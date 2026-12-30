"""Make synergy and contradiction references mutual, in place in data/npp.csv.

A relationship authored on one card only is invisible to the player holding the
other one, so every pairing has to appear on both faces. Agency wildcards (*XXX)
are left one-directional on purpose: 'any Foreign Affairs card' cannot be
printed back onto six separate cards without clutter.
"""
from __future__ import annotations

import csv
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "npp.csv"


def bare(token: str) -> str:
    return token.split("|", 1)[0].strip()


def main() -> None:
    with DATA.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
        fields = list(rows[0])

    by_id = {r["card_id"]: r for r in rows}
    added = 0

    for col in ("synergy", "contradicts"):
        # snapshot first: we are mutating while reading
        pairs: list[tuple[str, str]] = []
        for r in rows:
            for tok in filter(None, (t.strip() for t in r[col].split(";"))):
                t = bare(tok)
                if t.startswith("*") or t.startswith("~"):
                    continue
                pairs.append((r["card_id"], t))

        for src, dst in pairs:
            target = by_id.get(dst)
            if target is None:
                continue
            existing = {bare(t) for t in target[col].split(";") if t.strip()}
            if src in existing:
                continue
            target[col] = ";".join(filter(None, [target[col], src]))
            added += 1

    with DATA.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    fan = sorted(
        ((len([t for t in r["synergy"].split(";") if t.strip()])
          + len([t for t in r["contradicts"].split(";") if t.strip()]), r["card_id"])
         for r in rows), reverse=True)[:5]
    print(f"added {added} reverse references")
    print("busiest cards (total refs):", ", ".join(f"{cid} {n}" for n, cid in fan))


if __name__ == "__main__":
    main()
