import io

from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.membership.api import spreadsheet_safe

TITLE = "National Democratic Congress Tolon Constituency: summary"


def cell(value):
    return value if isinstance(value, int) else spreadsheet_safe(value)


def xlsx(sections: list[dict]) -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.title = "Summary"
    sheet.append([TITLE])
    sheet["A1"].font = Font(bold=True, size=14)
    sheet.append([f"Produced {timezone.localtime():%d %B %Y %H:%M}"])
    for section in sections:
        sheet.append([])
        sheet.append([section["title"]])
        sheet.cell(sheet.max_row, 1).font = Font(bold=True)
        sheet.append(section["columns"])
        for row in section["rows"]:
            sheet.append([cell(v) for v in row])
        if section["note"]:
            sheet.append([section["note"]])
    sheet.column_dimensions["A"].width = 40
    sheet.column_dimensions["B"].width = 20
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def pdf(sections: list[dict]) -> bytes:
    styles = getSampleStyleSheet()
    output = io.BytesIO()
    story = [
        Paragraph(TITLE, styles["Title"]),
        Paragraph(f"Produced {timezone.localtime():%d %B %Y %H:%M}. Internal use only.", styles["Normal"]),
    ]
    style = TableStyle(
        [
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]
    )

    def text(value):
        # Paragraph reads markup, so stored names are escaped.
        escaped = str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        return Paragraph(escaped, styles["Normal"])

    for section in sections:
        story += [Spacer(1, 12), Paragraph(section["title"], styles["Heading2"])]
        data = [section["columns"], *[[text(v) for v in row] for row in section["rows"]]]
        story.append(Table(data, colWidths=[300, 150], style=style, hAlign="LEFT", repeatRows=1))
        if section["note"]:
            story.append(Paragraph(section["note"], styles["Italic"]))
    SimpleDocTemplate(output, pagesize=A4, title=TITLE).build(story)
    return output.getvalue()
