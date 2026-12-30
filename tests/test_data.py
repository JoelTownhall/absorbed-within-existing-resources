"""Data integrity tests. Run: python -m pytest -q   (or: python tests/test_data.py)"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from awer.cards import PILLARS, load_crisis, load_idc_basic, load_npp  # noqa: E402
from awer.engine import Config, Game  # noqa: E402
from awer.validate import validate  # noqa: E402


def test_card_data_is_valid():
    r = validate()
    assert r.ok, "validator errors:\n" + "\n".join(r.errors)


def test_no_validator_warnings():
    # Warnings are things that would survive to print and confuse a player.
    r = validate()
    assert not r.warnings, "validator warnings:\n" + "\n".join(r.warnings)


def test_every_reference_resolves_both_ways():
    npp = {c.card_id: c for c in load_npp()}
    for c in npp.values():
        for col in ("synergy", "contradicts"):
            for t in getattr(c, col):
                if t.startswith("*"):
                    continue
                assert t in npp, f"{c.card_id} -> unknown {t}"
                assert c.card_id in getattr(npp[t], col), \
                    f"{c.card_id} -> {t} is not mutual on {col}"


def test_deck_counts():
    npp = load_npp()
    assert len(npp) == 72
    assert len(load_idc_basic()) == 72
    assert len(load_crisis()) >= 2


def test_pillars_are_known():
    for c in load_npp():
        assert c.pillar in PILLARS
        if c.secondary:
            assert c.secondary[0] in PILLARS


def test_game_runs_and_scores():
    for seed in range(25):
        r = Game(Config(seed=seed), ["balanced"] * 4).run()
        assert r.quadrant in {"The Greatest Government", "Populist Winner",
                              "Vindicated by History", "Headless Chicken"}
        assert len(r.raw_scores) == 4
        assert sum(r.pillars.values()) == r.n_total
        # every ending names a winner: the top scorer
        assert r.raw_scores[r.winner] == max(r.raw_scores)


def test_three_player_game_runs():
    r = Game(Config(players=3, seed=7), ["balanced"] * 3).run()
    assert len(r.raw_scores) == 3


def test_results_are_reproducible():
    a = Game(Config(seed=99), ["balanced"] * 4).run()
    b = Game(Config(seed=99), ["balanced"] * 4).run()
    assert a.raw_scores == b.raw_scores
    assert a.quadrant == b.quadrant


def test_headless_chicken_still_has_a_winner():
    for seed in range(200):
        r = Game(Config(seed=seed), ["balanced"] * 4).run()
        if r.quadrant == "Headless Chicken":
            assert r.raw_scores[r.winner] == max(r.raw_scores) > 0
            return
    raise AssertionError("no Headless Chicken in 200 games — thresholds may be too soft")


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS  {name}")
            except AssertionError as e:
                fails += 1
                print(f"FAIL  {name}\n      {e}")
    print(f"\n{fails} failures")
    sys.exit(1 if fails else 0)
