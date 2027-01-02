# Lumina SFX in Fang Frenzy (audio v3, 2026-11-28)

Rendered with `wp/library/sounds/lumina-sfx/scripts/remix.mjs` (Lumina Open Game Audio License 1.0: shipping rendered
sounds inside the game is allowed, no attribution required; redistributing the recipe library or a batch of renders as
a sound pack is not). Renders live in `design/source/fang_audio_v3/lumina/`; every game file that uses one is listed in
`design/source/fang_audio_v3/LICENSES.json` with license `LuminaOGAL-1.0`.

| render | recipe | settings | used in |
|---|---|---|---|
| fang-thunder | close-lightning-thunder | pitchShift -2, cavern 0.35 | bigwin_hit, win_max, fg_intro, tomb_rumble |
| fang-wind | howling-wind-loop | pitchShift -3, hallway 0.3 | BGM bed, fg_intro, sun_wait_loop |
| fang-coffin-creak | cupboard-door-creak | pitchShift -4, cavern 0.25 | fg_trigger |
| fang-chain | chain-rattle-short | pitchShift -2, hallway 0.2 | spin, bigwin_hit |
| fang-chain-pull | chain-pulled-slowly-through-a-ring | pitchShift -1, hallway 0.25 | scarab_rise, sun_start, tomb_rumble |
| fang-wings | crow-leaves-a-fence-post | hallway 0.15 | bat cues, cape sweeps, Count foley |
| fang-reveal | clean-title-reveal-with-soft-hit | pitchShift -3, cavern 0.3 | sun_show, win_panel |
| fang-glass-reveal | glass-edge-panel-reveal | pitchShift -2, cavern 0.3 | sun_show, sun_levelup |
| fang-chime | quest-completed-chime | pitchShift -5, cavern 0.3 | moon voice stingers |

## 2026-11-29: symbol acts, the Count, the hall

| render | recipe | settings | used in |
|---|---|---|---|
| fang-hinge | old-gate-hinge-oiled-turn | pitchShift -3, hallway 0.2 | act_h1 (coffin lid) |
| fang-drips | greenhouse-drips-loop | hallway 0.2 | act_h2 (slurp, blood drops) |
| fang-squelch | mud-squelch-footstep | pitchShift +4, dry | act_h3 (cloves pop) |
| fang-stink | plasma-vent-hiss | pitchShift -5, hallway 0.15 | act_h3 (the stink) |
| fang-flap | duck-flapping-after-a-bath | pitchShift +2, hallway 0.15 | act_h4, count_bats |
| fang-swarm | sparrows-startle-out-of-ivy | pitchShift -2, cavern 0.25 | act_w (bats burst) |
| fang-swarm2 | ducks-scatter-from-a-reed-bed | pitchShift -1, cavern 0.25 | count_bats |
| fang-hiss | cat-hisses-and-springs-away | pitchShift -6, hallway 0.2 | count_hiss |
| fang-rain | rain-on-window-loop | hallway 0.2 | amb_bed |
| fang-hearth | hearth-fire-behind-an-iron-grate-low-simmer-loop | hallway 0.2 | amb_bed |
| fang-owl | owl-double-hoot | outdoor_open 0.35 | amb_owl |
| fang-wolf | wolf-howl-behind-the-treeline | pitchShift -1, outdoor_open 0.4 | amb_wolf |
| fang-far-thunder | distant-rolling-thunder | pitchShift -1, outdoor_open 0.3 | amb_thunder |
| fang-raven | raven-caw | pitchShift -3, cavern 0.4 | amb_raven |
| fang-steps-above | wood-planks-slow-stalking-approach | pitchShift -2, hallway 0.45 (low-passed 900 Hz in build) | amb_steps |
| fang-door-far | room-door-slam | pitchShift -4, cavern 0.55 (low-passed 1.4 kHz in build) | amb_door |
| fang-beam-creak | barn-timber-creak | pitchShift -3, hallway 0.35 | amb_creak |
| fang-heartbeat | low-health-heartbeat-loop | pitchShift -2, small_room 0.15 | amb_heart |

Kenney (CC0, kenney.nl) files used the same day, copied into `design/source/fang_audio_v3/raw/`: impact-sounds
impactWood_heavy_002 / impactWood_light_001, _003 / impactGlass_light_002, _004; rpg-audio cloth1, cloth3, clothBelt2;
casino-audio chips-stack-3, chip-lay-2, chips-collide-2. All pitched, layered and EQ'd per the sound-library rules.

<!-- BEGIN BLOOM AUDIO -->
## Lumina SFX in Midnight Bloom

Midnight Bloom uses two edited Lumina SFX recipes from the local 1.5.0 studio (commit `9ee6301`) under the Lumina Open Game Audio License 1.0. All other Lumina contributions are individual CC0 source-recording excerpts from the local catalogue. Source hashes and credits appear in SOURCES.json and LICENSES.json.

| Source | Recipe | Edit |
|---|---|---|
| silk | `silk-swipe-right` | Dry render, trimmed, filtered and mixed with recordings |
| cork | `bottle-cork-pull` | Dry render, trimmed, filtered and mixed with recordings |

<!-- END BLOOM AUDIO -->
