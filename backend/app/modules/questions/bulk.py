"""Bulk question upload: parse the sheet, check every row, then save all or nothing.

Differences from TF on purpose: nothing is saved unless every row is valid (no
half-imported files to clean up), and errors come back per row and column
instead of inside a base64 workbook.
"""

import io
import json
import secrets
import zipfile
from dataclasses import dataclass, field
from typing import Any

from openpyxl import load_workbook
from pydantic import ValidationError

from app.core.errors import AppError, ValidationAppError
from app.db.utils import utcnow
from app.domain.catalog import ModuleDef
from app.domain.questions import QuestionType
from app.modules.catalog import registry
from app.modules.courses import registry as course_registry
from app.modules.media import repository as media_repo
from app.modules.media import service as media
from app.modules.passages import repository as passages_repo
from app.modules.questions import repository, service, validation
from app.modules.questions.bulk_columns import OPTION_COLUMNS, SHEET
from app.modules.questions.schemas import QuestionIn

MAX_ROWS = 1000
MAX_SHEET_BYTES = 5 * 1024 * 1024
MAX_ZIP_BYTES = 50 * 1024 * 1024
MAX_ZIP_ENTRIES = 500
T = QuestionType


@dataclass
class RowError:
    row: int
    column: str
    message: str


@dataclass
class Media:
    data: bytes
    content_type: str
    kind: str
    token: str = field(default_factory=lambda: secrets.token_urlsafe(18))


class RowFailed(Exception):
    def __init__(self, column: str, message: str) -> None:
        super().__init__(message)
        self.column = column
        self.message = message


# ---------- cell helpers ----------


def _text(row: dict[str, Any], name: str) -> str:
    value = row.get(name)
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def _bool(row: dict[str, Any], name: str) -> bool:
    return _text(row, name).lower() in {"true", "yes", "y", "1"}


def _int(row: dict[str, Any], name: str, default: int | None = None) -> int | None:
    text = _text(row, name)
    if not text:
        return default
    try:
        return int(float(text))
    except ValueError as exc:
        raise RowFailed(name, "must be a whole number") from exc


def _float(row: dict[str, Any], name: str, default: float) -> float:
    text = _text(row, name)
    try:
        return float(text) if text else default
    except ValueError as exc:
        raise RowFailed(name, "must be a number") from exc


def _json(row: dict[str, Any], name: str) -> Any:
    text = _text(row, name)
    if not text:
        return []
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise RowFailed(name, f"is not valid JSON ({exc.msg})") from exc


def _pairs(text: str, column: str, sep: str = ":") -> dict[str, str]:
    out: dict[str, str] = {}
    for part in [p for p in text.split("|") if p.strip()]:
        if sep not in part:
            raise RowFailed(column, f"'{part.strip()}' should look like KEY{sep}value")
        key, value = part.split(sep, 1)
        out[key.strip().upper()] = value.strip()
    return out


def _snake_blank(entry: dict[str, Any]) -> dict[str, Any]:
    """TF writes blanksJson in camelCase; accept both."""
    names = {"blankId": "blank_id", "blankAnswer": "blank_answer", "alternateAnswers": "alternate_answers", "correctOptions": "correct_options"}
    return {names.get(k, k): v for k, v in entry.items()}


# ---------- catalogue lookup ----------


def _find(items: list[Any], value: str) -> Any:
    wanted = value.strip().casefold()
    return next((i for i in items if i.key == wanted or i.title.casefold() == wanted), None)


def _place(row: dict[str, Any], skills: list[Any], modules: list[ModuleDef]) -> tuple[str, str, str | None, str | None]:
    component = _find(skills, _text(row, "componentName"))
    if component is None:
        raise RowFailed("componentName", "is not a component in the catalogue")
    module = _find([m for m in modules if m.skill == component.key], _text(row, "moduleName"))
    if module is None:
        raise RowFailed("moduleName", f"is not a module of {component.title}")
    area_key = topic_key = None
    if _text(row, "areaName"):
        area = _find(list(module.areas), _text(row, "areaName"))
        if area is None:
            raise RowFailed("areaName", f"is not an area of {module.title}")
        area_key = area.key
        if _text(row, "topicName"):
            topic = _find(list(area.topics), _text(row, "topicName"))
            if topic is None:
                raise RowFailed("topicName", f"is not a topic of {area.title}")
            topic_key = topic.key
    elif _text(row, "topicName"):
        raise RowFailed("areaName", "is needed when a topic is given")
    return component.key, module.key, area_key, topic_key


# ---------- one row -> QuestionIn ----------


def _solution(qtype: QuestionType, row: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """(solution fields, extra top-level fields) for the row's type."""
    sol: dict[str, Any] = {"answer_explanation": _text(row, "answerExplanation")}
    extra: dict[str, Any] = {}
    options = {c[-1]: _text(row, c) for c in OPTION_COLUMNS if _text(row, c)}
    if qtype in (T.MCQ, T.IDENTIFYING_INFORMATION, T.READING_COMPREHENSION, T.SELECT_IN_PASSAGE):
        correct = [c.strip().upper() for c in _text(row, "correctOptions").split(",") if c.strip()]
        if qtype == T.SELECT_IN_PASSAGE:  # sentences are keyed 0, 1, 2...
            letters = list(options)
            options = {str(i): options[k] for i, k in enumerate(letters)}
            correct = [str(letters.index(c)) for c in correct if c in letters]
        sol.update(options=options, correct_options=correct, passage=_text(row, "passage"))
        extra.update(is_multi_answer=_bool(row, "isMultiAnswer"), correct_option_limit=_int(row, "correctOptionLimit"))
    elif qtype in (T.SUMMARY_COMPLETION_BLANKS, T.MULTIPLE_SENTENCE_ENDINGS, T.FLOW_CHART_COMPLETION):
        sol.update(options=options, blanks=[_snake_blank(b) for b in _json(row, "blanksJson")], steps=_json(row, "stepsJson"))
    elif qtype in (T.MATCH_THE_FOLLOWING, T.MATCHING_FEATURES, T.PLAN_MAP_DIAGRAM_LABELLING):
        left = _pairs(_text(row, "matchingOptionsLHS"), "matchingOptionsLHS")
        right = _pairs(_text(row, "matchingOptionsRHS"), "matchingOptionsRHS")
        sol.update(
            matching={**left, **right},
            correct_matching=_pairs(_text(row, "correctMatching"), "correctMatching", "="),
            left_column_label=_text(row, "leftColumnLabel"), right_column_label=_text(row, "rightColumnLabel"),
        )
    elif qtype == T.JUMBLED_SENTENCES:
        sol["pieces"] = [p.strip() for p in _text(row, "orderedPieces").split("|") if p.strip()]
    elif _text(row, "blanksJson"):
        sol["blanks"] = [_snake_blank(b) for b in _json(row, "blanksJson")]
    criteria = [c.strip() for c in _text(row, "rubricCriteria").split("|") if c.strip()]
    if criteria or _text(row, "rubricInstructions"):
        extra["rubric"] = {"criteria": criteria, "instructions": _text(row, "rubricInstructions")}
    if _text(row, "passage") and "passage" not in sol:
        sol["passage"] = _text(row, "passage")
    sol["reference_text"] = _text(row, "referenceText")
    extra.update(
        max_words=_int(row, "maxWords"), speaking_time=_int(row, "speakingTime"),
        preparation_time=_int(row, "preparationTime"), replay_limit=_int(row, "replayLimit"),
        passage_view_time=_int(row, "passageViewTime"),
    )
    return sol, extra


def _status(text: str) -> str:
    value = text.strip().lower() or "draft"
    return "draft" if value == "new" else value


def build_question(row: dict[str, Any], place: tuple[str, str, str | None, str | None], passages: dict[str, Any], files: dict[str, Media]) -> QuestionIn:
    type_text = _text(row, "questionType").upper() or "MCQ"
    try:
        qtype = QuestionType(type_text)
    except ValueError as exc:
        raise RowFailed("questionType", f"'{type_text}' is not a supported type") from exc
    component, module, area, topic = place
    sol, extra = _solution(qtype, row)

    images = [n.strip() for n in _text(row, "questionImages").split("|") if n.strip()]
    for name in images:
        if name not in files or files[name].kind != "image":
            raise RowFailed("questionImages", f"'{name}' is not an image in the media zip")

    paragraph_id = None
    if _text(row, "paragraphTitle"):
        found = passages.get(passages_repo.title_key(_text(row, "paragraphTitle")))
        if found is None:
            raise RowFailed("paragraphTitle", "no saved passage has this title")
        paragraph_id = str(found)

    payload = {
        "question_title": _text(row, "questionTitle"),
        "question_description": _text(row, "questionDescription"),
        "instructions": _text(row, "instructions"),
        "type": qtype,
        "applications": [a.strip().lower() for a in (_text(row, "applications") or "placement").split(",") if a.strip()],
        "difficulty_level": (_text(row, "difficultyLevel") or "easy").lower(),
        "status": _status(_text(row, "status")),
        "component": component, "module": module, "area": area, "topic": topic,
        "marks": _float(row, "marks", 1), "duration": _int(row, "duration", 60),
        "is_shuffle_option": _bool(row, "isShuffleOption"),
        "paragraph_id": paragraph_id,
        "resource": {
            "image_ids": [files[n].token for n in images], "audio_id": None,
            "audio_script": _text(row, "audioScript") or "",
        },
        "keywords": [k.strip() for k in _text(row, "keywords").split(",") if k.strip()],
        "solution": sol,
        **{k: v for k, v in extra.items() if v is not None},
    }
    try:
        return validation.check(QuestionIn.model_validate(payload))
    except ValidationError as exc:
        first = exc.errors()[0]
        raise RowFailed(".".join(str(p) for p in first["loc"]), first["msg"]) from exc
    except AppError as exc:
        raise RowFailed("question", exc.message) from exc


# ---------- the file ----------


def read_rows(data: bytes) -> list[dict[str, Any]]:
    if len(data) > MAX_SHEET_BYTES:
        raise ValidationAppError("The sheet can be at most 5 MB.")
    try:
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:  # openpyxl raises several types for a bad file
        raise ValidationAppError("This is not a readable .xlsx file.") from exc
    sheet = book[SHEET] if SHEET in book.sheetnames else book.worksheets[0]
    rows = sheet.iter_rows(values_only=True)
    header = [str(h).strip() if h is not None else "" for h in next(rows, ())]
    if "questionTitle" not in header:
        raise ValidationAppError(f"The '{SHEET}' sheet must start with the template's header row.")
    out = []
    for values in rows:
        if values is None or all(v in (None, "") for v in values):
            continue
        out.append(dict(zip(header, values, strict=False)))
        if len(out) > MAX_ROWS:
            raise ValidationAppError(f"Upload at most {MAX_ROWS} questions at a time.")
    if not out:
        raise ValidationAppError("The sheet has no questions.")
    return out


def read_media(data: bytes | None) -> dict[str, Media]:
    if not data:
        return {}
    if len(data) > MAX_ZIP_BYTES:
        raise ValidationAppError("The media zip can be at most 50 MB.")
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise ValidationAppError("The media file is not a valid zip.") from exc
    entries = [i for i in archive.infolist() if not i.is_dir()]
    if len(entries) > MAX_ZIP_ENTRIES:
        raise ValidationAppError(f"The media zip can hold at most {MAX_ZIP_ENTRIES} files.")
    files: dict[str, Media] = {}
    for info in entries:
        name = info.filename.rsplit("/", 1)[-1]
        if info.file_size > media.MAX_AUDIO_BYTES:  # checked before reading: no zip bombs
            raise ValidationAppError(f"'{name}' is larger than 10 MB.")
        content = archive.read(info)
        detected = media.sniff(content)
        if detected is None:
            continue  # not audio or an image; ignored unless a row refers to it
        files[name] = Media(data=content, content_type=detected[0], kind=detected[1])
    return files


async def import_questions(actor: dict[str, Any], sheet: bytes, media_zip: bytes | None) -> tuple[int, list[RowError]]:
    rows = read_rows(sheet)
    files = read_media(media_zip)
    snap = await registry.snapshot()
    course_keys = await course_registry.keys()
    passages = await passages_repo.by_titles([_text(r, "paragraphTitle") for r in rows if _text(r, "paragraphTitle")])

    errors: list[RowError] = []
    built: list[tuple[int, QuestionIn]] = []
    for index, row in enumerate(rows, start=2):  # row 1 is the header
        try:
            place = _place(row, list(snap.skills), list(snap.modules))
            q = build_question(row, place, passages, files)
            if unknown := sorted(set(q.applications) - course_keys):
                raise RowFailed("applications", f"unknown course: {', '.join(unknown)}")
            built.append((index, q))
        except RowFailed as exc:
            errors.append(RowError(index, exc.column, exc.message))

    seen: dict[tuple[str, str], int] = {}
    for index, q in built:
        key = (q.module, repository.title_key(q.question_title))
        if key in seen:
            errors.append(RowError(index, "questionTitle", f"same title as row {seen[key]} in this module"))
        seen.setdefault(key, index)
    for module, title in await repository.existing_title_keys(list(seen)):
        errors.append(RowError(seen[(module, title)], "questionTitle", "a question with this title is already in the bank"))
    if errors:
        return 0, sorted(errors, key=lambda e: e.row)

    used = {t for _, q in built for t in [*q.resource.image_ids, *([q.resource.audio_id] if q.resource.audio_id else [])]}
    for name, item in files.items():
        if item.token in used:
            await media_repo.store(item.data, token=item.token, filename=name, content_type=item.content_type, kind=item.kind, owner=actor["_id"])

    now = utcnow()
    docs = []
    for _, q in built:
        doc = service.to_document(q)
        doc.update(
            created_by=actor["_id"], created_by_name=actor.get("full_name", ""), updated_by_name=actor.get("full_name", ""),
            created_at=now, updated_at=now, in_use=False,
        )
        docs.append(doc)
    return await repository.insert_many(docs), []
