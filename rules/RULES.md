# Absorbed Within Existing Resources

A board game about the Australian Budget process, for 3–4 players, about 90 minutes.

Each player runs a portfolio family of three agencies. Over two Budget years you
draft New Policy Proposals, survive the interdepartmental committee, get them
through the Expenditure Review Committee, and try to end the game with more
points than anyone else — but only if the government survives the election.

---

## 1. Setup

**Four players.** One portfolio family each:

| Family | Agencies | Pillar |
|---|---|---|
| Defence | Military, Home Affairs, Intelligence | Safer |
| Industry | Industry & Trade, Climate & Energy, Ag & Resources | Richer |
| Social | Welfare, Education, Health | Fairer |
| Culture | Communications, Sport & Arts, Foreign Affairs | Prouder |

**Three players.** Take Defence, Industry and Social. The three Culture agencies
sit in the **residual pool** with no minister. A player may pick one up at any
time by spending 1 capacity, and a Machinery of Government crisis can force one
on someone. Announceables are scarce in this game, which is the point.

Each player takes their three agency NPP decks (6 cards each, 18 total), their
basic IDC cards, 3 capacity tokens and a set of minister markers.

Place the four pillar tracks and the P track where everyone can see them. Shuffle
the crisis deck. Put the six central-agency token bundles in a ring in the middle.

---

## 2. The year

Each Budget year is: **draw → two turns → legislation → crisis.**

### 2.1 Draw

Draw **one NPP from each of your three agency decks**. Keep **two**, discard the
third face down. You may instead pay 1 capacity to hold the third card over to
next year.

Refresh your basic IDC hand to six cards: 2 Note, 1 Support, 1 Do not support,
1 Further work required, 1 Support subject to.

### 2.2 A turn

1. **Propose.** Going clockwise, each player plays one NPP face up and chooses
   its stated cost. Spend 1 capacity.
2. **Respond.** Every other player answers each proposal with one face-down basic
   IDC card. Token holders instead reveal a special card **face up, first** —
   central agencies commit publicly before the room does.
3. **Reveal** all IDC cards at once and total the modifiers.
4. **Resolve.** See §3.

Take two turns. You will play both NPPs you kept.

### 2.3 Tokens

Six bundles — PM, PMO, PM&C Secretary, PM&C EL2, Treasury, Finance — in a ring.
Each turn, players take the next bundles in the ring, so two sit out each turn
and nobody holds the same hat twice running.

- One special card per turn. Once played it is **exhausted for the rest of the
  year** and refreshes at Budget night.
- You may **not** play your token's card on your own proposal.
- In the three-player game, drop the PMO bundle and give *Announceable* to the
  PM&C Secretary.

---

## 3. Resolution

Roll **2d6** against the printed **Difficulty**.

| Modifier | |
|---|---|
| Support | **+1** |
| Support subject to | **+1**, and you name one condition |
| Note | 0 |
| Further work required | 0, delay one turn |
| Do not support | **−2**, and the measure must be listed for discussion |
| Co-sponsorship | **+2**, but the P splits evenly; the N does not |
| Each incoherence marker on the table | **−1** |
| Each cost band rise (Fiscal Repair) | **−1** |

Meet or beat the Difficulty and the measure is **agreed**. A measure flagged
**Legislation** goes to the OPC queue instead of being funded (§4). Anything else
is funded immediately: put a minister marker in its Sponsor box.

Fail, and the card is discarded. You spent the capacity either way.

---

## 4. Legislation

A legislated measure is approved but not delivered.

1. **Year of approval.** It joins the OPC queue.
2. **Following year.** It needs one of **three OPC slots** for the whole table,
   claimed in turn order. No slot, no bill; it waits another year.
3. With a slot, roll 2d6 against **Difficulty + 2** at the end of that year.
   - **Pass** — double the N and the P. The program cannot be raided as an offset.
   - **Miss by 1–2** — passes amended. Halve the N, *or* give a rival the pillar
     points. Sponsor chooses.
   - **Fail** — sits on the Notice Paper. Retry next year at +1 cumulative.

**A bill unpassed when the game ends scores nothing.** Not even the P. A
legislated measure started in the final year is almost always a mistake, which
people will keep making.

---

## 5. Tax

A measure flagged **Tax** can be claimed by whoever holds the Treasury token,
using *Claim the Tax Element*. Treasury becomes the sponsor; the original sponsor
keeps half the P and loses all the N. The token rotation is public, so playing a
tax measure the turn before someone else picks up Treasury is a blunder you will
make once.

---

## 6. Crisis

Draw a crisis card after Year 1 and a different one after Year 2. For a steadier
game, split the deck:

- **After Year 1:** Machinery of Government, EL2 Ascendancy, Caretaker
- **After Year 2:** Scandal, Fiscal Repair, The Independent Review

Scandal plus Fiscal Repair in one game is brutal. Play it once before deciding
that is a bug.

---

## 7. Budget night

### 7.1 Relationships

Resolve across every funded measure.

- **Synergy** — both cards funded: each gains **+1 N**. Printed on both cards.
- **Contradiction** — both funded: both score **zero N**, keep their P, and the
  table takes an **incoherence marker**. Funding a contradiction on purpose to
  zero out a rival's flagship is a legitimate play.

### 7.2 Scoring

Each funded measure scores twice, for two different people.

- **Sponsor points.** The sponsoring minister banks the card's N and P. A
  co-sponsor splits the P; the N is not split.
- **Pillar points.** The card's N also goes to its **Pillar track**, and to the
  player whose family owns that pillar. Secondary pillar values score the same
  way at their printed value.

A measure that was **Absorbed within existing resources** scores its P, no N, and
still consumed the capacity.

### 7.3 The election

Total the four pillar tracks to get **N**, and the P track to get **P**.

| | P below threshold | P at or above |
|---|---|---|
| **N at or above** | **Vindicated by History** | **The Greatest Government** |
| **N below** | **Headless Chicken** | **Populist Winner** |

The result names the kind of government you were. It does not change anyone's
score.

In *Vindicated by History* the player with the most sponsored N takes **+5** —
the martyr prize.

**Thresholds** (calibrated by simulation, see the repo README):

| Game | N | P |
|---|---|---|
| 4 players, 2 years | **23** | **25** |
| 4 players, 3 years | **34** | **35** |
| 3 players, 2 years | **13** | **17** |
| 3 players, 3 years | **17** | **23** |

An optional **pillar floor** adds a condition to The Greatest Government: no pillar may
finish below the floor. With the current deck the floor cannot exceed **3** —
Prouder simply does not have the supply. Use 3 for a harder game, 0 for none.

### 7.4 Winning

Individual score = sponsor points + pillar points (plus the martyr prize).
Highest wins, whichever way the election went.

Then read out the four pillar totals and say how Australia changed. A pillar that
finished negative should be read out slowly.

---

## 8. Known open questions

Things the simulation flagged that the design has not yet settled. See the
README for the numbers behind each.

1. **The Industry seat is handicapped.** Its decks average difficulty 7.8 against
   Culture's 6.4, it holds 5 of the 18 legislation cards, and all 4 tax cards.
   It leads about 18% of games against Defence's 32%. Pick one fix: strip two tax
   flags, move a legislation flag, or lower two difficulties.
2. **Culture's N supply is thin** — 32 positive N against Richer's 64. That is
   deliberate (Culture sells announceables, not outcomes), but it caps the pillar
   floor at 3 and makes The Greatest Government hard for reasons nobody at the table can see.
3. **The double-dip.** A sponsor whose family owns the card's pillar currently
   banks the N twice. Turning that off narrows the spread between first and last
   from 18 points to 13 — flatter, but it pushes play toward cross-family
   trading, which is what the design is for.
4. **Three-player mode is thin.** It produces about half the N of the four-player
   game. The thresholds above compensate, but the residual pool may need to start
   partly dealt out.
