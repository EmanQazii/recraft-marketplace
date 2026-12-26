"""Downloads of an analytics report: CSV for spreadsheets and a printable A4 PDF.

The CSV keeps raw numbers (rupees as whole numbers, no separators) so Excel can sum them; it is
UTF-8 with a byte-order mark so Excel opens names correctly. The PDF formats everything for
reading: measures with their change, bar charts and the tables.
"""

import csv
import io
from datetime import date
from pathlib import Path
from typing import Any

from fpdf import FPDF

from app.schemas.analytics import AnalyticsReportOut, AnalyticsSeries, AnalyticsTable
from app.services.analytics import PKT

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
UNIT_SUFFIX = {"rs": " (Rs)", "percent": " (%)", "hours": " (hours)", "kg": " (kg)"}

# The admin dashboard's Workshop olive palette.
OLIVE = (46, 56, 40)
OLIVE_SOFT = (233, 231, 221)
TURMERIC = (226, 169, 59)
INK = (31, 35, 24)
MUTED = (98, 104, 86)
LINE_COLOURS = [(46, 56, 40), (226, 169, 59), (121, 169, 204)]


INSIGHTS = ("seller", "craftsman")


def filename(report: AnalyticsReportOut, ext: str) -> str:
    kind = f"{report.key}-statement" if report.key in INSIGHTS else report.key
    return f"recraft-{kind}-{report.period.start.isoformat()}-to-{report.period.end.isoformat()}.{ext}"


# ---------- formatting ----------

def _date(d: date | str) -> str:
    d = date.fromisoformat(d) if isinstance(d, str) else d
    return f"{d.day} {d.strftime('%b %Y')}"


def _period(report: AnalyticsReportOut) -> str:
    p = report.period
    return _date(p.start) if p.start == p.end else f"{_date(p.start)} to {_date(p.end)}"


def _grouped(v: float, digits: int = 0) -> str:
    return f"{v:,.{digits}f}"


def fmt(v: Any, unit: str) -> str:
    if v is None or v == "":
        return "–"
    if unit == "text":
        return str(v)
    if unit == "date":
        return _date(v)
    v = float(v)
    if unit == "rs":
        return f"Rs {_grouped(v)}"
    if unit == "percent":
        return f"{_grouped(v, 1)}%"
    if unit == "hours":
        if v >= 48:
            return f"{_grouped(v / 24, 1)} days"
        if v >= 1:
            return f"{_grouped(v, 1)} h"
        return f"{round(v * 60)} min" if v * 60 >= 1 else "Under 1 min"
    if unit == "rating":
        return f"{v:.2f}"
    if unit == "kg":
        return f"{_grouped(v, 1)} kg"
    return _grouped(v, 0 if v == int(v) else 1)


def change_pct(value: float | None, previous: float | None) -> float | None:
    if value is None or not previous:
        return None
    return round((value - previous) * 100 / previous, 1)


def _change_text(value: float | None, previous: float | None, unit: str, compared: bool) -> str:
    if not compared:
        return "Right now"
    if previous is None:
        return "No data in the previous period"
    if value == previous:
        return "Same as the previous period"
    pct = change_pct(value, previous)
    if pct is None:
        return f"Previous period: {fmt(previous, unit)}"
    return f"{'Up' if pct > 0 else 'Down'} {abs(pct):g}% on {fmt(previous, unit)}"


def _bucket_label(d: date, interval: str) -> str:
    return d.strftime("%b %Y") if interval == "month" else f"{d.day} {d.strftime('%b')}"


# ---------- CSV ----------

def to_csv(report: AnalyticsReportOut) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    p = report.period
    w.writerow([f"ReCraft: {report.title}"])
    w.writerow(["Period", p.start.isoformat(), p.end.isoformat()])
    w.writerow(["Previous period", p.previous_start.isoformat(), p.previous_end.isoformat()])
    w.writerow(["Generated", report.generated_at.astimezone(PKT).strftime("%Y-%m-%d %H:%M"), "Pakistan time"])
    w.writerow([])
    w.writerow(["Summary"])
    w.writerow(["Measure", "This period", "Previous period", "Change (%)", "Unit"])
    for m in report.metrics:
        w.writerow([m.label, _raw(m.value), _raw(m.previous), _raw(change_pct(m.value, m.previous)), m.unit])
    for s in report.series:
        w.writerow([])
        w.writerow([f"{s.title} by {p.interval}{UNIT_SUFFIX.get(s.unit, '')}"])
        w.writerow(["Date", *[line.label for line in s.lines]])
        for pt in s.points:
            w.writerow([pt.bucket.isoformat(), *[_raw(pt.values.get(line.key)) for line in s.lines]])
    for t in report.tables:
        w.writerow([])
        w.writerow([t.title])
        if t.note:
            w.writerow([t.note])
        w.writerow([c.label + UNIT_SUFFIX.get(c.unit, "") for c in t.columns])
        for row in t.rows:
            w.writerow([_raw(row.get(c.key)) for c in t.columns])
        if not t.rows:
            w.writerow(["Nothing in this period"])
    if report.notes:
        w.writerow([])
        w.writerow(["How these numbers are counted"])
        for note in report.notes:
            w.writerow([note])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def _raw(v: Any) -> Any:
    if v is None:
        return ""
    if isinstance(v, float) and v == int(v):
        return int(v)
    return v


# ---------- PDF ----------

class _Pdf(FPDF):
    def __init__(self, report: AnalyticsReportOut):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.report = report
        self.add_font("Roboto", "", str(FONTS / "Roboto-Regular.ttf"))
        self.add_font("Roboto", "B", str(FONTS / "Roboto-Bold.ttf"))
        self.set_margins(15, 15, 15)
        self.set_auto_page_break(True, margin=18)
        self.c_margin = 1.5
        self.set_title(f"ReCraft {report.title}, {_period(report)}")
        self.set_author("ReCraft")

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("Roboto", "", 8)
        self.set_text_color(*MUTED)
        at = self.report.generated_at.astimezone(PKT)
        source = "statement" if self.report.key in INSIGHTS else "admin report"
        self.cell(0, 5, f"ReCraft {source}, made {_date(at.date())} at {at.strftime('%H:%M')} Pakistan time")
        self.set_x(self.l_margin)
        self.cell(0, 5, f"Page {self.page_no()} of {{nb}}", align="R")

    @property
    def width(self) -> float:
        return self.w - self.l_margin - self.r_margin

    def ensure(self, h: float) -> None:
        if self.get_y() + h > self.page_break_trigger:
            self.add_page()


def _fit(pdf: FPDF, text: str, width: float) -> str:
    if pdf.get_string_width(text) <= width:
        return text
    while text and pdf.get_string_width(text + "…") > width:
        text = text[:-1]
    return text + "…"


def _header(pdf: _Pdf) -> None:
    r = pdf.report
    pdf.set_fill_color(*OLIVE)
    pdf.rect(0, 0, pdf.w, 34, style="F")
    pdf.set_xy(15, 9)
    pdf.set_font("Roboto", "B", 10)
    pdf.set_text_color(*TURMERIC)
    pdf.cell(0, 5, "ReCraft")
    pdf.set_xy(15, 15)
    pdf.set_font("Roboto", "B", 20)
    pdf.set_text_color(243, 240, 229)
    pdf.cell(0, 9, r.title)
    pdf.set_xy(15, 25)
    pdf.set_font("Roboto", "", 10)
    pdf.cell(0, 5, f"{_period(r)}, compared with {_date(r.period.previous_start)} to "
                   f"{_date(r.period.previous_end)}")
    pdf.set_xy(15, 40)
    pdf.set_text_color(*MUTED)
    pdf.set_font("Roboto", "", 10)
    pdf.multi_cell(pdf.width, 5, r.description)
    pdf.ln(3)


def _metrics(pdf: _Pdf) -> None:
    cols, gap, h = 3, 4, 23
    w = (pdf.width - gap * (cols - 1)) / cols
    for i, m in enumerate(pdf.report.metrics):
        if i % cols == 0:
            pdf.ensure(h + gap)
            y = pdf.get_y()
        x = pdf.l_margin + (i % cols) * (w + gap)
        pdf.set_fill_color(*OLIVE_SOFT)
        pdf.rect(x, y, w, h, style="F")
        pdf.set_xy(x + 4, y + 3)
        pdf.set_font("Roboto", "", 8.5)
        pdf.set_text_color(*MUTED)
        pdf.cell(w - 8, 4, _fit(pdf, m.label, w - 8))
        pdf.set_xy(x + 4, y + 8)
        pdf.set_font("Roboto", "B", 15)
        pdf.set_text_color(*INK)
        pdf.cell(w - 8, 7, _fit(pdf, fmt(m.value, m.unit), w - 8))
        pdf.set_xy(x + 4, y + 16)
        pdf.set_font("Roboto", "", 7.5)
        pdf.set_text_color(*MUTED)
        pdf.cell(w - 8, 4, _fit(pdf, _change_text(m.value, m.previous, m.unit, m.compared), w - 8))
        if i % cols == cols - 1 or i == len(pdf.report.metrics) - 1:
            pdf.set_xy(pdf.l_margin, y + h + gap)
    pdf.ln(2)


def _chart(pdf: _Pdf, s: AnalyticsSeries) -> None:
    chart_h, label_w = 48, 22
    pdf.ensure(chart_h + 24)
    pdf.set_font("Roboto", "B", 12)
    pdf.set_text_color(*INK)
    pdf.cell(0, 7, s.title, new_x="LMARGIN", new_y="NEXT")
    # Legend
    pdf.set_font("Roboto", "", 8)
    x = pdf.l_margin
    for i, line in enumerate(s.lines):
        pdf.set_fill_color(*LINE_COLOURS[i % len(LINE_COLOURS)])
        pdf.rect(x, pdf.get_y() + 1.2, 3, 3, style="F")
        pdf.set_xy(x + 4.5, pdf.get_y())
        pdf.set_text_color(*MUTED)
        pdf.cell(pdf.get_string_width(line.label) + 2, 5.5, line.label)
        x += pdf.get_string_width(line.label) + 11
    pdf.ln(7)
    top = pdf.get_y()
    left = pdf.l_margin + label_w
    width = pdf.width - label_w
    peak = max([v for pt in s.points for v in pt.values.values()] + [0])
    # Axis labels and guide lines
    pdf.set_draw_color(*OLIVE_SOFT)
    pdf.set_line_width(0.2)
    for frac in (0, 0.5, 1):
        y = top + chart_h * (1 - frac)
        pdf.line(left, y, left + width, y)
        pdf.set_xy(pdf.l_margin, y - 2)
        pdf.set_font("Roboto", "", 7)
        pdf.set_text_color(*MUTED)
        pdf.cell(label_w - 2, 4, fmt(peak * frac, s.unit) if peak else ("0" if frac == 0 else ""), align="R")
    n = max(len(s.points), 1)
    slot = width / n
    lines = len(s.lines)
    bar = max(min(slot * 0.8 / lines, 8), 0.4)
    for i, pt in enumerate(s.points):
        for j, line in enumerate(s.lines):
            v = pt.values.get(line.key, 0)
            if peak and v > 0:
                h = chart_h * v / peak
                pdf.set_fill_color(*LINE_COLOURS[j % len(LINE_COLOURS)])
                bx = left + i * slot + (slot - bar * lines) / 2 + j * bar
                pdf.rect(bx, top + chart_h - h, bar, h, style="F")
    # Date labels, at most about eight
    step = max(1, -(-n // 8))
    pdf.set_font("Roboto", "", 7)
    pdf.set_text_color(*MUTED)
    for i in range(0, n, step):
        pdf.set_xy(left + i * slot - 8 + slot / 2, top + chart_h + 1)
        pdf.cell(16, 4, _bucket_label(s.points[i].bucket, pdf.report.period.interval), align="C")
    if not peak:
        pdf.set_xy(left, top + chart_h / 2 - 3)
        pdf.set_font("Roboto", "", 9)
        pdf.cell(width, 6, "Nothing in this period", align="C")
    pdf.set_xy(pdf.l_margin, top + chart_h + 9)


def _widths(pdf: _Pdf, t: AnalyticsTable) -> list[float]:
    """Each column as wide as its heading and values need; text columns take what is left over
    or give way when the table is too wide."""
    natural = []
    for c in t.columns:
        pdf.set_font("Roboto", "B", 8)
        w = pdf.get_string_width(c.label)
        pdf.set_font("Roboto", "", 8.5)
        for row in t.rows[:60]:
            w = max(w, pdf.get_string_width(fmt(row.get(c.key), c.unit)))
        natural.append(min(w + 2 * pdf.c_margin + 1, 75 if c.unit == "text" else 40))
    text = [i for i, c in enumerate(t.columns) if c.unit == "text"] or list(range(len(t.columns)))
    spare = pdf.width - sum(natural)
    flex = sum(natural[i] for i in text) or 1
    return [w + spare * w / flex if i in text else w for i, w in enumerate(natural)]


def _table(pdf: _Pdf, t: AnalyticsTable) -> None:
    row_h = 6.5
    pdf.ensure(7 + (5 if t.note else 0) + row_h * 3)
    pdf.set_font("Roboto", "B", 12)
    pdf.set_text_color(*INK)
    pdf.cell(0, 7, t.title, new_x="LMARGIN", new_y="NEXT")
    if t.note:
        pdf.set_font("Roboto", "", 8.5)
        pdf.set_text_color(*MUTED)
        pdf.multi_cell(pdf.width, 4.5, t.note, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)
    widths = _widths(pdf, t)

    def head() -> None:
        pdf.set_fill_color(*OLIVE)
        pdf.set_text_color(243, 240, 229)
        pdf.set_font("Roboto", "B", 8)
        for c, w in zip(t.columns, widths, strict=True):
            pdf.cell(w, row_h, _fit(pdf, c.label, w - 3), fill=True, align="L" if c.unit == "text" else "R")
        pdf.ln(row_h)

    head()
    pdf.set_font("Roboto", "", 8.5)
    if not t.rows:
        pdf.set_text_color(*MUTED)
        pdf.cell(pdf.width, row_h, "Nothing in this period", new_x="LMARGIN", new_y="NEXT")
    for i, row in enumerate(t.rows):
        if pdf.get_y() + row_h > pdf.page_break_trigger:
            pdf.add_page()
            head()
            pdf.set_font("Roboto", "", 8.5)
        pdf.set_fill_color(*(OLIVE_SOFT if i % 2 else (255, 255, 255)))
        pdf.set_text_color(*INK)
        for c, w in zip(t.columns, widths, strict=True):
            pdf.cell(w, row_h, _fit(pdf, fmt(row.get(c.key), c.unit), w - 3), fill=True,
                     align="L" if c.unit == "text" else "R")
        pdf.ln(row_h)
    pdf.ln(5)


def to_pdf(report: AnalyticsReportOut) -> bytes:
    pdf = _Pdf(report)
    pdf.add_page()
    _header(pdf)
    _metrics(pdf)
    for s in report.series:
        _chart(pdf, s)
    for t in report.tables:
        _table(pdf, t)
    if report.notes:
        pdf.ensure(20)
        pdf.set_font("Roboto", "B", 11)
        pdf.set_text_color(*INK)
        pdf.cell(0, 7, "How these numbers are counted", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Roboto", "", 9)
        pdf.set_text_color(*MUTED)
        for note in report.notes:
            pdf.multi_cell(pdf.width, 4.8, note, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1.5)
    return bytes(pdf.output())

