"""Seat-balance report over the card data. Run: python -m awer.balance

Answers 'is any seat carrying a structural handicap?' from the cards alone,
before any simulation. The three handicaps that matter:
  difficulty  - hard decks land fewer measures
  legislation - delayed a year, and worth nothing if the game ends first
  tax         - claimable by whoever holds the Treasury token
"""
from __future__ import annotations

import statistics
from collections import defaultdict

from .cards import FAMILY_PILLAR, PILLARS, load_agencies, load_npp

FAMILIES = ["Defence", "Industry", "Social", "Culture"]


def main() -> None:
    npp = load_npp()
    agencies = load_agencies()

    print("=" * 74)
    print("SEAT BALANCE BY FAMILY")
    print("=" * 74)
    print(f"{'family':10} {'pillar':8} {'diff':>6} {'N':>6} {'P':>6} "
          f"{'on-pillar':>10} {'leg':>5} {'tax':>5} {'N supply':>9}")
    supply: dict[str, int] = defaultdict(int)
    for c in npp:
        supply[c.pillar] += max(c.n_value, 0)
        if c.secondary:
            supply[c.secondary[0]] += max(c.secondary[1], 0)

    rows = []
    for f in FAMILIES:
        deck = [c for c in npp if c.family == f]
        own = sum(c.pillar == FAMILY_PILLAR[f] for c in deck)
        leg = sum(c.legislation for c in deck)
        tax = sum(c.tax for c in deck)
        md = statistics.mean(c.difficulty for c in deck)
        rows.append((f, md, leg, tax))
        print(f"{f:10} {FAMILY_PILLAR[f]:8} {md:>6.1f} "
              f"{statistics.mean(c.n_value for c in deck):>6.1f} "
              f"{statistics.mean(c.p_value for c in deck):>6.1f} "
              f"{own:>7}/{len(deck)} {leg:>5} {tax:>5} "
              f"{supply[FAMILY_PILLAR[f]]:>9}")

    print("\nPER AGENCY")
    print(f"{'agency':18} {'family':10} {'diff':>6} {'N':>6} {'P':>6} {'leg':>5} {'tax':>5}")
    for a in agencies:
        deck = [c for c in npp if c.agency == a.agency]
        print(f"{a.agency:18} {a.family:10} "
              f"{statistics.mean(c.difficulty for c in deck):>6.1f} "
              f"{statistics.mean(c.n_value for c in deck):>6.1f} "
              f"{statistics.mean(c.p_value for c in deck):>6.1f} "
              f"{sum(c.legislation for c in deck):>5} {sum(c.tax for c in deck):>5}")

    # ---- flags -------------------------------------------------------
    print("\nFLAGS")
    diffs = {f: d for f, d, _, _ in rows}
    legs = {f: l for f, _, l, _ in rows}
    taxes = {f: t for f, _, _, t in rows}
    worst = max(diffs, key=lambda f: diffs[f])
    best = min(diffs, key=lambda f: diffs[f])
    if diffs[worst] - diffs[best] >= 1.0:
        print(f"  {worst} decks average {diffs[worst]:.1f} difficulty against "
              f"{best}'s {diffs[best]:.1f} — roughly "
              f"{abs(_pass(diffs[worst]) - _pass(diffs[best]))*100:.0f} points of pass rate.")
    for f in FAMILIES:
        if legs[f] >= 5:
            print(f"  {f} holds {legs[f]} legislation cards: delayed a year each, "
                  f"and worth nothing if the game ends before passage.")
        if taxes[f] >= 3:
            print(f"  {f} holds {taxes[f]} of the tax cards — Treasury can strip "
                  f"the N off most of this family's best measures.")
    floor = min(supply[p] for p in PILLARS)
    thin = min(PILLARS, key=lambda p: supply[p])
    print(f"  Lowest pillar supply is {thin} at {floor} positive N across the whole "
          f"deck.\n  A uniform pillar floor cannot exceed about "
          f"{max(1, floor // 8)} without making The Greatest Government unreachable.")


_PASS = {2: 36, 3: 35, 4: 33, 5: 30, 6: 26, 7: 21, 8: 15, 9: 10, 10: 6, 11: 3, 12: 1}


def _pass(target: float) -> float:
    return _PASS[max(2, min(12, round(target)))] / 36


if __name__ == "__main__":
    main()
