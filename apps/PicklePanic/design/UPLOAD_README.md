# Pickle Panic — PUBLISHED 2026-11-20 00:36: front v21 (math v2 unchanged)

Hand-drawn frame acts (house rule C1b) for the seven premium / feature symbols: H1 burger pops apart, H2 hot dog squeezes, H3 rings tossed, H4 spears fan, W chomps, S bell dings, P lid flips. 8 drawings each (1 and 8 = the resting art), 42 files in frontend/assets/pickle/frames/ (4.4 MB; H2 H3 H4 W lossless, H1 S P q92). Played on a settled board (one cell at a time), at the start of a win, and as S / W / P land (P not in the free game: the collection is the beat there). Spec src/game/symbolFrameAct.ts, gate design/check_symbol_frames.mjs (in the build chain).

Pacing changes that come with it (all bounded by one act, about 0.5 s): the next free spin, the next autoplay / Space-hold round and the base-game collection wait until running landing / win acts have shown their last drawing. A round started by a press is never held back.

Verified on this staged build (isolated headless Chrome, design/qa/1119-symbol-frames/out/*_final, *_built3, *_passive3; scripts film.mjs + analyze.py): 390x844 whole bonus 34/34 acts 2..7; 1920x1080 whole bonus 34/34, win 13/13 (passive log), idle 25/25, Space-hold 20/20 over 4 rounds (turbo holds 0.7x); 0 ghost frames, every round reached end-round, no console errors. ship.sh all clean; preflight 1 FAIL (A3, the documented false positive on the sound-on icon) / 4 WARN (A1 no check_symbol_idle in the build chain; A5 steam and button art read as flat fill, by design; A9 internal identifiers named after the source game, none in the bundle; B6 cover background p10 = 23). Upload 45 files / 7.6 MB + 1 old bundle deleted, re-plan 0; math plan 7 unchanged.

Not verified: autoplay itself (the same code path as Space-hold, which was filmed), a real phone (GPU memory +36 MB of textures), turbo outside the Space-hold run. Open for Stone: acts from a top-row cell rise over the board frame (in portrait the rings reach the Cook's apron); in a win the rings cross the winning card above. Not submitted for review; Studio store art untouched. Backup of v20: _upload_backups/PicklePanic-frontend-v20-20261119. PLATFORM_RELEASE.json is the 11-02 record and was not regenerated.

---

# Pickle Panic — ankle correction candidate

The v13 ankle acceptance below is withdrawn. Current correction uses newly painted continuous thigh-to-shoe source and one weighted mesh per leg, on both characters. Bones, animation curves, physics and motion amplitude are unchanged; leg weights were rebuilt. Current evidence: design/qa/review_1101_ankles/. Platform store art updated: tile106674 / cover106675. Frontend correction published as v14 on 2026-11-02; math remains v2. Desktop1280×720 and portrait425×812 completed book74, payout330.4 and balance1329.4, no pageerrors. Source/build/stage hashes match; scratch replan0.

---

# Historical v13 release (character acceptance withdrawn)

Current release candidate: final cast source/atlas repairs, complete prize-jar rules and centred amount example. Original bones, animation curves and amplitude retained. MG torso/hand/scarf fragments, FG shoulder caps, both characters’ leg silhouettes and raised flex arms repaired. Buy cards, thumbnail FG and cover FG rebuilt from current source. Built-in imagegen source/provenance: design/source/review_1101/PROMPTS.md. Prior revisions are preserved as history below and are not current acceptance evidence.

Validation: production build + configured guards PASS (15 existing type diagnostics, no new errors); all 200000 books/LUT payout matches, RTP96.02/96.04/96.06%, max10000x; official self-check39 PASS /1 NEEDS A HUMAN /1 N/A. Thirteen motions per role,190 actual Pixi renders per role including joint extrema, source light/dark and alpha diffs reviewed. Desktop1280×720 and portrait425×812 complete natural feature book74 with330.4 payout and no pageerrors. Seven currencies, dynamic ladder, resume, low balance/Space hold, replay, social screens, invalid RGS and subcent .001 verified. Mute has positive audio sample then zero output. Evidence: design/qa/review_1101/SELF_CHECK.md and ACCEPTANCE.json.

Stage: /Users/stone/stake-engine/upload/PicklePanic/ (frontend, unchanged math, thumbnail BG/FG/provider logo, cover BG/FG). No offline stub. No ZIP. Studio publication completed: front v13 / unchanged math v2. Upload16 actions/5,691,823bytes, replan0 actions. Final result: PLATFORM_RELEASE.json. Platform thumbnail105451 and cover105453 were also updated through the Studio Media Editor using final staged foregrounds and verified as selected. The square/local layer package and platform 3:4/16:9 compositions share the same final source revision; platform title/placement are editor compositions, not byte-identical PNG exports. Closed approval is not reopened or changed. Studio publishing does not mean Engine certification or casino release.

Remaining manual scope: Engine originality/rating, real RGS session, physical older Android/iOS and audible headset checks. None is represented by an offline mock test.

---

2026-10-18 latest repair: F–H implemented and verified (quiet tile, 894x200 phone tickets, narrow bottom-anchored rays). Print theme now maps base_ticker to the actual ticket sprite. H4 middle spear rotates independently +/-0.22 rad. Steam 1/5/6 soft: 20.7/20.8/29.9%; FG wall peak local contrast: 5.31%; tile inner luminance range: 5.04%. Nine UI/steam style gates pass. Production build passes with 15 existing type diagnostics, no new errors; review tags: 0 FAIL / 8 WARN (7 retired assets and existing portrait sizing reminder). Alpha/atlas audits pass. Local MG/FG, 375x812 tickets, EPIC/MAX and H4 book preview inspected with no observed console errors. Evidence: design/qa/review_1018/. Originals and exact prompts: design/source/review_1018/prompts_full.json. Package: /Users/stone/stake-engine/upload/PicklePanic/, including current 10/17 cover and thumbnail. Math unchanged. Platform NOT updated. Three-unfamiliar-human H4 recognition and real platform/touch-device checks remain outstanding.

Earlier audit/history below is superseded by the repair results above.

Latest local package: 2026-10-17 A–E art revision. H4 now has three independently animated parallel blunt-cut spears in a paper boat; female chef wears a tomato-red high-neck sleeveless chef vest in every runtime illustration and the cover; door panels/hardware/steam are re-inked with a large cast-iron badge; the board uses an olive/plum enamel casing with the original transparent opening; both backgrounds have faint wall details, with background-motion masks regenerated against the final plates. Thumbnail remains the existing single male boss, so it needs no clothing change; the staged cover foreground is updated. All selected imagegen originals, condensed prompts and before-images are retained under design/source/review_1017_ae/. This A–E revision has NOT been uploaded, published or submitted on the platform. Math unchanged.

Validation: production build and asset/audio/reference/social/type-baseline/mesh guards pass (15 existing type diagnostics, no new errors); H4 colors95 74, soft 37.1%, palette fit 61.9%; original frame alpha preserved pixel-for-pixel; cast underlay L/R 0%; desktop and 390×844 / 320×568 local book preview inspected with no browser errors. The three-new-viewer H4 recognition survey and real platform/touch-device verification remain human checks. Evidence: design/qa/review_1017_ae/.

Release staging: /Users/stone/stake-engine/upload/PicklePanic/ (2026-10-13).

- frontend/: static game, original pickle assets and licensed fonts. No offline server stub.
- math/: 100,000 base, 50,000 bonus and 50,000 superbonus books, matching LUTs and index.json.
- thumbnail/: 1024×1024 BG, transparent single pickle boss FG, separate Silverstars provider logo.
- cover/: 1920×1080 BG and transparent cast FG. Separate overlay-safe layers.

5×4, 1,024 ways. Every Cook collects all Pickle Jars at ×1. In Free Spins, meter 4/8/12 adds 10 spins per newly reached stage and replaces all 10/J/Q symbols respectively on later spins. Three/four/five Scatters award 10/12/15 spins. No free-spin Scatter retrigger. Diner Service costs 100× and opens at meter 0; Extra Dill costs 150× and opens at meter 4 with 10 already replaced, without extra opening spins. Both buys start with 10 spins. RTP: base 96.02%, Diner Service 96.04%, Extra Dill 96.06%; max win 10,000× BASE bet.

User-approved rugged underground American sci-fi comic. Two different original pickle characters, own #7 cast rigs, new food and jar symbols, cool fermentation-station backgrounds, new transitions, UI and original synthesized sound (v2, 2026-10-14). Original raster sources, prompts, measured cuts and export scripts remain in the app design directory.

All 200,000 published books match their LUT payouts. Existing 15 type-check baseline issues remain; the build introduces no new errors. Local preview checks and remaining integration limitations are documented in /Users/stone/stake-engine/docs/handoff/PicklePanic.md.

Store BG luminance: thumbnail mean 155.7, cover mean 145.0; dark fractions 12.5% / 12.3%. Low p10 is deliberate solid comic ink, visually checked with both composites.

2026-10-13 21:4x review pass (code only, no math, no new thumbnail/cover requested): larger symbol plates and food, jar value fitted to the label, duplicate top-right title removed, FS counter clear of the title, Scatter on the intro card, cast + jars on the buy cards, ringing bells on the FS intro, portrait cast waist-up behind the housing, cast steps back for throw/cheer so no motion touches the board, mipmapped cast atlases, portrait FS label no longer over Balance. New art/audio is requested in design/ART_REQUEST_2026-10-13.md (not yet delivered).

2026-10-14 sound v2 (design/generate_pickle_audio_v2.py + generate_pickle_music.py, brief design/ART_REQUEST_2026-10-13.md §S): every cue rebuilt from physical models (service bells, glass jars, steel trays, blast door, steam), 48 kHz stereo, BS.1770 loudness-matched, no two files identical (design/audio_v2_report.json). Main score 61 s in 2 stems, free-spin score 64 s in 3 stems layered by the Cook meter (AAC, seamless Web Audio loops); five big-win fanfares cut to their presentation lengths with music ducking; separate voices for both characters. Template sounds.wav reduced to 0.1 s of silence.

2026-10-14 production v2 (design/ART_REQUEST_2026-10-13.md A–I, sources and prompts in design/source/production_v2/): drawn royals; five distinct big-win objects with animated debris; hand-drawn UI set (Spin 4 states, buttons, Buy Bonus, 13 icons); blast-door transition with wheels, latch, steam; layered symbols with land/win performances; new free-spin background; drawn logo; four new motions per character (reach-clamped off the board); ink/paper/brine FX. Sound reworked again: main score 3 stems, character voices from CC0 human recordings (provenance in design/source/production_v2/voice_sources/LICENSES.md). 46 unreferenced intermediate images moved to design/_runtime_unused_20261014 so they do not ship.

2026-10-15 background motion (src/components/BackgroundFx.svelte, cut-outs from design/build_bg_fx.py; nothing newly painted): free spins — the brine gush flows (displacement over its own cut-out), drops swell, fall, splash and ripple the puddle; base game — bubbles rise inside the two fermentation tanks, sky stars glint. Flat inks, hard edges, no glow.

2026-10-15 UI: Buy Bonus label centred on the hanging sign's paper (offset + size 0.44); bet bar end-cap rivets painted out (original kept as design/source/production_v2/ui_bar_v2_with_rivets_backup.png) and the menu/turbo buttons enlarged 1.4x in landscape so they sit on the caps.

Platform: math v1 + front v1 published 2026-10-15 00:35 via stakecli; this UI update is published as the next front version. No ZIP files were requested or produced.


2026-10-21 chef revision: fuller red-vest FG chef, waist indentation removed; synchronized rig/atlas, buy card, animated cut-in, MAX plaque layers and cover foreground. Existing single-boss thumbnail included. See design/ART_REQUEST_2026-10-21.md and design/qa/review_1021/. Local staged package only; platform NOT updated.


2026-11-02 Neon spin update: published frontend v15, math v2 retained. See RELEASE-RECEIPT-20261102-neon.json.

2026-11-07 UI update: bar cap rule removed (black line), cap ghost discs cleaned, all bar icons re-inked in the relish/ink style. Frontend only; math v2 retained.

2026-11-10 Bet bar v3: the connected console (jar buy tile, menu, BALANCE/WIN, BET box, steppers, Spin, Auto Spin over Turbo) in the game's print dress; board and cast re-placed for the room it leaves on every screen; rules page controls guide rewritten for it. Frontend only; math v2 retained.

2026-11-18 review fixes (rejected 4.3/9: low quality assets, poor animations, bad sound design): winning symbols pop out on their whole paper card with running beads and ink shards, small-win amounts on the painted order ticket instead of over the art; the cook cheers on wins of 2x and up (also in free spins) and keeps celebrating, fully lit, through a big win; big-win plaques sway, bob and catch a light sweep; intro and free-spin cards keep moving while they wait; loading scrim covers every aspect. Backgrounds: drawn hanging lamps, kitchen clock with ticking hands, a flying saucer through the space windows, wall fan, drawn steam and slime-drip loops, and new 9:16 portrait plates for both scenes. Reel start: no more empty cells (symbols half inside the window were culled). Game Info redesigned (feature cards, symbols on their paper cards, large pay figures, illustrated rules). Sound rebuilt (v3, design/generate_pickle_audio_v3.py + generate_pickle_music_v3.py): one key family across scores and cues, a win ladder that climbs without clipping, audible reel-stop pitch steps, medium wins now voiced, all one-shots on Web Audio (mute works on iOS). Frontend only; math v2 retained.

Platform 2026-11-19: front v19 published (math v2 unchanged; v18 superseded the same night); approval closed, not resubmitted.

2026-11-19 self-check fixes (official self-check 38 PASS / 0 FAIL, design/ENGINE_SELF_CHECK_20261119.md): pressing Spin while the last win is replaying no longer drags the lit Wild down and out under the board frame; settings, insufficient-balance notice, autoplay notice and error card now wear the game's paper ticket (cream stock, ink edge, red knobs) instead of the platform's grey panel; pop-out S (400×225) bet list keeps DONE in view with four amounts a row, the buy confirmation puts cost and CONFIRM side by side at the foot; landscape phones (≤440 px tall) see the whole BUY button. Frontend only; math v2 retained.

Platform 2026-11-19: front v20 published (5 up / 3 del, re-plan 0; math re-plan 0 = v2 unchanged); approval closed, not resubmitted.
