"""Bulk upload: a per-type xlsx template, and the upload itself."""

import io
from typing import Annotated, Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile
from openpyxl import Workbook
from openpyxl.styles import Font
from pydantic import BaseModel

from app.api.deps import require
from app.core.rate_limit import limiter
from app.domain.questions import TYPE_LABELS, QuestionType
from app.modules.catalog import registry
from app.modules.questions import bulk
from app.modules.questions.bulk_columns import SHEET, columns_for, sample_row

router = APIRouter(prefix="/questions/bulk", tags=["question bank"])

Write = Annotated[dict[str, Any], Depends(require("questions", "write"))]
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class RowErrorOut(BaseModel):
    row: int
    column: str
    message: str


class BulkResultOut(BaseModel):
    created: int
    errors: list[RowErrorOut]


@router.get("/template")
async def template(_: Write, type: QuestionType = QuestionType.MCQ) -> Response:  # noqa: A002
    columns = columns_for(type)
    book = Workbook()
    sheet = book.active
    assert sheet is not None
    sheet.title = SHEET
    sheet.append([name for name, _ in columns])
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    sample = sample_row(type)
    sheet.append([sample.get(name, "") for name, _ in columns])

    notes = book.create_sheet("Instructions")
    notes.append(["Column", "What to put in it"])
    for name, note in columns:
        notes.append([name, note])
    notes.append([])
    notes.append(["questionType values", ", ".join(f"{t.value} ({TYPE_LABELS[t]})" for t in QuestionType)])

    catalogue = book.create_sheet("Catalogue")
    catalogue.append(["componentName", "moduleName", "areaName", "topicName"])
    snap = await registry.snapshot()
    skills = {s.key: s.title for s in snap.skills}
    for module in snap.modules:
        if not module.areas:
            catalogue.append([skills.get(module.skill, module.skill), module.title, "", ""])
        for area in module.areas:
            catalogue.append([skills.get(module.skill, module.skill), module.title, area.title, ""])
            for topic in area.topics:
                catalogue.append([skills.get(module.skill, module.skill), module.title, area.title, topic.title])

    buffer = io.BytesIO()
    book.save(buffer)
    filename = f"rhetora-questions-{type.value.lower()}.xlsx"
    return Response(
        content=buffer.getvalue(), media_type=XLSX,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )


@router.post("", response_model=BulkResultOut)
@limiter.limit("10/minute")
async def upload(
    request: Request,
    actor: Write,
    file: Annotated[UploadFile, File()],
    media_zip: Annotated[UploadFile | None, File()] = None,
) -> BulkResultOut:
    sheet = await file.read(bulk.MAX_SHEET_BYTES + 1)
    archive = await media_zip.read(bulk.MAX_ZIP_BYTES + 1) if media_zip is not None else None
    created, errors = await bulk.import_questions(actor, sheet, archive)
    return BulkResultOut(
        created=created,
        errors=[RowErrorOut(row=e.row, column=e.column, message=e.message) for e in errors],
    )
