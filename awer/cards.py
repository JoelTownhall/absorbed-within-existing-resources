"""Load the card data. data/*.csv is the master; everything else derives from it."""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"

PILLARS = ("Safer", "Richer", "Fairer", "Prouder")
FAMILY_PILLAR = {"Defence": "Safer", "Industry": "Richer",
                 "Social": "Fairer", "Culture": "Prouder"}


def _parse_secondary(raw: str) -> tuple[str, int] | None:
    """'Richer +1' -> ('Richer', 1);  'Fairer -2' -> ('Fairer', -2)."""
    if not raw:
        return None
    m = re.match(r"\s*(\w+)\s*([+-]\d+)\s*$", raw)
    if not m:
        return None
    pillar, val = m.group(1), int(m.group(2))
    return (pillar, val) if pillar in PILLARS else None


def _parse_refs(raw: str) -> list[str]:
    """Split a reference cell into bare tokens, dropping any '|aside'."""
    if not raw:
        return []
    return [t.split("|", 1)[0].strip() for t in raw.split(";") if t.strip()]


@dataclass(frozen=True)
class NPP:
    card_id: str
    agency: str
    agency_code: str
    family: str
    title: str
    difficulty: int
    n_value: int
    p_value: int
    pillar: str
    secondary: tuple[str, int] | None
    legislation: bool
    tax: bool
    synergy: list[str] = field(default_factory=list)
    contradicts: list[str] = field(default_factory=list)
    special_rule: str = ""
    quote: str = ""
    attribution: str = ""

    @property
    def is_announceable(self) -> bool:
        return self.p_value >= 3


@dataclass(frozen=True)
class IDCBasic:
    card_id: str
    agency: str
    agency_code: str
    family: str
    response: str
    modifier: int
    effect: str
    card_text: str


@dataclass(frozen=True)
class IDCSpecial:
    card_id: str
    token: str
    role_label: str
    card_name: str
    when_played: str
    modifier: str
    effect: str
    quote: str


@dataclass(frozen=True)
class Crisis:
    card_id: str
    crisis: str
    preferred_slot: str
    trigger: str
    effect: str
    duration: str
    quote: str


@dataclass(frozen=True)
class Agency:
    agency: str
    agency_code: str
    family: str
    family_pillar: str


def _read(name: str) -> list[dict]:
    with (DATA / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_npp() -> list[NPP]:
    return [
        NPP(
            card_id=r["card_id"], agency=r["agency"], agency_code=r["agency_code"],
            family=r["family"], title=r["title"], difficulty=int(r["difficulty"]),
            n_value=int(r["n_value"]), p_value=int(r["p_value"]), pillar=r["pillar"],
            secondary=_parse_secondary(r["secondary_pillar"]),
            legislation=r["legislation"] == "Y", tax=r["tax"] == "Y",
            synergy=_parse_refs(r["synergy"]), contradicts=_parse_refs(r["contradicts"]),
            special_rule=r.get("special_rule", ""), quote=r["quote"],
            attribution=r["attribution"],
        )
        for r in _read("npp.csv")
    ]


def load_idc_basic() -> list[IDCBasic]:
    return [
        IDCBasic(r["card_id"], r["agency"], r["agency_code"], r["family"],
                 r["response"], int(r["modifier"]), r["effect"], r["card_text"])
        for r in _read("idc_basic.csv")
    ]


def load_idc_special() -> list[IDCSpecial]:
    return [IDCSpecial(**r) for r in _read("idc_special.csv")]


def load_crisis() -> list[Crisis]:
    return [Crisis(**r) for r in _read("crisis.csv")]


def load_agencies() -> list[Agency]:
    return [Agency(**r) for r in _read("agencies.csv")]


def npp_by_id() -> dict[str, NPP]:
    return {c.card_id: c for c in load_npp()}


def agencies_by_family() -> dict[str, list[Agency]]:
    out: dict[str, list[Agency]] = {}
    for a in load_agencies():
        out.setdefault(a.family, []).append(a)
    return out
