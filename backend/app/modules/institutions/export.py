"""Spreadsheet export of a cohort's learner report."""

from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font

from app.modules.institutions.schemas import LearnerReportOut

HEADERS = ("Name", "Email", "Modules completed", "Average accuracy %", "APS score")


def learners_to_xlsx(report: LearnerReportOut, title: str) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Learners"

    sheet.append([title])
    sheet["A1"].font = Font(bold=True, size=14)
    sheet.append([])
    sheet.append(list(HEADERS))
    for cell in sheet[3]:
        cell.font = Font(bold=True)

    for row in report.items:
        sheet.append(
            [row.full_name, row.email, row.modules_completed, row.average_accuracy, row.aps_score or ""]
        )

    for column, width in zip("ABCDE", (28, 34, 20, 20, 14), strict=True):
        sheet.column_dimensions[column].width = width

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
