# What review actually raises — fix these before submitting, not after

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
`wp-alchemy/packages/utils-shared/amount.ts`; every other tree still has the old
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
dragon behind them): `wp-dragon/apps/DragonTide/design/logo_pearlstorm/build_logo_pearlstorm.py`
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
(`new-games/wild-alchemy/qa/qa1117_replay.mjs --size 400x225`).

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
+ CDP, `new-games/sea-dragon/qa-1112/drive.mjs` `film:` step, contact sheets)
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

Tags: Poor animations x3, Low quality assets x2, Bad sound design, Poor bet UI bar. Comments: "background too static", "character animations could be improved" (x2), "symbol win animations could be improved", "board/symbol animations", "AI generated sound effects". The game is Pearl Storm's machine and code (including Pearl's own post-review animation fixes, 903f2371) with new art, cast and audio; Pearl Storm is live. Filmed both staged builds with the same books (`new-games/obsidian-sun/qa-1119-review/tools/film.mjs`, `motion_map.py`; diagnosis `診斷_1119.jpg`).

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
