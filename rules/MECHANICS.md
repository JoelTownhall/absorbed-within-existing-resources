# Unbuilt mechanics

Design that exists on paper but not in `data/` or `awer/engine.py`. Each entry
gives the intent, the table rules, the engine change, and an acceptance test —
something the simulation should show if the mechanic works as designed.

Ordered by priority. The first two are load-bearing: until they exist, the
sweep's "no strategy dominates" result is weaker than it looks, because the
mechanism that was meant to punish pure announcing isn't in the model.

Status key: **absent** (nothing in code) · **vestigial** (a stub exists)

---

## 1. Delivery and capacity — *absent in effect, capacity is vestigial*

**Intent.** The thesis of the game in one rule: the player who wins most at ERC
has no departmental capacity left to deliver any of it, and loses. Funding is not
success. This is the counterweight to announcing.

**Table rules.**

Two non-convertible currencies, and the non-convertibility is the joke.

- **Departmental** — your staff. Actions per round. Comes from role cards.
- **Administered** — program money. Flows out the door, never becomes capacity.

A funded program scores in full only if its sponsor had **at least 1 spare
departmental capacity** in the year it started. Otherwise it **half-scores** and
generates an Estimates card against its sponsor.

**Efficiency dividend.** Every player loses 1 departmental capacity permanently
at the end of each year. More work, fewer people, forever.

**Absorbed within existing resources** already exists as a Finance card: the
measure passes, scores its P, no N, and still consumes capacity. Under this rule
it becomes the most common and most painful outcome, which is correct.

**Engine change.** `Player.capacity` currently resets to 3 each year and never
binds. Replace with:

- `departmental` (from role cards, see §4) and `administered` as separate pools
- spend 1 departmental per NPP played, per clearance rung (§5), per offset defence
- at scoring, halve a measure's N and P if its sponsor ended that year at 0
- decrement every player's departmental by 1 at year end

**Acceptance.** The `announcer` policy's lead rate should fall below parity, and
mean score should separate from `builder` by more than noise. If announcing still
wins after this, the P values are too generous relative to N.

---

## 2. Offsets — *absent*

**Intent.** The conflict engine. You cannot lodge without a saving, and the pool
of available savings is other players' existing programs. One rule generates most
of the table conflict without any trading machinery.

**Table rules.**

- Every NPP needs an **offset** named at lodgement. No offset, no roll — or
  −3 and Finance's *Costing not agreed* becomes playable against you.
- An offset is either an **unallocated saving** (scarce, drawn from a small deck)
  or **an existing funded program on the board**, including your own.
- Raiding another player's program: they may **resist** by spending 1 departmental
  capacity. If they resist, you find another offset or lodge at −3.
- A **terminated** program loses all its points, sponsor and pillar.
- **Legislated programs are raid-proof.** This is the payoff for the legislation
  track and the reason slow money becomes furniture.
- **Administrative measures sunset after two years** and must be re-funded. This
  is where most of the offset supply comes from.
- **Foreign Affairs is the default donor**: any player may take a DFAT program as
  an offset with no resistance roll (see §4 for its compensating strength).
- **Military programs cannot be raided at all.**

**Offsets must be found in the same years as the spend.** If you implement the
forward estimates board (§7), this is where it bites.

**Engine change.** Add `Submission.offset` and a `terminated` flag on funded
submissions. Add a resistance step in `_play_turn`. Scoring must skip terminated
programs. Fiscal Repair already terminates programs crudely — rebuild it on top
of this rather than beside it.

**Acceptance.** Seat lead rates should move: Foreign Affairs' family (Culture)
should get worse before its announceable trade (§6) compensates, and Defence
should get better. If Military being un-raidable makes Defence run away with the
game, cap it — un-raidable only while the program is under two years old.

---

## 3. Cost cards and the costing bluff — *absent*

**Intent.** Turns costing into a bluff, which is the single most faithful thing
the game can do. The card has a true cost band; the player chooses what to state.

**Table rules.**

- Each NPP has a printed **true cost band** (1–5). The sponsor plays a **cost
  card** face up giving the **stated** band.
- Understating by one band: **+1** to the ERC roll (easier to sell), but **−2**
  on the delivery check (§1) and the offset must still cover the true cost at
  Budget night.
- Treasury's *Model it* reveals the true band. If understated, the sponsor takes
  a **credibility marker**: −2 on everything they lodge for the rest of the year.
- PMO's *Rewrite* replaces the sponsor's cost card with one of the PMO's choosing.

**Engine change.** Add `true_cost` to `data/npp.csv` (derive from difficulty and
N as a first pass, then hand-tune). Add a `stated_cost` decision to the agent
policies — this is the first genuinely interesting choice the agents get.

**Acceptance.** A policy that always understates should beat one that never does
at low Treasury-token frequency, and lose at high frequency. If understating wins
regardless, the credibility marker is too weak.

---

## 4. Role cards — *absent*

**Intent.** The twelve seats should not be interchangeable. Each role carries a
stat line and one ability plus one vulnerability, so that a Machinery of
Government reshuffle changes how you play, not just what you hold.

`data/roles.csv` holds the stat lines. Fields:

- **departmental** — capacity contributed per year
- **clout** — flat modifier at ERC for this role's measures
- **exposure** — how easily this role's programs can be raided (low/med/high)
- **legislation** / **tax** — counts, derived from the NPP decks, for reference
- **ability** / **vulnerability** — the text on the card

**Family bonus.** While you hold all three roles of one family you get a
**portfolio secretary**: one free clearance rung per year across any of your
roles, and you may bundle two NPPs into a single submission. Hold roles from
three different families and you get nothing plus one extra clearance rung on
everything, because no two briefing chains know what the other is doing. This is
what gives the MOG its sting.

**Engine change.** Load `roles.csv`; `Player` holds role objects rather than
agency name strings. Apply `clout` in `_play_turn`, `departmental` in §1,
`exposure` in §2. The family bonus is a check on `len(set(families))`.

**Acceptance.** Seat lead rates should spread *more* than the current 18–32%, not
less — the asymmetry is intentional. What matters is that no seat sits below
about 15% once §1 and §2 are in.

---

## 5. The clearance ladder — *absent*

**Intent.** The best comedy surface, and a real decision: process costs time you
do not have, and skipping it plants landmines that detonate later.

**Table rules.**

Five rungs: **EL2 draft → Band 1 → Band 2 → Deputy → Secretary.** Each rung costs
1 departmental capacity and draws a comment card.

- Most comments are cosmetic: +0, wants a diagram, wants it on one page.
- Some are destructive: *the Deputy has a view*, return to drafting.
- A few are gold: *the Secretary is interested*, +2 at ERC.

**Skipping rungs is legal and fast.** Each skipped rung places a face-down **risk
card** on the submission, which triggers on a failed roll later or during a
Scandal. A completed ladder gives **+1**; each skipped rung gives **−1**.

The mechanic that lands: the person who wrote it holds the true-value card, and
each clearance step may swap the stated summary for a more palatable, less
accurate one. By the time it reaches Cabinet nobody in the room knows what it
does.

**Wednesday afternoon.** All clearance actions in the final round of a year
resolve simultaneously, in random order.

**Engine change.** A per-submission `rungs_cleared` integer and a `risk` list.
Risk cards travel with the submission through a MOG, face down — the inheriting
player must not be told what they are.

**Acceptance.** `processor` should become the strongest policy in long games and
the weakest in a two-year game. If process never pays, the gold comments are too
rare.

---

## 6. Announceables as currency — *vestigial*

**Intent.** Culture's compensating strength. It loses every argument at ERC, so
it needs a different currency: the government needs good news to survive, and
Culture manufactures it.

**Table rules.** Culture roles generate **announceable tokens** when their
measures are funded. Other players need them to buy down scandal exposure and to
reach the P threshold. They are **tradeable**, and the deals are unenforceable,
which is the correct amount of enforceable.

**Engine change.** `Game.announceables` exists but is only spent as a Scandal
buy-down by its own holder. Make them generated on funding, transferable, and
spendable against the P threshold.

**Acceptance.** Culture's lead rate should reach parity without changing a single
card's N or P. If it doesn't, Prouder's 32 positive N is too thin and the deck
needs rebalancing instead.

---

## 7. Smaller pieces

**Forward estimates board.** A four-year track; every program occupies cells
across years, and offsets must be found in the same years. **Re-profiling**: once
per program, push cost into year four — lowers the ERC difficulty, reduces the
points. Cheaper today, someone else's problem.

**Relationship types.** Only *synergy* and *contradiction* are built. The design
also had **cannibalisation** (both score, combined N capped, so the second is
wasted money that still counts against the bottom line), **dependency** (scores
full N only if a named measure from another family is also funded) and
**sequencing** (legislate first, then fund; wrong order and the money sits
unspent). Adding these means new columns in `npp.csv` and a resolution order in
`_score`.

**MOG detail.** Currently crude. Missing: the handover note read aloud (which may
be a lie), risk cards travelling face down, the one-year ban on offsetting
against a program you just inherited, and the bluffing problem created by
face-up selection of which role to give away.

**Estimates and MYEFO.** A short final phase: measures that half-scored under §1
generate Estimates cards; terminating measures come back and you discover what
you actually built.

**Secret objectives.** One per player, drawn at setup. "Get any measure into the
Budget with the word *strategy* in the title." "Kill a rival's program."

**End-of-game titles.** Whoever contributed most to each pillar gets a title —
Architect of a Safer Australia — worth nothing. Ministers would still fight
for it.

**Postcard lines.** On the reverse of the highest-N and lowest-N card in each
deck, a single sentence on what the measure looked like ten years on, read aloud
at scoring.

---

## Deck size

The decks are **6 cards per agency**, not the 10 originally discussed. Six × 12
agencies × draw-three-keep-two over two years is what the game actually consumes;
a player sees about a third of their material. If you want the flagship to appear
reliably, deal each agency's flagship into the opening hand rather than the deck,
rather than growing the decks.
