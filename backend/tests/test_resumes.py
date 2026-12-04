"""Resume extraction limits, safe names, the offline profile and starting an HR interview."""

import io
import zipfile
from typing import Any

import pytest
from bson import ObjectId

from app.core.errors import ValidationAppError
from app.modules.interview import service as interviews
from app.modules.interview.schemas import StartInterviewIn
from app.modules.resumes import extract, service

BODY = (
    "Priya Sharma - Final-year B.Tech CSE student\n"
    "Skills: Python, React, SQL, Communication\n"
    "Project: Built a campus events app used by 800 students.\n"
    "Internship: Data analyst intern at a retail start-up, built weekly sales dashboards."
)


def pdf_with(text: str) -> bytes:
    """A minimal one-page PDF whose page draws `text`."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % i + body + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1))
    for off in offsets:
        out.write(b"%010d 00000 n \n" % off)
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref))
    return out.getvalue()


def docx_with(xml: str, name: str = "word/document.xml") -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(name, xml)
    return out.getvalue()


def paragraphs(*texts: str) -> str:
    runs = "".join(f"<w:p><w:r><w:t xml:space=\"preserve\">{t}</w:t></w:r></w:p>" for t in texts)
    return f"<w:document><w:body>{runs}</w:body></w:document>"


def test_plain_text_is_cleaned_and_kept() -> None:
    text, source = extract.extract(("  " + BODY + "\x00\x07\n\n\n\n").encode())
    assert source == "text" and text == BODY


def test_pdf_text_is_extracted() -> None:
    sentence = "Final year student with Python and React projects and an internship in data analysis " * 3
    text, source = extract.extract(pdf_with(sentence))
    assert source == "pdf" and "Python and React" in text


def test_docx_runs_become_lines_and_escapes_are_decoded() -> None:
    text, source = extract.extract(docx_with(paragraphs(*BODY.replace("&", "&amp;").splitlines(), "R&amp;D club lead")))
    assert source == "docx"
    assert text.splitlines()[0].startswith("Priya Sharma") and "R&D club lead" in text


def test_docx_entities_are_never_expanded() -> None:
    xml = '<!DOCTYPE d [<!ENTITY boom "BOOMBOOMBOOM">]>' + paragraphs(*BODY.splitlines(), "&boom;")
    text, _ = extract.extract(docx_with(xml))
    assert "BOOMBOOMBOOM" not in text.replace("&boom;", "")


def test_oversized_docx_xml_is_refused() -> None:
    big = paragraphs("x" * (extract.MAX_DOCX_XML_BYTES + 10))
    with pytest.raises(ValidationAppError, match="too large"):
        extract.extract(docx_with(big))


@pytest.mark.parametrize(
    "data",
    [
        b"x" * (extract.MAX_FILE_BYTES + 1),  # too big
        b"\xff\xfe\x00binary",  # not text
        docx_with("<x/>", name="other.xml"),  # a zip that is not a Word document
        b"PK\x03\x04 broken zip",
        b"%PDF-1.4 broken",
        b"Too short to be a resume.",
    ],
)
def test_bad_uploads_get_a_friendly_error(data: bytes) -> None:
    with pytest.raises(ValidationAppError):
        extract.extract(data)


def test_text_is_capped() -> None:
    assert len(extract.checked("word " * 10_000)) == extract.MAX_TEXT_CHARS


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("C:\\Users\\me\\My CV (final).pdf", "My CV (final).pdf"),
        ("../../etc/passwd", "passwd"),
        ("<script>alert(1)</script>.docx", "script.docx"),
        ("", None),
        ("<>", None),
    ],
)
def test_file_names_are_display_only(raw: str, expected: str | None) -> None:
    assert service.safe_file_name(raw) == expected


def test_offline_profile_reads_headline_and_skills() -> None:
    profile = service.fallback_profile(BODY)
    assert profile.headline.startswith("Priya Sharma")
    assert profile.skills == ["Python", "React", "SQL", "Communication"]


def _fake_store(monkeypatch: pytest.MonkeyPatch, resume: str | None) -> dict[str, Any]:
    """The HR agent is unreachable here (conftest), so the planned round is used."""
    saved: dict[str, Any] = {}

    async def for_interview(_: ObjectId) -> dict[str, Any] | None:
        return {"text": resume, "profile": service.fallback_profile(resume).model_dump()} if resume else None

    async def insert(doc: dict[str, Any]) -> dict[str, Any]:
        saved.update(doc, _id=ObjectId(), created_at=__import__("datetime").datetime.now())
        return saved

    monkeypatch.setattr(interviews.resumes, "for_interview", for_interview)
    monkeypatch.setattr(interviews.repository, "insert", insert)
    return saved


async def test_hr_interview_works_without_resume_or_jd(monkeypatch: pytest.MonkeyPatch) -> None:
    saved = _fake_store(monkeypatch, None)
    out = await interviews.start({"_id": ObjectId()}, StartInterviewIn(role="  Java   developer "))
    assert out.role == "Java developer" and not out.used_resume and not out.has_job_description
    # One question at a time: the introduction first, the rest planned.
    assert len(out.questions) == 1 and out.questions[0].text.startswith("Tell me about yourself")
    assert out.main_questions == 7 and out.main_asked == 1
    assert len(saved["fallback_questions"]) == 7 and "Java developer" in saved["fallback_questions"][1]
    assert saved["mode"] == "hr" and saved["engine"] == "fallback"


async def test_hr_interview_uses_resume_and_jd_when_given(monkeypatch: pytest.MonkeyPatch) -> None:
    saved = _fake_store(monkeypatch, BODY)
    body = StartInterviewIn(role="Data analyst", job_description="SQL\n\n\n\nExcel  ")
    out = await interviews.start({"_id": ObjectId()}, body)
    assert out.used_resume and out.has_job_description
    assert saved["job_description"] == "SQL\n\nExcel"
    assert saved["resume_profile"]["headline"].startswith("Priya Sharma")
    assert "resume" in saved["fallback_questions"][2] and "job description" in saved["fallback_questions"][3]


async def test_hr_interview_can_skip_a_saved_resume(monkeypatch: pytest.MonkeyPatch) -> None:
    saved = _fake_store(monkeypatch, BODY)
    out = await interviews.start({"_id": ObjectId()}, StartInterviewIn(role="Tester", use_resume=False))
    assert not out.used_resume and saved["resume_profile"] is None


def test_hr_interview_role_is_required() -> None:
    with pytest.raises(ValueError):
        StartInterviewIn(role="")


def test_old_interviews_show_a_readable_role() -> None:
    assert interviews.role_text({"role": "data_analyst"}) == "Data Analyst"
    assert interviews.role_text({"role": "general"}) == "Graduate / fresher role"
    assert interviews.role_text({"role": "Java developer"}) == "Java developer"
