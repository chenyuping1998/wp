# Fishnet Fatale (platform slug fishnet-fatale; team silver-stars; release scope: Stake only)

Platform state 2026-12-13: the game is NOT on the platform yet. stakecli cannot create a game: Stone creates
"Fishnet Fatale" (slug fishnet-fatale) on the Engine dashboard first, then math v1 and front v1 upload and publish.
Not submitted for review.

## What this package is

A 1960s Las Vegas showroom on the Delft Tulips machine (6 reels x 5 rows, 8+ of a symbol anywhere pays, Stage
Tumble; High-Roller chips 2x-1000x multiply a winning spin; Free Spins add every chip to a TOTAL that never resets).
Win cap 25,000x. Cast: the showroom headliner (base game) and the lounge singer (Free Spins), both adults, costume-level
glamour, no nudity. Source game words (Delft, tulip, painter, Medusa, Dragon Tide, Plumed Altar and others) are
grepped out of the frontend by design/ship.sh.

- math/  - math-sdk/games/fishnet_fatale/library/publish_files (math v1, 12-13 full run)
- frontend/ - apps/FishnetFatale build (adapter-static), all build-time checks green
- thumbnail/, cover/ - store art (BG + FG layers; the PREVIEW-only files are not uploaded)

## Math v1 (stakecli compliance PASS, 2-star and 3-star; check_books 400,000 books, 0 differences)

| Mode | Cost | RTP | Notes |
|---|---|---|---|
| base | 1x | 96.03% | SD 36.0, Free Spins every 140 spins, hit rate 24% |
| ante (FRONT ROW) | 1.25x | 96.04% | Free Spins every 106 spins |
| matinee (MATINEE) | 50x | 96.05% | 10 Free Spins |
| bonus (LATE SHOW) | 100x | 96.06% | 15 Free Spins |
| super_bonus (HEADLINER) | 200x | 96.07% | 15 Free Spins, chips doubled |
| gala (MIDNIGHT GALA) | 500x | 96.08% | 20 Free Spins, every chip 10x or more |
