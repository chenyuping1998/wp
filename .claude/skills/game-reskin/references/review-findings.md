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
