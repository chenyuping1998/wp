# Bounty Blade — rules text, English master (draft 2026-11-14)

Every sentence below is a fact of the math (`math-sdk/games/bounty_blade`, checked book by book by
`design/measure_published.py`). This is the master for `src/game/rulesText.ts`; the other 15
languages are translated from it. Social-casino wording is produced by `socialTerms.ts` as in the
sibling games (no "bet", "buy", "win" in social mode).

## How to play
- 5 reels, 5 rows, 19 fixed paylines.
- A line pays for 3, 4 or 5 matching symbols in a row starting from the leftmost reel. Only the
  highest win on each line is paid. Wins on different lines are added.
- All payouts are multiples of the total bet.

## Pay table (x total bet, for 3 / 4 / 5)
| Symbol | 3 | 4 | 5 |
|---|---|---|---|
| Oni mask (H1) | 2 | 5 | 10 |
| Straw hat (H2) | 1 | 3 | 6 |
| Sake flask (H3) | 1 | 3 | 6 |
| Rice balls (H4) | 0.5 | 1.5 | 3 |
| Koban coins (H5) | 0.5 | 1.5 | 3 |
| A, K, Q, J tags (L1-L4) | 0.1 | 0.5 | 1 |
| WILD | - | - | 10 |

## WILD
- WILD substitutes for every symbol except the Bounty scatter.
- WILD does not land from the reels: it is created by VOLLEY, DUEL and SLASH.

## VOLLEY
- When a VOLLEY symbol lands, it expands to fill its reel, shows a multiplier from x2 to x200 and
  throws 1 to 6 blades. Every blade turns one symbol on another reel into a WILD.
- The whole expanded reel is WILD and carries the multiplier.

## DUEL
- When a DUEL symbol lands on a reel that takes part in a line win, it expands to fill its reel
  and two swordsmen duel. Each shows a multiplier from x2 to x200; the winner's multiplier stays.
- The whole expanded reel is WILD and carries the winner's multiplier.
- A DUEL symbol that cannot take part in a line win does not expand and pays nothing.

## Reel multipliers
- A line win is multiplied by the multipliers of the expanded reels that are part of the winning
  line. When a line runs through more than one expanded reel, their multipliers are added
  together first.
- A board shows only one kind of special symbol (VOLLEY, DUEL or Bounty scatter), at most one
  per reel.

## BOUNTY HUNT (free spins)
- 3 Bounty scatters award 10 free spins.
- During the free spins VOLLEY and DUEL land more often and with higher multipliers.
- 2 scatters during the free spins award +2 spins, 3 scatters award +4 spins.

## SUPER BOUNTY HUNT
- 4 Bounty scatters award 10 super free spins. No DUEL and no scatter lands during them.
- Every WILD created by a VOLLEY fills one slot of the meter. Every 6 slots unlock a SLASH SPIN
  and award +3 spins.
- SLASH SPIN: an extra spin that does not use up a free spin. Only SLASH symbols land. Each one
  expands to fill its reel as a WILD reel with a multiplier from x2 to x200.
- The first SLASH SPIN lands 2 SLASH symbols, the second 3, the third 4, the fourth 5. At most 4
  SLASH SPINs can be unlocked in one feature.

## Feature buy
| Feature | Cost | RTP |
|---|---|---|
| VOLLEY: one spin with a guaranteed VOLLEY of at least 2 blades | 60x | 96.04% |
| DUEL: one spin with 2 guaranteed DUEL symbols | 60x | 96.05% |
| BOUNTY HUNT: 10 free spins | 100x | 96.06% |
| SUPER BOUNTY HUNT: 10 super free spins | 200x | 96.08% |

## General
- RTP of the base game: 96.03%.
- Maximum win: 20,000x the total bet. When it is reached the round ends and the maximum win is
  paid.
- Malfunction voids all pays and plays.
- An interrupted round is resumed when the game is opened again.

## Not said on purpose
- How often each multiplier comes up, and that the loser's multiplier in a DUEL is for show.
  (The winner's multiplier is the result; the loser's is drawn by the client and can be larger.
  Check before submission whether the reviewer wants this stated. Duel at Dawn's own rules do
  not state it.)
