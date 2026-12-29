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
Once the new package is verified, delete the superseded `<Game>-stage-*.tgz`
and `dist/` playtest builds you made this round, keeping the newest one per game
(house-rules H7); "before" rollback backups stay.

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
(one character + props on transparency, no title — the page sets the name). Keep clear
what the page draws over it:

- top-right ~16% × 14%: the star-rating pill
- bottom-left ~24% × 34%: the square game thumbnail tile

Compose it from the game's own finished art (backdrop, **exactly ONE character** — the MG lead by
default, same limit as the thumbnail — and a feature symbol or prop; no title) and separate the figure from the
backdrop with a hard ink offset shadow — NOT a pale spotlight panel, which the
user rejected on Go Banandit as a white slab behind the character. Reference implementation:
`wp-banandit/apps/GoBanandit/design/build_cover_art.py` (writes
`design/cover/<Game>-Cover-BG.png`, `-FG.png` + `_preview_overlays.png` with the
two overlays drawn on — check that preview). Stage both as `upload/<Game>/cover/`.

**The other characters go to Media** (Stone, 2026-12-23: 「封面規定只能放一個人物 但其他人物圖可以放media區」, house rule G1b;
until then our covers showed two). Export every other character (the FG lead, the characters a player can pick) as a
full-body cut-out at the master's own resolution, never upscaled: `upload/<Game>/media/asset/characters/<Game>-Character-<Name>.png`.
A group picture is fine there too. Optional for an Only-on-Stake game; uploaded by hand in Studio → game → Media, tagged `asset`.
Reference: Rap Sheet `wp/apps/HardTime/design/build_cover_art.py` (cover) and `build_media_art.py` (the rest).

**Store art is not uploaded by stakecli.** Stone places the thumbnail and cover
by hand in the studio, or asks Claude to (Starboard Sweetheart 12-06 「幫我傳商店圖」 — done in Stone's Chrome,
because the in-app browser cannot fill a file input). The Studio route and its traps, measured 12-06:
Studio → game → Media → Create tile. Tile 3:4 and Wide 16:9 **share one BG layer and one FG layer** — a file
loaded in Wide replaces it in 3:4 too — so build and Save 3:4 first ("Tile saved and set as the game cover"),
then swap layers for Wide and Save ("Wide tile saved"); each Save writes its own `tile-3:4` / `tile-16:9` webp.
The editor **auto-shrinks a new FG** into its focus box, which leaves the figure's cut-off bottom edge in mid-frame
(behind the 3:4 title's letter gaps, or plainly visible in Wide): drag a corner handle (scales from the centre)
until the cut sits outside the frame. The title is two canvas text boxes — double-click a line, select all, type;
the font-width slider ignores scripted values, so click it and use the arrow keys, and take the widest step that
stays inside the title guides. Gradient colour is a colour input (set its value directly). Wide has a
"Foreground focus" square in the centre and no title/gradient by default; Delft Tulips and Starboard (Stone picked
one figure over the two-figure cover file) use the MG lead alone there. Both tiles show "In review" until Engine
checks them. Other pictures (`media/asset/`) go in through the Media page's own upload dialog. Filling that page's hidden
file input by script queues the files but opens no dialog, so a second try queues them twice; what worked (Sold to the
Swan, 12-24): put the files on a temporary file input, then dispatch dragenter / dragover / drop with them on the page,
remove duplicates in the dialog, add the tag `asset`, Upload. Every package README and every upload report states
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


**Phone memory (B16, house-rules G10, 2026-12-06).** After staging, measure the staged frontend itself in an
iPhone 12-sized WebKit and look at the five screenshots it writes; preflight B16 FAILs without a record whose
fingerprint matches the staged `frontend/`:

```bash
/Applications/anaconda3/bin/python3 wp/.claude/skills/game-reskin/scripts/phone_memory_probe.py \
  --frontend upload/<Game>/frontend --stub-from dist/<game>-playtest \
  --out <tree>/apps/<Game>/design/qa/phone-memory.json
```

Sumo Monkey front v50 crashed on an iPhone 12 the moment the rules opened (Engine live test); nothing on a desktop
browser showed it. Restaging anything in `frontend/` (even one file) invalidates the record: measure again.

## 7b. One command for the mechanical gates — `verify_package.py` (2026-12-14)

Stone 12-14: 「整體要加速、品質要不變」. The 12-14 audit (`docs/verification-speedup-2026-12-14.md`) found most of
the packaging time was not the tools but waiting on them in the foreground and calling them one by one. So after
staging, run the whole mechanical chain as one background job:

```bash
/Applications/anaconda3/bin/python3 wp/.claude/skills/game-reskin/scripts/verify_package.py <tree>/apps/<Game> \
  --upload upload/<Game> [--ship] [--source-names "Old1,Old 1"] [--phone-args=--intro-click]
```

- The character checks are not in this chain: they belong to delivery/motion changes and run before staging, against
  the last published package. Run `scripts/cast_gate.py <tree>/apps/<Game> [--baseline upload/<Game>/frontend]`
  first (house-rules G6b: hands B8, A17, silhouette vs the published version B9, the 0.12 s sheets, layer tools, A16);
  staging first makes `upload/<Game>/frontend` the new version, and its silhouette row then says 同一版.
- Order, one at a time (8 GB Mac): `--ship` runs `design/ship.sh` → phone memory (B16) → bet bar (B17) → do the
  buttons answer (B23, `ui_feedback.py`, 30 s: turbo's face changes colour, every bet −/+ press is heard over the music;
  a bar without `bar:…` labels needs `"feedback_args": "--turbo x,y --plus x,y --minus x,y --buy x,y"` in
  `design/verify.json`, screen fractions at 1000×452; measured 12-26: Pickle Panic `--turbo .8133,.9336 --plus .6887,.8967
  --minus .566,.8967`, Static Shift `--turbo .814,.932 --plus .6887,.8967 --minus .566,.8967`, Tunnel Teller `--turbo
  .792,.9307 --plus .662,.8702 --minus .662,.9233 --buy .2167,.8953`, Ahoy Sweetheart `--turbo .7913,.9322 --plus
  .6613,.8967 --minus .54,.8967 --buy .2167,.8967`, Rap Sheet `--turbo .792,.9322 --plus .662,.8732 --minus
  .662,.9204 --buy .2167,.8967`) → packaged UI shots under the deep path (D9, `design/ui_shots.json`;
  B24 compares its `settings` / `rules` / `paytable` shots) → how alive the package is (B22, `motion_life.py`; needs
  `design/motion_boxes.json`, boxes read off a 1440×900 screenshot) → `preflight.py` (always) → contact sheets → summary.
- **Reuse, never guess**: steps 1–3 are skipped only when the staged frontend's fingerprint (the same `tree_hash`
  B16/B17 use), the playtest stub, the arguments AND the measuring script's own hash all match the last run this
  tool recorded (`design/qa/verify/stamps.json`), and the result file is still that run's. A changed measuring
  script re-measures (Stone 12-14 chose 「作廢重量」). Results not produced by this tool are measured again.
  `--force` re-measures everything.
- `--ship` runs `design/ship.sh` as `arch -arm64 zsh ship.sh`, exactly like a terminal launch (from the x86_64
  anaconda Python a plain `zsh` would run the whole build translated). The `--ship` path has been tested on fake
  games only (12-15); the first real `--ship` run must be watched.
- **`--ship` decides `SKIP_STUB`／`SKIP_MATH_CHECKS` itself**: only when the math source (`math-sdk/games/<game>/
  library/publish_files`, read from ship.sh), the stub builder and the stub file (or the math `design/*.py`
  checks) are byte-identical to the last passing run. Do not set the two variables by hand any more.
- Per-game arguments go in `<app>/design/verify.json` (`stub`, `phone_args`, `bar_args`, `ui_steps`,
  `source_names`), so the command is the same every time.
- Outputs: `design/qa/verify/SUMMARY.md` (every step, reused or rerun, preflight FAIL/WARN, notes),
  `verify/sheets/` (screenshots tiled at **native size** — no downscale; each sheet stays within what Claude reads
  without shrinking: 1000×452 in pairs, 390×844 in threes, 1440×900 alone; `scripts/contact_sheet.py`), a Mac
  notification at the end. Exit 1 on any failed step or preflight FAIL.
- It does not replace anything a person must look at: open every sheet (single shots when a detail needs a zoom),
  the phone-memory shots, and the preflight manual list, and report them as before. Launch it with
  `run_in_background` and do light work meanwhile; do not poll it.
- `bar_audit.mjs` and `package_ui_shots.mjs` now wait for load + a quiet network (1.5 s) + 3 s instead of always
  14 s (still capped at `--load-wait`; `--fixed-wait` restores the old wait). `blob:`／`data:` requests are not
  counted: the games' web workers never report "finished" in headless Chrome, so counting them kept every load at
  the full 14 s. The intro clicks and the rest before measuring are unchanged. Measured 12-14 on Hairpin Heat and
  Bounty Blade: every caption/figure/BUY size, every problem, every D9 measure, missing request and page error
  identical to the fixed wait; the shots show the same states (differences only in which symbol is mid idle-act
  and the clock); load 7–8 s instead of 14 s, bar audit 68 → 54 s, UI shots 140 → 126 s.
  `phone_memory_probe.py`'s timeline is untouched (its budget is calibrated on it).
- Both now start Chrome with `--remote-debugging-port=0` and read the port from the profile's `DevToolsActivePort`
  (hardening: the old random port, 9600–9789 / 9800–9949, could land on another session's headless Chrome; not
  observed — the "Chrome did not start" failures on 12-14 were all Rosetta runs, below). Both print a WARNING line
  when node itself runs under Rosetta.
- **Never launch these Chrome tools from the anaconda Python without `arch -arm64`.** `/Applications/anaconda3/bin/
  python3` is an x86_64 build running under Rosetta on this M2. A `node` it starts runs as x64 too, and the headless
  Chrome that node starts is translated as well: the game cannot draw within the 14 s wait. 12-14/15, same frozen
  package, nothing else running: from the shell `bar_audit.mjs` passed in 44 s (twice); launched from Python it took
  170–185 s and failed every size with a black page or the intro card (twice, with or without `LC_CTYPE`, piped or
  to a file), and `package_ui_shots.mjs` died with "Not attached to an active page"; launched from Python as
  `arch -arm64 node …` it passed in 49 s with every caption, figure and BUY size identical to the shell run.
  `verify_package.py` now prefixes every `node` step with `arch -arm64`. (`phone_memory_probe.py` is unaffected: its `wkmem`
  helper is x86_64 and translated, but the WebKit WebContent/GPU/Networking processes that run the game and are
  measured are native ARM64 — checked with `vmmap -summary` during a B16 run, 12-15.)
- Guards in `verify_package.py` that hold whatever the cause: before each browser step that actually runs it waits
  (up to 20 min) until no other session's headless Chrome or phone probe has been running for 5 s (two at once
  slow each other), and two `verify_package.py` runs queue on a lock (`~/.cache/stake-verify/browser.lock`); it
  clears the step's old screenshots first (the tools do not, so a run that dies halfway would mix old shots into the
  sheets); a new bar/UI shot that is one flat colour (nothing drawn) fails the run and is not recorded for reuse
  (`package_ui_shots.mjs` itself exits 0 on a black shot); and if the staged frontend's fingerprint changes between
  the start and the end of the run (12-14: another session re-staged Hairpin Heat mid-run), every browser result is
  dropped and the run fails. A shot stuck on the intro card is not flat and is only caught by looking at the
  sheets — look at every one.
- `preflight.py` runs its checks concurrently and prints exactly what the sequential version printed (13 packages
  compared byte for byte, 12-14).

## 7c. Films and screenshots of the acceptance matrix — `play_matrix.mjs` (2026-12-15)

Every game used to grow its own capture scripts (`film.mjs`, `film_cmp.mjs`, `film_shots(2).mjs`, `film_from.mjs`,
`film_round.mjs`, `cap.mjs`, `shots.mjs`, `capture.mjs`, `actlog.mjs`, `symfilm.mjs` … about 14 h of the 16 days
audited on 12-14), each with its own trap (a fixed 14 s wait, a random debug port, launched from the Intel Python).
One tool now does it, on the **upload package under the platform's deep path** with **real books** from the playtest
stub, walking the SKILL.md acceptance matrix (sizes × states):

```bash
arch -arm64 node wp/.claude/skills/game-reskin/scripts/play_matrix.mjs --dir upload/<Game>/frontend \
  --stub dist/<game>-playtest --out <dir> --plan <app>/design/play_matrix.json [--ui-steps <app>/design/ui_shots.json]
# or inside the one-command check (queues behind other browsers, reuses an unchanged result):
/Applications/anaconda3/bin/python3 wp/.claude/skills/game-reskin/scripts/verify_package.py <app> --upload upload/<Game> \
  --only phone,bar,ui,matrix,preflight
```

- **The plan** (`<app>/design/play_matrix.json`, format in the script header) names states, not ids: `"book": "dead"`,
  `"pay>=25"` (lowest payout ≥ 25×), `"max"`, `"event:freeSpinTrigger"`, `"cat:scatter3"` (the stub catalogue),
  `"winlevel:each"` (one film per big-win level), or an id. `report.json` records the id and payout each resolved to.
  Without a plan a generic one runs (idle, dead, small, ≥25×, top, FG trigger, retrigger, insufficient balance,
  replay, and the `ui_shots.json` panels); anticipation tiers and the buy click-through are game-specific — write them
  into the plan. Template: `wp-bounty/apps/HairpinHeat/design/play_matrix.json` (buy click-through, turbo button,
  replay "Start Replay" click, `expectError` for the insufficient-balance scene).
- **Two capture modes, with the old scripts' own values** (Stone: do not change waits for speed):
  `"clock": "slow"` is `film_shots2.mjs` (game clock at 0.25×, a JPEG every 33 ms of game time, `f<game ms>.jpg` +
  `frames.json` — what `reel_trace.py`, `cast_strip.py`, `head_track.py` read); `"clock": "real"` is `film_round.mjs`
  (CDP screencast at the page's rate, `f_<ms>.jpg` + `index.json` + `calls.json` — what `sheet.py`, `track_head.py`
  read; ends 3 s after `/wallet/end-round`, a centre click after 5 s without an RGS call). Load is 載好就量 (capped at
  the old 14 s), then 3 centre clicks 1.5 s apart, as every film script did.
- **Steps are a superset of `ui_shots.json`**, so `"steps": "@ui"` replays the D9 panel walk verbatim (buy, confirm,
  bet menu, autoplay, menu, rules, paytable, settings, with their `expect` measures); `"@ui:replay"` runs the file's
  `replay` list in replay mode (`package_ui_shots.mjs` never read that list).
- **It fails loudly instead of filming the wrong thing**: a book id that is not in the mode (the stub would silently
  play a random one), a press that starts no round (card still up, panel open, buy click missed), the game playing a
  different mode than the forced book's (a BONUS book needs a real buy click-through — tooling-pitfalls, play_matrix traps), a replay scene
  whose page never fetched the asked `/bet/replay` book, a shot or film that is
  one flat colour (the loading shot is only noted: a portrait loader can still be black at 1 s), a package re-staged mid-run, any missing request or page error → exit 1. Rosetta prints a WARNING.
- A film that hits `film.secs` before `/wallet/end-round` on a paying round is noted ("the end of the round is not in
  it") and the page reloads before the next scene — otherwise the next press lands in that round's tail (a 231× FG
  needs more than 90 s). Page errors are listed per scene in `report.json` with their text.
- Outputs: `shots/<size>_<name>.png`, `<size>/<scene>/` frames, `report.json`, `sheets/` (native-size contact sheets
  of the shots via `contact_sheet.py`; one labelled overview per film — a downscaled index for finding frames,
  never the 1:1 look). Delete the frames once the sheets and numbers you need are kept (house-rules H7).
- It does not replace dev-server probes: a packaged bundle has no dev hooks (`window.__ef`, `__HM_TRACE__`, devBooks),
  so `play_books.mjs`, `timeline_cdp.mjs`, `tt_play.mjs`, `film_dev.mjs` (event-bus timelines, cast logs) stay where they
  are. Game-specific page probes plug in with `--preload <file.js>` and `"film": {"dump": "__GLOBAL__"}` instead of a fork.
- Chrome runs with `package_ui_shots.mjs`'s flags — scrollbars shown: the panels' styled scrollbars are part of the
  screen under review, and hiding them re-wraps the text (`cdp_lib.mjs`, which `film_round.mjs` borrows, hides them).
- Proof that it reproduces the old scripts (Hairpin film_shots2, Static Shift film_round, Ahoy package_ui_shots, frame
  by frame): `docs/verification-speedup-2026-12-14.md` §7. Traps found on the way: tooling-pitfalls.md.
- The old scripts are not deleted (other sessions may be running them); do not copy one for a new game.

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

## 平台暫存區約 20 天會清檔（2026-12-24）

Tunnel Teller 12-02 上傳的 8 個數學檔、12-04 前後的音效／字型在 12-24 已不在平台暫存區（同一天的 Hairpin Heat 也只剩一個數學檔），已發布的版本不受影響。所以 `plan_upload` 會多出「沒改過的檔」：

- 前端：多出來的檔要和上一個已發布的暫存包逐位元相同，才算補傳、可以執行；有任何不同或不屬於這款的檔照 G4a 停下。
- 數學沒動的輪次：數學計畫不是 0/0 時，先用 SHA-256 對上一包，全同就不傳數學、只發布前端。
- 可照抄 `new-games/tunnel-teller/review-1224/ship/upload_v41.py`（基準一定要是**上一個已發布版本**的暫存包 .tgz；ship.sh 每次重打都會留一份，最新那份可能是沒發布過的，先對版本；`._*` 是這台 Mac 的 tar 附註，要略過）。
