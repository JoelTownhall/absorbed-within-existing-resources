"""Game engine for Absorbed Within Existing Resources.

Faithful where it matters for tuning (draw/keep, the IDC modifier economy, 2d6
resolution, the legislation lag, crises, two-track scoring) and abstract where it
does not (the full 24 special cards are represented by the six that carry real
mechanical weight; see SPECIALS below).
"""
from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass, field

from .cards import (FAMILY_PILLAR, PILLARS, NPP, agencies_by_family, load_crisis,
                    load_npp)

FAMILIES_4 = ["Defence", "Industry", "Social", "Culture"]
FAMILIES_3 = ["Defence", "Industry", "Social"]
TOKENS = ["PM", "PMO", "PMC-SEC", "PMC-EL2", "TSY", "FIN"]

# The basic IDC hand each player holds per year, sized to the number of
# responses they must make: (players - 1) * turns_per_year.
IDC_MIX = ["Note", "Note", "Support", "Do not support",
           "Further work required", "Support subject to"]

MODIFIER = {"Note": 0, "Support": +1, "Do not support": -2,
            "Further work required": 0, "Support subject to": +1}


@dataclass
class Config:
    players: int = 4
    years: int = 2
    turns_per_year: int = 2
    draw_per_agency: int = 1
    opc_slots: int = 3
    # Calibrated by sweep.py against a 4-player / 2-year game. A 2-year game
    # produces mean N 20 and mean P 24, so the 40/40 pair in the first draft of
    # the rules was about double what the deck can deliver.
    n_threshold: int = 23
    p_threshold: int = 25
    pillar_floor: int = 0          # minimum per pillar for a Landslide
    specials_enabled: bool = True
    double_dip: bool = True        # sponsor also takes pillar N when family matches
    crises_enabled: bool = True
    multipliers: tuple = (1.5, 1.0, 0.5, 0.0)   # landslide, re-elected, vindicated, wipeout
    seed: int | None = None


@dataclass
class Submission:
    card: NPP
    sponsor: int
    year: int
    modifiers: int = 0
    passed: bool = False
    absorbed: bool = False         # funded at zero: P only, no N
    p_override: int | None = None
    n_override: int | None = None
    credit_to: int | None = None   # sponsor credit stolen (Captain's Call, tax claim)
    supporters: list[int] = field(default_factory=list)


@dataclass
class Player:
    idx: int
    family: str
    agencies: list[str]
    policy: str
    deck: dict[str, list[NPP]] = field(default_factory=dict)
    hand: list[NPP] = field(default_factory=list)
    idc: list[str] = field(default_factory=list)
    capacity: int = 3
    sponsor_n: int = 0
    sponsor_p: int = 0
    pillar_points: int = 0

    @property
    def own_pillar(self) -> str:
        return FAMILY_PILLAR[self.family]


@dataclass
class Result:
    pillars: dict[str, int]
    n_total: int
    p_total: int
    quadrant: str
    multiplier: float
    raw_scores: list[float]
    final_scores: list[float]
    winner: int
    funded: int
    absorbed: int
    bills_passed: int
    bills_stranded: int
    contradictions: int
    policies: list[str]


class Game:
    def __init__(self, cfg: Config, policies: list[str] | None = None):
        self.cfg = cfg
        self.rng = random.Random(cfg.seed)
        self.by_id = {c.card_id: c for c in load_npp()}
        self.crises = load_crisis()
        fams = FAMILIES_4 if cfg.players == 4 else FAMILIES_3
        fam_ag = agencies_by_family()
        self.players: list[Player] = []
        for i in range(cfg.players):
            fam = fams[i]
            ags = [a.agency for a in fam_ag[fam]]
            pol = (policies or ["balanced"] * cfg.players)[i]
            p = Player(idx=i, family=fam, agencies=ags, policy=pol)
            for ag in ags:
                d = [c for c in self.by_id.values() if c.agency == ag]
                self.rng.shuffle(d)
                p.deck[ag] = d
            self.players.append(p)
        # three-player game: Culture decks sit in the residual pool
        self.residual: list[NPP] = []
        if cfg.players == 3:
            for a in fam_ag["Culture"]:
                self.residual += [c for c in self.by_id.values() if c.agency == a.agency]

        self.funded: list[Submission] = []
        self.opc_queue: list[Submission] = []
        self.bills_passed = 0
        self.bills_stranded = 0
        self.absorbed_count = 0
        self.incoherence = 0
        self.cost_band_penalty = 0
        self.announceables: dict[int, int] = defaultdict(int)
        self.spent_specials: set[str] = set()

    # ------------------------------------------------------------------ dice
    def d6(self) -> int:
        return self.rng.randint(1, 6)

    def roll(self) -> int:
        return self.d6() + self.d6()

    # ------------------------------------------------------------- selection
    def _draw(self, p: Player) -> None:
        drawn: list[NPP] = []
        for ag in p.agencies:
            for _ in range(self.cfg.draw_per_agency):
                if p.deck[ag]:
                    drawn.append(p.deck[ag].pop())
        keep = self.cfg.turns_per_year
        drawn.sort(key=lambda c: self._card_value(p, c), reverse=True)
        p.hand = drawn[:keep]

    def _card_value(self, p: Player, c: NPP) -> float:
        """How much this player's policy wants to play this card."""
        pass_odds = _pass_probability(c.difficulty)
        leg_discount = 0.45 if c.legislation else 1.0   # may never resolve
        own = c.pillar == p.own_pillar
        if p.policy == "announcer":
            v = c.p_value * 2 + c.n_value * 0.2
        elif p.policy == "builder":
            v = c.n_value * (2.0 if own else 0.8) + c.p_value * 0.3
        elif p.policy == "processor":
            v = (c.n_value + c.p_value) * 1.0 + (12 - c.difficulty) * 0.8
        elif p.policy == "spoiler":
            v = c.p_value * 1.8 + (2 if c.tax else 0)
        elif p.policy == "team":
            v = c.n_value * 1.5 + c.p_value * 0.8
        else:  # balanced
            v = c.n_value + c.p_value + (1.5 if own else 0)
        return v * pass_odds * leg_discount

    # -------------------------------------------------------------- the IDC
    def _refill_idc(self, p: Player) -> None:
        responses = (self.cfg.players - 1) * self.cfg.turns_per_year
        hand: list[str] = []
        while len(hand) < responses:
            hand += IDC_MIX
        p.idc = hand[:responses]

    def _respond(self, responder: Player, sub: Submission) -> str:
        """Pick an IDC card from a constrained hand."""
        c = sub.card
        helps_me = (c.pillar == responder.own_pillar
                    or (c.secondary and c.secondary[0] == responder.own_pillar))
        want_support = False
        want_block = False
        if responder.policy == "announcer":
            want_block = c.n_value > c.p_value
            want_support = helps_me
        elif responder.policy == "builder":
            want_support = helps_me or c.n_value >= 4
            want_block = c.n_value <= 0
        elif responder.policy == "processor":
            want_support = c.n_value + c.p_value >= 5
        elif responder.policy == "spoiler":
            want_block = c.n_value + c.p_value >= 4
        elif responder.policy == "team":
            want_support = c.n_value > 0
            want_block = c.n_value < 0
        else:
            want_support = helps_me or c.n_value >= 4
            want_block = c.n_value < 0

        order = []
        if want_support:
            order = ["Support", "Support subject to", "Note", "Further work required",
                     "Do not support"]
        elif want_block:
            order = ["Do not support", "Further work required", "Note",
                     "Support subject to", "Support"]
        else:
            order = ["Note", "Further work required", "Support subject to",
                     "Support", "Do not support"]
        for want in order:
            if want in responder.idc:
                responder.idc.remove(want)
                return want
        return "Note"

    # ------------------------------------------------------------- specials
    def _apply_special(self, holder: Player, token: str, sub: Submission) -> None:
        """The six special cards that carry real mechanical weight."""
        if not self.cfg.specials_enabled or holder.idx == sub.sponsor:
            return
        key = f"{token}"
        if key in self.spent_specials:
            return
        c = sub.card
        if token == "FIN" and c.n_value >= 4 and self.rng.random() < 0.5:
            # Absorbed within existing resources
            sub.absorbed = True
            self.spent_specials.add(key)
        elif token == "TSY" and c.tax:
            # Claim the tax element
            sub.credit_to = holder.idx
            sub.n_override = 0
            sub.p_override = max(1, c.p_value // 2)
            self.spent_specials.add(key)
        elif token == "PM" and c.p_value >= 4 and self.rng.random() < 0.4:
            # Captain's Call: auto-pass, N halved, P doubled to the PM
            sub.modifiers += 99
            sub.n_override = c.n_value // 2
            sub.p_override = c.p_value * 2
            sub.credit_to = holder.idx
            self.spent_specials.add(key)
        elif token == "PMO" and c.p_value >= 2 and self.rng.random() < 0.4:
            # Announceable
            sub.p_override = c.p_value + 2
            sub.n_override = c.n_value - 1
            self.announceables[holder.idx] += 1
            self.spent_specials.add(key)
        elif token == "PMC-SEC" and c.n_value >= 3 and self.rng.random() < 0.3:
            # Coordination comment
            sub.modifiers -= 2
            self.spent_specials.add(key)
        elif token == "PMC-EL2" and self.rng.random() < 0.25:
            # Late night rewrite: move a point between N and P
            sub.n_override = c.n_value + 1
            sub.p_override = max(0, c.p_value - 1)
            self.spent_specials.add(key)

    # ----------------------------------------------------------------- turn
    def _play_turn(self, year: int, turn: int) -> None:
        subs: list[Submission] = []
        for p in self.players:
            if not p.hand or p.capacity <= 0:
                continue
            card = p.hand.pop(0)
            subs.append(Submission(card=card, sponsor=p.idx, year=year))
            p.capacity -= 1

        # token ring: four live hats out of six, advancing each turn
        offset = (year * self.cfg.turns_per_year + turn) * self.cfg.players
        holders = {p.idx: TOKENS[(offset + i) % len(TOKENS)]
                   for i, p in enumerate(self.players)}

        for sub in subs:
            for p in self.players:
                if p.idx == sub.sponsor:
                    continue
                resp = self._respond(p, sub)
                sub.modifiers += MODIFIER[resp]
                if resp in ("Support", "Support subject to"):
                    sub.supporters.append(p.idx)
            for p in self.players:
                self._apply_special(p, holders[p.idx], sub)

        for sub in subs:
            target = sub.card.difficulty + self.incoherence + self.cost_band_penalty
            if self.roll() + sub.modifiers >= target:
                sub.passed = True
                if sub.card.legislation:
                    self.opc_queue.append(sub)
                else:
                    self.funded.append(sub)
                    if sub.absorbed:
                        self.absorbed_count += 1

    # ----------------------------------------------------------- legislation
    def _resolve_legislation(self) -> None:
        queue, self.opc_queue = self.opc_queue, []
        for i, sub in enumerate(queue):
            if i >= self.cfg.opc_slots:
                self.opc_queue.append(sub)       # no slot: waits another year
                continue
            target = sub.card.difficulty + 2 + self.incoherence
            r = self.roll() + sub.modifiers
            if r >= target:
                sub.n_override = (sub.n_override if sub.n_override is not None
                                  else sub.card.n_value) * 2
                sub.p_override = (sub.p_override if sub.p_override is not None
                                  else sub.card.p_value) * 2
                self.funded.append(sub)
                self.bills_passed += 1
            elif r >= target - 2:
                sub.n_override = (sub.n_override if sub.n_override is not None
                                  else sub.card.n_value) // 2
                self.funded.append(sub)
                self.bills_passed += 1
            else:
                self.opc_queue.append(sub)

    # ---------------------------------------------------------------- crisis
    def _crisis(self, slot: int) -> str:
        if not self.cfg.crises_enabled or not self.crises:
            return ""
        card = self.rng.choice(self.crises)
        name = card.crisis
        if name == "Machinery of Government":
            pool = []
            for p in self.players:
                if len(p.agencies) > 1:
                    ag = self.rng.choice(p.agencies)
                    p.agencies.remove(ag)
                    pool.append((ag, p.deck.pop(ag)))
            self.rng.shuffle(pool)
            for p, (ag, deck) in zip(self.players, pool):
                p.agencies.append(ag)
                p.deck[ag] = deck
        elif name == "Scandal":
            for sub in sorted(self.funded, key=_p, reverse=True):
                if _p(sub) < 3:
                    continue
                bonus = min(2, self.announceables[sub.sponsor])
                self.announceables[sub.sponsor] -= bonus
                if self.roll() + bonus < 7:
                    sub.n_override = 0
                    self.incoherence += 1
                    for s in sub.supporters:
                        self.players[s].sponsor_p -= 2
        elif name == "Fiscal Repair":
            for p in self.players:
                mine = [s for s in self.funded if s.sponsor == p.idx]
                if mine:
                    worst = min(mine, key=lambda s: _n(s) + _p(s))
                    self.funded.remove(worst)
            self.cost_band_penalty += 1
        elif name == "Caretaker":
            for p in self.players:
                if p.hand:
                    card0 = p.hand.pop(0)
                    self.funded.append(Submission(
                        card=card0, sponsor=p.idx, year=slot, passed=True,
                        n_override=card0.n_value // 2, p_override=card0.p_value * 2))
        elif name == "The Independent Review":
            for p in self.players:
                for ag in p.agencies:
                    if p.deck[ag]:
                        p.hand.append(p.deck[ag].pop())
                        break
        elif name == "EL2 Ascendancy":
            self.spent_specials.clear()
        return name

    # ----------------------------------------------------------------- score
    def run(self) -> Result:
        for year in range(self.cfg.years):
            for p in self.players:
                p.capacity = 3
                self._draw(p)
                self._refill_idc(p)
            for turn in range(self.cfg.turns_per_year):
                self._play_turn(year, turn)
            self._resolve_legislation()
            if year < self.cfg.years - 1:
                self._crisis(year)
        self._resolve_legislation()
        self.bills_stranded = len(self.opc_queue)
        return self._score()

    def _score(self) -> Result:
        ids = {s.card.card_id for s in self.funded}
        contradictions = 0
        zeroed: set[str] = set()
        bonus: dict[str, int] = defaultdict(int)

        for sub in self.funded:
            c = sub.card
            for t in c.contradicts:
                hit = (t in ids) if not t.startswith("*") else any(
                    self.by_id[i].agency_code == t[1:] for i in ids)
                if hit:
                    zeroed.add(c.card_id)
                    contradictions += 1
            for t in c.synergy:
                hit = (t in ids) if not t.startswith("*") else any(
                    self.by_id[i].agency_code == t[1:] for i in ids)
                if hit:
                    bonus[c.card_id] += 1

        pillars = {p: 0 for p in PILLARS}
        fam_owner = {pl.own_pillar: pl.idx for pl in self.players}

        for sub in self.funded:
            c = sub.card
            n = 0 if (c.card_id in zeroed or sub.absorbed) else _n(sub) + bonus[c.card_id]
            p = _p(sub)
            credit = sub.credit_to if sub.credit_to is not None else sub.sponsor
            self.players[credit].sponsor_n += n
            self.players[credit].sponsor_p += p
            pillars[c.pillar] += n
            if c.secondary and c.card_id not in zeroed and not sub.absorbed:
                pillars[c.secondary[0]] += c.secondary[1]
            # pillar points to the family that owns the pillar
            owner = fam_owner.get(c.pillar)
            if owner is not None:
                if owner != credit or self.cfg.double_dip:
                    self.players[owner].pillar_points += n
            if c.secondary:
                o2 = fam_owner.get(c.secondary[0])
                if o2 is not None and (o2 != credit or self.cfg.double_dip):
                    self.players[o2].pillar_points += (
                        c.secondary[1] if c.card_id not in zeroed else 0)

        n_total = sum(pillars.values())
        p_total = sum(pl.sponsor_p for pl in self.players)
        floor_ok = all(v >= self.cfg.pillar_floor for v in pillars.values())
        hi_n = n_total >= self.cfg.n_threshold and floor_ok
        hi_p = p_total >= self.cfg.p_threshold
        if hi_n and hi_p:
            quad, mult = "Landslide", self.cfg.multipliers[0]
        elif hi_p:
            quad, mult = "Re-elected", self.cfg.multipliers[1]
        elif n_total >= self.cfg.n_threshold:
            quad, mult = "Vindicated by History", self.cfg.multipliers[2]
        else:
            quad, mult = "Wipeout", self.cfg.multipliers[3]

        raw = [pl.sponsor_n + pl.sponsor_p + pl.pillar_points for pl in self.players]
        if quad == "Vindicated by History":
            top = max(range(len(raw)), key=lambda i: self.players[i].sponsor_n)
            raw[top] += 5
        final = [x * mult for x in raw]
        # On a Wipeout nobody scores, so there is no winner. Returning an index
        # here would silently resolve the all-zero tie to seat 0.
        winner = -1 if mult == 0 else max(range(len(final)), key=lambda i: final[i])

        return Result(
            pillars=pillars, n_total=n_total, p_total=p_total, quadrant=quad,
            multiplier=mult, raw_scores=raw, final_scores=final, winner=winner,
            funded=len(self.funded), absorbed=self.absorbed_count,
            bills_passed=self.bills_passed, bills_stranded=self.bills_stranded,
            contradictions=contradictions,
            policies=[pl.policy for pl in self.players],
        )


def _n(s: Submission) -> int:
    return s.n_override if s.n_override is not None else s.card.n_value


def _p(s: Submission) -> int:
    return s.p_override if s.p_override is not None else s.card.p_value


_PASS_TABLE = {2: 36, 3: 35, 4: 33, 5: 30, 6: 26, 7: 21,
               8: 15, 9: 10, 10: 6, 11: 3, 12: 1}


def _pass_probability(target: int) -> float:
    """P(2d6 >= target), used by the agents to discount hard cards."""
    return _PASS_TABLE.get(max(2, min(12, target)), 1) / 36
