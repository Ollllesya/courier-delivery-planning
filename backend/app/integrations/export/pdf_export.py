from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.integrations.export.model import ExportCourier, ExportPlan, long_date

FONTS_DIR = Path(__file__).resolve().parents[2] / "resources" / "fonts"
FONT_REGULAR = "DejaVuSans"
FONT_BOLD = "DejaVuSans-Bold"
PAGE_MARGIN = 15 * mm
STOP_COLUMNS = ("Рейс", "Зупинка", "Посилка", "Адреса", "Вага, кг", "Пріоритет", "Статус")
STOP_COLUMN_WIDTHS = (12 * mm, 16 * mm, 20 * mm, 60 * mm, 16 * mm, 22 * mm, 34 * mm)
HEADER_FILL = colors.HexColor("#EEF1F4")
GRID_COLOR = colors.HexColor("#CBD2DB")


def _register_fonts() -> None:
    pdfmetrics.registerFont(TTFont(FONT_REGULAR, str(FONTS_DIR / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont(FONT_BOLD, str(FONTS_DIR / "DejaVuSans-Bold.ttf")))


def _styles() -> dict[str, ParagraphStyle]:
    return {
        "title": ParagraphStyle("title", fontName=FONT_BOLD, fontSize=18, leading=22, spaceAfter=8),
        "heading": ParagraphStyle(
            "heading", fontName=FONT_BOLD, fontSize=13, leading=17, spaceAfter=6
        ),
        "body": ParagraphStyle("body", fontName=FONT_REGULAR, fontSize=9, leading=12),
        "cell": ParagraphStyle("cell", fontName=FONT_REGULAR, fontSize=8, leading=10),
        "cellBold": ParagraphStyle("cellBold", fontName=FONT_BOLD, fontSize=8, leading=10),
    }


def _table(rows: list[list[Paragraph]], widths: tuple[float, ...]) -> Table:
    table = Table(rows, colWidths=widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), HEADER_FILL),
                ("GRID", (0, 0), (-1, -1), 0.4, GRID_COLOR),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return table


def _p(text: object, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(text)), style)


def _summary(plan: ExportPlan, styles: dict[str, ParagraphStyle]) -> list[object]:
    rows = [
        [_p(label, styles["cellBold"]), _p(value, styles["cell"])]
        for label, value in plan.summary_rows
    ]
    table = Table(rows, colWidths=(60 * mm, 110 * mm))
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, GRID_COLOR)]))
    return [_p(f"План доставки на {long_date(plan.date)}", styles["title"]), table]


def _courier_page(courier: ExportCourier, styles: dict[str, ParagraphStyle]) -> list[object]:
    head = f"{courier.full_name} · {courier.type_label} · {courier.phone}"
    sub = (
        f"Рейсів: {courier.trips_count} · посилок: {len(courier.stops)}"
        f" · завершення {courier.finish_time}"
    )
    rows = [[_p(name, styles["cellBold"]) for name in STOP_COLUMNS]]
    for stop in courier.stops:
        values = (
            stop.trip_number, stop.stop_order, stop.parcel_id, stop.address,
            f"{stop.weight_kg:g}".replace(".", ","), stop.priority, stop.status,
        )
        rows.append([_p(value, styles["cell"]) for value in values])
    return [
        PageBreak(),
        _p(head, styles["heading"]),
        _p(sub, styles["body"]),
        Spacer(1, 4 * mm),
        _table(rows, STOP_COLUMN_WIDTHS),
    ]


def _unassigned_page(plan: ExportPlan, styles: dict[str, ParagraphStyle]) -> list[object]:
    if not plan.unassigned:
        return []
    rows = [[_p(name, styles["cellBold"]) for name in ("Посилка", "Адреса", "Причина")]]
    rows += [
        [
            _p(u.parcel_id, styles["cell"]),
            _p(u.address, styles["cell"]),
            _p(u.reason, styles["cell"]),
        ]
        for u in plan.unassigned
    ]
    return [
        PageBreak(),
        _p("Не ввійшли в план", styles["heading"]),
        _table(rows, (24 * mm, 80 * mm, 66 * mm)),
    ]


def build_pdf(plan: ExportPlan) -> bytes:
    _register_fonts()
    styles = _styles()
    story: list[object] = _summary(plan, styles)
    for courier in plan.couriers:
        story += _courier_page(courier, styles)
    story += _unassigned_page(plan, styles)
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=PAGE_MARGIN,
        rightMargin=PAGE_MARGIN,
        topMargin=PAGE_MARGIN,
        bottomMargin=PAGE_MARGIN,
        title=f"План доставки на {long_date(plan.date)}",
    )
    document.build(story)
    return buffer.getvalue()
