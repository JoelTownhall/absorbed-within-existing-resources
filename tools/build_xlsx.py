"""Regenerate the card workbook from data/*.csv. Run: python tools/build_xlsx.py

The workbook is now a generated export, not the master. This also fixes the
column misalignment in the original hand-built file, where quote and attribution
sat under the Sponsor / Co-sponsor headers.
"""
from __future__ import annotations

import sys
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from awer.cards import (load_agencies, load_crisis, load_idc_basic,  # noqa: E402
                        load_idc_special, load_npp)

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else (
    Path(__file__).resolve().parents[1] / "build" / "AWER_card_content.xlsx")

FONT = "Arial"
HDR_FILL = PatternFill("solid", fgColor="1F3864")
HDR_FONT = Font(name=FONT, size=10, bold=True, color="FFFFFF")
BODY = Font(name=FONT, size=10)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTRE = Alignment(vertical="top", horizontal="center")
THIN = Border(bottom=Side(style="thin", color="BFBFBF"))
FAMILY_FILL = {"Defence": "DDEBF7", "Industry": "E2EFDA",
               "Social": "FCE4D6", "Culture": "FFF2CC"}


def sheet(wb, title, headers, widths, rows, centre_cols=(), fill_by=None):
    ws = wb.create_sheet(title)
    for c, h in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=c, value=h)
        cell.fill, cell.font = HDR_FILL, HDR_FONT
        cell.alignment = Alignment(wrap_text=True, vertical="center",
                                   horizontal="center")
    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "A2"
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for r, row in enumerate(rows, start=2):
        for c, v in enumerate(row, start=1):
            cell = ws.cell(row=r, column=c, value=v if v != "" else None)
            cell.font = BODY
            cell.alignment = CENTRE if c in centre_cols else WRAP
            cell.border = THIN
        if fill_by is not None:
            f = PatternFill("solid", fgColor=FAMILY_FILL[row[fill_by]])
            for c in range(1, 4):
                ws.cell(row=r, column=c).fill = f
        ws.row_dimensions[r].height = 30
    ws.sheet_view.showGridLines = False
    return ws


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    sheet(wb, "NPP Cards",
          ["Card ID", "Agency", "Family", "Title", "Difficulty (2d6)",
           "N — National Interest", "P — Announcement", "Pillar",
           "Secondary Pillar", "Legislation?", "Tax?", "Synergy (card IDs)",
           "Contradicts (card IDs)", "Special Rule", "Quote", "Attribution"],
          [9, 16, 11, 40, 11, 12, 12, 10, 14, 11, 8, 26, 28, 30, 62, 26],
          [[c.card_id, c.agency, c.family, c.title, c.difficulty, c.n_value,
            c.p_value, c.pillar,
            f"{c.secondary[0]} {c.secondary[1]:+d}" if c.secondary else "",
            "Yes" if c.legislation else "", "Yes" if c.tax else "",
            " ".join(c.synergy), " ".join(c.contradicts), c.special_rule,
            c.quote, c.attribution] for c in load_npp()],
          centre_cols=(1, 5, 6, 7, 8, 10, 11), fill_by=2)

    sheet(wb, "Basic IDC Cards",
          ["Card ID", "Agency", "Family", "Response", "Modifier",
           "Mechanical Effect", "Card Text (agency voice)"],
          [10, 16, 11, 20, 10, 62, 62],
          [[c.card_id, c.agency, c.family, c.response, c.modifier, c.effect,
            c.card_text] for c in load_idc_basic()],
          centre_cols=(1, 5), fill_by=2)

    sheet(wb, "Special IDC Cards",
          ["Card ID", "Token", "Role", "Card Name", "When Played", "Modifier",
           "Mechanical Effect", "Quote"],
          [10, 11, 15, 32, 32, 14, 68, 56],
          [[c.card_id, c.token, c.role_label, c.card_name, c.when_played,
            c.modifier, c.effect, c.quote] for c in load_idc_special()],
          centre_cols=(1, 6))

    sheet(wb, "Crisis Cards",
          ["Card ID", "Crisis", "Preferred Slot", "Trigger",
           "Mechanical Effect", "Duration", "Quote"],
          [9, 30, 26, 56, 82, 22, 60],
          [[c.card_id, c.crisis, c.preferred_slot, c.trigger, c.effect,
            c.duration, c.quote] for c in load_crisis()],
          centre_cols=(1,))

    sheet(wb, "Agencies",
          ["Agency", "Code", "Family", "Family Pillar"],
          [20, 10, 14, 16],
          [[a.agency, a.agency_code, a.family, a.family_pillar]
           for a in load_agencies()],
          centre_cols=(2,))

    wb.save(OUT)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
