# Fishnet Fatale (platform slug fishnet-fatale; team silver-stars)

發行範圍：Only on Stake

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
