# Hypno Monkey

## 2026-12-23 重播第一盤修正｜已發布 front v34／math v5

發行範圍：Only on Stake

平台現況：**front v34／math v5 已發布（2026-12-23 02:15 台北）**＝這一包（數學沒動）。上傳 3 檔（程式、index.html、version.json）、移除 1 個舊程式檔，發布後重排 0。**沒有送審**：v31 的退件鎖到約 12-24 00:50 台北，要不要送由 Stone 決定。**Studio 商店圖沒換**：新縮圖與封面在這包的 `thumbnail/`、`cover/`，要 Stone 在 Studio 手動換。前一版 front v33／math v5。

修的缺陷（自查 [171]，v33 以前就有）：重播或恢復一局時，第一盤讀不到自己的事件。事件清單前面多一個 `createBonusSnapshot`，它和第一個 `reveal` 都是 0 號；`bookEventHandlerMap.ts` 只比編號，找到的是快照。結果：沒中的手錶整盤不出現，催眠師在有中獎或有手錶的盤面上亂做空動作。派彩金額沒有錯，一般下注也沒有錯。
- 量：每個模式抽 2,000 局真牌本模擬（沒有照出現機率加權），36 % 的重播第一盤演錯，16 % 的重播少了手錶；改完 0。工具與輸出：`new-games/hypno-monkey/qa/replay-1223/`。
- 改法：找位置時編號和類型一起比（`positionOf`）。只動這一個檔，美術、音效、數學都沒動。
- 閘門：preflight A29 補上「只比編號」這種寫法，會擋。
- 驗證（都在這一包上）：實拍 book 31155 的下注和重播，v33 重播 0 只手錶、v34 和下注一樣 15 只（`replay_v33_vs_v34.jpg`）；B16 PASS（回收後閒置 851、規則 929、賠率表 958、玩三手 888、玩後開規則 950 MB）；B17、D9 PASS；截圖 29 張、頁面錯誤 0；動畫複查證據逐格和 v33 相同，0 項未結；preflight 0 FAIL、5 WARN（A21、A5、A9、B11、B13，和 v33 同一批，處置見下一節）。
- 還沒做：官方自查沒有在這一款重跑。

## 2026-12-22 全面優化（照 Delft Tulips）＋空白卡修正｜已發布 front v33／math v5

發行範圍：Only on Stake

平台現況：**front v33／math v5 已發布（2026-12-22 09:03 台北）**＝這一包，發布後重排 0（v32 是 00:15 發的全面優化版；v33 只多空白卡修正，數學沒動）。**沒有送審**：v31 的退件（Low quality assets ×2、Poor animations ×2、Bad sound design）鎖到約 12-24 00:50 台北，要不要送由 Stone 決定。**Studio 商店圖沒換**：新縮圖與封面在這包的 `thumbnail/`、`cover/`，要 Stone 在 Studio 手動換。前一版 front v32／math v5。

v33 修的缺陷：同一輪先有 Scatter 落地、之後那一格換成大圖騰（禮帽、鈴鐺…）時，圖案消失只剩空白底卡，留到這一手結束（v31 送審版就有）。原因：Scatter 沒底卡，`SymbolSprite.svelte` 的底卡在 `{#if card}` 裡，換圖騰時才建立，被加在圖案上面。改成底卡永遠先建、只切顯示。重現用 BASE book 43677（開發版與打包版都重播確認）。圖：`design/qa/1209-optimize/1222_空白卡_修正前後.jpg`。

量測（都在這一包上）：手機記憶體 B16 PASS（v33 重量：回收後閒置 841、規則 933、賠率表 943、玩三手 875、玩後開規則 936 MB）；下注列 B17 PASS；打包版截圖 29 張、頁面錯誤 0、購買鈕第一屏（1000×452 底邊 333／上限 348；手繪框變厚後矮螢幕規則重收）；preflight 0 FAIL、5 WARN；動畫 API 複查 18 段查完，2 項（團長大獎後手一格換手圖）逐格看過結案。
WARN 處置：A21 程式畫的小圖示 4 處（灰塵小圖示、下注列兩個小圖示、共用設定視窗的原生滑桿）待換手繪件；A5 的 5 條是註解或備援字元裡的 emoji，不會出貨；A9 原始碼內部仍有來源遊戲的識別字（玩家看不到，出貨檢查 all clean）；B11 包 47 MB 偏大（B16 有過）；B13 X 宣傳包還沒錄。
還沒做：1000×452 與直式的購買確認截圖沒點到（`design/ui_shots.json` 點擊座標是舊版面的，1440×900 那張正常）；和 Delft 發布版的並排比對 12-22 做了（REPORT 最後一節）：動的量不輸 Delft，抓到並修掉空白卡；沒比到的是大獎（抽樣沒有不進免費遊戲的大獎 book），Delft 大獎每級有專屬場景圖，催眠猴沒有。更正（12-22）：Fishnet（12-15，606d68b52，已在發布的 v14）和 Tan Lines（12-17）早就修過同一個問題（底卡放在永遠掛載的容器裡），不用移植；是當時沒移植到催眠猴。還沒寫成 preflight 閘門（H1c）。

這一包和 v31 的差別（細節 `design/qa/1209-optimize/REPORT.md`）：
- 美術：除兩隻角色外全部照角色的卡通描線畫風重畫：圖騰卡（大圖奶油卡、小圖四種花色卡）、盤框、MG／FG 背景拆層會動、懷錶五階、下注列、彈窗、牌子、大獎牌五級、開場頁三張、特效貼圖（手繪星芒、裂紋、彩紙、放射光）、商店縮圖與封面。
- 程式畫的零件換成手繪件：開場卡框、轉場最高點（整片米白 → 手繪布幕合上）、關閉鈕、音量滑桿、爆開彩紙、懷錶外圈。
- 音效：整套錄音版（`design/audio-1209/`），不再載入任何和梅杜莎相同的檔。
- 數學 v5：只重排主遊戲權重（FG 每 240 → 130 手、標準差 8.7 → 22.5、RTP 96.03 不變；book 與 bonus／super 表不動）。
- 角色：沒中沒懷錶的手也有動作；骨架與逐格圖沒動。

## 2026-12-07 購買視窗第一屏看得到購買鈕（D9）｜已發布 front v31／math v4

發行範圍：Only on Stake

平台現況：**front v31／math v4 已發布（2026-12-07 21:03 台北）**＝這一包（數學沒動）。上傳 5 檔、移除 3 個舊檔，發布後重排 0。審核單關閉、未送審，Studio 商店圖沿用平台現況。前一版 front v30。

起因：v30 打包版截圖時，1000×452 的購買視窗要往下捲才看得到 BUY FEATURE（house-rules D9）。Stone 選「兩款都改」（Static Shift＋催眠猴），照 Hard Time 的做法處理。
- 只在高 421–500、寬 > 600 的橫式畫面生效（1000×452、pop-out L 800×450）；高 ≤ 420 原本的規則不動。
- 內容不變，只收緊：
  - 插圖條高 90 → 52。
  - 懷錶縮小、移到插圖條中間，避開節目名牌。
  - 招牌、卡片內距、算式、分隔線跟著縮。
- 兩個購買鈕底邊 350：1000×452 畫面可用到 371，800×450 可用到 369，都在發布的這一包上量的。鈕下面那行「96.06% RTP／CONFIRM ON NEXT SCREEN」也完整在畫面內（第一版只收到 60 px 時被切一半，所以再收）。
- 1440×900 和直式不變。
- `design/ui_shots.json` 1000×452 購買確認的點擊位置改到 (0.28, 0.65)。

量測（最終版）：
- `design/qa/bar-checks.json` PASS（en／de／ru）。
- `bar-audit.json` PASS。
- `phone-memory.json` PASS（鎖屏版探針），回收後最高 879 MB（預算 1350），原始峰值 897 MB；五張截圖看過。
- 打包版介面 29 張，0 錯誤，D9 量測這次過了。
- preflight 0 FAIL，4 WARN 同 v30：9 個程式畫的框、4 檔有來源名稱、X 宣傳包未做、1 組相同音檔。

---

## 2026-12-07 晚 Starboard 自查兩項移植｜已發布 front v30／math v4

發行範圍：Only on Stake

平台現況：**front v30／math v4 已發布（2026-12-07 19:52 台北）**＝這一包（數學沒動）。上傳 3 檔、移除 1 個舊檔，發布後重排 0。審核單關閉、未送審，Studio 商店圖沿用平台現況。前一版 front v29。

起因：Starboard Sweetheart 12-07 跑官方 self-check，找到下注列的問題。Tunnel Teller v18 先修，這款補其中兩項（new-games/tunnel-teller/review-1207/peer/port_hits_space.py）：
- 自動轉與加速的觸控圈不再重疊（[193–195]）：兩圈相碰時，各自在中線切平。
- 選單開著時，按空白鍵不再開轉；管轄區關掉空白鍵時也停用。
- 下注列的選單、自動轉、加速三顆鈕加了 `bar:menu／bar:auto／bar:turbo` 標籤，玩家看不到，給量測工具找按鈕用（這款的圖示是畫的，不是貼圖）。
- 重播列（[174]）、重播卡多語（[172]）、規則頁 Bet amount（[235]）原本就有，不用改。重播列德文 1000×452 標籤 6.2 px、直式 5.3 px，五款裡最大。

量測（最終版）：
- `design/qa/bar-checks.json` PASS（en／de／ru）。觸控圈測試先用「模擬整圈」反向測過，確定會 FAIL。
- `bar-audit.json` PASS。
- `phone-memory.json` PASS（鎖屏版探針），五張截圖看過。
- 打包版介面 29 張，0 錯誤。**只有 1000×452 購買鈕要捲動（D9）沒過**，等 Stone 決定。
- preflight 0 FAIL，4 WARN 和 v29 相同。

---

## 2026-12-07 下注列放大字＋WIN 常駐＋買入鈕寫字（Tunnel Teller 退件移植）｜已發布 front v29／math v4

發行範圍：Only on Stake

平台現況（當時）：front v29／math v4 已發布（2026-12-07 16:06 台北），只改下注列與規則頁「Balance and win」一行；上傳 3 檔、移除 1 個舊檔，發布後重排 0。審核單關閉、未送審，Studio 商店圖沿用平台現況。preflight 0 FAIL／4 WARN（A5 v3 下注列範本的程式畫框與 emoji 備用字、A9 內部名稱、B9 一組重複音檔、B13 X 宣傳包，都是舊的）；B16 回收後玩後開規則 897 MB（預算 1350），WebGL 還原通過。前一版 front v28（12-04：v27 幣別表、v28 六列重播卡＋開場黑塊；這兩版之前沒寫進這份 README）。

起因：Tunnel Teller 12-07 退件「Poor bet UI bar」；Stone 選「版型不動，只放大字＋加 WIN」「全部改，preflight 擋」（house-rules D10、preflight B17）。
- BALANCE／WIN／BET 標籤 1000×452 到 8.8 px、1920×1080 到 21 px；WIN 平常也顯示（$0.00），中獎時轉金色；BET 框加寬；BALANCE 與 WIN 之間一條細分隔線。
- 買入鈕：懷錶圖示縮小上移，墨色標籤兩行「BUY／BONUS」（玩家語言），1000×452 字 9.1 px。
- 量測 `design/qa/bar-audit.json`、手機記憶體 `design/qa/phone-memory.json`（鎖屏版探針）、打包版 UI 截圖步驟 `design/ui_shots.json`；紀錄 new-games/tunnel-teller/review-1207/port/HypnoMonkey/（含本機 RGS 測試殼 stub/，真 book 抽樣）。

---

**PUBLISHED 2026-12-01 — front v26 / math v4.** Anchored fabric pennants, grounded balloon sway, a faster spiral sign and moving stage lights. Matched desktop, 4:3 and portrait browser captures, plus a complete 15-spin feature return. Updated 3 front files and removed one old bundle. Re-plan 0, preflight 0 FAIL / 3 WARN. The package includes the current thumbnail and cover. Platform gallery and approval have not been updated. Evidence and the 34.5s film are in design/qa/1201-background/.

<!-- pearl-motion-release:start -->
**PUBLISHED 2026-11-30 — front v25 / math v4 unchanged; not submitted.** Premium acts, masked shine, normal/turbo cascade rhythm, scene focus, anticipation, portal and big-win motion updated. MG pointing art and near wrists repaired at source; original bone curves, IK and 620ms throw preserved. All 18 MG/FG motion groups reviewed (US$2.626538); 14 findings individually checked against native images and continuous runtime poses. Current 684-frame preview, 32 layers, Spine images and runtime atlas match. Published-v24 silhouette comparison: all 39 changed regions reviewed, no unintended exposure. Desktop 9 real books and portrait turbo completed; new 105.129s original-audio preview in `design/qa/1130-finalize/video/`. Current preflight: 0 FAIL / 3 WARN. Uploaded 4 front files, removed 1 old bundle; re-plan 0 actions; platform verified v25. Current store BG/FG copies are included in this package; platform gallery and approval submission have not been changed. Physical phones were not tested.
<!-- pearl-motion-release:end -->

**PUBLISHED 2026-11-19: front v22 (math v4 unchanged; not submitted)** — reel-start fix (Pickle Panic review 2026-11-18): SymbolWrap now culls on the tile's edges in the masked layer (a padding tile parked in its resting slot stays unmounted, the unmasked win layer keeps the centre test), so no half-cell hole runs down the reels as a spin starts. Upload: 3 files + 1 obsolete bundle delete, re-plan 0, scratch 198 = local 198. No approval open, so none moved; Studio store art not touched. On this cascade board the falling tiles no longer vanish half-way out at the bottom or pop in half-way down at the top. preflight 0 FAIL / 3 WARN (A5 emoji fallback glyphs in the bar code, A9 internal names, B9 one duplicate sound pair — all older).

PUBLISHED 2026-11-18: front v21 (math v4 unchanged; not submitted) — official self-check on front v20: 37 PASS · 0 FAIL · 1 AT RISK · 2 NEEDS A HUMAN · 1 N/A. Fixed: [195] at pop-out S (and portrait) the clock line's game name ran into the painted wordmark, so under 600 px wide the clock stands alone (as Capo Nostra); page <title>Hypno Monkey</title>; the pay table calls the scatter Hypno Spiral like the rules (was Hypnosis Paddle) and says a base-game spin is multiplied by the SUM of up to 6 watches. Report apps/HypnoMonkey/qa/selfcheck-1118/SELF_CHECK_1118.md.

PUBLISHED 2026-11-18: front v20 + math v4 (not submitted; platform list_game_versions shows both, nothing approved/open) — Stone: 「龍潮上了 幫我把催眠猴整體節奏跟表演等等參考龍潮瘋狂優化」. Dragon Tide (live as Pearl Storm) rhythm and performance ported: play request sent while the old board leaves and end-round inside the round-end pause (a 600 ms RGS adds nothing to a round); 天使奧丁 clock (first win frame 2.06 s, every tumble link 3.0 s, a no-win free spin 2.09 s); x100+ watch = one short whole-screen knock after the board lands, then the still board holds so the value reads; review "Poor animations" fixes (winners act for the whole mark, solid violet win frame, glow light ball, readout springs in, FG plaques keep moving, portal lit from its eye, Odin timing 2.33 s); big-win plaques on 25/50/100/200x climbing tier by tier (turbo at 0.7x, house rule A7); FG plaques start / return on their own; mix ducks by role; reel stop pitch steps x0.96-x1.05; currency amounts always two decimals (shared amount.ts). Scatter: the paddle's flat-cut top repainted round and a gold sunburst plate behind it (house rule C6). Math v4: only the single wasted watch on a base spin with no win is re-drawn (x100+ about 22 %: a wasted x100+ every ~29 spins, was ~14; mass throws unchanged); payouts, LUTs and every other event byte-equal (repaint_wasted_watches.py verified 100,000 books). A free game runs about 35-40 % longer than v19 (Dragon Tide's clock). Evidence apps/HypnoMonkey/qa/qa-1118b/.

PUBLISHED 2026-11-18: front v19 (math v3 unchanged; not submitted) — ported from Dragon Tide's Stake review of 2026-11-18. In social play the rules called the game a "pay-anywhere" slot and the reviewer underlined the "pay"; the social build now says "win-anywhere" (Stake's list maps pay → win). design/check_social_words.mjs treated a hyphen as part of a word, so it never saw the "pay" in "pay-anywhere"; a hyphen is now a word boundary (preflight A13). Runtime social audit (XGC/XSC) clean on every screen incl. a negative control.

Status 2026-11-17: PUBLISHED front v18 + math v3 (not submitted). Front v24 published 2026-11-20 15:30; math remains v4. Two changes (Stone 11-20). (1) On a win, H1-H5 and the Scatter play their hand-drawn frame act in place of the mesh warp, then burst as before (whole-symbol swell to 1.22 and glow kept; L1-L4 unchanged). Normal speed: the act sits in the middle of the 1.3 s marker, tumble step time unchanged (measured 1304-1318 ms). Turbo: drawings held 0.7x (house rule A7), so a tumble step with a premium win takes about 0.22-0.26 s longer (255 -> 479-519 ms); steps with only low symbols unchanged. A Scatter that lands and wins at once carries its act on, not restarted. Top-row H1 / H5 wins reach 17-21 px over the board frame at 1920 (unmasked layer, not clipped). (2) A wasted watch left on the board after a round that pays nothing no longer freezes the board: ReelSymbol's boardActing skips watch cells (their 'land' state never resolved, no totem is drawn there) and MedusaThrow's focusPaused only holds while a round is in progress. Packaged build, passive log: 1920x1080 Space-hold 10 rounds (wins on H1-H5, tumble chain, wasted watch) + 25 s settled 90/90 acts complete; feature 72/72; 390x844 Space-hold + settled 35/35; symbols moving on the settled board after a wasted-watch round 0 of 29 (v23) -> 30 of 30. Dev build runs per symbol and size in design/qa/1120-symbol-frames/summary_winact.txt (double-draw 0, mesh objects 0). Not verified: real phones, a person watching it in a visible browser, retrigger / resume / bought-feature paths, svelte-check (not installed in this workspace; tsc + svelte compile clean on the edited files). Preflight 0 FAIL, 3 WARN (as v23). Upload: bundle, index.html, version.json; re-plan 0. v23 frontend backup: _upload_backups/HypnoMonkey-frontend-v23-20261120. Store art on the platform not changed; not submitted for review.

Front v23 published 2026-11-20; math remains v4. The five premium symbols and the Scatter now have hand-drawn frame acts (house rule C1b), six drawings each: top hat pops, lollipop boings, crystal ball clouds over, bell rings, banana peels, Scatter paddle spins. They play one cell at a time on a settled board (only while no round is running) and the Scatter also plays as it lands; a win still uses the mesh warp and burst, with no frame act. A landing act is always allowed to finish: the next free spin, a tumble, autoplay and Space-hold wait for it (at most one act, about half a second; turbo holds every drawing 0.7x). Top-row hat and banana acts reach above the board frame and are lifted out of the board mask for that moment. Verified on the packaged build with a passive draw log (no screenshots while running): 1920x1080 feature 8/8 Scatter landings complete, Space-hold 10 rounds + 30 s settled 38/38 acts complete; 390x844 Space-hold 11 rounds + 20 s settled 23/23. Not verified: real phones (about +29 MB of textures), a person watching the swaps in a visible browser, retrigger / resume / bought-feature paths. Preflight 0 FAIL, 3 WARN (emoji in unused fallback strings, internal medusa* identifiers, one duplicated audio file; all as in v22). Upload: 39 files (bundle, index.html, version.json, 36 frames), 1 old bundle deleted; re-plan 0. Evidence: design/qa/1120-symbol-frames/. Store art on the platform not changed; not submitted for review.

Front v18: shared-package fixes ported from Bounty Blade's 2026-11-17 Engine self-check: a replay URL without a usable `amount` shows a 1.00 stake instead of $0.00 (guideline 172), and a failed sound-sprite load no longer throws (sprite sounds off, the game goes on); plus the bet menu no longer closes on the same touch that opened it (self-check [194], from Static Shift). Math unchanged (v3). ship all clean, preflight 0 FAIL / 3 WARN (A5 emoji glyphs in bar code, A9 internal Medusa ids, B9 big-win loops 3/4/5 are one file — all as in v17). Evidence qa/release-20261117-port/.

Front v17 (2026-11-12): Dragon Tide self-check fixes ported — the replay card names the mode and shows base bet x cost multiplier = total cost (guideline 174), the unused Stake Engine loader GIFs are gone (275), canvas display:block (no 5 px page overflow), the bet menu's SCROLL FOR MORE shows only while more is below. Math unchanged (v3). The history below is older.

Front v9 published 2026-11-03; math remains v1. TOTAL plate uses actual glyph-ink centring and fits values through 15000; five pixel-extraction cases were within 1px. FG bows return to idle instead of the unrelated raised-arm recovery; repeated held big-win cues no longer restart the raise (MG/FG regression added to build). Buy Bonus now uses app-owned illustrated circus-ticket cards: configured 15 spins, 100x/400x, watch ranges and RTP, with unchanged confirmation/affordability flow. Desktop, portrait, 400x225, SC copy and 216 actual-game motion samples checked; 50-frame FG recovery GIF retained. Cast artwork and rig keys remain byte-identical. Uploaded 6 files (5,403,307 bytes), deleted 3 obsolete style/bundle files; 188 unchanged; replan 0 actions. Platform confirms front v9/math v1. Thumbnail/cover remain in the package; platform store art not changed. Evidence: qa/release-20261103-panel-motion/.

Front v8 published 2026-11-02; math remains v1. All auxiliary round controls now use clean single-edge SVG discs (menu/close, +/−, autoplay, turbo, sound, settings, info and paytable), including active/disabled/hover states and the rules guide. Transparent margins preserve hit areas and prevent adjacent mobile faces overlapping. This corrects v7, which simplified only Spin. Desktop/mobile closed/open menus, Turbo 2, max-bet disabled state, rules guide and +/− behaviour verified; no old double-ring plates rendered. Build/guards PASS. Uploaded 7 files (4,594,972 bytes), removed 3 obsolete bundle/style files; 186 unchanged. Replan 0 actions; get_game confirms front v8/math v1. Evidence: qa/release-20261102-all-buttons/. Existing thumbnail/cover remain in this package; platform store art not changed.

Front v7 published 2026-11-02; math remains v1. Spin is a clean red disc with one gold edge and no idle ring. Pocket-watch multipliers reserve independent cells before dropping alongside symbols; losing watches enter with the reveal, not over landed totems. Rules match this behaviour; mobile double-tap zoom disabled. Upload: 3 files (4,553,554 bytes), 1 obsolete bundle deleted, 188 unchanged; post-upload plan: 0 actions. Platform get_game confirmed front v7 / math v1. Thumbnail and cover rebuilt into this package; platform store images were not changed. Release evidence and limited Engine self-check are in qa/release-20261102-spin-watch/; this is a version publication, not a new approval submission.

Front v6 published 2026-10-30; math remains v1. Added pulsing winner outlines, larger popping win amounts and burst-synchronised sound; includes current synchronized cast atlases. Upload verified with zero remaining actions.

Front v5, staged 2026-10-29 (math unchanged, still v1). Front v5: both casts' cheer is a plain raise (IK off on the raised arm, elbow leads, no 200-degree forearm swing).

Front v4, published 2026-10-29 (math unchanged, still v1). Front v4: cast cheer motions no longer twitch (bezier handles fixed); a pocket watch holds its own cell (no symbol under it, stays in the cell after settling or breaking, falls out with the board on the next spin).

Front v3, published 2026-10-29 (math unchanged, still v1). Front v3: spin and tumble rhythm from the frame-exact GoO 1000 transcription (reel stagger, near-constant fall with 0.12-cell landing overshoot, fixed tumble clock with a silent beat and white flash, bottom-first refill, watches settled one by one with a held formula).

Front v2: Front v2: Buy Bonus label fitted inside the booth window; a wasted watch lands on a board cell; x100+ watches push the camera in on the impact with a stronger shake; watches show a coloured gem dial with a big gold "100x" over the lower half (ref. GoO 1000 orbs); turbo tier 2 bolts separated by a disc-red keyline; pay table says 6-reel, 5-row.

Front v1 + math v1 published 2026-10-29.

v2: base spins with no win throw more watches, about 4 in 10 of them x100+ (wasted, so they pay nothing but land with the full thunderclap and board shake; a x100+ watch shows about 1 in 28 base spins); new Super Free Spins buy at 400x where every watch is x10+; bigger watch numbers with a tier-colour glow; both casts' cheer poses fixed (no bent-back wrist, open hand seated on the cuff).

Circus reskin of Medusa Gaze. 6 reels x 5 rows, scatter pays (8+ of a symbol anywhere), tumbles. The hypnotist may throw pocket-watch multipliers (x2-x500, five watch colours by tier); on a winning spin they ride the last refill and multiply the spin, on a spin with no win they shatter. Free Spins: watch multipliers add to a total that never resets. Max win 15,000x bet.

- `math/`: base (cost 1), bonus buy (cost 100) and super buy (cost 400) books + LUTs + index.json. RTP base 96.03%, bonus 96.06%, super 96.08%. `stakecli compliance` PASS, 2-star and 3-star.
- `frontend/`: static build. Medusa-only art folders the game no longer loads are removed (see `design/ship.sh`). Internal `medusa*` folder and code names remain for generic FX, UI icons and shared audio; no Medusa text, art or voice is visible or audible.
- `thumbnail/`: 1024x1024 BG (circus plaza, no text), transparent hypnotist FG, separate Silverstars logo. `*-PREVIEW-only.png` is a review composite, do not upload.
- `cover/`: 1920x1080 BG and transparent FG with both casts (MG hypnotist, FG assistant). Top-right and bottom-left kept clear.

Store BG brightness (mean L): thumbnail 160.8, cover 153.5.

Cast: MG hypnotist and FG assistant are Spine 4.3 stand34 rigs. Assistant passed Claude's third-round native-resolution check on 2026-10-28 (`design/cast_fg/QA_CLAUDE_1028.md`), and was played in game in portrait 375x812 and desktop 1280x720.

Still open: hypnotist and assistant reaction voices and plaza crowd ambience are not delivered (silent for now). Circus SFX and music are original synthesized cues.
