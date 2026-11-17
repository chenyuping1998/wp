# Obsidian Sun

PUBLISHED 2026-11-17: math v1 + front v1 on the platform (slug obsidian-sun, team silver-stars) = this package (wp-obsidian 0409bddb). First publish. Not submitted for approval; store thumbnail / cover not yet set in Studio (upload them from thumbnail/ and cover/). Local naming: the maths here is 'math v2' in math-sdk (= Dragon Tide math v4 books); the platform calls it v1.

Aztec-style highland temple slot on the 天使奧丁 rule set (the Dragon Tide machine and maths, unchanged), original art only. 6 reels x 5 rows, scatter pays (8+ of a symbol anywhere), tumbles. Sun gems (x2-x1000, any number per board) land on the board; in the base game a winning tumble sequence is multiplied by the sum of the gems on the board, in Free Spins every gem adds to a TOTAL multiplier that starts at 0 and never resets. Sun Stone scatter: 4/5/6+ pay 3x/5x/100x (not multiplied); 4+ award 15 Free Spins, 3+ in Free Spins award +5. Max win 20,000x bet.

- `math/`: base (cost 1), Extra Bet / ante (cost 1.25), bonus buy (cost 100) and super buy (cost 200) books + LUTs + index.json (math-sdk `obsidian_sun`). v1 = Dragon Tide math v3; v2 = Dragon Tide math v4: the pearls on spins that pay nothing are re-drawn so a wasted x100+ shows about every 30 base spins instead of every 12 (presentation only: payouts and lookup tables unchanged). RTP base 96.03%, ante 96.04%, bonus 96.06%, super 96.08%. `stakecli compliance` PASS, 2-star and 3-star, 0 failures / 0 warnings.
- `frontend/`: static build (`design/ship.sh`). Internal `dragon*` / `medusa*` / `hypno*` folder and code names remain from the template for generic FX, UI and audio keys; no Dragon Tide, Medusa or Hypno Monkey text or art is visible.
- `thumbnail/`: 1024x1024 BG (the temple plaza, no text) with a soft contact shadow, transparent FG with ONE character only (the sun priest, right of centre), separate Silverstars logo for the free bottom-left corner. `*-PREVIEW-only.png` is a review composite, do not upload.
- `cover/`: 1920x1080 BG (the plaza with the volcanoes, cropped from the right so the stairs stay out of the bottom-left) and transparent FG with both casts (the serpent priestess turned to face the sun priest). Top-right and bottom-left kept clear. Built by `design/build_store_art.py` from the approved full-body masters.

Store BG brightness (mean L): thumbnail 158.3, cover 166.7 (composites 146.9 / 155.8), `check_thumbnail.py` PASS.

Cast: MG sun priest and FG serpent priestess are Spine 4.3 stand34 rigs (new-games/obsidian-sun/art/cast, `tools/rebuild.sh`: split along the painted edges, whole legs with repainted hidden parts, raised-arm drawings swapped in at the fastest frame like G153's act1, rest pose = the approved master pixel for pixel). Every motion was scanned at 15 fps for floating pieces (none of 3 px or more) and for cut edges showing in motion (`seam_check.py`, only natural edges left). The runtime atlas and rig JSON are checked against the export at build time (`design/check_cast_revision.mjs`) and in the staged package (`design/ship.sh`).

Art: gen-order-1112 (cut by `design/art1112/build_final_art.py`): nine symbols (four masks / objects on the carved frame, five day-sign tablets), the Sun Stone scatter with its SCATTER ribbon, five gem tiers + blank, MG / FG board frames (nine-sliced), logo, bet bar in obsidian, turquoise and matte gold, stepped-temple Buy Bonus, four TOTAL plates, free-spin counter, intro / outro panels, five win banners, the sun-stone transition ring, loading cards, buy-menu art and the moving backdrop props (cloud bands, feather banners, brazier fire and smoke, a macaw crossing the sky; in the hall feather garlands, torch fire and smoke, the skylight patch).

Timeline: Dragon Tide's, aligned to the 天使奧丁 recordings; in turbo a board that pays nothing stays 0.5 s (house rule A7).

Layout (house rule D7, like Wild Alchemy): the board is centred and stands on the bet bar, the cast in the strip to its right ~3% of the width off the frame; checked at 1920x1080, 1440x900, 1280x720, 1024x768 and 1000x1000, base and free game.

Audio: the game's own set, 92 files synthesized by `design/generate_obsidian_sun_audio.py` (clay ocarina, two-tone slit drum, skin drum, conch, seed rattles, ankle bells, stone, jade, feather wind, brazier fire; wordless formant chant for the adult priest and priestess). Nothing sampled; no file shared with any other game (md5 cross-check). Reel stop: a stone slab set down, a small step up per reel, under the win sounds (as Dragon Tide 11-16).

Still open: The shared client asks the RGS for the round only after the old board has left, so on the live RGS the new board comes in later than in the mock by the request time.
