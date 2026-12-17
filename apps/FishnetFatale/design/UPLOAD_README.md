# Fishnet Fatale (platform slug fishnet-fatale; team silver-stars)

發行範圍：Only on Stake

**Platform now (2026-12-18 00:3x): PUBLISHED front v13 + math v2** (re-plan 0; not submitted). v13 = v12 with a bigger board and cast (Stone 12-17「fishnet的人物跟盤面有點小」): the landscape board was held back by a reach constant carried over from the template (the sun priest's staff swing) and the figure stood off the frame by its widest act; src/game/castPlacement.ts now measures this cast's own ink. At 1440x900 the frame is 610 -> 646 px wide (+6%), the headliner 430 -> ~520 px tall (+21%, sized at 1.12 board heights because a third of her ink box is feathers), the singer grows with the board (+6%); portrait figure 0.36 -> 0.42 (+17%). No act touches the frame (max-reach frames checked at 1440x900 and 1024x768, MG and FG). Commit 5942ab0f; B18b review reused (evidence identical, 0 pending); preflight 0 FAIL / same 4 WARN; B16/B17/D9 OK; matrix recorded at 8 sizes. Upload: bundle + index.html + version.json (old bundle deleted). Before/after: new-games/fishnet-fatale/qa/1217-size/. Use v13 for submission; the submission text in new-games/fishnet-fatale/submission/ still applies.

v12 (2026-12-17 15:4x) = v11 plus one keyboard fix ported from Static Shift's official self-check ([171]/[222]): Shift+↑/↓ (bet), Shift+B/F (buy) and Shift+A (autoplay) only act on the bare board — not with a panel open and not in a replay (this game plays a replay on its own bar without setting the replay flag, so the replay URL mode counts as a replay too). Evidence new-games/hairpin-heat/qa/shortcut-1217/. v11 (12-17 01:xx) = the pre-submission self-check fixes and the 72 -> 55 MB slimming (new-games/fishnet-fatale/qa/1216-selfcheck/REPORT.md).

Platform state 2026-12-16: the platform HAS been updated. PUBLISHED math v2 + front v10 (front v4 = the AI-feel
audit fixes, v5 = uncut free-spins panels and the portrait intro card 3 value, v6 = low symbols lifted into the palette,
v7 = the Scatter reads at a glance (SCATTER word centred, hot-pink neon plate) and smoother hand-drawn cast acts
(63 extra in-betweens, 50-100 ms holds), v8 = a see-through hole closed on the singer's glove wrist in two
cheer drawings, v9 = flat painted cards on the board, a small hand-drawn act every spin and a win warm-up,
v10 = both cast with a fuller bust (costume still fully covers it): every hand-drawn act, the idle rig, intro cards
2 and 3; intro card 1 and 2 redrawn on the flat-card board). Re-plan after publishing: 0 differences. The store
thumbnail and cover in this folder were rebuilt with the new cast, and Studio's 3:4 tile and 16:9 cover were
replaced with it by hand on 12-16 (In review there). Not submitted for review.

## What this package is

A 1960s Las Vegas showroom on the Delft Tulips machine (6 reels x 5 rows, 8+ of a symbol anywhere pays, Stage
Tumble; High-Roller chips 2x-1000x multiply a winning spin; Free Spins add every chip to a TOTAL that never resets).
Win cap 25,000x. Cast: the showroom headliner (base game) and the lounge singer (Free Spins), both adults, costume-level
glamour, no nudity. Source game words (Delft, tulip, painter, Medusa, Dragon Tide, Plumed Altar and others) are
grepped out of the frontend by design/ship.sh.

- math/  - math-sdk/games/fishnet_fatale/library/publish_files (math v2, the 12-14 market price list)
- frontend/ - apps/FishnetFatale build (adapter-static), all build-time checks green
- thumbnail/, cover/ - store art (BG + FG layers; the PREVIEW-only files are not uploaded)

## Math v2 (12-14; stakecli compliance PASS, 2-star and 3-star, 8 modes; check_books 550,000 books, 0 differences)

| Mode | Cost | RTP | Notes |
|---|---|---|---|
| base | 1x | 96.03% | SD 36.0, Free Spins every 140 spins, hit rate 24% |
| ante (FRONT ROW) | 3x | 96.04% | switch; more Neon Stars, Free Spins every 34 spins; wins on the 1x bet |
| ante_vip (VIP BOOTH) | 6x | 96.045% | switch; even more Neon Stars, Free Spins every 15 spins; wins on the 1x bet |
| matinee (MATINEE) | 50x | 96.05% | 10 Free Spins |
| bonus (LATE SHOW) | 100x | 96.06% | 15 Free Spins |
| super_bonus (HEADLINER) | 200x | 96.07% | 15 Free Spins, chips about twice as often |
| gala (MIDNIGHT GALA) | 500x | 96.08% | 20 Free Spins, every chip 10x or more |
| revue (SHOWSTOPPER) | 1,000x | 96.09% | 20 Free Spins, chips about twice as often, every chip 10x or more |

Max win 25,000x the base bet in every mode. Max compliant bet level 2-star 100x / 3-star 500x (the 1,000x buy).
Math v1 (12-13) had six modes with FRONT ROW at 1.25x; its books for base and the four v1 buys are byte-identical in v2.
