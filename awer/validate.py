"""Check the card data holds together. Run: python -m awer.validate"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict

from .cards import (FAMILY_PILLAR, PILLARS, load_agencies, load_crisis,
                    load_idc_basic, load_idc_special, load_npp)

EXPECTED_PER_AGENCY = 6
EXPECTED_IDC_RESPONSES = {
    "Note": 2, "Support": 1, "Do not support": 1,
    "Further work required": 1, "Support subject to": 1,
}


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.notes: list[str] = []

    def error(self, m: str) -> None:
        self.errors.append(m)

    def warn(self, m: str) -> None:
        self.warnings.append(m)

    def note(self, m: str) -> None:
        self.notes.append(m)

    @property
    def ok(self) -> bool:
        return not self.errors


def validate() -> Report:
    r = Report()
    npp = load_npp()
    agencies = load_agencies()
    by_id = {c.card_id: c for c in npp}
    codes = {a.agency_code for a in agencies}

    # ---- structural -------------------------------------------------
    dupes = [cid for cid, n in Counter(c.card_id for c in npp).items() if n > 1]
    if dupes:
        r.error(f"duplicate NPP card ids: {dupes}")

    per_agency = Counter(c.agency for c in npp)
    for a in agencies:
        got = per_agency.get(a.agency, 0)
        if got != EXPECTED_PER_AGENCY:
            r.error(f"{a.agency}: {got} NPP cards, expected {EXPECTED_PER_AGENCY}")

    for c in npp:
        if c.pillar not in PILLARS:
            r.error(f"{c.card_id}: unknown pillar {c.pillar!r}")
        if not 2 <= c.difficulty <= 12:
            r.error(f"{c.card_id}: difficulty {c.difficulty} outside 2-12")
        if FAMILY_PILLAR[c.family] != c.pillar and c.secondary is None:
            r.note(f"{c.card_id} ({c.family}) scores only into {c.pillar} "
                   f"— its sponsor's family pillar is {FAMILY_PILLAR[c.family]}")

    # ---- reference integrity ---------------------------------------
    def check_refs(card, refs, label):
        for t in refs:
            if t.startswith("~"):
                r.error(f"{card.card_id}: unresolved {label} prose {t[1:]!r}")
            elif t.startswith("*"):
                if t[1:] not in codes:
                    r.error(f"{card.card_id}: {label} wildcard {t!r} is not an agency code")
            elif t not in by_id:
                r.error(f"{card.card_id}: {label} points at unknown card {t!r}")
            elif t == card.card_id:
                r.error(f"{card.card_id}: {label} points at itself")

    for c in npp:
        check_refs(c, c.synergy, "synergy")
        check_refs(c, c.contradicts, "contradiction")
        both = set(c.synergy) & set(c.contradicts)
        if both:
            r.error(f"{c.card_id}: {sorted(both)} listed as both synergy and contradiction")

    # ---- contradiction symmetry ------------------------------------
    # A contradicting B only fires if the engine checks both directions; the
    # printed cards should say so on both faces or players will miss it.
    for c in npp:
        for t in c.contradicts:
            if t.startswith("*"):
                continue
            other = by_id[t]
            if c.card_id not in other.contradicts:
                r.warn(f"asymmetric contradiction: {c.card_id} lists {t}, "
                       f"but {t} does not list {c.card_id}")
    for c in npp:
        for t in c.synergy:
            if t.startswith("*"):
                continue
            other = by_id[t]
            if c.card_id not in other.synergy:
                r.warn(f"asymmetric synergy: {c.card_id} lists {t}, "
                       f"but {t} does not list {c.card_id}")

    # ---- deck shape -------------------------------------------------
    for a in agencies:
        deck = [c for c in npp if c.agency == a.agency]
        leg = sum(c.legislation for c in deck)
        tax = sum(c.tax for c in deck)
        if leg > 3:
            r.warn(f"{a.agency}: {leg} legislation cards out of {len(deck)} "
                   f"— a player drawing badly may be unable to score before the game ends")
        if tax > 2:
            r.warn(f"{a.agency}: {tax} tax cards — Treasury can strip most of this deck")
        own = FAMILY_PILLAR[a.family]
        if not any(c.pillar == own for c in deck):
            r.warn(f"{a.agency}: no card scores into its own family pillar ({own})")

    # ---- pillar supply ----------------------------------------------
    supply: dict[str, int] = defaultdict(int)
    for c in npp:
        supply[c.pillar] += max(c.n_value, 0)
        if c.secondary:
            supply[c.secondary[0]] += max(c.secondary[1], 0)
    r.note("positive N available per pillar (whole deck): "
           + ", ".join(f"{p} {supply[p]}" for p in PILLARS))
    thin = [p for p in PILLARS if supply[p] < 20]
    for p in thin:
        r.warn(f"pillar {p} has only {supply[p]} positive N in the whole deck "
               f"— a pillar floor may be unreachable")

    # ---- IDC decks ---------------------------------------------------
    idc = load_idc_basic()
    for a in agencies:
        deck = [c for c in idc if c.agency == a.agency]
        if len(deck) != EXPECTED_PER_AGENCY:
            r.error(f"{a.agency}: {len(deck)} basic IDC cards, expected {EXPECTED_PER_AGENCY}")
        got = Counter(c.response for c in deck)
        if got != Counter(EXPECTED_IDC_RESPONSES):
            r.error(f"{a.agency}: IDC mix is {dict(got)}, expected {EXPECTED_IDC_RESPONSES}")
        for c in deck:
            if not c.card_text:
                r.error(f"{c.card_id}: no card text")

    # ---- special + crisis ---------------------------------------------
    spec = load_idc_special()
    per_token = Counter(c.token for c in spec)
    for token, n in per_token.items():
        if n != 4:
            r.error(f"token {token}: {n} special cards, expected 4")
    if len(per_token) != 6:
        r.error(f"{len(per_token)} special tokens, expected 6")

    cri = load_crisis()
    if len(cri) < 2:
        r.error("need at least 2 crisis cards (one drawn after each of years 1 and 2)")

    # ---- text completeness ---------------------------------------------
    for c in npp:
        if not c.quote:
            r.error(f"{c.card_id}: no quote")
        if not c.attribution:
            r.error(f"{c.card_id}: no attribution")

    return r


def main() -> int:
    r = validate()
    for m in r.errors:
        print(f"ERROR  {m}")
    for m in r.warnings:
        print(f"WARN   {m}")
    for m in r.notes:
        print(f"note   {m}")
    print(f"\n{len(r.errors)} errors, {len(r.warnings)} warnings")
    return 1 if r.errors else 0


if __name__ == "__main__":
    sys.exit(main())
