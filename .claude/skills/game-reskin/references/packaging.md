# Packaging: the repeatable pipeline

Every math change, however small, invalidates the frontend's compiled config,
the playtest stub, and every downstream zip. This sequence ran identically
five separate times shipping Capo Nostra's math retargets in one session —
worth writing as a script per-game (`design/ship.sh` or similar) on the FIRST
pass rather than retyping it each time. Paths below are the pattern; adjust
the game/app names.

**打包 = stage into `/Users/stone/stake-engine/upload/<Game>/` and stop.** Not
`wp/upload/`, not the app's `build/`, and no zips unless Stone asks for them.

## 0. What every game's `design/ship.sh` must do

Each lineage grew its own script and each one had a different hole (Turf's did
not deploy the playtest, had no `--check`, and did not copy store art; Sumo
Monkey ran Sushi's script for weeks; Pickle's stage script did not copy the
math). When scaffolding, make the new game's `ship.sh` do all of this, with its
own paths, game name, win cap and contamination word list:

- no arguments: math → build (with the guard chain) → stage frontend → store art
  check → README → sanity checks. **No zips.**
- `--zip`: the same, then the zips. `--check`: sanity checks only, no rebuild.
- `SKIP_STUB=1` / `SKIP_MATH_CHECKS=1` skip the memory-heavy steps when the math
  has not changed (the stub builder has used 13 GB on this 8 GB machine).
- copies `thumbnail/` (three files) and `cover/` (BG + FG) and fails if any is
  missing; writes the README with the platform state.
- fails, never passes, when a tool it needs is missing: Sushi's `--check`
  printed "all clean" while `rg` was not installed.
- its contamination greps cover the whole `assets/` tree (audio too) and the
  SOURCE game's theme words, not only its name.

Then `scripts/preflight.py <app> --upload upload/<Game>` on the staged result.

## 1. Sync the math config into the frontend

```bash
cd wp/apps/<Game> && \
  <math-sdk-python> design/sync_math_config.py /path/to/math-sdk
```

Writes `src/game/config.ts` from the math-sdk's own
`library/configs/config_<game>.json` — this is the ONLY place the frontend's
RTP figures, paylines, symbol paytable, and per-mode cost/max-win come from.
Never hand-edit `config.ts`; it says at its own top where it's generated from.

## 2. Copy the math library into the upload package

```bash
cp math-sdk/games/<game>/library/publish_files/* upload/<Game>/math/
```

## 3. Rebuild the playtest stub data

```bash
cd wp/apps/<Game> && \
  <math-sdk-python> design/build_playtest_stub_data.py
```

This regenerates the sampled-book catalogue the local playtest shell serves
in place of a real RGS. It reads whatever's in `library/publish_files/`, so
it must run AFTER step 2, not before. Expect it to take a couple of minutes
on a full library — background it. **It loads a whole books bundle into memory
(one run reached 13 GB): tell Stone before starting it, never run two at once,
and skip it (`SKIP_STUB=1`) when the math has not changed.**

## 4. Run the frontend build + guards

```bash
cd wp/apps/<Game> && pnpm run build
```

This chains the design-time guard scripts (`check_undefined_refs`,
`check_assets_exist`, `check_sprite_keys`, `check_social_words`,
`check_symbol_weight`, motion/anticipation/idle-sway checks, whatever the
game accumulated) before `vite build`. A green build here does not by itself
mean the game LOOKS right — see `stake-engine-slot`'s note on trusting a
green build too much — but a failing one means don't proceed to packaging.

## 5. Deploy the playtest build

```bash
rsync -a --exclude stub-data.js --exclude stub.js --delete-after \
  wp/apps/<Game>/build/ dist/<game>-playtest/
cp wp/apps/<Game>/design/playtest_stub.js dist/<game>-playtest/stub.js
```

Then confirm `index.html` still has the stub scripts injected before
`</head>` (the rsync overwrites `index.html` from the fresh build, which
strips them — re-inject if missing, don't assume they survived):

```html
<script src="./stub-data.js"></script>
<script src="./stub.js"></script>
```

## 6. Deploy the upload frontend

```bash
rsync -a --delete wp/apps/<Game>/build/ upload/<Game>/frontend/
```

**Only on the FIRST staging.** After that, look at what is already staged
before overwriting it. A reskin's `static/` still carries the source game's
leftovers (Deadwood Express's `build/` had Hot Miami's `hotMiami*` sprites,
spines, cast rigs and audio — 190 files the game never loads), and the first
staging pass usually prunes them and swaps the full-size art for
resized/palette-compressed copies (Deadwood: 66 MB → 31 MB, symbols 1254 px
RGBA → 512 px indexed). `rsync --delete build/` puts all of that straight back
and nothing downstream fails — the game still boots, the greps in step 7 still
pass, the zip is just twice the size and full of the old game.

For a code-only rebuild, replace just the code and leave the assets:

```bash
B=wp/apps/<Game>/build; U=upload/<Game>/frontend
tar czf _upload_backups/<Game>-frontend-$(date +%m%d-%H%M).tgz -C upload/<Game> frontend
cp $B/index.html $U/index.html
rm -rf $U/_app/immutable && cp -R $B/_app/immutable $U/_app/immutable
# anything the new bundle references that the pruned staging lacks?
(cd $B && find . -type f -not -path './_app/*' | sed 's|^\./||') | while read f; do
  [ -e "$U/$f" ] || ! grep -rqF "$f" $U/_app $U/index.html || echo "PRUNED BUT REFERENCED: $f"
done
```

If art genuinely changed, re-run whatever produced the compressed copies (the
game's `design/export_upload_art.mjs` or equivalent) rather than copying from
`build/`. Tell-tale that you got this wrong: `cmp` reports every PNG in
`assets/<game>/` as changed when you only touched code.

**Before writing anything into `upload/<Game>/`, look at what is there**
(`ls -l`). On 2026-10-04 a cover script overwrote the cover Stone had placed in
`upload/CapoNostra/cover` seven minutes earlier. A file newer than your own last
output is somebody else's: stop and ask. Back up what you replace
(`_upload_backups/<Game>-<part>-<MMDD-HHMM>.tgz`); the math library is not in
git, so a LUT that is overwritten without a backup is gone.

**Vite bundles every `new URL('…', import.meta.url)` in `assets.ts`
unconditionally.** Turning `preload` off does not keep a file out of the build
(Capo shipped 4.5 MB of Hot Miami parts that way, Hard Time 7.5 MB). Delete the
registry entry and the file. Do not write `assets/…` paths in comments either:
`check_assets_exist.mjs` reads comments too and fails the build on them. Move
retired assets out of `static/` into `design/_legacy_assets/`, or the next
staging uploads them again (Turf nearly re-uploaded 79 old cast files).

**A SvelteKit build is not byte-reproducible**: comparing sha256 of two builds
says nothing about whether the code changed. Compare sizes or normalise first.
And a background job's "exit 0" is the wrapper's; write `$?` into the log.

## 6b. Cover art — every game ships one

The game's Stake Engine page shows a wide **cover art** banner ("Change cover
art" in the dashboard). It is separate from the square thumbnail and every game
needs its own (user, 2026-10-04 — it used to be whatever image was at hand).
The docs (game-tile page, read 2026-12-03) now say the 16:9 cover is composed in the Studio tile editor and
exported at 640×360 from the layers you upload (see SKILL.md step 7); we keep delivering it at **1920×1080**, as TWO layers like the
thumbnail: `<Game>-Cover-BG.png` (opaque backdrop) and `<Game>-Cover-FG.png`
(cast + props on transparency, no title — the page sets the name). Keep clear
what the page draws over it:

- top-right ~16% × 14%: the star-rating pill
- bottom-left ~24% × 34%: the square game thumbnail tile

Compose it from the game's own finished art (backdrop, BOTH cast figures — the
cover may show both; the square THUMBNAIL shows exactly one character, house rule G1b,
a feature symbol, the title in the game's display face) and separate the figures from the
backdrop with a hard ink offset shadow — NOT a pale spotlight panel, which the
user rejected on Go Banandit as a white slab behind the character. Reference implementation:
`wp-banandit/apps/GoBanandit/design/build_cover_art.py` (writes
`design/cover/<Game>-Cover-BG.png`, `-FG.png` + `_preview_overlays.png` with the
two overlays drawn on — check that preview). Stage both as `upload/<Game>/cover/`.

**Store art is not uploaded by stakecli.** Stone places the thumbnail and cover
by hand in the studio. Every package README and every upload report states
whether the platform's store art has been changed, and after any change to a
character the thumbnail, cover, buy card, cut-in and win plaque are redone
together (Sumo Monkey's store art still showed the old thin-limbed figures after
the cast was redrawn). The provider logo file in `thumbnail/` is the studio's
logo, identical in every game: Turf War's `Silverstars-Logo.png` was the game's
own title for five weeks and was copied into three more games before anyone
looked (`preflight.py` compares it against the other games' copies).

**Not dark — thumbnail or cover.** Before staging, run

```bash
python3 wp/.claude/skills/game-reskin/scripts/check_thumbnail.py --upload upload/<Game>
```

It measures every `thumbnail/*-BG.png` and `cover/*-BG.png` at 200 px high and
FAILS on mean luma < 80 or > 30% of pixels below 32 (WARN under mean 100).
A dark upload is not rejected, it is silently rewritten: Turf War's first cover
(mean 18, a night plate pushed further toward black behind the cast) came back
"automatically lightened by 35%" (2026-10-11). Night-themed games still need a
bright backdrop here — lift the plate (gamma + pale haze, strongest behind the
cast) instead of darkening it; a lit backdrop also separates a dark figure
better than a black one.

## 6c. Ship weight — slim the package before its first upload

The Engine docs (read 2026-11-25, `stake-engine-slot/references/review-log.md` "Engine docs 2026-11-25") list an
optimised bundle size among what makes a great game, because long loads make a poor experience. Sumo Monkey v39
downloaded 79 MB before its intro card and 103 MB before the first spin; after one pass (front v40, 2026-11-26) it
downloaded 40 MB and 48 MB, with no visible or audible difference. preflight B11 flags a staged frontend over 60 MB,
any image over 3 MB, and more than 1 MB of files no html/js/json names (B11's thresholds are ours, not Engine's).

**Measure first, with a server-side request log.** pixi 8 fetches images in a worker, so the page's resource timing
misses them; Sumo's page-side count said 28 MB where the server saw 103 MB. See `tooling-pitfalls.md` 量開場下載量
and Sumo's `design/qa/review_1126/tools/load_probe.mjs`.

**The pass** (template: `wp-banandit/apps/SumoMonkey/design/slim_assets.py`; copy it and adjust the audio folder and
the sound-map name):

- Every static sprite PNG over 1 MB becomes webp at quality 90, method 6. The 1920 backgrounds fell from 3.7 MB to
  about 0.55 MB each and the alpha plaques from 2–2.5 MB to about 0.4 MB. Side by side at 1:1 there is no visible
  difference (`SumoMonkey/design/qa/review_1126/畫質對照_webp_1126.png`, `對照_v39_v40.jpg`). pixi loads webp through
  the same loader, so only the URL changes.
- Every WAV of 100 KB or more becomes AAC m4a at 160 kbps (`afconvert -f m4af -d aac -b 160000`). Decoded in headless
  Chrome, onset and length match the WAV within 0–14 ms, which is threshold noise, because Chrome honours the
  encoder-delay edit list. Very short clicks and ticks stay WAV; they weigh nothing. The music was already m4a.
- References are patched everywhere a path is written out: `assets.ts`, CSS URLs built in components (Sumo's Buy
  Bonus cards use `art('sumoBackground/bg_base.png')`), the `"image"` of a spritesheet json beside the PNG, and the
  sound map in `Sound.svelte`.
- The originals move to `design/_png_sources/<same path>` and `design/_wav_sources/`, out of `static/` so they do not
  ship. **A builder that writes one of these PNGs into static again must be followed by a rerun of the pass.** A
  builder that reads one must read it from `_png_sources`.
- Put `slim_assets.py --check` in the build chain. It fails when a heavy PNG or WAV is back in static, or when a
  literal sprite path in src names a file that does not exist.
- Drop preloads nothing uses. Sumo's `gbBgFeature` pulled 3.9 MB into pixi, but only a CSS card showed that file,
  and CSS loads it when the menu opens.

**Not dead, although the probe never saw a request:** `_app/immutable/bundle.*.js` (index.html inlines the code and
keeps that URL as the base for dynamic imports; every game has it), and files whose names are built at runtime
(Sumo's `card_${name}.png`). B11's "not named literally" list includes these; check each one before deleting it.

Each change of format shows up in stakecli as one delete plus one upload per file (Sumo v40: 66 up, 63 delete). Raise
the upload script's delete guard for that one run, and check the planned delete list is only the old PNGs, WAVs and
bundle before executing.

## 6d. Network 媒體素材包 — 只有發行範圍是 network 的遊戲（house-rules G8，2026-12-03）

Engine 公告：network 遊戲的團隊 Media 與遊戲 Media 沒有素材就上不了線。公告只列種類、沒給尺寸；下面的尺寸與檔名是
Claude 12-03 自訂的。12-03 看過 Studio：Media 只收 JPEG／PNG／WebP／AVIF／影片，**不收 SVG**；遊戲 Media 目前只有 tile 編輯器存的 3:4 與 16:9。Stone 12-03 確認目前每一款都只上 Stake，所以現在沒有
遊戲要做；換皮也不可以走 network（官方 Distribution 頁）。

**README 要寫發行範圍**：每一包的 `README.md` 寫一行 `發行範圍：Only on Stake` 或 `發行範圍：network`。preflight B12
讀這一行：network 才檢查下面的資料夾；只上 Stake 的不檢查；沒寫就 INFO 提醒。

**每款遊戲**（`upload/<Game>/media/`，`_preview/` 不上傳）：

```
media/
  brand/                         標籤 brand
    <Game>-Logo.png              遊戲 logo，全彩，透明底，寬 ≥ 2000 px（只有字標＋它本身的裝飾，沒有背景）
    <Game>-Logo-White.png        同一個 logo 的白色單色版（選配，深色版面用）
  asset/                         標籤 asset
    tiles/
      <Game>-Tile-1x1.png        1080×1080
      <Game>-Tile-3x4.png        1080×1440（直式）
      <Game>-Tile-16x9.png       1920×1080（橫式）
    characters/
      <Game>-Character-MG.png    全身、透明底、高 ≥ 2000 px，核准過的母圖（和遊戲內同一版）
      <Game>-Character-FG.png
    backgrounds/
      <Game>-Background-MG.png   ≥ 1920×1080，空景：不含盤面、UI、角色、字
      <Game>-Background-FG.png
    symbols/
      <Game>-Symbol-<名稱>.png   WILD、SCATTER、每個大圖騰各一張；透明底、≥ 512 px；含框（C3）
  _preview/                      所有檔並排的總覽圖（亮底＋暗底），不上傳
```

- tile＝背景＋一隻角色（G1b，預設 MG）＋遊戲 logo；**不放 logo 以外的字**：沒有倍數、NEW、BONUS、工作室名（Stake tile
  規則）。「壓 logo」「一隻角色」「tile 標 asset」是我們的解讀，公告沒寫，對過 Media 分頁再定。三種比例各自構圖，不是同一張裁切；亮度照 G2 用 `check_thumbnail.py <tile>` 量，四邊不可暗（Stake：avoid dark edges）。
- 去背的檔要真的有 alpha（四角透明），不是畫出來的棋盤格；B12 會查。
- 角色、logo、圖騰都從來源層出，不重新生圖、不從截圖裁；角色改版後素材包和縮圖、封面一起重出（B17）。

**團隊 brand 包**（一次做，所有 network 遊戲共用；放 `upload/_Team/brand/`，Stone 傳到團隊 Media）：白色、黑色單色、全彩 ×
直式／橫式／只有星形，交 PNG（Media 不收 SVG，SVG 原檔留本機）。平台上現行的是描線字標「SILVERSTARS STUDIO」
（團隊 Media 與 Settings 都是 `silverstars_logo_black_2x`，黑底，Settings 要求無背景；透明底同款
`wp-skills/apps/GoBananasBoat/design/vendor_logo/silverstars_logo_2x.png`）；縮圖包裡的彩色金字 `Silverstars-Logo.png` 是另一款。
以哪款為準先問 Stone（house-rules G8「Studio 實際畫面」）。

**上傳**：stakecli 不傳這些。Stone 在 Studio 的團隊 Media、遊戲 Media 分頁手動上傳，logo 標 `brand`、其他標 `asset`
（格式與長寬比會自動標）。README 與上傳回報寫清楚素材包傳了沒、是哪一版。

## 7. Sanity checks on the staged package — these are the actual gate

```bash
cd upload
grep -c "<old game name>" <Game>/frontend/index.html            # must be 0
grep -oE "localhost:[0-9]+|stub\.local" <Game>/frontend/index.html  # must be empty
ls <Game>/frontend | grep -iE "stub|playtest"                    # must be empty
```

If any of these fail, the upload package still has playtest-only or
old-game-name contamination — it is not ready to upload.

Also confirm the staged build is the current one: staged later than the last
change to `src/`, to the assets AND to the shared `packages/` (Capo was staged
before a shared LabelWin fix and nobody noticed; Hard Time's rig fix waited
three days for a restage). `preflight.py` compares `build/index.html` with the
staged one and flags a `src/` newer than the build.

## 8. Zip — only when Stone asks for zips (`ship.sh --zip`)

The staged folder is the deliverable; uploading goes through stakecli, which
reads the folder. A zip made "just in case" goes stale and becomes a second,
wrong copy of the truth (Capo's zips were two weeks older than its staging).

```bash
cd upload
rm -f <Game>-frontend.zip <Game>-math.zip <Game>-upload.zip
zip -qr <Game>-frontend.zip <Game>/frontend
zip -qr <Game>-math.zip <Game>/math
zip -qr <Game>-upload.zip <Game>
```

`<Game>-upload.zip` is the combined one (frontend + math + thumbnail +
README) — check what the platform's actual submission flow expects before
assuming all three are needed; some flows want the combined zip only, others
want frontend/math separately.

## 9. Verify live, not just via file greps

Start the playtest server, open it with the RGS-stub query params it needs
(`?rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en`), and actually
look at the panels that changed — RTP figures in the rules modal, paytable
labels against their art, a spin through at least the mode that was just
retargeted. A rebuilt zip that was never opened is not verified.

## 10. Update the handoff doc as part of packaging, not after

Whatever running-log doc this game keeps (HANDOFF.md or equivalent) should
get its "last updated" line and a short section for whatever just changed —
written at packaging time, with the actual measured before/after numbers,
while they're still on screen. Reconstructing exact retarget numbers from a
`git diff` after the fact is much slower than writing two sentences now.
