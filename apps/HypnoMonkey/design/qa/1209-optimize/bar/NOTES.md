# 12-09 下注列重排（相撲猴／Hairpin v14 版型）— notes

Dev build only (`hypno-dev`, port 3047, `?mock=1`). No production build, no ship.sh, no packaging gates run.

## Layout

- **Landscape:** an upright BUY BONUS sign (two lines, BUY / BONUS) stands left of one full-width console. Along the console: menu · BALANCE · WIN · − · BET · + · Spin · Auto Spin · Turbo. The console is centred on the screen (it was the whole group before); it moves only to keep 12 px off a screen edge.
- **Portrait:**
  - top: WIN
  - middle row: menu · Auto Spin · − · Spin · + · Turbo · BUY sign
  - bottom: BALANCE · BET
- **Free spins:** the sign and − / + are hidden.
  - Landscape: BET takes their room.
  - Portrait: menu, Auto Spin, Spin and Turbo close up round Spin.
- **Replay:** the replay card's six rows sit on one plate as a 3 × 2 grid, with menu and Turbo beside it.
  - Landscape: Turbo moves into Auto Spin's slot.
  - Portrait, with no replay button: menu and Turbo stand side by side in the middle.
- **WIN** is always shown (it reads $0.00 between wins). While a win shows, it is drawn on the lit plate with a gold figure.
- **Hover and press** swap in the lit drawing at the same place and size. Nothing turns grey or white.

## Files changed

| File | Change |
|---|---|
| `src/components/ui/MummyBar.svelte` | The face is rewritten. Kept: every 12-07 fix (touch circles cut flat at the midline, Space dead while the menu is open, `bar:*` labels), turbo 2, the insufficient-balance press, Esc, the opaque panels, the drawn speaker and ∞, `inlineBetAnchor`, `barFade`, the replay grid, and `barFootprint`. |
| `src/components/ui/mummyBarGeometry.ts` | Rewritten with modes base / fg / replay. `barGroup` now centres the console. `barShapes` returns `{buy, rects, discs}` from the base layout. `propsAnchor(canvas, box, figureHeight)` is new. `AUTO_ROUNDS` is new. |
| `src/components/ui/BarSlice.svelte` | **New.** A nine-slice sprite that supports the kit's `pad`. |
| `src/components/ui/BarIcon.svelte` | Rewritten. The rules page's icons are the kit PNGs with the bar's marks drawn on them. |
| `src/components/ui/ModalGameRules.svelte` | The controls section only. It is now in 16 languages and RTL for ar. The rest of the page is unchanged and still English. |
| `src/game/barKit.ts` | **New.** The single kit table. |
| `src/game/rulesControls.ts` | **New.** Controls text in 16 languages. |
| `src/game/twoLines.ts` | **New.** Copied from Hairpin. |
| `src/game/assets.ts` | One import, plus `...barKitAssets`. |
| `src/game/stageLayout.ts` | 3 lines: `bar.rects`, and `propsAnchor(…, FIGURE_HEIGHT*unit)`. |
| `src/game/uiTheme.ts` | Comments only. `barHeight` stays 190, so the base board and the cast's base scale do not move. |
| `design/check_assets.mjs` | Also scans `src/game/barKit.ts`. |
| `design/ui_shots.json` | Click points re-measured for buy, menu, rules, pay table, settings, autoplay and bet menu. Every point was checked in the dev build: each opens the right modal or panel. The 1000x452 `confirm` click missed BUY FEATURE and was moved; the 1440 and 390 confirm points were checked and still hit. |
| `static/assets/sprites/hypnoUi/bar_kit/readout_plate_lit.png` | **New** placeholder: `fs_counter_panel.png` brightened and warmed, same frame. |

Backups of every changed file from before the work are in `pre/*.orig`. The before stage values are in `pre/stage_before.json`, the after values in `stage_after.json`.

## The kit table: `src/game/barKit.ts`

To swap in the painted kit, drop the PNGs in and edit only this table. No other file names a bar texture.

| slot | key | placeholder file | size | pad (l r t b) | nine-slice (l r t b) | other |
|---|---|---|---|---|---|---|
| console | hmBarConsole | hypnoUi/bar_strip.png | 1600×200 | 0 0 12 10 | 88 88 40 36 | Drawn 142 units tall (k = 142/178), stretched horizontally only. |
| plate | hmBarPlate | hypnoUi/fs_counter_panel.png | 512×320 | 7 6 52 54 | 64 64 88 98 | Text field (l r t b) 57 57 85 94. |
| plateLit | hmBarPlateLit | hypnoUi/bar_kit/readout_plate_lit.png | 512×320 | same | same | Shown for WIN while a win shows, and for BET on hover or press. |
| round / roundLit | hmBarRound / hmBarRoundLit | button_disc.png / button_disc_on.png | 256×256 | 0 | — | `face` 0.5 (face diameter ÷ texture width); icons are sized from it. |
| spin / spinLit | hmBarSpin / hmBarSpinLit | the same two disc files | 256×256 | 0 | — | `face` 0.5. Spin has no placeholder of its own yet. |
| buy / buyLit | hmBarBuy / hmBarBuyLit | buybonus_plate.png / _lit | 640×640 | 8 8 4 16 | — | `label` band x .175, y .40, w .6375, h .25 (fractions of the texture). `lines` 2. `drawsIcon` false. `width` 212 wide / 150 tall. |
| icons | — | null for every icon | — | — | — | menu, menuClose, minus, plus, auto, turbo and spin are drawn as vectors. Give one `{ key, src }` (a square PNG, the mark across about 0.78 of it) to use a painted icon: `barKitAssets` registers it and it is drawn across the face. |
| colors | — | — | — | — | — | Caption, figure, win figure, icon (normal, lit, muted), turbo-on face and bolt, buy label, and the pop-up panel colours. |

### Shapes each slot is drawn at (bar units; 1920×1080 = 1 px per unit)

- **Console:** 142 tall. Landscape width ≈ 1460. End caps take `slice.l` and `slice.r` × k.
- **Plate:**
  - Landscape: 110 tall. BALANCE 272, WIN 200 and BET 190 wide; in free spins BET is 366 wide.
  - Portrait: 120 tall. BALANCE and BET 512 wide, WIN 460 wide.
  - Replay: landscape 154 × ≈600; portrait 200 × 1040.
  - So the frame must survive nine-slicing from about 1.7 : 1 to 5.2 : 1. The corners (the slice margins) must hold every ornament that must not stretch.
- **Round buttons:** 80 across in landscape, 120 in portrait. **Spin:** 160 across in landscape, 168 in portrait.
- **Buy sign:** 212 wide in landscape and 150 in portrait. Its height follows the PNG's opaque aspect (≈ 1 : 1 today).
  - The BUY label at 1000×452 measures 8.79 px against a minimum of 8. The margin is thin: a painted sign whose label window is shorter than about 25 % of the sign's height fails D10. Either keep the window at least that tall, or raise `width.wide`.
- **Lit drawings** must be the same pixel size as their normal drawing. They are drawn texel for texel in the same place.

## Measured (dev build, en / USD, at rest)

Text size is measured the way `bar_audit.mjs` measures it: font size × world scale × 0.7, in CSS px.

| size | caption | figure | BUY label | D10 minimum |
|---|---|---|---|---|
| 1920×1080 | 21.0 | 30.8 | 21.0 | 19 / 19 / 19 |
| 1440×900 | 15.75 | 23.1 | 15.75 | — |
| 1024×768 | 11.2 | 16.43 | 11.2 | — |
| 1000×452 | 8.79 | 12.89 | 8.79 | 8 / 8 / 8 |
| 390×844 | 9.10 | 13.65 | 5.37 | 8.5 / 8.5 / 4 |

**Board grow, before → after:**

| size | before | after |
|---|---|---|
| 390×844 | 1.338 | 1.338 |
| 1000×452 | 1.342 | 1.399 |
| 1440×900 | 1.363 | 1.414 |
| 1920×1080 | 1.193 | 1.244 |
| 1024×768 | 1.45 | 1.45 |

The cast's `k` is 1 at every size. Captures: `before_*.png`, `after_*.png`, `compare_landscape.jpg`, `compare_390x844.jpg`.

**Other states captured:**

| state | files |
|---|---|
| Hover: rest (top row) vs lit (bottom row), every control | `hover_1920.png`, `hover_1000x452_x2.png` (enlarged 2×) |
| Win: WIN plate lit | `win_end_1920x1080.png` |
| Autoplay running: counter on Spin; buy, ± and auto dimmed | `auto_1920x1080.png` |
| Panels | `menu_*.png`, `autopanel_*.png` |
| Free spins | `fg_1920x1080.png`, `fg_1000x452.png`, `fg_390x844.png` |
| Long amounts: 9-digit balance, 5-digit win (MXN) | `fit_1920x1080.png`, `fit_1000x452.png`, `fit_390x844.png` |
| Replay | `replay_during_*` and `replay_after_*` at 1000×452, 1440×900 and 390×844 |
| Turbo 2: two bolts | `turbo2_390x844_bar.png` |
| Bar in other languages | `lang_*_bar.png` (de, ar, ja, fi) |

**Checks run in the dev build:**

- **Hit test,** done the way `bar_checks.mjs` `hits` does it (points at 0.3–0.7 between the two controls' origins; the origin is the disc centre):
  - At 1000×452 and 1440×900: auto, auto, auto | turbo, turbo, turbo.
  - At 390×844, auto and turbo are not neighbours (−, Spin and + stand between them), so the points land on minus, spin and plus, never on the wrong one of the two.
  - Portrait replay, menu → turbo (now neighbours): menu ×5, a gap, turbo ×5.
- **Touch** (`pointerType` touch, at 390×844), each control's effect:

  | control | effect |
  |---|---|
  | + / − | step the bet 1 → 2 → 1 |
  | turbo | cycles 1 → 2 → off |
  | menu | opens and closes |
  | auto | panel opens and closes |
  | BET | opens betAmountMenu |
  | sign | opens buyBonus |

- **Space:** with the menu open no round starts. Positive control: the same synthetic keydown with the menu closed did start a round (balance 1000 → 999.9).
- **Long amounts** (`balanceAmount` 12,345.67, then 399,400,000 with a 12,345.68 win, MXN):
  - The plates widen and re-share the row. − slides with BET and still hits as itself, and the figures stay inside their fields.
  - Captions do not shrink. The figures shrink together to one size: 19.58 px at 1920 (minimum 19) and 8.19 at 1000×452 (minimum 8). At 390×844 they stay 13.65.
  - In portrait the WIN plate does not widen (111–279), so it does not reach the balloons.
- **Social mode** (`social=true`): the controls guide (3,150 characters) contains none of `check_social_words`' restricted words, which that gate does not scan in `rulesControls.ts`. The bar reads PLAY / BONUS, BALANCE, WIN and AMOUNT.
- **Rounds:** a base win round and an autoplay run into free spins both went back to idle, and replays ran to idle at both sizes. The console stayed clean in every check.

**Read-only gates:**

| gate | result |
|---|---|
| `check_undefined_refs` | OK |
| `check_social_words` | OK |
| `check_assets` | OK, 170 paths (it was 180 earlier today; the main session's audio manifest changed at 17:13) |
| `check_string_literals` | OK, 562 names, after fixing a comment of mine that quoted a dollar sign (see below) |
| `check_font_coverage` | exit 1 |

- **`check_string_literals`:** my comment's quoted dollar sign made the gate's own regex loop until Node ran out of heap. That is a gate bug: a quoted `$` anywhere in `src` will hang it.
- **`check_font_coverage`:** it reads the i18n catalogues, `Game.svelte` and `MedusaThrow.svelte`. I changed none of them, so this failure is not from this work.

## Not verified

- **Gates I did not run** (the owner runs them): `bar_audit.mjs`, `bar_checks.mjs`, `package_ui_shots.mjs`, preflight, and any production or packaged build. The text sizes above use bar_audit's formula in the dev build, not the gate itself.
- **Real devices:** only synthetic pointer events in a desktop browser. No phone, and no physical touch.
- **Autoplay** was run in landscape only. **Hover** was captured at 1920 and 1000×452 only.
- **The console sits slightly right of centre** where the BUY sign forces the 12 px edge clamp: centre 962 against 960 at 1920, 725 against 720 at 1440×900, and 518.5 against 512 at 1024×768. To centre it, about 13 units would have to come out of the sign gap or the console gaps.
- **Landscape replay:** the 154-unit plate is taller than the 142-unit console, so its frame covers the console's top and bottom rails (`replay_after_1440x900.png`). It reads as a panel set into the console; judge it again once the kit is painted.
- **Replay row text** is small, with no gate threshold for it: at 1000×452 the captions are 5.95 px and the values 8.32 px. At 390×844 they are 6.66 and 9.33.
- **Translations** of the controls guide are not reviewed by a native speaker. The texts are adapted from Hairpin v14 with Hypno's own sentences added. The rest of the rules page is still English only.
- **Bet menu** (`InlineBetMenu`, not changed here) opens at the top left of the BET plate at 1000×452, over the board.
- **Placeholder art:**
  - Hover on the small round buttons is subtle (`button_disc_on.png` versus `button_disc.png`, plus a gold mark).
  - Spin uses the small-button disc drawn large.
- **The board now grows a little** in landscape and its frame sits closer to the console: at 1440×900 the frame is about 40 px above the console top. The cast stays clear according to `stageLayout`. I checked the 16:10, 4:3 and 16:9 screenshots by eye only.
