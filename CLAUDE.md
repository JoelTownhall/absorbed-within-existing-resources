# Working in this repo

A board game about the Australian Budget process. `rules/RULES.md` is the game as
it currently plays. `rules/MECHANICS.md` is the design that exists on paper but
not in code — that is the backlog.

## Conventions

**`data/*.csv` is the only source of truth.** The workbook in `build/` and the
PDFs in `build/` are generated. Never edit them, and never edit a card in the
workbook expecting it to stick.

**Regenerate after any data change:**

```bash
python -m awer.validate      # must be 0 errors, 0 warnings
python tests/test_data.py    # or pytest -q
python -m render.cards       # build/*.pdf
python tools/build_xlsx.py   # build/AWER_card_content.xlsx
```

**Relationships are mutual.** If card A lists B as a synergy or contradiction, B
must list A. `tools/symmetrise.py` fixes this in place; the validator and tests
enforce it. A one-directional relationship is invisible to the player holding the
other card, which is why it is an error rather than a warning.

**Reference syntax** in the `synergy` and `contradicts` columns:
`MIL-01` a specific card · `*FOR` any card of that agency · `;` separates
multiple · `|aside` is a human note ignored by the loader.

**Warnings are errors.** The validator's warnings are things that would survive
to print and confuse someone at the table. Keep it clean.

## Changing the rules

Anything that changes what a game produces needs the thresholds rechecked:

```bash
python -m awer.sweep --games 3000
```

`tune_thresholds` prints the grid and recommends an N/P pair. Copy the result
into `Config` defaults and into `rules/RULES.md` §7.3. The published thresholds
are calibrated, not chosen — the first draft of the rules had them at roughly
double what the deck can deliver.

`python -m awer.balance` answers "is any seat handicapped" from the cards alone,
without running a game. Run it after touching difficulty, legislation or tax
flags.

## Engine fidelity

`awer/engine.py` is faithful where it matters for tuning and abstract where it
does not. Six of the twenty-four special cards are implemented — the ones with
real mechanical weight — and the agent policies in `sweep.py` are heuristics, not
players. Treat quadrant frequencies as well-estimated and seat balance as
directional.

Two invariants the tests enforce and you should not break:

- every ending names a winner (the top scorer); the election result is flavour
  and never changes a score
- `sum(pillars.values()) == n_total`

## Picking up the backlog

`rules/MECHANICS.md` is ordered by priority and each entry carries an acceptance
test — something the sweep should show if the mechanic works. Start with §1
(delivery and capacity) and §2 (offsets). Until those exist, the "no strategy
dominates" result is weaker than it reads, because the mechanism designed to
punish pure announcing is not in the model.

`Player.capacity` is a stub: it resets to 3 a year and never binds. §1 replaces
it. `Game.announceables` is a stub too — generated nowhere, spent only as a
Scandal buy-down.
