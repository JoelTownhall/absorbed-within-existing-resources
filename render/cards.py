"""Render the decks to print-ready PDFs. Run: python -m render.cards

Writes one PDF per deck into build/, laid out 3x3 on A4 with crop marks.
Card faces follow the layout in the Print Guide: flags in the top corners,
difficulty large and central, N and P beneath it, relationship symbols and the
sponsor boxes lower down, quote at the base.
"""
from __future__ import annotations

import sys
import textwrap
from pathlib import Path

from reportlab.lib.colors import Color, HexColor, black, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from awer.cards import (load_crisis, load_idc_basic, load_idc_special,  # noqa: E402
                        load_npp)

OUT = Path(__file__).resolve().parents[1] / "build"
CARD_W, CARD_H = 63 * mm, 88 * mm
IDC_W, IDC_H = 44 * mm, 68 * mm
CRISIS_W, CRISIS_H = 88 * mm, 126 * mm
BLEED = 3 * mm

FAMILY = {
    "Defence": HexColor("#2F5496"),
    "Industry": HexColor("#548235"),
    "Social": HexColor("#C55A11"),
    "Culture": HexColor("#BF8F00"),
}
TOKEN = {
    "PM": HexColor("#5B2C6F"), "PMO": HexColor("#7D3C98"),
    "PMC-SEC": HexColor("#1F3864"), "PMC-EL2": HexColor("#2E75B6"),
    "TSY": HexColor("#117864"), "FIN": HexColor("#922B21"),
}
PILLAR_MARK = {"Safer": "SAFER", "Richer": "RICHER",
               "Fairer": "FAIRER", "Prouder": "PROUDER"}


def _wrap(c, text, x, y, width, font, size, leading, max_lines=None, align="left"):
    c.setFont(font, size)
    chars = max(8, int(width / (size * 0.5)))
    lines = textwrap.wrap(text, chars) or [""]
    if max_lines:
        lines = lines[:max_lines]
    for i, ln in enumerate(lines):
        yy = y - i * leading
        if align == "center":
            c.drawCentredString(x + width / 2, yy, ln)
        else:
            c.drawString(x, yy, ln)
    return y - len(lines) * leading


def _crop(c, x, y, w, h):
    c.setStrokeColor(Color(0, 0, 0, 0.45))
    c.setLineWidth(0.3)
    t = 2.6 * mm
    for px, py, dx, dy in ((x, y, -1, 0), (x, y, 0, -1), (x + w, y, 1, 0),
                           (x + w, y, 0, -1), (x, y + h, -1, 0), (x, y + h, 0, 1),
                           (x + w, y + h, 1, 0), (x + w, y + h, 0, 1)):
        c.line(px, py, px + dx * t, py + dy * t)


def _grid(c, w, h, n):
    """Yield (x, y) origins for n cards, paginating as needed."""
    pw, ph = A4
    cols = max(1, int((pw - 16 * mm) // w))
    rows = max(1, int((ph - 16 * mm) // h))
    per = cols * rows
    mx = (pw - cols * w) / 2
    my = (ph - rows * h) / 2
    for i in range(n):
        if i and i % per == 0:
            c.showPage()
        k = i % per
        col, row = k % cols, k // cols
        yield mx + col * w, ph - my - (row + 1) * h


# ------------------------------------------------------------------ NPP
def draw_npp(c, card, x, y):
    _crop(c, x, y, CARD_W, CARD_H)
    col = FAMILY[card.family]
    c.setStrokeColor(col)
    c.setLineWidth(0.8)
    c.rect(x, y, CARD_W, CARD_H)

    # top band
    c.setFillColor(col)
    c.rect(x, y + CARD_H - 15 * mm, CARD_W, 15 * mm, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 5.5)
    c.drawString(x + 3 * mm, y + CARD_H - 5 * mm, card.agency.upper())
    c.setFont("Helvetica", 5)
    c.drawRightString(x + CARD_W - 3 * mm, y + CARD_H - 5 * mm, card.card_id)
    _wrap(c, card.title, x + 3 * mm, y + CARD_H - 9.5 * mm,
          CARD_W - 6 * mm, "Helvetica-Bold", 7.2, 7.6, max_lines=2)

    # corner flags
    c.setFont("Helvetica-Bold", 5.5)
    if card.legislation:
        c.setFillColor(HexColor("#C00000"))
        c.drawString(x + 3 * mm, y + 69.5 * mm, "LEGISLATION")
    if card.tax:
        c.setFillColor(HexColor("#117864"))
        c.drawRightString(x + CARD_W - 3 * mm, y + 69.5 * mm, "TAX")

    # difficulty
    c.setFillColor(black)
    c.setFont("Helvetica-Bold", 24)
    c.drawCentredString(x + CARD_W / 2, y + 60 * mm, str(card.difficulty))
    c.setFont("Helvetica", 5)
    c.setFillColor(HexColor("#666666"))
    c.drawCentredString(x + CARD_W / 2, y + 56 * mm, "DIFFICULTY  (2d6)")

    # N and P
    c.setFillColor(col)
    c.setFont("Helvetica-Bold", 13)
    c.drawCentredString(x + CARD_W * 0.28, y + 47 * mm, f"N {card.n_value:+d}")
    c.setFillColor(HexColor("#8B4513"))
    c.drawCentredString(x + CARD_W * 0.72, y + 47 * mm, f"P {card.p_value:+d}")
    c.setFont("Helvetica-Bold", 5.5)
    c.setFillColor(col)
    c.drawCentredString(x + CARD_W * 0.28, y + 43 * mm, PILLAR_MARK[card.pillar])
    c.setFillColor(HexColor("#8B4513"))
    c.drawCentredString(x + CARD_W * 0.72, y + 43 * mm, "ANNOUNCEMENT")
    if card.secondary:
        c.setFillColor(HexColor("#555555"))
        c.setFont("Helvetica-Oblique", 5.5)
        p2, v2 = card.secondary
        c.drawCentredString(x + CARD_W / 2, y + 38.5 * mm, f"also {p2.lower()} {v2:+d}")

    # relationships — fixed slots so long lists cannot run into the boxes below
    if card.synergy:
        c.setFillColor(HexColor("#333333"))
        c.setFont("Helvetica-Bold", 5)
        c.drawString(x + 3 * mm, y + 33 * mm, "SYNERGY")
        _wrap(c, "  ".join(card.synergy), x + 3 * mm, y + 30 * mm,
              CARD_W - 6 * mm, "Helvetica", 5.5, 5.8, max_lines=1)
    if card.contradicts:
        c.setFillColor(HexColor("#C00000"))
        c.setFont("Helvetica-Bold", 5)
        c.drawString(x + 3 * mm, y + 26 * mm, "CONTRADICTS")
        _wrap(c, "  ".join(card.contradicts), x + 3 * mm, y + 23 * mm,
              CARD_W - 6 * mm, "Helvetica", 5.5, 5.8, max_lines=1)

    # sponsor boxes
    by = y + 15 * mm
    c.setStrokeColor(HexColor("#BBBBBB"))
    c.setLineWidth(0.4)
    bw = (CARD_W - 9 * mm) / 2
    for i, label in enumerate(("SPONSOR", "CO-SPONSOR")):
        bx = x + 3 * mm + i * (bw + 3 * mm)
        c.rect(bx, by, bw, 5.5 * mm)
        c.setFillColor(HexColor("#999999"))
        c.setFont("Helvetica", 4.2)
        c.drawString(bx + 1 * mm, by + 1.1 * mm, label)

    # quote
    c.setFillColor(HexColor("#444444"))
    qy = _wrap(c, f"\u201c{card.quote}\u201d", x + 3 * mm, y + 11 * mm,
               CARD_W - 6 * mm, "Helvetica-Oblique", 5.4, 5.8, max_lines=3)
    c.setFillColor(HexColor("#888888"))
    _wrap(c, f"\u2014 {card.attribution}", x + 3 * mm, qy - 0.4 * mm,
          CARD_W - 6 * mm, "Helvetica", 4.6, 5, max_lines=1)


# ------------------------------------------------------------------ IDC
def draw_idc(c, card, x, y):
    _crop(c, x, y, IDC_W, IDC_H)
    col = FAMILY[card.family]
    c.setStrokeColor(col)
    c.setLineWidth(0.8)
    c.rect(x, y, IDC_W, IDC_H)
    c.setFillColor(col)
    c.rect(x, y + IDC_H - 7 * mm, IDC_W, 7 * mm, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 5)
    c.drawString(x + 2.5 * mm, y + IDC_H - 4.6 * mm, card.agency.upper())

    c.setFillColor(black)
    _wrap(c, card.response, x + 2.5 * mm, y + IDC_H - 14 * mm,
          IDC_W - 5 * mm, "Helvetica-Bold", 9, 9.5, max_lines=2, align="center")
    c.setFont("Helvetica-Bold", 14)
    c.setFillColor(HexColor("#C00000") if card.modifier < 0
                   else HexColor("#375623") if card.modifier > 0 else HexColor("#777777"))
    c.drawCentredString(x + IDC_W / 2, y + IDC_H - 26 * mm,
                        f"{card.modifier:+d}" if card.modifier else "0")

    c.setFillColor(HexColor("#333333"))
    _wrap(c, card.effect, x + 2.5 * mm, y + IDC_H - 33 * mm,
          IDC_W - 5 * mm, "Helvetica", 5, 5.6, max_lines=6)
    c.setFillColor(HexColor("#555555"))
    _wrap(c, f"\u201c{card.card_text}\u201d", x + 2.5 * mm, y + 10 * mm,
          IDC_W - 5 * mm, "Helvetica-Oblique", 5, 5.5, max_lines=4)


def draw_special(c, card, x, y):
    _crop(c, x, y, IDC_W, IDC_H)
    col = TOKEN.get(card.token, black)
    c.setStrokeColor(col)
    c.setLineWidth(1.0)
    c.rect(x, y, IDC_W, IDC_H)
    c.setFillColor(col)
    c.rect(x, y + IDC_H - 8 * mm, IDC_W, 8 * mm, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 5.5)
    c.drawString(x + 2.5 * mm, y + IDC_H - 5.2 * mm, card.role_label.upper())
    c.setFont("Helvetica", 4.6)
    c.drawRightString(x + IDC_W - 2.5 * mm, y + IDC_H - 5.2 * mm, card.card_id)

    c.setFillColor(black)
    _wrap(c, card.card_name, x + 2.5 * mm, y + IDC_H - 13 * mm,
          IDC_W - 5 * mm, "Helvetica-Bold", 7.5, 8, max_lines=2, align="center")
    c.setFillColor(HexColor("#666666"))
    _wrap(c, card.when_played, x + 2.5 * mm, y + IDC_H - 23 * mm,
          IDC_W - 5 * mm, "Helvetica-Oblique", 5, 5.4, max_lines=2, align="center")
    c.setFillColor(col)
    c.setFont("Helvetica-Bold", 6.5)
    c.drawCentredString(x + IDC_W / 2, y + IDC_H - 29 * mm, card.modifier)
    c.setFillColor(HexColor("#222222"))
    _wrap(c, card.effect, x + 2.5 * mm, y + IDC_H - 35 * mm,
          IDC_W - 5 * mm, "Helvetica", 5, 5.6, max_lines=8)
    c.setFillColor(HexColor("#555555"))
    _wrap(c, f"\u201c{card.quote}\u201d", x + 2.5 * mm, y + 9 * mm,
          IDC_W - 5 * mm, "Helvetica-Oblique", 5, 5.5, max_lines=3)


def draw_crisis(c, card, x, y):
    _crop(c, x, y, CRISIS_W, CRISIS_H)
    col = HexColor("#922B21")
    c.setStrokeColor(col)
    c.setLineWidth(1.4)
    c.rect(x, y, CRISIS_W, CRISIS_H)
    c.setFillColor(col)
    c.rect(x, y + CRISIS_H - 16 * mm, CRISIS_W, 16 * mm, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 6)
    c.drawString(x + 4 * mm, y + CRISIS_H - 6 * mm, "CRISIS")
    c.drawRightString(x + CRISIS_W - 4 * mm, y + CRISIS_H - 6 * mm, card.card_id)
    _wrap(c, card.crisis, x + 4 * mm, y + CRISIS_H - 12.5 * mm,
          CRISIS_W - 8 * mm, "Helvetica-Bold", 12, 12.5, max_lines=1)

    c.setFillColor(HexColor("#666666"))
    _wrap(c, card.preferred_slot, x + 4 * mm, y + CRISIS_H - 21 * mm,
          CRISIS_W - 8 * mm, "Helvetica-Oblique", 6.5, 7, max_lines=1)
    c.setFillColor(HexColor("#222222"))
    ny = _wrap(c, card.trigger, x + 4 * mm, y + CRISIS_H - 28 * mm,
               CRISIS_W - 8 * mm, "Helvetica-Bold", 7, 8, max_lines=4)
    _wrap(c, card.effect, x + 4 * mm, ny - 3 * mm,
          CRISIS_W - 8 * mm, "Helvetica", 7, 8.4, max_lines=14)
    c.setFillColor(HexColor("#888888"))
    c.setFont("Helvetica", 6)
    c.drawString(x + 4 * mm, y + 16 * mm, f"Duration: {card.duration}")
    c.setFillColor(HexColor("#555555"))
    _wrap(c, f"\u201c{card.quote}\u201d", x + 4 * mm, y + 12 * mm,
          CRISIS_W - 8 * mm, "Helvetica-Oblique", 6.5, 7.2, max_lines=3)


def render(name, cards, w, h, fn):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.pdf"
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setTitle(f"Absorbed Within Existing Resources — {name}")
    for card, (x, y) in zip(cards, _grid(c, w, h, len(cards))):
        fn(c, card, x, y)
    c.save()
    print(f"  {path.name}  ({len(cards)} cards)")
    return path


def main() -> None:
    print("rendering to build/")
    render("npp-cards", load_npp(), CARD_W, CARD_H, draw_npp)
    render("idc-basic", load_idc_basic(), IDC_W, IDC_H, draw_idc)
    render("idc-special", load_idc_special(), IDC_W, IDC_H, draw_special)
    render("crisis-cards", load_crisis(), CRISIS_W, CRISIS_H, draw_crisis)


if __name__ == "__main__":
    main()
