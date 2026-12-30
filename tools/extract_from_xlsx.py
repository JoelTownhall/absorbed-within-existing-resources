"""One-off: pull card data out of the original workbook into data/*.csv.

Resolves the free-text Synergy/Contradicts columns into structured references:
  CLI-01      a specific card
  *FOR        any card of that agency (wildcard)
  ~note text  unresolvable prose, kept for a human to fix
Run once; after that data/*.csv is the master and the workbook is a generated export.
"""
import csv
import difflib
import re
import sys
from pathlib import Path

import openpyxl

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "/mnt/user-data/outputs/AWER_card_content.xlsx")
OUT = Path(__file__).resolve().parents[1] / "data"
OUT.mkdir(parents=True, exist_ok=True)

AGENCY_CODE = {
    "Military": "MIL", "Home Affairs": "HOM", "Intelligence": "INT",
    "Industry & Trade": "IND", "Climate & Energy": "CLI", "Ag & Resources": "AGR",
    "Welfare": "WEL", "Education": "EDU", "Health": "HEA",
    "Communications": "COM", "Sport & Arts": "SPO", "Foreign Affairs": "FOR",
}

# shorthands the spreadsheet uses for agency names
AGENCY_ALIAS = {
    "Climate": "Climate & Energy",
    "Industry": "Industry & Trade",
    "Ag": "Ag & Resources",
    "Resources": "Ag & Resources",
    "Sport": "Sport & Arts",
    "Arts": "Sport & Arts",
    "Comms": "Communications",
    "DFAT": "Foreign Affairs",
    "Defence": "Military",
}

wb = openpyxl.load_workbook(SRC)


def rows(sheet, ncols):
    ws = wb[sheet]
    for r in range(2, ws.max_row + 1):
        vals = [ws.cell(row=r, column=c).value for c in range(1, ncols + 1)]
        if vals[0] is None:
            continue
        yield ["" if v is None else str(v).strip() for v in vals]


# ---------------------------------------------------------------- NPP
npp = list(rows("NPP Cards", 17))
by_title = {}
for r in npp:
    by_title[r[3].lower()] = r[0]
titles = list(by_title)

unresolved = []


def resolve(raw, own_id):
    """Turn one free-text reference cell into a list of structured tokens."""
    if not raw or raw in {"—", "-", ""}:
        return []
    out = []
    for part in re.split(r";", raw):
        part = part.strip()
        if not part:
            continue
        # strip any parenthetical aside -> keep as a trailing note
        aside = ""
        m = re.search(r"\(([^)]*)\)\s*$", part)
        if m:
            aside = m.group(1)
            part = part[: m.start()].strip()
        if ":" not in part:
            unresolved.append((own_id, part, "no agency prefix"))
            out.append("~" + part)
            continue
        agency, target = [x.strip() for x in part.split(":", 1)]
        agency = AGENCY_ALIAS.get(agency, agency)
        if agency not in AGENCY_CODE:
            # e.g. "Any Fiscal Repair crisis"
            unresolved.append((own_id, part, "not an agency"))
            out.append("~" + part)
            continue
        if target.lower() in {"any", "any card"}:
            out.append("*" + AGENCY_CODE[agency])
            continue
        key = target.lower()
        if key in by_title:
            out.append(by_title[key])
            continue
        # fuzzy: the spreadsheet shortens some titles
        cand = difflib.get_close_matches(key, titles, n=1, cutoff=0.55)
        # prefer a match inside the named agency
        agency_titles = [t for t in titles if by_title[t].startswith(AGENCY_CODE[agency])]
        cand_a = difflib.get_close_matches(key, agency_titles, n=1, cutoff=0.45)
        pick = cand_a[0] if cand_a else (cand[0] if cand else None)
        if pick:
            out.append(by_title[pick])
        else:
            unresolved.append((own_id, part, "no title match"))
            out.append("~" + part)
        if aside:
            out[-1] = out[-1] + "|" + aside
    return out


npp_out = []
for r in npp:
    # NOTE: the source workbook has a column misalignment — quote/attribution
    # sit under the 'Sponsor'/'Co-sponsor' headers (cols 14/15) and cols 16/17
    # are empty. Read 14/15. Sponsor/Co-sponsor are blank boxes on the printed
    # card, not data, so they are dropped here.
    (cid, agency, family, title, diff, n, p, pillar, sec, leg, tax,
     syn, con, quote, attrib, _c16, _c17) = r
    contradicts = resolve(con, cid)
    # prose that is a rule note rather than a card reference belongs elsewhere
    special_rule = "; ".join(t[1:] for t in contradicts if t.startswith("~"))
    contradicts = [t for t in contradicts if not t.startswith("~")]
    npp_out.append({
        "card_id": cid,
        "agency": agency,
        "agency_code": AGENCY_CODE[agency],
        "family": family,
        "title": title,
        "difficulty": int(diff),
        "n_value": int(n),
        "p_value": int(p),
        "pillar": pillar,
        "secondary_pillar": sec,
        "legislation": "Y" if leg == "Yes" else "N",
        "tax": "Y" if tax == "Yes" else "N",
        "synergy": ";".join(resolve(syn, cid)),
        "contradicts": ";".join(contradicts),
        "special_rule": special_rule,
        "quote": quote,
        "attribution": attrib,
    })

with (OUT / "npp.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(npp_out[0]))
    w.writeheader()
    w.writerows(npp_out)

# ---------------------------------------------------------------- basic IDC
idc = []
for r in rows("Basic IDC Cards", 7):
    cid, agency, family, resp, mod, effect, text = r
    idc.append({
        "card_id": cid, "agency": agency, "agency_code": AGENCY_CODE[agency],
        "family": family, "response": resp, "modifier": int(mod.replace("+", "")),
        "effect": effect, "card_text": text,
    })
with (OUT / "idc_basic.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(idc[0]))
    w.writeheader()
    w.writerows(idc)

# ---------------------------------------------------------------- special IDC
spec = []
for r in rows("Special IDC Cards", 7):
    cid, role, name, when, mod, effect, quote = r
    spec.append({
        "card_id": cid, "token": cid.rsplit("-", 1)[0], "role_label": role,
        "card_name": name, "when_played": when, "modifier": mod,
        "effect": effect, "quote": quote,
    })
with (OUT / "idc_special.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(spec[0]))
    w.writeheader()
    w.writerows(spec)

# ---------------------------------------------------------------- crisis
cri = []
for r in rows("Crisis Cards", 7):
    cid, name, slot, trigger, effect, duration, quote = r
    cri.append({
        "card_id": cid, "crisis": name, "preferred_slot": slot,
        "trigger": trigger, "effect": effect, "duration": duration, "quote": quote,
    })
with (OUT / "crisis.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(cri[0]))
    w.writeheader()
    w.writerows(cri)

# ---------------------------------------------------------------- agencies
FAMILY_PILLAR = {"Defence": "Safer", "Industry": "Richer",
                 "Social": "Fairer", "Culture": "Prouder"}
seen, ag = set(), []
for r in npp:
    if r[1] in seen:
        continue
    seen.add(r[1])
    ag.append({"agency": r[1], "agency_code": AGENCY_CODE[r[1]], "family": r[2],
               "family_pillar": FAMILY_PILLAR[r[2]]})
with (OUT / "agencies.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(ag[0]))
    w.writeheader()
    w.writerows(ag)

print(f"npp {len(npp_out)}  idc {len(idc)}  special {len(spec)}  crisis {len(cri)}  agencies {len(ag)}")
if unresolved:
    print(f"\n{len(unresolved)} unresolved references (kept as ~prose):")
    for cid, part, why in unresolved:
        print(f"  {cid}: {part!r}  [{why}]")
