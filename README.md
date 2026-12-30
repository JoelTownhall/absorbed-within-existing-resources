# Absorbed Within Existing Resources

A board game about the Australian Budget process. Three or four players run
portfolio families, push New Policy Proposals through the interdepartmental
committee and the Expenditure Review Committee, and discover at Budget night
whether the country improved and whether the government survived.

`rules/RULES.md` is the game as it currently plays. `rules/MECHANICS.md` is the
design that exists on paper but not yet in code — delivery and capacity, offsets,
the costing bluff, role cards, the clearance ladder — each with an acceptance
test. That is the backlog. `CLAUDE.md` has the repo conventions.

## Layout

```
data/            the master card data — 72 NPPs, 72 basic IDC, 24 special, 6 crisis
data/roles.csv   the twelve role stat lines (not yet loaded by the engine)
awer/cards.py    loader and dataclasses
awer/validate.py reference integrity and deck shape
awer/balance.py  seat-balance report from the cards alone
awer/engine.py   the game engine
awer/sweep.py    Monte Carlo: thresholds, variants, policy tournament
render/cards.py  CSV -> print-ready PDF, 3x3 on A4 with crop marks
tools/           xlsx export, reference symmetriser, the one-off importer
tests/           data integrity and engine invariants
```

`data/*.csv` is the single source of truth. The spreadsheet in `build/` is a
generated export, not a master — edit the CSVs and regenerate.

## Running it

```bash
pip install -r requirements.txt

python -m awer.validate        # must be clean before you print anything
python -m awer.balance         # is any seat carrying a handicap?
python tests/test_data.py      # or: pytest -q
python -m render.cards         # build/*.pdf, ready to print
python tools/build_xlsx.py     # regenerate the workbook export
python -m awer.sweep --games 3000
```

## What the simulation found

Run against 3,000 games of the four-player, two-year game with all players on the
balanced policy.

**The published thresholds were about double what the deck can deliver.** A
two-year game produces mean N of 20 and mean P of 24. The 40/40 pair in the first
draft of the rules made a Headless Chicken result almost certain. Calibrated values are in
RULES.md §7.3; `tune_thresholds` in `sweep.py` regenerates them if you change the
cards.

**No strategy dominates.** Across every matchup of six agent policies —
announcer, builder, processor, spoiler, team, balanced — lead rates sit between
22.8% and 25.8% against a parity of 25%. Pure spoiling is the weakest, slightly.
The "announce everything, deliver nothing" hole the design was most at risk of
is not open.

**The Industry seat is handicapped, and it is structural rather than bad luck.**

| Family | Mean difficulty | Legislation | Tax | Lead rate |
|---|---|---|---|---|
| Defence | 7.3 | 3 | 0 | 32.3% |
| Social | 7.6 | 3 | 0 | 30.8% |
| Industry | 7.8 | 5 | 4 | 18.0% |
| Culture | 6.4 | 3 | 1 | 18.9% |

Industry has the best raw N per card and lands the least of it: hardest decks,
most measures deferred a year by legislation, and every tax card claimable by
whoever holds Treasury. Culture trails for the opposite reason — easy cards worth
little. Both are fixable in the data without touching the engine.

**A pillar floor above 3 puts The Greatest Government out of reach.** Positive N supply is
Richer 64, Fairer 62, Safer 49, Prouder 32. Any uniform floor binds on Prouder
first.

**The double-dip is what creates the score spread.** A sponsor whose family owns
the card's pillar currently banks the N twice. Turning it off narrows the mean
gap between first and last from 18 points to 13. Worth deciding deliberately
rather than by default — `Config(double_dip=False)`.

**Three-player mode is thin**, at about half the N of the four-player game. The
separate thresholds compensate, but the residual Culture pool may need to start
partly dealt.

## What is not built

Roughly half the design is specified but unimplemented, and two pieces of it are
load-bearing: **delivery and capacity** (a program scores in full only if its
sponsor had spare departmental capacity the year it started — the rule where the
player who wins most at ERC loses the game) and **offsets** (every NPP needs a
saving, and the pool of savings is other players' programs). Until those exist,
the "no strategy dominates" result above is weaker than it reads, because the
mechanism designed to punish pure announcing is not in the model.

Also unbuilt: the costing bluff, the twelve role cards, the clearance ladder,
announceables as a tradeable currency, the forward estimates board, and the
cannibalisation / dependency / sequencing relationship types. All of it is
written up in `rules/MECHANICS.md`, in priority order, with an acceptance test
for each.

## Fidelity

The engine is faithful where it matters for tuning: draw-three-keep-two, the
constrained IDC hand, 2d6 against printed difficulty, the legislation lag and
OPC slot contention, crises, and the two-track scoring. It is abstract where it
does not: six of the twenty-four special cards are implemented as the ones
carrying real mechanical weight, and the agent policies are crude heuristics
rather than players. Treat the quadrant frequencies as well-estimated and the
seat-balance numbers as directional.

## Fixed along the way

The hand-built workbook this started from had a column misalignment — quote and
attribution sat under the `Sponsor` and `Co-sponsor` headers while the `Quote`
columns were empty. The validator also found one card listed as both a synergy
and a contradiction of the same target, a second such conflict that only appeared
once references were made mutual, and 35 relationships authored on one card only,
invisible to the player holding the other. All are fixed in `data/`.
