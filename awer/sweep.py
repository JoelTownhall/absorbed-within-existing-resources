"""Monte Carlo over the design. Run: python -m awer.sweep [--games N]

Answers the questions you cannot answer by reading the cards:
  - how often does each of the four endings come up?
  - where should the N and P thresholds sit?
  - does any agent policy dominate?
  - is any seat unviable?
"""
from __future__ import annotations

import argparse
import itertools
import statistics
from collections import Counter, defaultdict

from .engine import FAMILIES_3, FAMILIES_4, Config, Game

POLICIES = ["announcer", "builder", "processor", "spoiler", "team", "balanced"]


def play(cfg: Config, policies: list[str], seed: int):
    c = Config(**{**cfg.__dict__, "seed": seed})
    return Game(c, policies).run()


def sample(cfg: Config, games: int, policies=None, base_seed: int = 0):
    out = []
    for i in range(games):
        pol = policies or ["balanced"] * cfg.players
        out.append(play(cfg, pol, base_seed + i))
    return out


def distribution(results) -> dict:
    q = Counter(r.quadrant for r in results)
    n = len(results)
    return {k: round(100 * v / n, 1) for k, v in q.most_common()}


def report_totals(cfg: Config, games: int) -> None:
    res = sample(cfg, games)
    ns = [r.n_total for r in res]
    ps = [r.p_total for r in res]
    print(f"\n{'='*66}\nWHAT A GAME ACTUALLY PRODUCES  ({games} games, "
          f"{cfg.players}p / {cfg.years}y, all balanced)\n{'='*66}")
    for label, xs in (("N (sum of pillars)", ns), ("P (announcements)", ps)):
        xs = sorted(xs)
        print(f"  {label:22} mean {statistics.mean(xs):6.1f}   "
              f"p10 {xs[len(xs)//10]:3}   median {statistics.median(xs):5.1f}   "
              f"p90 {xs[9*len(xs)//10]:3}   max {xs[-1]:3}")
    print(f"  {'measures funded':22} mean {statistics.mean([r.funded for r in res]):6.1f}")
    print(f"  {'bills passed':22} mean {statistics.mean([r.bills_passed for r in res]):6.1f}"
          f"   stranded mean {statistics.mean([r.bills_stranded for r in res]):4.1f}")
    print(f"  {'absorbed at zero':22} mean {statistics.mean([r.absorbed for r in res]):6.1f}")
    print(f"  {'contradictions fired':22} mean "
          f"{statistics.mean([r.contradictions for r in res]):6.1f}")
    pil = defaultdict(list)
    for r in res:
        for k, v in r.pillars.items():
            pil[k].append(v)
    print("  pillar means:          "
          + ", ".join(f"{k} {statistics.mean(v):.1f}" for k, v in pil.items()))


def tune_thresholds(cfg: Config, games: int) -> None:
    """Grid over N and P thresholds, looking for a usable spread of endings."""
    print(f"\n{'='*66}\nTHRESHOLD GRID  (target: Landslide 10-25%, Wipeout 10-25%)\n{'='*66}")
    res = sample(cfg, games)
    ns = [r.n_total for r in res]
    ps = [r.p_total for r in res]
    n_opts = [int(statistics.quantiles(ns, n=10)[i]) for i in (4, 5, 6, 7)]
    p_opts = [int(statistics.quantiles(ps, n=10)[i]) for i in (4, 5, 6, 7)]
    print(f"{'N thr':>6} {'P thr':>6} | {'Landslide':>10} {'Re-elected':>11} "
          f"{'Vindicated':>11} {'Wipeout':>9}")
    best = None
    for nt, pt in itertools.product(sorted(set(n_opts)), sorted(set(p_opts))):
        q = Counter()
        for r in res:
            hi_n = r.n_total >= nt
            hi_p = r.p_total >= pt
            q["Landslide" if (hi_n and hi_p) else
              "Re-elected" if hi_p else
              "Vindicated by History" if hi_n else "Wipeout"] += 1
        tot = len(res)
        pct = {k: 100 * v / tot for k, v in q.items()}
        land, wipe = pct.get("Landslide", 0), pct.get("Wipeout", 0)
        reel, vind = pct.get("Re-elected", 0), pct.get("Vindicated by History", 0)
        flag = ""
        # Wanted: Landslide hard but reachable, Re-elected the natural drift,
        # Vindicated a real option, Wipeout a genuine threat but not the norm.
        if 12 <= land <= 28 and wipe <= 48 and vind >= 8 and reel >= 12:
            flag = "  <-- usable"
            score = abs(land - 20) + abs(wipe - 38) + abs(reel - 24) + abs(vind - 14)
            if best is None or score < best[0]:
                best = (score, nt, pt)
        print(f"{nt:>6} {pt:>6} | {pct.get('Landslide',0):>9.1f}% "
              f"{pct.get('Re-elected',0):>10.1f}% "
              f"{pct.get('Vindicated by History',0):>10.1f}% "
              f"{pct.get('Wipeout',0):>8.1f}%{flag}")
    if best:
        print(f"\n  closest to an even spread: N={best[1]}, P={best[2]}")
    else:
        print("\n  no threshold pair in this grid gives a usable spread")


def policy_tournament(cfg: Config, games: int) -> None:
    """Every policy in every seat: does one strategy dominate?"""
    print(f"\n{'='*66}\nPOLICY TOURNAMENT  ({games} games per matchup)\n{'='*66}")
    wins: Counter = Counter()
    plays: Counter = Counter()
    scores: dict[str, list[float]] = defaultdict(list)
    fams = FAMILIES_4 if cfg.players == 4 else FAMILIES_3
    seed = 0
    scored_games = 0
    for combo in itertools.product(POLICIES, repeat=cfg.players):
        if len(set(combo)) == 1:
            continue
        for _ in range(max(1, games // 120)):
            r = play(cfg, list(combo), seed)
            seed += 1
            # Rank on raw score so Wipeouts (nobody scores) still tell us who
            # played best; ties are shared rather than resolved by seat order.
            top = max(r.raw_scores)
            leaders = [j for j, s in enumerate(r.raw_scores) if s == top]
            for j in leaders:
                wins[combo[j]] += 1 / len(leaders)
            if r.winner >= 0:
                scored_games += 1
            for j, pol in enumerate(combo):
                plays[pol] += 1
                scores[pol].append(r.raw_scores[j])
    print(f"{'policy':>12} {'lead rate':>11} {'mean score':>12}  "
          f"(parity = {100/cfg.players:.0f}%)")
    for pol in POLICIES:
        if not plays[pol]:
            continue
        print(f"{pol:>12} {100*wins[pol]/plays[pol]:>10.1f}% "
              f"{statistics.mean(scores[pol]):>11.1f}")

    print(f"\n{'seat':>12} {'lead rate':>11} {'mean score':>12}")
    seat_wins: Counter = Counter()
    seat_scores: dict[str, list[float]] = defaultdict(list)
    seed = 10_000
    for i in range(games):
        # rotate the policy assignment so no seat is permanently paired with one
        pol = [POLICIES[(i + j) % len(POLICIES)] for j in range(cfg.players)]
        r = play(cfg, pol, seed + i)
        top = max(r.raw_scores)
        leaders = [j for j, s in enumerate(r.raw_scores) if s == top]
        for j in leaders:
            seat_wins[fams[j]] += 1 / len(leaders)
        for j, f in enumerate(fams):
            seat_scores[f].append(r.raw_scores[j])
    for f in fams:
        print(f"{f:>12} {100*seat_wins[f]/games:>10.1f}% "
              f"{statistics.mean(seat_scores[f]):>11.1f}")


def variant_checks(cfg: Config, games: int) -> None:
    print(f"\n{'='*66}\nVARIANTS  ({games} games each)\n{'='*66}")
    for label, changes in [
        ("baseline", {}),
        ("no double-dip on own pillar", {"double_dip": False}),
        ("no central agency specials", {"specials_enabled": False}),
        ("no crises", {"crises_enabled": False}),
        ("three years", {"years": 3}),
        ("three players", {"players": 3}),
        ("pillar floor 8", {"pillar_floor": 8}),
    ]:
        c = Config(**{**cfg.__dict__, **changes})
        res = sample(c, games)
        d = distribution(res)
        spread = statistics.mean(
            max(r.raw_scores) - min(r.raw_scores) for r in res)
        print(f"  {label:30} N {statistics.mean([r.n_total for r in res]):5.1f}  "
              f"P {statistics.mean([r.p_total for r in res]):5.1f}  "
              f"gap {spread:4.1f}  | {', '.join(f'{k} {v}%' for k, v in d.items())}")
    print("\n  gap = mean points between the leading and trailing player; a very\n"
          "  small gap means the seats are interchangeable and the game is flat.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=2000)
    ap.add_argument("--players", type=int, default=4)
    ap.add_argument("--years", type=int, default=2)
    a = ap.parse_args()
    cfg = Config(players=a.players, years=a.years)
    report_totals(cfg, a.games)
    tune_thresholds(cfg, a.games)
    variant_checks(cfg, max(400, a.games // 4))
    policy_tournament(cfg, a.games)


if __name__ == "__main__":
    main()
