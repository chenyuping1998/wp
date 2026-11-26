# Math retargeting: RTP, tail probability, distribution shape

This is the exact discipline used tuning Capo Nostra's `bonus_epic` (The Don,
1000x buy) through four consecutive retargets in one day: an RTP cut, a
tail-probability compliance fix, a Probability-of-Payout-<-Bet target, and a
distribution-shape reshape. Every one of them followed the same loop —
**verify the assertion locally, run the real optimizer in the background,
measure the actual result, compare against the actual target, iterate if
short** — and every one of them needed at least one iteration because the
relationship between a config knob and its measured effect is not linear or
obvious in advance.

**Before you touch a slice: which knob does the request actually mean?** See
SKILL.md's "The user's vocabulary" — on this project "odds" means the
`self.paytable` payout values (cut the dict, don't touch slices) and "feature"
means the signature mechanics (reel special-symbol density, full-board-frame
chance), not the free-spin trigger rate. Turf War burned five optimizer runs
before that was pinned down.

## 跑之前的預檢（每一條都賠過一次以上的完整模擬）

Run the math with `/Applications/anaconda3/envs/math-sdk/bin/python` and
`PYTHONPATH` set to the math-sdk root (the system python3 is 3.9 and dies on
`match`). A full run is memory-heavy on this 8 GB machine: tell Stone before
starting it and never run two at once.

1. **Every paytable value is a multiple of 0.1×.** `verify_lookup_format`
   asserts `payout % 10 == 0` on the ×100 lookup table, at the very LAST step,
   after books and the Rust optimizer have run. A 0.25× line pay cost Hard Time
   a whole run; Dragon Tide (0.25/0.75 → 0.2/0.7) and Wild Alchemy (0.05 → 0.1)
   hit the same wall copying a reference paytable. Assert it before `run.py`;
   when a transcribed value does not fit, list the choices for Stone.
2. **The theoretical maximum reaches the win cap.** Before removing or changing
   the only multiplier carrier, compute best line pay × lines × top multiplier.
   Hard Time dropped its frames and could then reach 5,600× against a 20,000×
   cap; the cap had to move to 12,000×.
3. **Buy price × wincap slice.** `etl10k = Σ win × probability` for wins
   ≥ 10,000×, in base-bet multiples and NOT divided by the mode's cost, so its
   floor is (wincap slice RTP × mode cost). At a 1000× buy Hard Time's floor was
   already 1.000 and the buys were repriced to 100/300/600. Compute it before
   fixing a cap or a buy price. Since 2026-10-15 `stakecli compliance` prints
   the platform policy's own figures per mode (ETL 40x, ETL 10,000x, ETL sum,
   CVaR, tail probabilities against the 2-star and 3-star limits): that output
   is the authority, not the local `etl10k` warning discussed further down.
4. **After changing a cap or a buy price, every freegame criteria needs its own
   top-band suppressor.** The source game only tuned the one that had been
   rejected.
5. **Each target has a source.** Write the targets as a table: metric, target,
   source (Stake rule / Stone's preference / our own), how it is measured,
   tolerance. Capo's "payout < bet under 70%" was Stone's preference, guarded
   for two retargets as if it were Stake's rule, and he relaxed it when asked.
   Ask again before re-tuning to a preference.
6. **The signature mechanic's three numbers are agreed with Stone before the
   run**: how often it lands in the base game, what share of those pay, and the
   median multiple. Turf War's full-board frame went 1/120 → 1/70 → 1/50 → 1/35
   → split base/feature across five runs. For a multiplier object also agree the
   cap per board on winning and on dead spins, and whether values add or
   multiply (Hypno Monkey: four math rounds, one thrown away).
7. **Board legibility is a math acceptance item**: draw 20 boards from the books
   as thumbnails and look at how many cells the specials cover (Turf: several
   expanding wilds per spin, then frames hiding the symbols).
8. **Measure the optimizer's own noise before tuning a shape metric.** Same
   config, same books, optimizer only, three times. Capo's two runs differed by
   11.7 and 6.7 points on the metric being tuned, so an afternoon of
   `scale_factor` conclusions was noise. When the spread exceeds the tolerance,
   stop turning knobs: keep the books fixed, draw 8–10 solutions, pick with a
   script that scores EVERY target Stone gave (the first pick scored only one
   and quietly worsened another from 51.94 to 40.41), and ship that pick without
   running `run.py` again.
9. **Only `library/publish_files` is the result.** `library/lookup_tables` is the
   pre-optimisation table and reads 300–800% RTP.
10. **A new event is reconciled against the books**: `finalWin` = last
    `setTotalWin` = `payoutMultiplier`, and Σ `winInfo` includes the new
    mechanic's amount (Go Banandit's collect never sent `setTotalWin`, so the
    frontend added it itself). Change a value table and its checker
    (`check_books.py` allowed values) in the same commit.
11. **Rewriting books vs re-simulating**: rewriting may only touch presentation
    events on losing spins, with every other byte compared afterwards. Anything
    that changes a paying spin is a native re-run.
12. **Back up before overwriting**: math-sdk games are not in git. `tar czf
    _upload_backups/…` before changing a LUT or restaging math, never only in a
    session scratchpad.

If `run.py` hangs joining a worker on a large mode (the Manager return is too
big), merge the temp files instead of re-running:
`math-sdk/games/wild_alchemy/design/finish_run.py` is the worked example, and
`smoke_run.py` beside it is the small-sample check to run on any self-invented
mechanic before it is written into the SPEC.

## The assertion to check before every run

`OptimizationSetup.__init__` calls `verify_optimization_input`, which asserts
that each bet mode's `opt_params[mode]["conditions"]` RTP values sum (rounded
to 5 decimals) to that mode's own `bet_mode.rtp`. This is cheap and catches a
misaligned retarget before spending the real run's several minutes:

```python
import sys
sys.path.insert(0, "games/<game>")
sys.path.insert(0, ".")
from game_config import GameConfig
from game_optimization import OptimizationSetup
gc = GameConfig()
OptimizationSetup(gc)   # raises AssertionError if any mode's slices don't sum right
for bm in gc.bet_modes:
    print(bm.get_name(), bm.get_rtp())
```

Run this (with the correct math-sdk Python — see `stake-engine-slot` skill for
which interpreter actually works on this machine) EVERY time `game_config.py`
or `game_optimization.py` changes, before launching `run.py`.

## The house RTP band: 96.00–96.10%

Stone's standing rule (2026-10-11): every mode of every game, the existing ones
and every future one, sits between **96.00% and 96.10%**. Set `game_config.py`'s
`rtp=` targets inside the band from the start of a reskin; the source game's RTP
never carries over. (It was 96.0–96.7 for one day, then tightened. All six games
were moved on 2026-10-10/11.)

**Inside one game the modes must differ (Stone, 2026-10-15): the base spin is
lowest, every buy-bonus mode is a little higher, and a pricier buy is higher
again.** Steps of 0.01–0.02 points are enough. Capo Nostra is the pattern:
base 96.04 / bonus (100×) 96.05 / bonus_hits (500×) 96.06 / bonus_epic (1000×)
96.08. Giving every mode the same figure breaks the rule, and so does a base at
96.10, because then no buy can sit above it. Different games may use the same
figures; the rule is about the modes inside one game.

Check it on the staged bundle with the community `stakecli` (mnemoo/cli), which
prints each mode's exact RTP offline:
`stakecli compliance upload/<Game>/math | grep 'RTP: '`.

## Moving RTP without re-simulating: re-weight the lookup tables

When only the RTP has to move and the books are fine, don't re-run the
optimizer. `scripts/reweight_lut.py` tilts the published lookup-table weights:
books paying above the mode's own mean gain `×(1+x)`, books below shrink so the
total weight is unchanged, and `x` is solved exactly for the target. Books,
payouts and max win are untouched, so nothing in the frontend, the books or the
stub needs rebuilding beyond the RTP figures it prints.

    scripts/reweight_lut.py <game>/library/publish_files /tmp/out base=0.9604 bonus=0.9605 ...

Cost: every tail probability moves by about `x` relative. Taking all six games
from 94.x to 96.0x needed x = 1.7–3.7%: Capo's 1000× buy max-win odds went
1/20000 → ~1/19600. The `>=10x` and max-win lines the script prints are the
volatility check — read them before you install the tables. The above-mean
share (高均率) rises by the same `x`.

Rules that came out of doing it:
- **Reweight from the ORIGINAL optimizer tables**, not from an earlier reweight,
  so each table carries one tilt. Back them up first
  (`_upload_backups/LUT-pre-rtp96-1010.tgz` holds the six games' 94.x originals).
- **Update every copy of the figure, not just the LUT**: `game_config.py` `rtp=`
  values (so a later `run.py` targets the same number);
  `library/configs/{config,config_fe_<game>,math_config}.json` (the
  `config_fe` file is what `sync_math_config` writes into `src/game/config.ts`,
  so ship.sh step 1 silently REVERTS a hand-edited config.ts if you skip it;
  `math_config.json` keys its modes as `bet_mode`, not `name`); the frontend
  `config.ts` for apps with no sync step (Deadwood); the upload README / the
  `UPLOAD_README.md` it is copied from.
- The rules modal and buy menu read `config.betModes[*].rtp`, so a rebuild is
  enough there. Verify the BUILT bundle: `grep -oE 'rtp:\.9[0-9]+'
  upload/<Game>/frontend/index.html`.
- The books don't change, so `SKIP_STUB=1 ./design/ship.sh` skips the
  memory-heavy stub rebuild; the local playtest just samples with the old
  weights.

## Retargeting RTP by a flat amount

If every mode needs to move by the same absolute amount (e.g. "lower every
mode's RTP by 0.5 points"):

1. Move each bet mode's `rtp=` value in `game_config.py` by that amount.
2. For a mode whose optimizer conditions are auto-derived from `bet_mode.rtp`
   (a common pattern: `rtp=round(mode_rtps[mode] - <wincap slice>, 5)`), this
   is automatic — nothing else to touch.
3. For a mode whose conditions are hand-written slices (typically the base
   game, with one slice per feature-tier plus a `basegame` slice plus a
   `wincap` slice), retarget proportionally: hold the wincap slice's RTP
   fixed (it sets max-win frequency, not RTP; changing it as a side effect of
   an RTP retarget makes the advertised max win rarer or commoner for no
   reason), scale every OTHER slice by `(new_total - wincap) /
   (old_total - wincap)`, and adjust the largest slice by whatever rounding
   remainder is needed so the slices sum to EXACTLY the new target (the
   assertion checks exact equality at 5 decimals, not "close enough").

## Reading the actual distribution, not the summary file

`library/stats_summary.json` (written by `create_stat_sheet`) has the
headline numbers but rounds to 3 decimals — not enough precision to confirm a
tight compliance margin. Recompute directly from the published lookup table
for full precision, and to get numbers that map onto exactly what an external
dashboard checks:

```python
import sys
sys.path.insert(0, "/path/to/math-sdk")
from utils.analysis.distribution_functions import (
    make_win_distribution, get_etl_cvar_p5k_10k_vales, get_prob_scale,
)

dist = make_win_distribution("library/publish_files/lookUpTable_<mode>_0.csv")
total = sum(dist.values())
cost = <mode's bet cost, e.g. 1000.0>

p5k, p10k, etl10k, etl40, cvar = get_etl_cvar_p5k_10k_vales(dist, cost, total)
scale = get_prob_scale(cost)   # 1.0 / 0.8 / 0.5 / 0.2 by bet_cost bracket
raw_p5k, raw_p10k = p5k / scale, p10k / scale   # the number a platform dashboard shows

prob_less_bet = sum(wt for win, wt in dist.items() if win < cost) / total
average_win = sum(win * wt for win, wt in dist.items()) / total   # == RTP * cost, sanity check
```

Bucket a distribution by payout range the same way to see WHERE weight sits
(useful before deciding what to suppress/boost):

```python
buckets = [(0, 999.999), (1000, 1999.999), (2000, 4999.999), (5000, 9999.999),
           (10000, 19999.999), (20000, 20000)]
for lo, hi in buckets:
    w = sum(wt for win, wt in dist.items() if lo <= win <= hi)
    print(f"[{lo},{hi}] share={w/total:.6f}")
```

## The local `etl10k` volatility check is a false-positive generator for high-cost modes — do not trust it alone

> Read this with pre-run check 3 above. Both are true: the local check
> over-reports for high-cost modes, AND the quantity it measures has a real
> floor of (wincap slice RTP × mode cost) that can make a buy price impossible.
> `stakecli compliance upload/<Game>/math` settles which case you are in.

`utils/rgs_verification.py`'s `verify_mode_volatility` computes `etl10k` as
`sum(win * probability for win >= 10000)` — a dollar-weighted sum, **not
divided by `bet_cost`** (unlike `cvar`, and unlike `p5k`/`p10k` which get a
`get_prob_scale(bet_cost)` leniency multiplier). For a mode with bet_cost 500x
or 1000x, an ordinary, unremarkable win easily exceeds 10,000 in raw
base-bet-unit terms purely from the buy multiplier, so this check tends to
flag high-cost modes regardless of whether the underlying distribution is
actually risky. It did, in Capo Nostra, for a 500x mode whose REAL tail
probability was comfortably compliant the entire time (0.001 vs a 0.01
limit) — the local check never stopped complaining about it and was wrong to.

**The metric that matters is the raw probability** (`p5k`/`p10k` above, with
`prob_scale` divided back OUT to get the number a real platform dashboard
compares against its own star-tier thresholds), not `etl10k`. If a platform
review tool flags a specific mode's tail probability, treat that as
authoritative over the local `etl10k` warning; if only `etl10k` fires and the
recomputed raw probability is fine, it's very likely noise.

## Reshaping a distribution: `ConstructScaling`

A bet mode's `"scaling"` list of `{criteria, scale_factor, win_range,
probability}` entries locally reweights the optimizer's selection likelihood
for already-simulated books whose payout falls in `win_range`, for the given
fence `criteria`. It does NOT create new payout values — only the reels/
paytable determine what payouts exist; scaling only changes how often
existing ones get selected to hit the fence's RTP/hr target.

Things that are not obvious until measured:

- **The relationship is not linear.** A `scale_factor` of 0.12 does not
  produce roughly `1/8` of the old bucket's share — in practice, adjacent
  buckets and the fence's own RTP-preservation pull the actual result in
  directions a naive linear estimate misses. Always regenerate and remeasure
  after a change; size the NEXT iteration off the measured gap, not off a
  formula.
- **Suppressing one bucket doesn't say where the freed weight goes.** If the
  goal is "move weight from bucket A into bucket B specifically" (e.g. "lower
  the probability of paying less than the bet cost" — which needs weight to
  move from below-cost into above-cost, not just anywhere), suppress A AND
  explicitly boost B. Suppressing A alone leaves the optimizer free to send
  the freed weight anywhere that holds the fence's RTP target, including back
  into a below-cost bucket, which can move the target metric the WRONG way.
- **Check for existing scaling entries on OTHER criteria in the same win
  range before assuming a range is untouched.** A `ConstructScaling` list is
  usually shared across several bet modes (e.g. one `buy_scaling` object used
  by three different buy-in tiers), and each entry is scoped to one fence's
  own `criteria` label. A `(2000, 5000)` entry that looks like it covers "the
  2000-5000x range" for the mode being tuned may actually belong to a
  DIFFERENT mode's own criteria — check the `criteria` field, not just the
  `win_range`, before concluding a range has or hasn't been touched.
- **Mirror a bought-feature's scaling changes to its free-trigger entry
  point, if the source game has one.** If a feature can be entered either by
  buying it or by triggering it naturally (e.g. landing enough Scatters in
  base play), and both routes lead into the SAME feature math, retuning only
  the bought route's scaling produces two different payout shapes for what
  is supposed to be one feature — leaving one route amplified while the
  other is suppressed makes free-triggering rewarding in a way buying
  deliberately isn't (or vice versa), which reads as backwards regardless of
  which direction it points.

## Historical variance case: Go Boomana

Preserved from the `wp-skills` copy during the 2026-11-15 skill reconciliation.
These are that game's recorded measurements, not targets or timing estimates
for the current machine or optimizer revision:

- Four runs of an unchanged config recorded bonus200 break-even shares of
  14.9–29.1% and "lost more than half the stake" shares of 42–60%, while each
  run's RTP was 0.9600. This supports the pre-run noise check above; one
  before/after pair cannot establish the effect of a small scaling change.
- The historical best-of script scored each mode separately; scoring a sum
  across tiers let one good tier hide another tier's poor result. Any selected
  combination still needs the current RTP, target-metric and book/LUT checks.
- Increasing bought-tier simulation supply to 100,000 raised bonus100's
  break-even pool from 178 to 1,708 books and reduced the most common book
  from 1-in-492 to 1-in-1,666. Inspect book supply and weight concentration
  before asking a small pool to carry more probability.

The referenced `games/GoBoomana/optimise_best_of.py` is not present in this
checkout. The old note's optimizer correction constants and eight-core run
times are implementation-specific; inspect the current optimizer and follow
the house rule on permission and memory before planning repeated runs.

## The iteration loop in practice

1. Edit `game_optimization.py`.
2. Run the local assertion check above. Fix and repeat until it passes.
3. `run.py` in the background (it's minutes; never block on it in the
   foreground).
4. On completion, recompute the actual metric from `library/publish_files/`
   (not the summary file) using the snippets above.
5. Compare against the actual target. If short, adjust the SAME lever's
   magnitude (don't add new levers on the first miss) and repeat from 3.
6. Once the target is met, ALSO re-verify anything a previous retarget in the
   same session already fixed — a later change can undo an earlier one's
   compliance margin without erroring, since nothing enforces cross-fix
   consistency automatically. Re-run every metric that was previously a
   target, not just the newest one.
7. Only once satisfied: sync the frontend config, rebuild the playtest stub,
   and repackage — see `references/packaging.md`.

## 起伏加大的上限：Stake 2 星的 ETL 40x（Plumed Altar 2026-11-24）

- `stakecli check_math_compliance` 的 2 星上限：ETL 40x ≤ 0.8、ETL 10,000x ≤ 0.6、ETL sum ≤ 1.3、base 標準差 ≤ 50、CVaR ≤ 700（3 星分別 0.9／0.8／1.5／60／800）。我們每款都要 2 星＋3 星都過（preflight B4）。
- ETL 40x 大約等於「40 倍以上的贏分佔的 RTP」。把 RTP 從主遊戲小獎搬進 FS（FS 平均變大）會直接把它推過 0.8：Plumed Altar base 標準差 34.6 那版 ETL40 0.887，只剩 3 星。
- 做法：FS 的 RTP 比例維持原本附近，改 FS 內的分佈形狀——FS 的小結算（<40x，不算進 ETL 40x）權重加大、1000x+ 權重大幅加大，主遊戲中獎率略降。同樣 base 標準差 33.5 時 ETL40 0.693。調法與表在 `math-sdk/games/obsidian_sun/game_optimization.py` 的 `BASE_V3`。
- 只重排權重、不重跑模擬時，最佳化器要 `library/lookup_tables/lookUpTable_<mode>.csv`＋`Segmented`＋`library/forces/force_record_<mode>.json`；複製來的遊戲若只帶 publish 檔，要從來源遊戲的 library 複製（先逐筆比對贏分相同）。SDK 的 `execute_all_tests` 對購買模式的 etl 警告沒按價格換算，以 stakecli 為準。
