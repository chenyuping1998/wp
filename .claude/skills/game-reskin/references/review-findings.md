# What review actually raises — fix these before submitting, not after

## Tunnel Teller front v40，2026-12-24 第六次退件：Low quality assets ×3、Poor animations ×3

> "The character animation frame rate is too low. The symbol win animations could be improved. The background is too static."

六次裡評語最具體的一次。v40 發布版量到的（修正與結果見 `new-games/tunnel-teller/review-1224/README.md`）：

- 人物每手都播的手繪動作平均每秒只換 5～12.5 張圖，最長一張停 0.5 秒。12-21 加的程式彈簧（停格時身體微動）擋不住這句評語：**評審看的是換圖的頻率**。
- 圖騰中獎：每個圖騰只有整張縮放＋貼圖外的特效，物件本身沒有動作；60 fps 錄下來有一半的格是靜止的。
- 背景：空白區待機 2 秒內只有 7.5%～9.6% 的面積有變化（過審的 Bounty Blade 24%～26%），而且四張底圖外圈都有 10–15 px 空白紙邊。

v41（12-24）的做法：① 人物每格擺姿勢（`castLive.ts`，整張逐格圖不再出貨）；② 12 種圖騰拆件重做中獎、落地、待機（`symbolRig.ts`；大圖騰四種平塗底色、小圖騰深底，拿掉每格的木框）；③ 底圖重畫成有前中後層次和光、加大型常動物件（纜車吊桶、天輪、咬合齒輪、蒸汽、金礦車）。背景 51%、人物跳格 0。
變成閘門：B22（`motion_life.py`）、A32（`check_bg_rim.py`）、遊戲端 `design/check_symbol_idle.mjs`。**v41 12-25 已發布（同日 v42 補修自查抓到的三處）、還沒過審，不能當成已證明有效的配方。****12-25 晚：①「人物每格擺姿勢（castLive）」不要照抄**——Stone 看同做法的 Hairpin v26 不接受（「破綻太多了 骨架都分離的」），v42 聳肩那段也有同樣破綻，見 house-rules B22「剪貼手臂被退」。
做的時候踩到、下一款直接避開的：① 手臂從整張手繪圖切出來，單張看乾淨、進遊戲在**換圖那一格的前後兩格**才露出破洞、頭髮／背帶殘塊、手肘細縫，要逐格看；② 清理步驟是共用的，改完兩隻手都重看；③ 手甩過盤框時不要用硬擋推人（0.1 秒推 38 px＝跳格），讓身體提早慢慢讓開，每種版面各算距離；④ 改了人物程式，A16 複查就作廢，先重錄重審再打包；⑤ 捲動區第一行字的上標會被切，打包後用越南文／波蘭文看設定頁。
姊妹款用 B22 同一把尺量的結果（Hairpin、Tan Lines、Fishnet、Hypno、Ahoy 落在退件那一側）在 `new-games/tunnel-teller/review-1224/README.md`。

---

## Tan Lines front v8，2026-12-22 第一次退件：Poor animations ×2、Low quality assets ×1

> "The symbol animations could be improved."

Stone：「瘋狂加強圖騰動畫，但不要太亂，參考協作者的 Frenzy 或英雄小隊」。查到的原因（v8 實錄）：

1. 中獎格只長到 1.16 倍、沒有預備動作，還畫在有遮罩的那層：邊排被盤面切掉，也被隔壁的大格蓋住。
2. 大格（2×2 以上）中獎只脹 9 px，落地後完全不動，但它是盤面上最大的圖。
3. 字母中獎跟平常幾乎一樣；W／S／H 的中獎動作還是來源遊戲（監獄）寫的那一套。
4. 落地 0.24 秒、第一格就在最大幅度：錄影上只看到跳一下。
5. 逐格圖有 5 張合成瑕疵（鬼影線、手臂被柔邊方塊切掉），算在 Low quality assets。

v9 的做法（回合長度不變，HOLD_MS 970）：`cardBeat.ts` 一條共用節拍（蹲 → 彈 → 兩次小跳 → 歸位，1×1 和大格共用，中獎格越多幅度越小）；
手繪爆光畫在**所有**中獎卡後面（`WinBursts.svelte`），手繪金框跟著卡走；中獎層移到大格之上（`BoardWinLayer.svelte`）；
字母各一個專屬動作、底卡不動；落地 0.42 秒，turbo 1.6 倍速；瑕疵格用 `LEFT_OUT` 跳過。免費遊戲盤面外圍的光暈原本是三條粗線疊的，1:1 看是一條條橄欖色帶，換成一張柔光圖。**v9 12-22 發布、還沒送審，不能當成已證明有效的配方；Stone：Hard Time／Pickle Panic 等這款過審再移植。**

踩到的坑：
- 爆光畫在每一格裡面 → 右邊那格的爆光蓋住左邊的卡。要獨立一層。
- 中獎層移到大格上面後，「這格在大格底下」若即時判斷，按下一轉會先清掉 `bars`，藏住的小圖會冒出來。開演時記住。
- 整張不透明的人物卡落地歪 12 度，四角會露出暗盤面，看起來亂；改用縮放、寬窄。
- Scatter 觸發特效每一**格**放一次（2×2 就疊四個），又把 0 起算的列當成有補邊的列，整組高一格；程式畫的細圓圈和灰光斑一併拿掉，一個 Scatter 只放一次星光。
- 金框照人物卡的尺寸（0.94 格）畫，WILD 卡是 1.08 格 → 框壓在卡面上、切掉「WILD」字。框要跟著卡片的 sizeRatios。
- 上面兩個在縮圖總覽上看不出來，是免費遊戲中獎取 1:1 近景才抓到：**每種特殊圖騰的中獎都要看原尺寸近景，免費遊戲也要。**
- 新舊並排影片不能用固定秒數對齊：停輪長度每次不同，要各自量變暗的那一格。
- **12-22 官方自查才抓到（v9 已發布之後）：重播每次扣殺之後演的是前一轉的盤面**（A29）。12-18 的自查把「播到底、沒有錯誤」當成 [171] PASS，沒拿盤面對牌本；這次是看封頂局截圖，發現少一欄、大格上疊小卡，才追出來。截圖怪就追到底，不要當成「效果太多」。
- 同一次自查還有一個小的：恢復打到一半的免費遊戲時，`createBonusSnapshot` 會重播 `freeSpinTrigger`，Scatter 慶祝就亮在開場盤面的普通字母上。`freeSpinTrigger` 找不到自己的 reveal 時直接進轉場（TanLines `revealOf(...)` 判斷）。模板共通，沒被審核點過名，其他款下一輪改版時順手改。
- 量測工具：8 GB 的 Mac 同時跑四個無頭 Chrome 會衝到負載 100、頁面全部逾時（假 FAIL），一個 Chrome 連跑 20 頁 GPU 行程長到 2.9 GB。一次一組、每 8 頁重開（1222-selfcheck/runtime/run_queue.sh、pkg_audit `--max`）；用 `perl alarm` 砍 node 會留下 Chrome，要自己收。

---

## Sumo Monkey，2026-11-30 收到：玩法深度、美術品質、動畫三項再度退件

Stone 的截圖標籤：**Limited gameplay depth / Low quality assets / Poor animations**。

> "The background is too static, and character animations could be improved."
>
> "Board/symbol animations could be improved. Character animations could be improved."

本輪唯讀核對平台最新 front v47 / math v1，未核准；**評語截圖沒有審查引用版號**，不能宣稱已確認審的是 v47。
診斷：`wp-banandit/apps/SumoMonkey/design/qa/review_1130/退件診斷.md`。本輪未改產品或發布。

- 現行符號排程每 1.4 秒一格，20 格輪一遍要 **28 秒**；12 套逐格演出齊備仍可能讓短時間的普通遊戲很靜。檢查器覆蓋動作不等於玩家看到動作，應看完整盤面與普通轉動。
- 直式關掉觀眾／旗幟，FG 又關掉燈籠；390×844 的流蘇中心經 cover 後在 x 約 −11.9 / 401.9，僅邊緣可能露入。不能以場景裡「宣告了多少物件」當可見動態數量。
- 兩段評語都點名角色。v47 已有 ready／ready_up，但日常動作與事件差異仍需整段對照；沒有證據指向特定關節或圖層。
- 「玩法深度不足」本輪沒有更具體說明。先量收集／升級的可見頻率與差異，不能未查真 book 就推定應改 RTP、最高獎或整套數學。
- 晚載入的旗幟可以重現 effect 不再更新，但目前素材 preload:true、掛載在預載之後；這是潛在分支問題，**未證實是當前退件原因**。記錄要分清已觀察的現象、程式計算與推測。

---

Hot Miami took **four submissions**. Three rejections, then a pass — followed by
**two rounds of items to clear before going live**. Almost none of it was game
design.

Most of what follows is generic to this codebase, which means a reskin inherits
it. All of it is cheap to fix in advance and expensive to discover in a round
trip. Work through this list before the first submission of any new game.

**Two of these came back a second time** because the first fix was partial (the
balance message covered two routes of three) or applied reasoning instead of the
instruction (the disclaimer). Both are marked below.

Sources: the review comments of 2026-09-04 and 2026-09-06, and
`docs/handoff/hot_miami.md` under those dates.

---

## The five that will hit your reskin too

### 1. The disclaimer's closing line is DICTATED, not yours to word

It took two rounds because the first fix applied reasoning instead of the
instruction:

| round | instruction | result |
| :-- | :-- | :-- |
| 2026-09-04 | "remove the word Stake from the General Disclaimer" | read "Stake Engine" → changed to the studio's name |
| 2026-09-06 | "replace *Silverstars Studio* with *Engine*" | now exactly `TM and © 2026 Engine.` |

**Do not reason about what a copyright notice ought to contain.** It looks like
the studio's line and it is not. Use whatever review last dictated, verbatim,
and leave a comment saying so — otherwise the next person restores a studio name
on perfectly sensible grounds and it comes back a third time.

The required sentence is the malfunction clause; everything after it is yours to
word. In Hot Miami it lives in `ModalGameRules.svelte`, with the opening clause
coming from `socialTerms.ts` (which also swaps "pays" → "wins" in social mode).

**Verify against the BUILD, not the source:**

```bash
grep -rl "Stake Engine" apps/<App>/build/ | wc -l   # must be 0
```

Source-only greps miss it — the string can arrive through a shared component or
a generated file.

### 2. Balance too low needs a message on EVERY route into a bet

> 2026-09-04: "the game should display an insufficient balance message"
> 2026-09-06: "regardless of whether the bet is initiated using the Bet button,
> the spacebar, or Autoplay"

**It came back a second time because only two of the three routes were fixed.**
There are three, and they do not share a component:

| route | component | package |
| :-- | :-- | :-- |
| Bet button | `ButtonBet` | components-ui-pixi |
| spacebar | `ButtonBet`'s `OnHotkey` — same handler, so it follows for free | components-ui-pixi |
| Autoplay | `ButtonAutoSpin` (opener) **and** `AutoSpinsStartButton` (panel) | pixi **and** html |

Autoplay was a dead end: both of its buttons were `disabled` outright when the
balance was short, so there was no control left to press and no message to show.
Check all three by hand before claiming this one is done.

Note the layering trap: `components-ui-html` does **not** depend on
`components-ui-pixi`, so the html-side button cannot read `uiTheme`. The policy
therefore lives in `stateConfig.explainInsufficientBalance` (state-shared),
which both packages can see:

```ts
// the game's uiTheme.ts, alongside its other UI policy
stateConfig.explainInsufficientBalance = true;
```

Each control stays pressable and answers with the `message` modal rather than
the autoplay one — because "AUTO PLAY HAS STOPPED DUE TO…" is a false statement
when the player pressed spin by hand, or pressed Autoplay and it never started.

The policy is **off by default** so games that never opted in keep the disabled
controls they were built with. There used to be a
`uiTheme.betButtonMessageOnInsufficientBalance` for this; it is gone, because a
theme key the html package cannot read could only ever fix two routes of three.
If you find that name anywhere, it is stale.

### 3. Currency symbols that render as words

> "For the West African CFA Franc, the currency symbol should be displayed as
> XOF or CFA, not F CFA."

`Intl.NumberFormat` with `currencyDisplay: 'symbol'` renders XOF as the words
`F CFA`. Sweeping all 126 plausible platform currencies, exactly three do this:

| currency | `symbol` gives | fix |
| :-- | :-- | :-- |
| XOF | `F CFA` | `currencyDisplay: 'code'` → `XOF` |
| XAF | `FCFA` | → `XAF` |
| XPF | `CFPF` | → `XPF` |

**Superseded 2026-10-04 (Deadwood review, "symbols vs codes mixed"):**
`packages/utils-shared/amount.ts` no longer has `CODE_DISPLAY_CURRENCIES` or
`NO_LOCALISATION_CURRENCY_MAP`. It now carries the platform's own currency table
(`CURRENCY_META`: symbol and position per currency, XGC→GC, XSC→SC, XEC→SC) and
shows every amount to two decimals with thousands separators. Check the
worktree you are in has that version; do not rebuild the old branches.

**Superseded again 2026-11-17 (Wild Alchemy review, EGP shown as "ج.م"):**
the docs table moved to `studio.engine.io/docs/rgs#supported-currencies` and
now lists EGP as `EGP` after the amount, DKK as `kr`, plus AUD, BWP, GEL, HNL,
JMD, KGS, MZN, PGK, TMT, TTD, UAH, XCD, 22 crypto codes, XRC and WRW. The page
is rendered by JavaScript (a plain fetch returns an empty shell) — read it in
the browser pane and replace `CURRENCY_META` whole, never row by row from
memory. Crypto rows keep their own precision (`crypto: true`). Fixed in
`wp-aurum/packages/utils-shared/amount.ts`; every other tree still has the old
table — port it before that game is submitted.

### 3b. Title already taken / "substantially similar"

> "There is already an existing game with the exact same game title … must
> not create the impression that they are associated with another publisher."

Wild Alchemy (2026-11-17) collided with an existing title and sat next to
Pulse Gaming's *Wild Alchemist* on Stake (alchemist + WILD). Search the name
(and near variants) on stake.com and slotcatalog **before** a name is fixed;
avoid the obvious theme+WILD pairing. Renaming means: logo art (the lettering is
baked in — rebuild only the text band), `<title>`, rules heading/body var,
intro-card alt, clock nameplate, submission text; the Studio title is changed by
Stone in the dashboard.

Dragon Tide (2026-11-18) got the broader wording — "contains restricted
terminology or appears to reference an existing game, publisher, or established
game series" — with no exact namesake anywhere. The reviewer named no game; our
unconfirmed guess is the shared word with sea-god *Poseidon's Tide* and
*Atlantis Tides* (a Stake Engine game) already on Stake. Search the
**keyword on Stake** too (`site:stake.com "<word>"`), not only the full title, and
prefer a name that shares no word with a same-theme Stake title. Renamed Pearl
Storm. Its logo had the lettering woven into the art (letters on a ribbon, a
dragon behind them): `wp-pearl/apps/PearlStorm/design/logo_pearlstorm/build_logo_pearlstorm.py`
clears only the letters by colour cluster + component (faces, gold bevel, ink,
attached jade shadow), protects the ribbon/scrolls, smooths and re-inks every cut
edge, and sets the new word in the same treatment — reusable for any painted
wordmark. Also check names that echo the old title (a buy-panel tag "THE DRAGON
TIDE") and add the old title to ship.sh's sanity terms.

### 3b-2. Social: a hyphen does not hide a restricted word

Same review: the rules called the game a "pay-anywhere" slot in social mode and
the reviewer underlined the "pay". Both guards had `(?<![\w-])…(?![\w-])` around
the term list, so any hyphenated compound (pay-anywhere, buy-in, pay-out) was
invisible to them and self-check reported 0 hits. Fixed in
`stake-engine-slot/scripts/social_text_audit.js` (hyphen is a boundary, plus the
inflections) and in each game's `design/check_social_words.mjs` — copy that
regex into older trees before their next submission. Stake's list maps
pay → win, so the social variant is "win-anywhere". Prove the guard with a
negative control (inject "a pay-anywhere slot" and expect FAIL) before trusting
a PASS.

### 3c. Replay in Popout S (400×225)

> "The game does not correctly support replays in Popout S view, including
> loading and playing the requested event."

The replay card scrolled internally and its Start button sat below the fold;
the bar's six replay rows were squeezed into one row at 1.35× type and ran
together. Fix (Wild Alchemy `ReplayIntro.svelte`, `MummyBar.svelte`): card is a
flex column where only the rows block may shrink, `@media (max-height: 420px)`
puts the rows in a 3×2 grid; the bar uses 3×2 on tiny landscape as in portrait.
Always run the replay link at 400×225 before submitting
(`new-games/aurum-tower/qa/qa1117_replay.mjs --size 400x225`).

### 3d. Replay must look like Stake's example card (Delft Tulips, 2026-12-03)

> "Please ensure that the replay behavior and presentation closely resemble the
> provided example screenshot and that all required information is clearly
> visible during the replay."

Same review raised EGP again ("shown as EGP throughout the game") — the old
`ج.م` row from §3a's note, never ported out of wp-aurum.

The example: REPLAY badge, title "Bet Replay", rows **Mode / Base Bet / Cost
Multiplier / Total Bet Cost / Payout Multiplier / Total Win** (all six always —
`1x` and a `0.1x` win are shown, not hidden), a **▶ Start Replay** button and
"This is a replay of a previous bet round. No bets will be placed." Delft's
themed pixi plaque (REPLAY + win, one cost line, rows dropped at 1x / 0) failed.
Stake.us wording, exactly: Base Bet → **Base Play**, Cost Multiplier →
**Feature Multiplier**, Total Bet Cost → **Total Play Worth** (not WA's "Total
Play Amount"), Payout Multiplier → **Final Multiplier**.

Fix (`wp-delft/apps/DelftTulips/src/components/ReplayIntro.svelte`): DOM card
mounted after `</App>`, shown only once the loading screen is gone, rows also
published to `stateReplay.summary`; `MummyBar.svelte` draws them as a 3×2 grid
(column pairs) in place of balance + bet box while a replay is up. Replay keys
in `game/i18nText.ts` (16 langs). `check_social_words.mjs` listed only
`components/ui/ReplayIntro.svelte` — a card at another path was never scanned;
add the real path and prove it with a negative control. Every unreleased tree
with a themed replay card or the Arabic EGP row needs the same port.
Hypno Monkey (the only other unreleased game without the six rows, preflight
A20) got it 2026-12-04, front v28: same DOM card, `customLayoutOwnsReplay` in
wp-hypno's components-ui-pixi, the bar's 3×2 rows. The card brings component
CSS, so the rebuild also changes `_app/immutable/assets/style.*.css` — stage and
upload those too (`docs/review-port-1204/port.py --css`), or the package ships an
unstyled card. Same build: Medusa-family `EntryReveal.svelte` wrapped its
full-canvas veil in a 0.72 MainContainer → a hard-edged black block over the
top-left 72 % for ~1 s on every open (Delft self-check 11-23 fix: draw it at the
stage root). Only Medusa-family games draw that veil; the GoBanandit / Bounty
ones reveal per board column in board coordinates and are fine.

### 3e. Replay Total Win rounded to the stake's 2 places (Sumo Monkey, 2026-12-04)

> "The Total Win amount in Replay Mode is incorrectly rounded to 0.01 SC instead
> of displaying the actual win of 0.0050 SC. Please ensure that win amounts are
> displayed with up to four decimal places where necessary."

Reviewer's case: base replay, 0.01 XEC stake, 0.5x → 0.005 SC. Sumo's
`ReplayIntro.svelte` called `numberToCurrencyString(totalWin)` (default 2 = the
stake rule), so the card and the bar's replay row both read 0.01 SC. Static
Shift, Tunnel Teller, Hard Time and Hairpin Heat already passed
`WIN_MAX_FRACTION_DIGITS`; Sumo's card was written separately and missed it.
Fix: `numberToCurrencyString(totalWin, WIN_MAX_FRACTION_DIGITS)` for the Total
Win row only — Base Play / Total Play stay at exactly 2 (§ Capo 10-14). Shows
"0.005 SC" (as many places as needed, max 4), not padded "0.0050".
Check: replay link with `currency=XEC&social=true&amount=10000` and a 0.5x book
(stub `event=<id>`), at 800×600 and 400×225; card and bar row both read 0.005 SC.

The same thread raised the currency table again (issue 219, "only XGC, XSC, and
XEC should be displayed as GC, SC, and SC"): wp-banandit still had the old
table (Arabic EGP, DKK "KR", PEN after, no AUD … XCD / crypto / XRC / WRW).
Ported 2026-12-04 and re-compared with the docs page that day: 85 rows, 0
differences (XRC and WRW are listed as SC on the page). Trees still on the old
table: wp-hypno, wp-bounty, wp (and wp-pearl, live). Staged packages checked
2026-12-04 (`grep -rl ج.م upload/<Game>/frontend`): Pickle Panic, Static Shift,
Tunnel Teller, Hypno Monkey, Hairpin Heat and Hard Time all still carried the
old table — a tree being fixed is not the package being fixed. Same day: Pickle
Panic front v25 (also its replay card, same 2-place bug), Static Shift v23,
Tunnel Teller v12, Hypno Monkey v27, Hairpin Heat v13 rebuilt and published
(`docs/review-port-1204/`); Hard Time source fixed, package held (unfinished
11-27 work staged). Now gated: preflight A18 / A19 / B14 (house-rules H1c). Delft and Wild Alchemy (approved) show
the replay win the same way (`WIN_MAX_FRACTION_DIGITS`, 0.005 not 0.0050).

### 4. The store tile: one character, and mind what goes on top

> "The game thumbnail should contain only one main character."

The spec is "a feature character **or key item**" — singular. Also:

- 1024×1024, alpha genuinely reaching 0
- no text, no title, no provider logo baked in
- **no realistic firearms.** This game had art rejected for weapons once
  already, and its in-game character carries a deliberately non-realistic
  novelty prop for the same reason. A store tile still showing a real revolver
  is an unforced risk.
- **leave headroom.** The platform's Tile Editor composites a gradient and the
  game title over your foreground. Hot Miami's replacement art left 8px above
  the character's hair (the previous version had 86px), which risks the title
  landing on his head.

If you are tempted to salvage a two-character tile by cutting one out: four
approaches were tried and all failed. A straight vertical cut separates the
front figure cleanly but keeps his weapons; cutting the other way gives an
unarmed figure but in a pose that is its own problem; recolouring the in-game
mesh art produces something too static for a tile; and erasing a held weapon
leaves a hole in the fist, because the grip passes through the fingers.
**Regenerate the art.**

### 5. Portrait controls must survive the first spin

> "When the game is in mobile screen mode, after the first spin, several UI
> elements disappear, including the Bet controls, Autoplay button, Game Info
> button, Balance, and other game controls."

This was worse than it reads — it was a **dead end**, not a glitch:

1. `platformUx.closePanelsOnSpin` broadcasts `drawerFold` on every bet
2. in portrait the drawer holds the bet controls, autoplay, game info, balance —
   it is **not** a dismissible panel
3. `stateUi.drawerButtonShow` is `false` by default and only becomes true when
   free spins begin, so the button that reopens the drawer is hidden AND disabled
4. nothing broadcasts `drawerUnfold` in the base game

The primary controls were unrecoverable after one spin. The flag was copied from
a reference game whose `placeBet()` shuts seven *panels*; the word did not mean
the same thing in this layout.

Now guarded in the shared `ButtonBetProvider` — the fold only happens when the
player has a way to undo it. **Still check a portrait viewport before every
submission**, because this is the class of bug that no gate catches and that a
desktop-only pass never sees.

### 5b. …and portrait controls must fit on the screen at all

Separate from surviving the spin: `LayoutPortrait` puts the menu disc and Buy
Bonus at a fixed ±470 from centre, sized for the original round buttons. A
reskin that enlarges either one pushes it off the edge — on Deadwood Express at
375×812 the menu disc lost 9 px on the left and the Buy Bonus plate (drawn at
`buyBonusPlateScale` 1.25) lost 28 px on the right. Buy Bonus cannot simply move
in, because turbo sits next to it.

`uiTheme.portraitSideButtonX` (default 470) and `portraitBuyBonusScale`
(default 1) exist for this; Deadwood uses 445 / 0.85. At the same width the
text game name at top-left (ends ≈x 322) ran under the logo (starts 196 px in
from the right) — a game whose logo already spells the name can drop the text
below ~560 px canvas width. **Measure the bounds, don't eyeball them:** walk the
pixi tree and compare each control's `getBounds()` against `app.screen`.

---

## Deadwood Express: 5/10 "poor UI" — things that light up on a tap

Deadwood's first submission (2026-09-22) scored 5/10 with poor UI. The
collaborator's advice was that controls lighting up when tapped is what earns
that mark. Two separate things did it, and both are template behaviour a
reskin inherits:

**Sticky hover on touch.** The shared `Button` (every round control, Buy Bonus)
and `LabelBet` (the Bet panel) set `hovered` on `pointerover` and clear it on
`pointerout`. A finger fires `pointerover` on tap and **never** fires
`pointerout` when it lifts, so on a phone whatever was tapped last stayed
highlighted — the Bet panel kept its box after every tap. Fixed in the shared
components on 2026-09-23: hover ignores `pointerType === 'touch'` and a touch
`pointerup` clears it. Mouse behaviour is unchanged. Desktop testing never
shows this; a browser pane's "mobile" preset does not either, because its
clicks still arrive as mouse events. Verify with synthetic
`new PointerEvent(..., { pointerType: 'touch' })` dispatched on the canvas.

**The spin halo.** `uiTheme.spinButtonGlow` draws a breathing ring behind the
spin button that runs faster and brighter the moment Spin is pressed. The
collaborator's recent titles (Go Bananas Boat / Frostline / Bananaut /
Bananubis, Go Boomana) default `DEFAULT_SKIN = 'platform'`, whose flat
Hacksaw-style chrome ships it off. Deadwood set `spinButtonGlow: false`.

Note the naming trap when the user reports this: **`ButtonBet` is the spin
button** in this codebase, and the Bet *panel* is `LabelBet`. "Bet lights up"
can mean either — fix both rather than guess.

**Mouse hover read as greyed-out (反灰).** `hoverHighlight` draws a 16% white
overlay on round buttons and a 12% white box on the Bet readout; over painted
plates that reads as a disabled control. Set `uiTheme.hoverPlateLight` to a warm
palette colour (Turf War: 0x9c5a22) — buttons then redraw their own plate
additive in that tint, the Bet readout gets a lit underline — and give Buy
Bonus a warm `buyBonusHoverSpriteTint` (a grey tint added over the plate is
still 反灰). Deadwood's brass Buy Bonus is the reference look.

If a game still draws "poor UI" after that, the next lever is the whole
platform skin (every reskin from Hot Miami carries it as a second `setUiTheme`
block behind a `DEFAULT_SKIN` switch). It changes the whole bar's look, so ask
before flipping it.

---

## Deadwood Express, second review: the three presentation tags

Resubmitted after the "poor UI" fixes, Deadwood was rejected again
(2026-09-26): all three reviewers tagged **Low quality assets**, one added
**Poor animations**, and the tag set also includes **Poor bet UI bar**. The
tooltips define them, and each definition names mechanical causes, not taste:

| tag | reviewer's definition (paraphrased) |
| :-- | :-- |
| Low quality assets | generic/AI art, **standard fonts, emoji icons, gradient fills** |
| Poor animations | janky, **missing in key moments**, short of polish |
| Poor bet UI bar | unclear, hard to use, not the expected UX |

The copy fixes from the first round touched none of them. An audit on
2026-09-29 found every item below in a game that "looked done". **Run
`scripts/check_review_tags.py <app> --palette <source hexes>` first** — it finds
the mechanical causes statically (it cannot judge the art, or whether a moment
feels flat; the playthrough still has to happen).

### Low quality assets — where "standard fonts" hide

The game's own pixi text was already Cinzel/Saira. Georgia and Arial survived in
four places no one looks at together:

- **DOM panels' CSS** — the multiplier wheel (`font:bold … Georgia`, captions in
  Arial), the buy-feature modal's headings and prices, the opening intro card.
- **pixi `fontFamily:'Georgia'`** written inline in one component (the FG intro).
- **Text baked into SVG files.** The five big-win plaques were generated SVGs
  with `<text font-family="Georgia">BIG WIN</text>`. An SVG drawn as an image
  is sandboxed and cannot load web fonts, so it is ALWAYS a system face, on
  every machine. Set words at runtime; ship plates blank.
- **Canvas `measureText` strings** (`'bold 100px Georgia'`) used for fitting.
  Switching them to the web font also means setting `ctx.font` per call — set
  once at mount, it measures the fallback while the font is still loading.

After switching to Cinzel, check glyphs you did not think about: its `×` is
cap-height, so "30×" reads as "30X". Wrap it (`<i class="x">×</i>`, ~0.6em).

**"Gradient fills"** was literal: the plaques were flat octagons, a linear
gradient enamel under a gradient stroke, and the same file for all five tiers.
The fix was not a better gradient but a painted asset the game already had —
the Buy Bonus plate (brass, winged crest, dark inset) — reused for the big-win
plaque, the FG outro/retrigger plaque and the spin counter, with its inset
measured once (`apps/DeadwoodExpress/src/game/plate.ts`). One painted plate
across four surfaces also reads as a designed set. Likewise the big-win sun
rays were hard-edged filled wedges; a soft shaft texture
(`design/make_fx_ray.py`, additive, tinted) reads as light.

**Flat vector art beside painted art is the other half of "low quality".**
Hard Time (2026-09-29) had painted rusted-steel premiums and a UI kit, titles,
logo and low-pay suits that were all 3-colour flat fills (4-18 KB PNGs) — two
styles on one screen; Capo Nostra's logo and feature titles were the same.
`check_review_tags.py` now flags PNGs with ≤ 6 fill colours (icons excluded —
line icons are meant to be flat). When no image generator is available, a
material pass holds up: keep every shape and alpha exactly (no code moves),
split the flat fills into regions by colour, and re-fill each with texture
taken from the game's OWN painted art (a background wall's grain, a symbol's
rusted steel, a painted ring's brass), then bevel each region from its mask.
See `apps/HardTime/design/texture_flat_ui.py` and
`apps/CapoNostra/design/texture_flat_titles.py` — both back the flat
originals up once and always read from the backup, so they re-run safely.
Low-pay symbols come out brighter after bevelling; re-run the game's symbol
weight guard and dim them until the suits stay below the dimmest premium.

**Pixi 8 draws only the FIRST colour of an array fill.** Every
`fill: [0xf7e9c6, 0xddbc77, 0xa58145]` in this codebase (GoldText, counters,
titles) renders flat in the first stop. That quietly removed the "gradient"
look, but it also means an array meant as a tint does nothing — pass a single
value (`fill={0xe9cf95}`) when a title should be brass or teal.

**Source-palette leftovers survive in the places that only show at feature
time**: the FG outro title (yellow→PINK on purple stroke), the press-to-continue
prompt (pink on purple), anticipation frame lines and beam, big-win bokeh, the
wheel's top-value and hit tile, a modal scrollbar hover. Grep the source game's
hexes as `0x…`, `#…` AND `rgba(r, g, b` — the modal one was rgba.

**Shared pop-ups need looking at one by one.** `Modals.svelte` had GoBananas'
olive panels with one late line repainting SOME classes teal; the bet menu,
autoplay and notification pop-ups still came up olive, and `.pop-up-wrap` was
painted solid so every pop-up blacked out the game. Keep the wrap transparent
(the blur layer dims), re-skin `.rectangle`, `.ui-popup-standard-content-wrap`,
`.ui-modal-title-wrap`, `.toggle-wrap .amount`, then open each pop-up.

### Poor animations — "missing in key moments"

**The feature trigger is THE key moment.** Deadwood's `FreeSpinIntro` had been
cut down to a 96%-opaque rectangle with three lines of text — no art, no
motion, no character — while a full splash component sat unused beside it.
What replaced it (`apps/DeadwoodExpress/src/components/FreeSpinIntro.svelte`):

- the tier's painted card (art the rules modal already used) dealt in: scale
  0.6→1 with overshoot, a small turn, a landing flash (additive self-copy);
- the spin count held back, then dropped from 3× onto the card with a burst
  and a sound on impact, then a slow breathe;
- the FG character drawn IN FRONT of the scrim (`CastFigureMesh inline` adds
  its view to the enclosing container instead of stage index 2; the board's
  copy stands down via `featureSplashShow`), fading in;
- a light sweep across the card every few seconds so a waiting screen is alive.

**Start the timeline when the player can see it.** The intro is shown at FULL
BLACK (the transition resolves there, then holds ~0.33s and fades ~0.65s).
Started immediately, the whole deal played under the black and the player saw
a card already sitting there. Offset the entry timeline (T0 ≈ 0.55s); a
retrigger, which has no transition, starts at once.

**Count-ups must decide their precision from the FINAL amount.**
`bookEventAmountToCurrencyString` allows 4 decimals, so per frame it prints the
tween's in-between values: "$48.3293" on the way to $134.00 on the FG total,
"$84.995" in the bar's WIN readout. Use
`bookEventAmountToCountUpString(frame, final)` for anything that counts. The
shared `LabelWin` was fixed on 2026-09-29; each game's own outro/plaque is not.

**No animation on `setInterval`.** The press prompt pulsed at 50 ms (visibly
stepped), the big-win shake/flash and the transition fade ran on 16 ms
intervals (out of phase with the display — stutter on 120 Hz). Use
`requestAnimationFrame` or the pixi ticker, and ease the transition.

**DOM overlays sit above everything in the canvas.** The wheel's held-multiplier
readout is HTML, so it floated over the fade to black and over the TOTAL WIN
card. Gate DOM HUD on a "full-screen overlay" flag set by the transition and
the outro.

### Poor bet UI bar — the compact strip's defaults

The `compactBottom` strip's template stepper is `+` over `−` at scale 0.28 —
about 28 px across at 1280×720, 15 px on a phone in landscape — and the layout
leaves the span between Win and Bet empty on purpose, with a faint tick "to
make it read as designed space". Reviewers read it as unfinished. Theme keys
(shared, defaults unchanged for other games):

- `stepperLayout: 'flank'` + `stepButtonScale: 0.44` — `−  BET  +` in one row,
  the stepper as large as autoplay/turbo; Balance/Win cells widen into the gap;
- `portraitMenuScale / portraitStepScale / portraitStepX / portraitSideClusterX`
  — the template's portrait row made the menu disc the second-largest control;
- in 'flank' the Bet readout passes `centerGroup`: caption + value + chevron
  are centred as ONE group with the chevron beside the amount. Centring the
  text alone left the chevron hanging in the right-hand gap, and the user read
  − BET + as lopsided on first sight (2026-09-29). Draw the ± as the game's own
  line icons (`icons.increase/decrease`) — the text-glyph fallback looks tiny
  once the stepper is autoplay-sized;
- `buyBonusHideInFreeSpins` — otherwise the plate stays fully lit through the
  feature (in storybook it even looks enabled, because xstate sits idle there).

### Checking it: capture tips that saved turns

- The browser pane's screenshot of a viewport that is not 16:9 can crop ~13 px
  off the bottom — a phone-landscape bar looked clipped and was not. Confirm
  against the canvas itself before "fixing" it.
- Full-resolution frames of the pixi canvas: render `window.__PIXI_APP__`, draw
  its canvas into a 2D canvas, `toDataURL`, and POST to a tiny local sink
  server (Python `http.server` with CORS) writing into the scratchpad. A
  fire-and-forget loop grabbing a frame every ~0.4 s through a whole feature
  gives a contact sheet of every beat; screenshots taken between tool calls
  miss anything shorter than the tool latency (the wheel's landed state).
- DOM overlays (wheel, pop-ups) are not in the canvas; use the pane screenshot
  for those.

---

## Dragon Tide, 2026-11-12: "Poor animations" x2 on a game that passed self-check

Self-check was 38 PASS / 0 FAIL; the review scored 6.0 and two reviewers tagged
Poor animations. Filming the staged build at 100-150 ms a frame (headless Chrome
+ CDP, `new-games/pearl-storm/qa-1112/drive.mjs` `film:` step, contact sheets)
found five weak beats, all inherited from the template it was copied from:

| beat | what it was | fix |
| :-- | :-- | :-- |
| win mark (every link) | Medusa's petrify reskinned: 2-5 % wobble for 0.76 s, then a pale wash and a teal spiral; the gold frame drawn at 20-35 % alpha | winner pops to 1.22x, rocks, shines, glows for the whole mark; solid frame with entrance flash and a running bead |
| light ball before the burst | opaque flat white discs | additive glow (`fxGlow`) round a bright core |
| pearl readout | code-drawn plaque that only faded | springs in, halo flares per pearl, sheen on every number change |
| FG plaques | clock stopped at 2 s, then dead still until the press | breathe, sway, glow, motes, sheen; count beats |
| FG gate | template hypnosis spiral recoloured (six flat stripes) | the delivered painted ring turning in on itself |

Lessons:
- **A copied sibling's animations are inherited debt.** Before submitting a
  game forked from another, list every beat that came from the source and
  film it; a reskin of Medusa's petrify is still petrify.
- **Check the art delivery for pieces never wired.** `win-frame.png` was
  delivered on 11-09 and sat unused for three days while the frame was a
  faint code stroke.
- **Every looping screen keeps moving while it waits.** A rAF clock that stops
  ("if (ms < 2000)") leaves a plaque frozen for seconds.
- **Self-check does not cover this.** Its "still characters at feature beats"
  line only asks about the cast. Film the win mark, the burst, every plaque
  and every transition at 100-150 ms and look before submitting.
- Respect decisions already taken: the win amount stays "one number, no pop,
  no lift" (Stone 11-04) — the fix was the symbols and the frame, not the number.

## Static Shift, 2026-11-13: "background too static", "symbols not of satisfactory quality"

The game already had a "moving background" by our own rule: a pigeon walking and
a code-drawn sign changing colour. The review still called it static. What the
reviewer saw (`wp-banandit/apps/StaticShift/design/審核修正_20261113/診斷_*.png`):

| | what it was |
| :-- | :-- |
| plate | one flat 1672x941 image, **the same file for MG and FG** (md5 equal), `OVERSCAN = 1.00` so not even a drift |
| life | two things, both in the left strip; `StudioLife` switched off at aspect ≤ 1.3, so **portrait had nothing moving** and showed the wall blown up 2.4x |
| symbols | frameless AI "stickers" on pale lavender cards: purple props on purple cards, premiums / lows / specials one shape, busts cut with ragged edges, 79-90 % fill, Wild and Scatter with no plate or word, a branded-looking sneaker |

Lessons:
- **Count the moving things per layout, not per game.** Desktop, 16:10, 4:3
  and portrait each need several (≥ 3) visible moving objects in MG and in FG.
  A crop that hides the side strip hides the life.
- **MG and FG never share a plate.** Check md5 of the two background assets.
- **"Quality" on symbols means set design, not resolution:** one frame for the
  whole set, a flat ground per tier, a brightness ladder, specials with their
  own outline and word plate. Wild Alchemy (approved 11-13) is the reference
  board; Static Shift's sticker set was the counter-example.
- Fix: full symbol redraw as framed cards + layered MG/FG backgrounds with
  portrait plates (order `審核修正_20261113/需求單.md`).

## Bounty Blade, 2026-11-18: 5.7/9 "Low quality assets" + "Poor animations" on a game that passed self-check

Filmed the staged v9 at 110 ms a frame (`new-games/bounty-blade/qa/review-1117/tools/film.mjs`, CDP screencast; `devfilm.mjs` emits events on the dev server) at 1920 and 390x844. Diagnosis picture `qa/review-1117/診斷_1117.jpg`.

| what the reviewer saw | fix (front v10) |
| :-- | :-- |
| A K Q J = an italic system-looking font on navy rounded squares (Claude had code-drawn the lows on purpose: "low symbols recede") | painted brush letters (Codex r3–r6) on framed cards |
| premiums = frameless stickers floating on a flat navy fill | every symbol on a card: one gold frame (Codex r1) + own ground + faint seigaiha, lows on a steel frame, features on sunburst cards, WILD brightest. Card is a SEPARATE static layer (`SymbolCard.svelte`) so the object's idle act moves the object, not the card |
| flat navy board backing | painted indigo seigaiha cloth (r7) |
| win mark: square corner brackets narrower than the 3:2 cell, pale hairlines, tiny dark pill amounts | cell-shaped gold frame with running beads, objects pop 1.3x, ink-outlined coloured lines, amounts on the painted tag |
| FG intro/outro: cream card, small text, **dead still for 6 s**; the slam played under the transition | card clock waits for `sceneCovered` to clear, drops on ropes and swings, light sweep, number slam + shake, wanted posters thrown in and pinned, petals; outro cuts the target's poster with an ink stroke when the total lands |
| big win: flat wooden plate + font, hard cut between tiers, figure static | painted wordmarks (r8–r11), per-level flash + shake + figure slide-in + turning rays + petals |
| portrait: empty street under the board, almost nothing moving | the side figure stands between the board and the spin dial |

Lessons:
- **"Low quality assets" counts the LOW symbols too.** A code-drawn font tile is exactly the "standard fonts" in the tag's definition, however deliberate the receding was.
- **A board of frameless stickers reads as unfinished.** Wild Alchemy (framed cards) passed; Static Shift and Bounty Blade (stickers) were tagged.
- **A waiting card must move.** Any screen that waits for START/BACK needs continuous motion (sway, sweep, heartbeat, particles), and its entrance must start when the cover clears, not when the event fires.
- **Generated sunbursts: check for the rising-sun flag.** A vermilion disc with radiating rays was recoloured (indigo disc) before shipping.
- **Self-check passing says nothing about these tags.** Film every beat at ~110 ms and look, desktop AND portrait, before submitting.

## Pickle Panic, 2026-11-18: 4.3/9 "Low quality assets" x3, "Poor animations" x3, "Bad sound design" x2

Comments: "background too static, character animations could be improved", "Game Info could be more polished, symbol win animations could be improved". Filmed live v17 at 110 ms (`wp-banandit/apps/PicklePanic/design/qa/review_1118/tools/film.mjs`, diagnosis `診斷_1118.jpg`); fixed and published as front v18 the same night.

| what the reviewer saw | fix |
| :-- | :-- |
| win = mustard ring + grey on the losers; the paper card never moved, royals barely grew | the whole card pops (dip, 1.2 overshoot, rock, settle) with a paper flash, running beads on the frame, ink-edged shards; amount on the game's painted order ticket, not loose type on the art |
| cook dimmed under a full-canvas big-win scrim, standing still; a nod on base wins, nothing in FG | scrim covers the board only; cheer on wins >= 2x (FG too, throttled), keeps alternating cheers through the plaque |
| plaques and intro/FG cards froze once their entrance ended | sway, bob, light sweep; FG card clock runs while it waits; intro cards drop in and hang |
| background: only tank bubbles; right wall flat; portrait = 2.4x blow-up of a purple wall | Codex-drawn objects (lamp, clock with ticking hands, saucer masked to the windows, fan, steam and drip sheets) + 9:16 portrait plates (`design/art_request_1118/`) |
| Game Info: a narrow list, 40 px icons, a second black letter printed on the royals | feature cards for specials, symbols on their paper cards, big pay figures, art in the rules |
| sound: synthesized set whose win ladder clipped and did not climb, `<audio>` playbackRate "pitch" steps that never changed pitch, medium wins silent | v3 set in one key family, ladder climbs at <= -1.5 dBTP, one-shots on Web Audio (mute works on iOS); proved in-browser with an analyser tap (`audio_probe.mjs`) |
| black cell at the start of every spin | see below |

Lessons:
- **SymbolWrap culls on the symbol's CENTRE** (`props.y >= 0 && props.y <= rows*SIZE`) in every app of this codebase. A tile half inside the window is not drawn, so a one-cell black hole runs down each reel at spin start. Give it one cell of slack each way (BoardMask clips the overhang); the engine's `backIn` wind-up is then covered by the bottom padding tile, so the lift can stay. The padding rows are now mounted at rest, so gate anything that picks among resting symbols (the idle fidget) to the visible rows. Film the spin start at 30 ms to see it.
- **pixi-svelte appends a conditionally mounted child LAST.** An `{#if}`-mounted flash sprite or light sweep lands above the content it was meant to sit under (it washed out the royal letter and the win amount). Mount it always and toggle `visible`/`alpha`.
- **A board-only scrim un-darkens the bar:** pale "PRESS ANYWHERE" text then runs across a cream bar. Give the prompt its own ink tag. Pixi v8 ignores `strokeThickness`; use `stroke: { color, width }`.
- **A light cone under a hanging lamp is the "pale slab behind the figure" rejected in October** — keep light effects off the wall behind the cast.

## Plumed Altar, 2026-11-19: 4.0/9 on the SAME code as an approved game (fixes not yet re-reviewed)

Tags: Poor animations x3, Low quality assets x2, Bad sound design, Poor bet UI bar. Comments: "background too static", "character animations could be improved" (x2), "symbol win animations could be improved", "board/symbol animations", "AI generated sound effects". The game is Pearl Storm's machine and code (including Pearl's own post-review animation fixes, 903f2371) with new art, cast and audio; Pearl Storm is live. Filmed both staged builds with the same books (`new-games/delft-tulips/qa-1119-review/tools/film.mjs`, `motion_map.py`; diagnosis `診斷_1119.jpg`).

| what the reviewer saw | fix (front v10–v11) |
| :-- | :-- |
| subjects ~half the tile inside a thick carved frame, 30 times; lows = carvings the colour of their stone on dark basalt windows: the board read as a field of brown boxes | `design/art1112/tiles_1119.py`: frame shrunk to 0.58 of its border and nine-sliced back, subject 0.92 of the window, lows on a warm sandstone plate with CLAHE on the carving; frame acts re-exported with the new geometry (`export_game_frames.py` imports `high_layout()`); Codex redraw of the lows ordered |
| winners: pop + glow only (the drawn acts on the highs went up in v9, after the reviewed v8) | a ring of gold/turquoise sparks off every winner at the pop |
| figure only breathed through every win (Pearl's did too and passed: luck, not a bar) | cheer at 2x the bet / gem collect, not at the FG trigger (the ready wind-up follows within a second and would cut it); priest win_big → win_big_end at 1.8x/1.6x (~1.4 s), a cast/ready/transform arriving mid-cheer blends over 0.22 s; priestess cast_empty (her win_big_end has known sleeve fragments); drawn cheer key frames ordered |
| background: every mover in the left quarter; clouds ±20 px over two minutes | sun shafts, motes, embers off every fire, a flock crossing every 11 s, the volcano plume delivered on 11-12 and never wired, clouds ±2.4x; hall: skylight shafts with dust; bg object order to Codex |
| FG intro card: 0.6° sway, 1.4 % breathe = reads still in any two frames | 1.4° / 2.6 %, a turning sunburst behind the plaque |
| bar: flat charcoal round-rect + white stock disc; the painted console (`bar_strip.png`) and stone buttons were loaded and never drawn | `ui/BarConsoleArt.svelte` nine-slices the painted console in the bar's draw order; painted disc under SPIN |
| audio: script-synthesized set with formant "chant" voices | (Stone's call: recorded CC0/royalty-free sources) |

Lessons:
- **An approved sibling is not a bar.** Pearl Storm passed with a breathing figure and its own "static" moments; the same code with a darker, busier board and more synthetic audio scored 4.0. Reviewers vary; aim above the approved sibling on every tag, never "same as".
- **Grep the delivery for art that was loaded but never drawn.** Here: the painted bar console, the stone spin disc and the volcano plume — three fixes needing no new art.
- **Measure what the subject fills, not the tile.** A framed tile can fill 95 % of the cell while its subject fills 45 %. Board mock at real cell size, old vs new, before shipping (`tiles_1119.py --preview`).
- **Count motion per region** (`motion_map.py`: per-pixel range over 12 s of idle). "Moves somewhere" is not "the background moves"; a 125 s cloud period is invisible.
- **A known defect in a clip limits where that clip may be reused.** Before giving a clip a new trigger, read the notes on it (the priestess's win_big_end).
- **Sound:** two script-synthesized sets (Pickle, Plumed) drew "Bad sound design / AI generated". Freesound allows GenAI uploads if tagged and Pixabay allows AI uploads with no warranty — "free library" is not "recorded". Log each file's URL, author, date and the absence of a GenAI tag.

## Sumo Monkey, 2026-11-23: 5.7/9, "Low quality assets" only (front v28; the animation tag of 11-19 is gone)

No comments. Same score and tag as Bounty Blade's 11-18 rejection, which then passed at 2 stars on its v16 with framed cards for every symbol, a painted bar console, painted board cloth and painted wordmarks — use it as the comparison picture. Diagnosis `wp-banandit/apps/SumoMonkey/design/qa/review_1123/診斷_1123.jpg` (v28 beside Bounty Blade, same surfaces).

| what the reviewer saw on v28 | this round (Stone: code only, bar untouched, no new art) |
| :-- | :-- |
| bet bar: flat cream strip, black rule, stock glyph icons, dot-matrix "receipt" digits (all Sushi Monkey's) | not touched (Stone 「下注列先不動」) |
| lows / Scatter / Medallion bare on a flat grey board; Scatter = torii with "FS" on a scroll (C6 not met); Medallion value on a white code pill | Scatter: star plate + SCATTER ribbon as two layers around the torii, so its drawn act plays between them (front v30); lows, Medallion, board backing still open |
| big-win and FG plaques: painted, but the amount sits in a flat cream rectangle baked into the art | paper fibre + inset shadow, multiplicative so the paper keeps its warm hue (`texture_wells_1123.py`, v30) |
| DOSUKOI cut-in: a code-drawn white quadrilateral + full-canvas dim, while a painted DOSUKOI board (`sumoV9/dosukoi.png`) sat unused since 11-19 | the painted board, content laid into its well, board-only dim (v30) |
| "PRESS ANYWHERE TO CONTINUE" ran through the bar's labels, hollow-looking | on the painted wooden tag in ink, hung under the plaque / card (`PromptTag.svelte`); published front v29 |
| FG intro / total cards dimmed the whole canvas (cast and arena grey) | board-only scrim (`BoardScrim.svelte`) |
| paytable H2–H4 names rotated one place (the fan's name beside the belts) | names follow ART_BRIEF |
| upload shipped Sushi Monkey's sprite folders, two Sushi Spine rigs and `fonts/sushi` | moved out of `static/`; grep the build for the old name |

Lessons:
- **Triage the checker's flat-fill list by what is drawn, not by the file list.** 204 WARNs here, most of them dead copies. Walk the pixi tree (`texture.source.label`, `getBounds()` on screen) in each state — base, plaque up, FG card, cut-in — and the live remainder is the list. A walk taken at the wrong moment misses the plaques; check the state is actually on screen.
- **A painted asset delivered and never wired is the cheapest fix there is** (Plumed Altar had the same): grep the delivery for names no component loads.
- **Undimming the cast can create a twin.** A cut-in that draws its own copy of the side character was hidden by the full-canvas dim; with a board-only scrim the lit side figure and the cut-in's copy stood side by side. When a scrim shrinks, look for anything the old dim was hiding.
- **pixi v8 ignores `strokeThickness`**: a light label with that "outline" renders as hollow-looking hairline text. Use `stroke: { color, width }` or put the label on paper.
- **A sprite created at component init is rendered once at its parent's origin** before the first rAF positions it: a one-frame flash in the screen's top-left corner at the start of every drawn move. Position it synchronously at init.
- **Smoothing a drawn move without blending:** over the last 4 frames of a drawing's hold, squash about the foot line toward the next drawing's head height and shear (feet fixed) toward its upper body, closing ~65 % of the gap; give a 2-frame hold before a big step one frame from the next drawing. Values are computed offline per swap and clamped inside the move's union bounds (`SumoMonkey/design/sumo_frames/lean_table.py`), the player only interpolates (`sumoFrameTimeline.leanAt`). Keep the cue drawing (stomp landing) a snap.
- **Hand-over skeleton ↔ drawings: never crossfade at an arbitrary idle phase.** The rest drawing is the idle's FIRST frame, but the idle keeps swaying, so a plain 90 ms fade showed two pairs of gloves. What works: the skeleton eases to idle frame 0 and holds there (160 ms), then the drawing (still on its first, rest drawing) fades in, and only then the move's clock starts; at the end the skeleton is snapped to idle 0 under the opaque drawing before it fades out. Two drawn moves in a row (shiko → cheer) swap straight across. Check it on rendered frames, every frame, not on alpha logs.

## Sumo Monkey, 2026-11-26: "border effects" and ship weight (Engine docs; front v40–v43, not yet reviewed)

No review this round: the Engine docs (read 2026-11-25) name "border effects" next to standard fonts, gradients and emoji
as generic AI assets, and name bundle size and load time. `check_review_tags.py` (code-drawn frame) and preflight B11
were added for them the same day. Evidence: `wp-banandit/apps/SumoMonkey/design/qa/review_1126/`.

| what was on screen in v39 | fix |
| :-- | :-- |
| 103 MB before the first spin (18 PNGs over 1 MB, 56 WAVs) | webp q90 + m4a, unused preload dropped → 48 MB (v40; `packaging.md` §6c) |
| FS ticket: code-drawn rounded rect, ink stroke, black title band, drawn circle pips, copper outline at the top rung | the Buy Bonus card's wood frame nine-sliced round menu paper, one image per ticket shape + a copper-washed twin for the top rung; pips = the bar's medallion discs (v41–v42, `design/build_fs_ticket_1126.py`; Stone picked A of two mocks) |
| win ring: three stroked rounded rects, corner ticks, two drawn beads | the painted rope (`card_rope.png`) round the cell, copper disc on each corner; copper discs chase round it (v43, `design/build_rope_frames_1126.py`) |
| anticipation: drawn wash, three nested strokes, cell ticks, chevrons — barely visible | rope round the reel, pulsing copper-washed paper, three shide papers swaying from the top rope, copper discs bobbing where the chevrons were (v43) |

Lessons:
- **Replace drawn chrome with the game's own painted parts, composited by a builder.** Nine-slice a painted frame
  (`card_frame.png`) around painted paper, tile a painted rope, reuse the bar's discs. Pre-render one image per shape
  the component can take (ticket landscape / portrait-164 / portrait-124; anticipation 4–7 rows), because pixi-svelte
  has no nine-slice or tiling sprite. Mirror the builder's geometry constants in the component and name both places.
- **Mock it on a real frame at 1:1 first.** Paste a clean patch of background over the old element, taken from a frame
  just before it appears (the FS ticket fades in at about 14.4 s), then lay the options over that. Show the
  current version beside them.
- **Small sprites from big art alias** (no mipmaps). 256 px discs drawn at about 33 px shimmered at the rings, and a 2x
  rope halved on screen shimmered at the twists. Pre-scale with Lanczos to 1–2x the on-screen size (pips 64 px, rope
  at 1.25x game units), then zoom a 1:1 frame to check.
- **Text that moves inside a frame needs a fit.** In v41 the Russian БЕСПЛАТНЫЕ ВРАЩЕНИЯ ran up to the posts. Scale the
  title to fit the inner width and film de and ru as well as en.
- **A state shown by a drawn outline needs a painted state.** The top rung's copper outline became a copper-washed
  twin of the ticket image.
- **Refresh every root preview that shows what changed.** v39–v41 kept FG previews that still showed the old ticket.
- `check_review_tags` flat-fill also fires on thin, mostly transparent painted strokes (the rope frames) and on this
  game's flat screenprint copper (its own painted copper slip has 27 colours). Explain those WARNs rather than
  loosening the rule: a colours-per-opaque-pixel cut-off that clears the rope also clears Hard Time's genuinely flat
  low-pay suits.

## Sumo Monkey, 2026-11-26: "Poor animations" only, on front v43 (Low quality assets gone)

Comment: "Board/symbol animations could be improved. Character animations could be improved." The 11-23 review of v28 had
no animation tag, so v43 was filmed beside v28 with the same books (`SumoMonkey/design/qa/review_1126b/`, diagnosis
`診斷_1126b.jpg`; tools `pair.py` side-by-side, `region_energy.py`).

| what the reviewer saw on v43 | fix (front v44) |
| :-- | :-- |
| win ring: the v43 painted rope was ivory on ivory tiles over a plank grid — fainter than v28's code-drawn copper frame | the same painted rope recoloured to the royals' salmon (multiply, ink twists stay) and 1.6x thicker; Stone picked it from three in-game 1:1 options |
| winners: the inherited move at 30 % swell (~1.1x); the royals — nine wins in ten — showed only a paper flash | own pop (dip, 1.3x snap, 1.13x breathing hold) scaled down by the number of lit cells; royals swing on their rope loop; a drawn twirl for the five royals (Codex, blank faces, shipped lettering laid back on) |
| FS trigger: salt, then ~2 s still, three faint passes of the Scatter move, ~2 s still (≈ 8 s) | Scatters pop and act at once, frame impact, second pass with the burst: ≈ 3.8 s, nothing still |
| cast: by the maths 97 % of base spins showed only the idle (sway under 2x, nothing on a dead spin); drawn moves only on big wins | a move on every win as it lights (punch < 1x, drawn pump ≥ 1x), skipped when the spin goes on to a cued move; shadow-boxing when idle |

Lessons:
- **Measure "how often does the character visibly move" from the lookup table, not from the big-win film.** A reviewer
  plays mostly dead and small spins; a game whose drawn moves start at 2x shows them on ~3 % of spins.
- **A "painted part" swap can lose the signal.** v43 replaced a code-drawn frame (border effects) with painted rope and
  the rope matched the tile colour. Compare the replacement 1:1 against what it replaced before shipping; recolour the
  painted part rather than going back to code strokes.
- **Shrinking a move to stop a heap leaves no move.** Scale the pop by the number of lit cells instead of a flat 30 %.
- **A reaction added at the win must not delay cued moves.** Drawn moves are never cut, so a pump at winInfo pushed the
  big-win stomp off the plaque in the design; look ahead in the book to the next reveal and skip the reaction when a cued
  move follows. Check with a per-frame probe of clip/drawing timing against the previous build.
- **Drawn turns of a lettered card: draw it blank, lay the shipped face back on.** Generated letters never match; the
  face squashed to the drawn face width (board minus its thickness strip) reads as the same card turning. Additive paper
  flashes turn blank backs white — switch them off for those drawings.
- **Register drawn acts on the part the eye reads, not the whole box.** v44 fitted the generator's rest drawing to the
  shipped box (rope + plaque); its bows were taller, so the plaque was up to 43 px short and jumped at the swap back to
  the shipped art — published, then caught on a 3x crop of the swap and fixed in v45. Fit the face per axis, scale the
  rope / bow rows separately onto the shipped rows, stand every drawing on the edge that never moves (the plaque's
  bottom). Always look at the LAST drawing next to the rest art at 1:1+ in game before shipping.
- **A new pose bares what the old ones hid.** The spin crouch (front v46, every spin) spread the thighs and showed
  detached fur specks floating off the inner thigh edges, hidden under the other thigh since the 11-09 split. Zoom the
  deepest frame of any new clip at 3-4x on every joint and gap; clear only detached components in that zone, in the
  layer, the Spine image and the runtime crop together.

## When the game and the Game Info disagree, check WHICH ONE is wrong

Review will report the contradiction, not the cause. Twice on this game the text
and the behaviour disagreed, and **the right fix was different each time.**

**Hot Miami's Collector rule said it "never lands inside a Frame".** It does —
on 35.2% of Collector spins in the top tier, 18.6% and 17.9% in the others. The
guard was one-directional: `framable_positions()` stops a new Frame landing on
the Collector, but Frames are sticky across free spins and the board (Collector
included) is dealt *before* Frames are applied, so the Collector gets dealt onto
a Frame carried from an earlier spin.

**The text was changed, not the maths**, and the reason is the whole lesson:
`evaluate_collector()` sweeps every Frame on the board including the one it sits
on, so the player was paid correctly and nothing was broken. Only the sentence
was false. Regenerating 100MB of books and moving the RTP to make a decorative
sentence true would have been the wrong trade.

Contrast with the frame-doubling bug below, where the same shape of complaint —
"the game does not do what Game Info says" — was a genuine maths fault that cost
players money and had to be fixed at the source.

**So: before choosing, establish whether the player is actually harmed.** Walk
the books, measure the frequency, and check whether the money comes out right.
That measurement is what tells you which side of the contradiction to change.

## The maths bug that survived three submissions

Not generic — but the *shape* of it is, and it is worth understanding before
trusting any regenerated bundle.

Frames that took part in a win were supposed to double before the next spin.
They did — **unless a Collector also won on that spin.**

`resolve_collector()` replaced `self.win_data` wholesale with a single-position
sweep entry so the sweep could reuse the standard `winInfo` event. The doubling
code, written separately, read `win_data` afterwards — and so on any spin with a
Collector it saw only the sweep, and every line win that had happened a moment
earlier became invisible to it.

Measured over 4,000 published books before the fix:

| | spins |
| :-- | --: |
| Collector on the spin → **doubling missed** | **1,521** |
| Collector on the spin → correct | 4,608 |
| no Collector → correct | 7,377 |
| no Collector → missed | **0** |

100% of the failures on collector spins, zero elsewhere. Not a probability
question — one line. After the fix, across the full regenerated bundles: 81,137
doubling events in `bonus_hits` and 69,132 in `bonus_epic`, **zero missed**. RTP
re-optimised back to the published figures.

### The generalisable lesson

**When two features read the same mutable field at different points in a
sequence, the second one needs its own accumulated copy.** The fix was not to
stop the collector overwriting `win_data` (that would have changed the event
payload); it was to record the positions as each win is evaluated:

```python
self.spin_win_positions = {
    (p["reel"], p["row"]) for win in self.win_data.get("wins", []) for p in win["positions"]
}
```

### What to do about it on a reskin

If your game has any rule of the form *"X happens to Y because of a win"* —
sticky upgrades, doubling, collection, persistence — **write a script that walks
the generated books and asserts it**, and run it on every regeneration. It is
twenty lines and it is the only thing that would have caught this:

```python
# per spin: gather every winInfo position, then assert the follow-on event
# covers all of them that had state attached. Report by category (with/without
# the other feature) — the split is what localises the bug.
```

A green `run.py` proves internal consistency, not that your mechanic's own rules
hold. `check_math_bundle.py` checks RTP, counts and payout hashes — also not
your mechanic. Nothing in the toolchain checks the thing your Game Info promises
the player.

## Hairpin Heat, 2026-11-27: "Poor animations" only, on front v3 (a Bounty Blade reskin; Bounty v16 passed 2★)

No comments, no score shown (`get_conversation`: ratingProgress complete, averageRating 0). Filmed the packaged v3 beside
the packaged Bounty v16 with matching beats at 110 ms (`new-games/hairpin-heat/qa/review-1127/`, diagnosis
`診斷_1127.jpg`, tools `film.mjs` / `hitch.mjs` / `cast_freq.py`). Same machine and code, so every gap is something the
reskin replaced:

| beat | Bounty v16 (passed) | Hairpin v3 (rejected) |
| :-- | :-- | :-- |
| side figure's big reaction | 14 hand-drawn drawings (draw the sword up / throw) | rig win_big = a fist at the waist (the brief kept one hand on the hip, the other below the shoulder) — also on the FS cards and big-win screens |
| main feature reel | a full-reel character rises and throws, blades hit cells | a one-cell car drives ~0.35 s, mostly under smoke |
| duel | two full-reel characters face off, cut, the loser falls | two tiny cars side by side (~10 px wide on a phone) |
| commonest win | dark board, gold frame, gold line | pale lit cells on pale dimmed cells, thin pale line |

Not gaps: both games' big-win screens stand nearly still; not jank either (cold cache, CPU ×4: worst frame 83 ms).
Stone fixed only the first row, hand-drawn (front v4): driver whips his cap off and waves it, rival pulls a chequered flag
from behind her back and waves it (`art/2026-11-27-big-reactions/`, frame-animation.md method).

Lessons:
- **A reskin's "same machine" is not the same show.** List every beat where the sibling had a drawn character performing
  and the reskin put an object or a rig in its place; those are the first suspects for "Poor animations".
- **A side rig built to be safe ends up still.** Constraints that keep joints clean (hand on hip, arm below shoulder, feet
  planted) leave every clip looking like the rest pose. Give the figure one drawn big move; measure how often it shows
  (here 7.4 % of base spins) and reuse it on every card the figure stands on (CardCast `again`: replay while the card waits).
- **Drawn props go to the outer side of the side band.** The band mask cuts at the frame edge; a flag waved toward the
  board came out as a bare stick. Wave outward, or count the reach ('fit').
- **A prop must leave the way it came.** The generator's last in-between kept the flag in her hand and it vanished on the
  rest drawing; draw it being put away and play the start backwards.
- **Count the drawn top against real ceilings only** (portrait board frame, FS counter): open sky above a landscape figure
  should not shrink it. Even then, shrinking to fit a raised prop changes an approved cast size (front v4: the rival 16 %
  smaller in portrait FG and TITLE CHASE landscape) — Stone chose a LOW variant on the same sheet instead (front v5): size the
  figure by the rig alone and play the variant whose drawings never rise above the rest drawing where the high one does not
  fit. Compare cast sizes against the reviewed build in every layout before shipping a placement change.
- **Never import a helper from a pipeline script** (`process.py` re-ran the whole symbol-frame pipeline on import). Copy
  the function; after such an accident re-export to a temp folder and compare with the game files pixel by pixel.

## Hairpin Heat, 2026-12-03: "Low quality assets" x2, "Poor animations" x2, "Poor bet UI bar"; "The line and symbol win animations lack polish." (front v10)

Second rejection (the first, 11-27 on v3, was Poor animations only). Reviewed v10 = the 12-02 full-reel features, dark
board, hand-drawn WILD pennant and FG cards. Filmed the packaged v10 in slow motion (`new-games/hairpin-heat/qa/review-1203/
tools/film_prod.mjs`, Tunnel Teller's clock-slowing screencast), diagnosis `診斷_1203.jpg`. The win code is Bounty Blade's
(passed 2★), so "same as the approved sibling" was the finding, not a pass: Tunnel Teller's 12-02 table was the checklist.

| what v10 did | fix (front v11) |
| :-- | :-- |
| `Board.svelte` REPLACED `winningCells` with each reel's cells as the runner reached it: a cell lit on reel 1 finished its own 970 ms hold, was no longer in the list and stood down (opaque dark tint) while reels 3-5 were lit; the board only came back when the last reel finished, all at once, with lines and plates left on the bright board for ~1.5 s | one show owns its cells (`game/winShow.svelte.ts`): registered up front, lit in the runner's wake, ONE release for all (first cell's 970 ms or the last cell's drawn act, whichever is later), 220 ms ease back; lines and plates fade with them; volleys ADD to the dim list |
| lit cell = deep card + additive warm glow + gold wash (muddy beige), code-drawn keyline + two beads | the card's own frame relit gold (painted, `win_frame.png`), a painted comic ray burst on the card under the symbol, comic star glints, dip-pop-settle, smaller when 6+ cells light |
| four Graphics strokes per line in Bounty's colours (gold / cream / white: four lines unreadable), a tinted glow dot as runner | a MeshRope with a painted cream stripe tinted per line (racing colours, neighbours far apart in hue), a little side-view race car drives each line |
| value plate on the last winner's face | first non-paying cell further along the line, else the nearest non-paying cell in the last cell's reel: stub scan 89.5 % -> 0 % of plates over a winner (sparse boards), 94.8 % -> 14 % (9+ paying cells) |
| A K Q J (the commonest win) had no move of their own | drawn win-only acts (Codex sheets, 4 per sheet with a rest drawing each; registered by each sheet's own rest drawing, columns split by blob centroid) |
| duel lane plates, duel / extra-lap reel frames, the reveal frame, the cap plate: code-drawn (D8) | painted parts made from the game's own art (value tag recoloured red/blue, the relit card frame as a nine-slice, the amount plate) |
| bet bar: flat plate with grey dots, code-drawn BET box, a white "level" bar under the stake | a painted 1950s dashboard: enamel plate with chrome trim and screws, a chrome-bezel BET window, cream arrow keys; the level bar dropped |
| deep cards: flat fills | a tone-on-tone chequer in the picture field (Stone picked A of three) |

Lessons:
- **Never let a per-reel volley own the dim list.** A win that lights reel by reel has to hold every lit cell until one shared
  release, or the early cells go dark mid-show. Grep: `winningCells = symbolPositions.map` (12-03: the Bounty-family apps in
  wp-aurum / wp-banandit all have it; only Hairpin Heat was changed — the others are live or not asked).
- **A pixi-svelte child inside `{#if}` mounts later and is appended on top** of its siblings: the first burst covered the
  symbol. Give layered children explicit `zIndex` (the parent sorts on add).
- **pixi-svelte `Sprite`: a `scale` prop overrides `width`/`height`** (the arrow keys came out at the texture's 128 units).
- **Measure the plate rule over every book**, not on the three filmed boards (`plate_scan.py`).
- `check_review_tags.py` reported 0 Poor animations on v10 as on Tunnel v7; it cannot see a win that is one wash and a hairline.

## Hairpin Heat, 2026-12-06: "Low quality assets", "Poor bet UI bar", no comment (front v13; third rejection; fixed in front v14, published 12-07)

The 12-03 round had replaced the code-drawn parts with a painted 1950s dashboard bar (enamel plate, chrome screws, a
chrome-bezel BET window, arrow keys) and left the HTML panels (buy window, bet list, pay table, rules, settings, intro cards,
popups) in CSS frames. Stone picked: rebuild the bar on Sumo Monkey's layout (it passed), replace every UI asset, Codex
paints and Claude cuts (`new-games/hairpin-heat/art/2026-12-06-ui-kit/`, `tools/cut_kit.py` -> `hud_1206/` + `slices.json`).

| what v13 did | fix (front v14) |
| :-- | :-- |
| bar: the 12-03 painted 1950s dashboard (enamel plate, chrome trim, end screws, shaded metal), a chrome-bezel BET window with arrow keys, WIN shown only on a win | Sumo Monkey's order on one full-width ink-line console: BUY BONUS sign at the left end, then menu, BALANCE, WIN, − BET ＋, SPIN, auto, turbo; every readout on a painted plate with its caption on top; WIN always shown (zero until a win, then lit, amount red); no screws, no gradients; portrait follows Sumo (WIN centred, control row, BALANCE｜BET) |
| buy button: a flag icon, BUY BONUS as one line in a narrow ribbon (cap height 5.1 px at 1000x452, 3.8 at 390x844, German 2.8) | an upright painted sign (racing car over an empty cream plaque, 642x839) with the label on the plaque in two lines (`game/twoLines.ts`: the most even split at a space; CJK split by Intl.Segmenter; split before shaping so Arabic keeps its first word on top): 10 px at 1000x452, 5.5-7.9 px on a 390x844 phone, 24 px at 1920 |
| HTML panels: CSS borders and gradients | the painted kit as CSS border-image nine-slices (`game/htmlKit.ts` puts `--hh-*` urls and slice numbers on :root): popup frame, programme card, option tiles, red pills, round buttons; a thinner set (`-w-s`, 0.18) under max-width / max-height 500 |
| buy cards: a laurel behind the multiplier | laurel removed (it crossed 30x / 100x / 200x); icon 46 -> 62 % |
| pay table and rules 439 px wide on a 390 px phone (content-box + frame) | `box-sizing: border-box` and the thin frame on small screens |
| settings toggle at a fixed 15 % width (ON cut to "DN" on phones) | flex: the toggle its own width, the slider the rest |
| rules page controls guide described the old bar (arrow keys, WIN only on a win) with code-drawn icons | the bar's own painted parts per row (`BarIcon.svelte`), − and ＋ as two buttons, the sign with its two-line caption, texts in 16 languages (`rulesCommon.ts`) |
| buy window: BUY under a 14-line description (GREEN FLAG), so at 1440x900 all four BUY pills sat under the scroll cue | every card is four subgrid rows (sign, BUY, short line, details): BUY right under the sign at every size; `design/ui_shots.json` measures every visible pill against the cue (`"expect": true`) |
| phone memory (house-rules G10 / B16), already over budget in v12: idle 1,202 MB after GC on a 390x844 @3x WebKit | app-local `textureMemory.ts` (uploaded images released, renderer resolution capped at 2x), the popup ghost `display: none`, panel filters replaced by box-shadow: idle 869 MB under the same probe, 819 with the intro dismissed (`--intro-click`) |

Lessons:
- **A painted bar is not automatically a better bar.** The dashboard looked richer and was rejected again for the bar: the
  passed sibling's LAYOUT (labelled plates, − BET ＋, a named buy button, big type, edge to edge) is what reads as a slot bar.
  Copy the approved layout first, then dress it (house-rules D2 / reskin-ui-matches-approved).
- **Measure the buy label as cap height at 1000x452 and on a phone**, not at 1920. A one-line label in an ornament's ribbon
  is limited by the ribbon's width; give the label a plaque with height and split it in two lines.
- **Check every DOM panel at 1920x1080, 1000x452, 390x844 and 400x225** after a frame change: a border-image frame on a
  content-box panel widens it past a phone's width, and a fixed-percentage column squeezes its neighbour.
- **CSS media blocks must come after the base rule they override** (the bet list's small-screen DONE was overridden by a base
  rule further down).
- **The rules page shows the bar**: when the bar changes, its controls guide (icons and texts, every language) changes in the
  same round.
- **Screenshot the PACKAGE with measurements, not only pictures**: the dev checks ran at 1920, 1000x452, 390x844 and
  400x225; only the package shots at 1440x900 showed all four BUY pills under the cue. `package_ui_shots.mjs` steps can
  now carry `"expect": true`, and the buy step measures every pill (house-rules D9).
- **The phone memory probe must reach the board**: its screenshots stayed on Hairpin's opening card for two runs (the card
  needs a click, the probe pressed space). Open the five shots every time; `--intro-click` for click-to-close intros (G10).
- **A worktree whose packages are shared with a live game fixes memory in the app** (Hairpin in wp-bounty, shared with
  Bounty Blade): copy textureMemory.ts into the app and start it from Game.svelte; never edit the shared package.


## Hairpin Heat, 2026-12-11: "Poor animations" x2, "Low quality assets" x2, no comment (front v16; fourth rejection)

The bar tag of 12-03 / 12-06 is gone (v14 copied Sumo Monkey's layout). Neither the API nor the Studio page had a comment.
Diagnosis `new-games/hairpin-heat/qa/review-1211/` (README, `診斷_1211.jpg`). Stone picked a core-art redraw (symbols, cards,
backgrounds) plus the spin-start hitch fix; cast, maths and features stay.

| round | build | tags | what changed before it |
| :-- | :-- | :-- | :-- |
| 11-27 | v3 | animations | first build (light cards, rig cast, one-cell car) |
| 12-03 | v10 | assets x2, animations x2, bar x1 | drawn big reactions, full-reel features, dark cards, WILD pennant, FG cards |
| 12-06 | v13 | assets, bar | win show redone, drawn frames, dashboard bar, chequer cards |
| 12-11 | v16 | animations x2, assets x2 | Sumo-layout bar, whole UI kit, drawn cast win / trigger acts, anticipation |

Never redrawn in four rounds: the ten symbols, the cards, the MG / FG backgrounds, the cast's own drawing, the car, the logo.

Lessons:
- **Replacing the periphery round after round does not move a tag that keeps coming back.** Build the table above before the
  fix: when the same tag survives a round that replaced everything around a part, the part nobody touched is the suspect.
- **"Share of pixels that changed" measures art texture, not motion.** Sumo Monkey's stippled gorilla scored 24.5 % against
  Hairpin's flat driver at 7.7 %; tracking the head (template match, `tools/travel.py`) gave 10.6 px against 9.8 px, and
  Bounty Blade (passed) 4.5 px. Use a flat-art control and a displacement measure before calling a cast "still".
- **A passed sibling is a control, not a verdict.** Bounty Blade passed with the same bare letters and small symbols, so
  symbol layout alone does not separate pass from fail; say so on the diagnosis instead of using it as the reason.
- **Square symbol canvases in a 3:2 cell cap the symbol at about half the cell width** (384 x 384 into 224 x 147: the
  spark plug filled 20 % of the width). Draw symbols for the cell's aspect.
- **The package hitches about 100 ms 0.32 s into every spin** (1440x900, cold cache, CPU x4; v11 on 12-03: 50-67 ms).
  Cause and fix: see the 12-11 jank note in the app HANDOFF once confirmed.

## Tunnel Teller, 2026-12-02: "Poor animations" x2, "The symbol win animations could be improved." (front v7)

A 彩虹寶庫 (hold-and-win) remake forked from Pickle Panic; its `Symbol.svelte` was rewritten in the greybox pass and the
win was never upgraded from it. Filmed in slow motion (`new-games/tunnel-teller/review-1202-symbol-wins/tools/film.mjs`:
the page's clocks run at 0.25x and the compositor is screencast, ~240 game frames/s) beside Bounty Blade v16 (passed);
diagnosis `診斷_1202_圖騰中獎.jpg`, report `REPORT.md` there.

| what the reviewer saw on v7 | fix (front v8 with math v3, published 12-02; rhythm unchanged: each presentation still the reference's 1.0 s) |
| :-- | :-- |
| lit cells: a ±8 % sine, no hit, no flash; losers at alpha 0.4 faded toward the cream paper, so cream winners sat on a pale board | losers tinted toward the ink; winners dip 0.9 → 1.3 → settle 1.12 (x0.8 / x0.65 when 6–8 / 9+ cells light), additive flash, the painted ray burst in its own layer under all winners, four painted glints |
| code-drawn outline + thin line (border effects) | the cards' own wooden frame recoloured gold (`design/win_1202/build_win_parts.py`); the painted spark runs each line and the cells light in its wake (reel r at 30 + 60r ms) |
| the three lows and the prize ore had no move of their own; the highs' drawn acts were small (flame flicker) | drawn win-only eights for the lows and the prize ore (rock splits on a gold core, gear turns a tooth, coil springs, a glint runs the bezel); the highs' acts at 1.25x so reel 5's ends inside 1.0 s |
| the amount plate at the board centre covered the winners (the prize ore half hidden) | the plate stands on the row whose middle three cells hold fewest winners |
| after the 1.0 s presentation the board stood still; the idle replay redrew lines only | the replay relights the cells (hit, flash, act, spark) every 1.6 s; its acts never hold the next spin; idle acts start only if they finish before the next show |

Lessons:
- **A screenshot loop cannot judge a 1-second beat.** `Page.captureScreenshot` on this Mac takes ~350 ms: the whole v7 win
  was three frames. Slow the page's clocks (performance.now, Date.now, rAF timestamps, setTimeout/setInterval) and
  screencast instead.
- **`check_review_tags.py` reported 0 "Poor animations" on v7.** It cannot see a win that is only a small sine. Until it
  can, measure the win against the passed sibling's numbers (peak scale, flash, per-symbol move) by hand.
- **Fading losers toward a light board hides the winners.** Dim toward the ink (tint), not with alpha over a pale well.
- **Many lines at once heap up**: thinner lines and a smaller pop when many cells light; check the busiest real book.
- **A winning cell is a different component instance from the resting one** (this codebase: `SymbolWrap` draws a cell in the
  unmasked layer only while its state is 'win'). A release ease written in the win instance never plays: the cell is
  remounted at rest the frame the state changes (filmed: 1.12 -> 1.0 in one frame). Keep the cell in the win layer for the
  release, decided in the same derivation as the layer (`ReelSymbol.svelte` `inWinLayer`); an effect that sets a flag runs
  after the layer switch and comes too late. A first-render `winAt` of -Infinity also means "the win started long ago" in a
  fresh instance: anything computed from it before its effect runs must be harmless.
- **Measure act completeness passively and filter by state.** The DEV frame log now records the cell state; a win act that
  is still running when the log is read is not a cut (`tools/actlog.mjs` marks it). Landing fragments are a separate thing.
- **Generated framed cards come back taller than the square card** (1659x948 sheets, cards ~0.77 wide/high) while the subject
  is not squeezed: scale the subject uniformly from its width in the near-rest drawing, use the game's own frame and field
  pixels, and colour-match only the clusters the game art has (the rock has no gold: matching its "mids" turned the gold
  core olive).
- **An anticipation frame drawn under the reels is invisible.** Tunnel's two-dynamite tease (code-drawn rounded rect + pale
  fill) sat in the wells layer under the spinning strips and showed only as a hairline between them; it was one of the
  two expectation beats Stone asked to amplify. Draw the tease over the running reel (painted frame, sparks, embers),
  darken the stopped cells and the wells under them except the trigger symbols, and start it only once the reels before
  the first teasing reel are down (front v9).


## Tunnel Teller, 2026-12-07: "Poor animations", "Poor bet UI bar", no comment (front v16; fixed in the next front, not yet resubmitted)

Second rejection; the thread locks until 2026-12-10 07:11 Taipei. Diagnosis in `new-games/tunnel-teller/review-1207/`
(`診斷_1207.jpg`, bar measurements of eleven packages in `bar_audit/`, slow-clock films `film_tt1207*`, motion heat maps).
Stone picked: keep the v3 layout, enlarge the type and add WIN; the miner acts on every spin and the BONUS teller every
round; gate it in preflight and port the bar fix to every unreleased game.

| what v16 did | fix |
| :-- | :-- |
| bar captions BALANCE / BET 6.2 / 5.9 px at 1000x452 (14.7 at 1920), no WIN until a win, a long empty span between BALANCE and BET | captions 8.8 px (21 at 1920); WIN always shown ($0.00 at rest, red while counting) next to BALANCE with a divider; `CAPTION`, `WIN_X` in `mummyBarGeometry.ts` |
| BET box 164 wide; long languages (EINSATZ, APUESTA) and MX$1,000,000.00 crowded the painted frame | box 196 (landscape) / 204 (portrait); caption and figure each in a wrapper Container scaled to the frame's inner width |
| buy button: an icon with a one-line label of 5.9 px | two lines (split at the last space, player's language), 8.6 px at 1000x452, the icon smaller and raised |
| the miner moved only on wins, teases and a fidget every ~9 s: between spins of a dead run the cast side was nearly still (mean frame diff 3.1 during spins) | he points at the board on every spin press (`castAct('basegame', 'spin')`, the existing gaze clip; never over a big win, queued if another short act is ending); fidget every 4.5–7 s; 5.5 during spins |
| BONUS: the teller acted only on coin upgrades, teller landings and the vault opening; most rounds she stood still | every round: odd rounds the collect gesture, even rounds a small reaction (`castAct('freegame', 'respin')`) |
| BONUS board: empty and locked cells static; the upper row's gold dropped in flat | a glint sweeps the rivets diagonally every 3.4 s; each upper-row nugget hops (0.13 C up, a smaller second bounce) as it lands, 50 ms apart by column |

Lessons:
- **Measure the bar the way the reviewer sees it**: cap height in CSS px on the package at 1000x452 (the frame inside the
  Stake page), 390x844 and 1920x1080. `scripts/bar_audit.mjs` reads every Text through pixi's devtools hook; preflight B17
  refuses a package it has not passed (house-rules D10).
- **The same layout passed four reviews and failed three.** Bounty, Delft, Pearl and Aurum measure below the gate as well;
  approval of a sibling is not evidence a bar is fine.
- **pixi v8 `text.width` includes the Text's own scale**: a fit scale set on the Text and measured through `onresize`
  feeds back. Put fit scales on a wrapper Container.
- **"Poor animations" on a hold-and-win game includes the dead spins**: film ten dead hands in a row and look at the cast
  side; a character that only reacts to wins reads as a still picture for most of a session.

## Ahoy Sweetheart, 2026-12-13: "Low quality assets", "Poor animations", no comment (front v12; first submission, sent 12-11 17:44)

Thread locked until 2026-12-14 20:32 Taipei. The reviewed build is v12; v13 (spin-start hitch fix) was published after the
review. Tunnel Teller v22 and Hairpin Heat v16 drew the same two tags the same day and none of the three has been re-reviewed
after a fix, so no recipe for this pair is proven yet. The posted submission text still opens with the old name
"Starboard Sweetheart" — correct it before resubmitting. Diagnosis in `new-games/yacht-party/qa/review-1213/`.

What the v12 build still had that Tunnel Teller fixed after the same tags on 12-11 (none of these was gated then):
- win symbols popped to 1.3x and back with a radial burst per cell; win ropes ran through losing reels; the win
  figure sat in the middle of the board; the scrim was a hard-edged board-sized box;
- the transition peaks were flat paper-white rectangles (A21 caught only this one);
- every panel and intro card was ONE empty template plate (`ypPanel`) with a symbol pasted in: FREE GAME entry,
  BONUS entry, both settlements and the three intro cards all looked the same and unfinished;
- system-font close ×, the browser's range slider and plain white CSS cards in the HTML panels;
- no cast reaction to a spin press (the cast only moved on wins).

Fix applied 12-13/14 (front v14, then v15/v16 after the portrait / 4:3 / long-language / slam-stop films; not yet re-reviewed): Tunnel's win/scrim port; a painted card per use (three intro cards,
a love-letter FREE GAME panel, a VIP-invitation BONUS panel) with the words laid into each card's measured empty
field; painted transition walls (firework smoke in, sea spray out; flattened opaque, always >= 1.36x cover so no
edge shows at any ratio) and the BONUS-end flash replaced by the same wall; a four-plate big-win family that grows by
tier; swallowtail ribbons for feature titles; a cast beat on every spin / round. Art order:
`new-games/yacht-party/art/2026-12-13-cards-transitions/` (prompts generator `make_prompts.py`: empty fields, no text,
no people, magenta key). Lesson for every game: one plate per role, never one blank template reused for every card.
A title at the end of a screen-wide portrait ribbon falls off the screen: film every new card/ribbon at 390 x 844 in a
long language (ru) and at 4:3 before upload, not only 16:9 English (v14's balloon countdown, fixed in v15).
A new cast beat on every spin press must be filmed with a slam-stop on a trigger hand too: the throw arrived while
the hat was still tipped and cut it (v15; v16 finishes the tip sped up first, the same way the tease lowering does).

## Static Shift, 2026-12-14: "Poor animations" x2, no comment (front v29; resubmission locked until 2026-12-17 21:52 Taipei)

Filmed v29 and Sumo Monkey v51 dead spins at the screencast rate (960x540, `wp-banandit/apps/StaticShift/design/qa/reel-1214/`).
v29's five reels left together with no wind-up and no blur, and the cast stood still through every spin; Sumo winds up,
staggers the starts 100 ms, blurs each reel by its speed, and crouches (`mascotReady`) while the reels run.
Fix, front v30 (12-15, not yet re-reviewed): Sumo's reel blur, backIn wind-up, 70 ms stagger; a generated
`ready` / `ready_up` crouch on both Spine 4.3 rigs (`design/cast_v2/ready/add_ready.mjs`), held 1 s after the stop.

Lessons:
- **A crouch keyed on bones of a layered rig splits the waist unless it is built from the pelvis.** Lean the pelvis
  (hip) bone, not the chest: a chest tilt against the hip bares the waist. Squash the chest only along its own bone
  (scaleX when the bone points up): uneven scale shears the arms. Solve the root x per frame so the front thigh keeps
  its rest angle *relative to the pelvis*; the world angle is wrong once the pelvis leans. Then the belt and buckle stay shut.
- **Build a generated clip on idle's first frame, slots included.** The setup pose had a different hand and no mic.
- **Measure the gap between spins before wiring a per-spin beat.** FG and turbo spins follow 0.5-0.8 s after the stop:
  standing up in between bobbed the cast every spin. Hold the crouch about 1 s and stand only if no spin came
  (Sumo stays down through his free game because his end and next start events are 0-1 ms apart).
- Measure a cast beat with a head track (template match, `tools/track_head.py`), not contact sheets: a 25 px lean
  reads in the game but not in a strip of 90 px thumbnails.

## Hairpin Heat, 2026-12-16: "Poor animations" x2, no comment (front v19; fifth rejection; locked until 2026-12-18 15:18:19 Taipei)

Low quality assets is gone (the 12-11 core art redraw worked); the animation tag survived a round that already had Sumo
Monkey's reel motion (staggered starts, wind-up, settle), a per-spin cast crouch, redone symbol frame acts, the spin-start
hitch fix and the 12-14 board simplification (flat cards, smaller desaturated letters, the letters' big-pop drawing removed).
That is the same recipe Static Shift v30 / v31 answers its own "Poor animations" x2 with, so the recipe is not proven:
check what else differs before resubmitting either game. Diagnosis (`new-games/hairpin-heat/qa/review-1216/`, README and
診斷_1216.jpg, v19 package filmed against Sumo Monkey v51): **no single beat isolated.** v13 is the one round without the
animation tag, and the candidates (short car drive under smoke, standing-driver duel, standing idle cast that only turns its
head on sub-1x wins while Sumo throws a whole-body punch on every win) were all already in v13, so each is weak evidence.
Only in the tagged v16 / v19 and not in v13: drawn cast win and trigger acts, tease breathing, v15 board effects, redone
symbol acts, board simplification. One free-spin round measured no jank difference against Sumo. Lesson: before calling a
beat the cause, check it against the round that passed; the duel rules text already said drivers face off (the "cars side
by side" wording was only in the 11-26 submission note).

**Fix (Stone 12-16: "small code changes, existing art"; PUBLISHED front v20 12-17, math v3; resubmit after the unlock):**
1. Base wins under 1x (94 % of small wins) play the driver's hand-drawn fist pump on short holds: same 14 drawings,
   54 frames (0.90 s, from 67); the peak plays the nod sound. The rig nod (cue `winShort` -> `winSmall`) is now only
   the fallback for a cast with no drawn sheet.
2. STRAIGHT DASH:
   - drives at 0.20 s a cell (from 0.14);
   - all smoke is drawn under the car (it used to cover it);
   - a car that covers at most one cell (the bottom row) fishtails 0.6 s on the spot (+-0.14 rad, revving drawings)
     before it drives.
3. Ship weight (the same day's new B11 FAIL, Tunnel v35 "Performance issues"): `design/slim_assets.py`, 239 PNGs to
   webp, frontend 62 -> 43 MB.
Static Shift (same recipe, same tag) is evaluated against points 1-2 before its own resubmission.

| round | build | tags |
| :-- | :-- | :-- |
| 11-27 | v3 | animations |
| 12-03 | v10 | assets x2, animations x2, bar |
| 12-06 | v13 | assets, bar |
| 12-11 | v16 | animations x2, assets x2 |
| 12-16 | v19 | animations x2 |

## Sold to the Swan, 2026-12-27: "Poor animations" x2, "Low quality assets", "Poor bet UI bar"; "The line win animations are too simple and could be improved." (front v5; first submission, sent 12-26 20:42; locked until 2026-12-30 00:24 Taipei)

The comment names the line win; the other tags came without a word. Slow-motion films of v6 (same line win and bar as v5):

- **Line win:** three code-drawn strokes per line, all lines at once in 0.25-0.35 s, then nothing moved until everything left after 1 s.
  Five and more lines were a lattice of wires with loose ends. WIN on the bar stayed at $0.00 while the prices were up. The two
  earlier numeric gates (cast motion life, background life) were green and say nothing about this beat.
- **Bar (our reading, not the reviewer's words):** resting controls went half transparent, so the hall showed through; a white
  wedge in the corner of every readout plate read as a glitch; upright, the controls floated over the chairs without a console;
  BUY BONUS was a plain blue rectangle.
- **Assets (our reading):** the letters stood on the brightest cells of the board and all five premiums on one mint (C7 the wrong way round).

**Fix (front v7, published 12-28, not yet re-reviewed):**
1. A story per line instead of a stroke: a six-drawing swallow flies the line, pulls a painted silk ribbon (custom mesh, texture
   repeated by arc length, a wave running from the bird to the free end), the cells spring as she passes, feathers and tokens come
   loose, she hangs a price ticket on the end and leaves. Lines start 135 ms apart, the best one last; then all cells hop once.
2. Five and more lines stream past and are gone; one plaque adds the prices up as they come in, on the free side of the board.
3. WIN counts with every price that is hung, not after the show.
4. Length: one or two lines +0.1-0.2 s, four lines +0.5 s; 0.12 s was taken back from the dead time before the row push.
5. Bar: resting = solid under a shade; crested BUY sign; painted upright console; wedge removed; an arrow on BET.
6. Cells: letters on the dark of the board, each premium its own muted ground, recoloured from the painted cell (grain kept).

A bug this kind of show invites: drawing numbers computed from a clock that is still negative (`swSwallow-2`). `play.mjs`
prints missing sprite keys; films do not.
Gates: A36 (code-stroked pay lines FAIL), A37 (half transparent resting controls, INFO: approved games have them too).

| round | build | tags |
| :-- | :-- | :-- |
| 12-27 | v5 | animations x2, assets, bar |


## Here Be Snails, 2026-12-27: "Low quality assets" x2, "Poor animations" x2, no comment (front v2; first submission; locked until 2026-12-30 16:43:45 Taipei)

No word came with the tags, so all of this is our own reading: v2 filmed slowly next to Delft Tulips (approved, the same kind of
game: clusters, tumbles, 7 x 5). Every numeric gate was green on v2 (preflight 0 FAIL, motion life, B22 to B24).

What the approved one had and v2 did not:
- **A place.** v2's main game stood on an empty double page of parchment: 60 % of what shows beside the board had nothing drawn on it
  (approved games 0 to 33 %). The two feature scenes were full paintings, the page a player sees nine rounds out of ten was not.
- **A floor under the symbols.** Cells that had gone left one flat beige rectangle; Delft has a printed grid there.
- **Something that happens to each symbol.** A winning group vanished in one frame and one small bunch of it flew off. Delft bursts
  every cell.
- **A win you can see at once.** Every cell had its own double frame and black spikes; the other 30 cells went to 46 % opacity over
  beige, so the whole board turned to mud.
- **Drawing that keeps its shape.** The sword's act was warped between drawings that lean differently, and the blade bent into a hook.
- Beasts 75 to 100 px high, floating in the margin with nothing under their feet; a reaction to a losing spin one time in five.

**Fix (front v3, published 2026-12-28, not yet re-reviewed):** a garden with trees, a hedge and flowers behind the board; a printed floor; each symbol bursts
on its own cell, jumps off and flies its own arc with a short ink stroke; one outline round the whole group, the rest darkened but
solid (`DIM_ALPHA` 1); the sword is one rigid piece that swings, with a drawn slash; branches under the beasts' feet, the front row
larger, the one that is hit comes forward; landing cards no longer squash their paper; WIN counts from the burst on. The page behind
BIG WIN (the commonest of the five tiers) was bare as well: garden inside its ivy. Resting bar controls solid, as in Sold to the Swan v7.

Things that went wrong while fixing it:
- A busy garden right behind small figures hides them: trees and hedge are stepped 42 % back toward the sky there.
- What hangs from a ledge ends up behind the health bars. Wood and one leaf at each end is enough.
- The first outline was rectangles from code, which is exactly what A28 is about; the gate looks only into `SymbolWinAnim.svelte`
  and did not see it in `WinBursts.svelte`. It is now three tinted layers of a sheet with a drawn edge.
- Taking the vine from under the board dropped the moving background from 24.7 % to 16.5 % (B22 warns at 20): blossom now falls from
  the trees (23.6 %). Its first version faded in across the book's red edge, and single petals read as pebbles at 15 px. Start what
  falls inside the frame of the picture, and make half of it whole flowers.
- With every gate green the loading page still had a leaf cut off flat by our own compositing and three smudged ones. During play
  the board covers that part of the page. **After any change to a background, open the loading page and one 16:9 shot at 1:1.**
- A brush trail at 0.4 of a symbol's size turns a flight of swords into a flight of brooms: 0.2 and 1.5 long.

Gate: A38 (`check_bg_blank.py`, WARN: it cannot tell an empty page from a soft beach, so somebody has to look). **For every
unreleased game before it is sent in: film one ordinary win slowly next to an approved game of the same kind and list the
differences. The gates did not see any of the above.**

| round | build | tags |
| :-- | :-- | :-- |
| 12-27 | v2 | assets x2, animations x2 |
