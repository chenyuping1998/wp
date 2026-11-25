# New art in the app (2026-11-14, 01:35) — replaces the interim list in FRONTEND_BRIEF_1114.md

All under `static/assets/sprites/bountyBlade/`. Sizes and sheet positions: `manifest_1114.json`.
Everything here is final picked art (our own). Use it in place of grey interim panels. Pictures of
all cut pieces: `new-games/bounty-blade/art/2026-11-14-full-order/review/cut_hud.jpg`, `cut_fx.jpg`,
`cut_scene.jpg`, `slash_stage.jpg`.

## Symbols
`symbols/H2.png` (straw hat), `H3.png` (sake flask), `H5.png` (koban coins), `KILL.png` (SLASH) are
now real art, 384 px like the others. No interim symbol is left.

## VOLLEY reel — `volley/` + `src/game/volleyTimeline.ts`
Three pixi spritesheets: `volley_in` (8 drawings today, 15 later: read the count from the sheet),
`throw_right`, `throw_left` (4 drawings each; drawing 0 = ready stance in both). Frames
`<action>_00..`, each with `anchor` (middle of the base of the body); `meta.scale` 1.72 already
gives the game size (standing figure about 441 px at 1x in the 735 px reel). Timing, hold tables,
hand positions for the blade, stage numbers: `volleyTimeline.ts`. Blade sprite `fx/kunai_side.png`
(points right; rotate toward the target cell), burst `fx/impact_star.png` + `fx/splinter_0..5.png`.
Backdrop of the expanded reel: same treatment as the DUEL reel halves. The multiplier sits on
`hud/tag_plate.png`, never on the figure.

## SLASH reel — `slash/` + `src/game/slashTimeline.ts`
`room.jpg`, `door_left.png`, `door_right.png`, `ronin_back_wait.png`, `ronin_back_cut.png`,
`boss_calm.png`, `boss_startled.png`, `boss_beaten.png`. Staging and beats: `slashTimeline.ts`;
the picture `slash_stage.jpg` shows five moments of one reel at these numbers.

## Scene (three scenes, each: `00_base.jpg` 1920x1080 + cut objects to animate)
- `scene/mg/` (town street, day): `cloth_00..05` (banners, noren: sway), `lights_00..07` (lanterns
  swing, wind chime, clouds drift), `leaves_00..17` (bamboo sprigs sway, single leaves fall,
  sparrows 01-03 fly across now and then).
- `scene/fg/` (bamboo grove, moon): `sky_00..16` (moon, clouds drift, fireflies = the yellow dots:
  wander and pulse), `grove_00..18` (bamboo stalks and leaf fans sway, stone lantern, rope, leaves fall).
- `scene/sfg/` (the boss's gate, dusk): `cloth_00..06` (red banners, noren, lanterns), `air_00..17`
  (mist bands drift, crows 01/06 fly, 12 sits, braziers 02/03 flicker, maple leaves fall).
Objects have no baked position: place them where they read well against the base (banners and
lanterns hang from the top edge or stand at the sides, never over the board), record the layout
in one table per scene. Every scene must have at least three things moving on their own.

## HUD
- `hud/board_frame_1120x735.png`: the board frame baked for the 1120x735 board at 1.5x (draw at
  scale 1/1.5; the opening rectangle is in the manifest). `hud/board_frame.png` is the raw drawing.
- `hud/logo.png` (1368x885).
- Bar dress: `bar_plate.png`, `spin_plate.png` (red disc), `button_disc.png` (indigo disc),
  `tag_plate.png` (label plate), icons `icon_autoSpin`, `icon_turbo`, `icon_increase`,
  `icon_decrease`, `icon_menu`, `icon_menuExit`, `icon_info`, `icon_payTable`, `icon_settings`,
  `icon_soundOn`, `icon_soundOff`, `icon_kunai` (256 px, paper white with ink contour). Hover lights
  the plate itself (brighter tint / gold rim), never a white box.
- Buy menu: `buy_plate.png`, `buy_plate_lit.png` (hover / selected), `buy_icon_fg.png`,
  `buy_icon_sfg.png`.
- Panels: `panel.png` (free-game intro / outro / unlock panels; text goes on the paper area),
  `win_title_plate.png` (hanging wooden title plate), `fs_counter.png` (free-spin counter tag),
  `scroll_panel.png` (hanging scroll: SLASH SPIN reward panel).
- SLASH SPIN meter: `meter_holder.png` (six slots), `meter_pip_unlit.png`, `meter_pip_lit.png`
  (a kunai per slot; lit = with the red tassel).
- Big win backgrounds 1920x1080: `win_big_bg.jpg`, `win_super_bg.jpg`, `win_mega_bg.jpg`; people
  for them in `people/`: BIG = `fox.png`, SUPER = `butcher.png`, MEGA = `boss.png` (wanted posters
  `poster_fox.png`, `poster_butcher.png`, `poster_boss.png` for the torn-paper change between levels;
  `fx/paper_tear_0..2.png` are tear edges).
- Effects: `fx/flame_0..7.png` (200x300, an 8-drawing loop at 12 drawings a second: flame frames of
  the scatter tease, VOLLEY reel, score preview and the SLASH SPIN flame line are rows of these),
  `fx/leaf_0..4.png`, `fx/petal_0..4.png` (pink: tint toward rice paper #f2e8d5 if used).

## Side cast (not rigged yet: stills only)
Both stand on the RIGHT of the board, facing it: `people/ronin.png` (base game) as drawn, `people/kunoichi.png` (free games) mirrored (she looks right in the picture).
Until they are rigged show the still with a slow breathing scale (period 2 s, 0.6 %), facing the
board, never overlapping it. Numbers never sit on these pictures.
