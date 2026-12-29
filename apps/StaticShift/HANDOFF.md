# 2026-12-29 參考新款全面優化（front v34 候選）：**程式和圖都改好、已建置，還沒打包、沒上傳；平台仍是 front v33／math v3**
**卡在哪**：角色複查的 API 金鑰 401（最後成功 12-28 01:21），主持人三張手繪圖 01:12 改過，複查沒完成，`design/ship.sh` 的閘門（正確地）擋下。`upload/StaticShift` 裡是 00:47 的那包（驗證全過，但主持人頭髮有洋紅殘色），不要上傳那包。
**金鑰好了以後**：`qc-hub/claude-review/pipeline.py after-render static-shift` → `SKIP_STUB=1 zsh design/ship.sh` → `verify_package.py` 全跑 → `held_space.mjs`（座標見下）→ `design/qa/v34-1229/upload_v34.py StaticShift static-shift 33 3 /Users/stone/stake-engine/_upload_backups/StaticShift-frontend-v33-before-v34-20261229.tgz`（先加 `--dry-run`）→ 更新 `upload/StaticShift/README.md`（草稿 `design/qa/v34-1229/README_v34_草稿.md`）。改動清單也在那份草稿。
**12-29 上午再補（Stone：「那先不用 你先做你能做的」，不換金鑰能做的先做）**：購買選單／確認框／押注清單／START 16 語言、pl/tr/vi 換 Anton、程式審查找到的七個小錯；官方自查 0 FAIL，紀錄 `design/qa/selfcheck-1229/REPORT.md`；下注列注額刻度線拿掉、三格對齊；小畫面長金額、800×450／320 寬購買選單排版修好。最後建置 `bundle.CB39jzN_.js`。都是用暫存包驗的，沒寫進 `upload/` 的 frontend。
改程式前先知道的：
- **人物換圖補格**：`src/game/castWarp.ts` 讀 `static/assets/castSpine43/{dj,host}/warp.json`，由 `design/人物逐格_20261209/warp_table.py` 產生。手繪圖（`ss_*_*.webp`）只要換過就要重跑它，build 裡的 `design/check_cast_warp.mjs` 會擋沒跟上的。Claude 複查只看手繪圖，看不到補格；換表後要錄打包版、把每個換圖點用原尺寸看過。
- **背景光影**：`src/components/SceneLife.svelte`＋`src/game/sceneLayout.ts`。探照燈只放主持人對側（B7：人物後面不要亮塊）。
- **音樂**：`Sound.svelte` 的音量一律走 `setMediaLevel`；免費遊戲結束在 `bookEventHandlerMap.ts` 的 `freeSpinEnd` 換回 `bgm_main`。
- **下注被拒**：`actor.ts` 按下時記住盤面，被拒就用 `reelForSpinning.svelte.ts` 的 `putBack` 放回。
- **量測座標**：`design/verify.json`（1000×452）、`design/motion_boxes.json`（forceBook=1785）；`held_space.mjs` 要帶 `--menu .186,.894 --auto .815,.852`。
- **主持人頭髮去背殘色**：`design/人物逐格_20261209/depink_light.py` 修了三張（舉拳 m_f3_f4、m_f4_f5，大獎 f6），原圖備份在同資料夾 `hair_before/`；圖集只有這三格變。
- 上傳腳本 `design/qa/v34-1229/upload_v34.py`（平台暫存區會清舊檔，補傳的檔必須和上一個已發布包逐位元相同）。
---

# 2026-12-24 長按空白鍵誤下注＋共用修正移植（來源 Sold to the Swan，`wp-earlybid`）：**只改原始碼，沒打包、沒上傳、沒提交**
- **長按空白鍵**：下注列選單開著時長按空白鍵，關掉選單後鍵盤的重複會直接下注；回合中開選單再長按，會在選單後面一直轉。`packages/components-shared` 的 `types.ts`、`EnableHotkey`、`OnHotkey`、`EnableSpaceHold` 已改，**現行 `upload/` 的包還有這個錯**。
- 同一批：放開空白鍵還原玩家原本的加速、買特色後回到原本的模式、下注被拒不停在購買價、已結束的上一局不帶回注額與模式、登入 15 秒沒回應跳通知、讀圖失敗重試（`pixi-svelte` 的 `src`＋`dist`）、注額與餘額用百萬分之一比較、下注列與快捷鍵照地區開關（加速／自動轉／購買／停輪／空白鍵）。
- 驗證與還沒驗的：見 `/Users/stone/stake-engine/docs/held-space-port-1224/README.md`（含移植前的檔案備份）。
---

# 2026-12-20 續玩防呆移植（Tan Lines 12-18 自查）：只改原始碼，沒打包、沒上傳
`src/game/utils.ts` convertTorResumableBet：authenticate 交回沒有 `event` 欄位的未完成局時 `Number(undefined)`＝NaN，每個事件都被前後兩個篩選丟掉，這局沒演就直接結算付分。改成沒有可用的事件編號就從第 0 個事件開始演（同 wp-tanlines b8a9ebf8）。真 RGS 多半會給 event 或 null（null 本來就是 0），屬防呆；平台上的版本不變，下次出包才生效。驗證：讀程式（函式與 Tan Lines 範本同邏輯）＋邏輯單元測試（undefined／null／'abc'／'-2'→0、'3'→3）；沒重建、沒用 qa_resume 實機跑。
---

# 2026-12-04 相撲猴審核問題移植：**PUBLISHED front v22 → **v23****（數學不動）
共用 amount.ts 換官方幣別表（EGP 原本顯示阿拉伯字 ج.م、缺 AUD…XCD／加密幣／XRC／WRW）。只換 index.html／version.json／bundle，規範化後 bundle 差異只有這次修改；preflight 0 FAIL（新閘門 A18／A19／B14 PASS）；plan 3 傳 1 刪、replan 0。做法與紀錄 `/Users/stone/stake-engine/docs/review-port-1204/`，規則 house-rules H1c。未 commit。
---

> Current platform status (2026-10-20): front v1 and math v1 published. Thumbnail/cover platform upload pending browser login; no approval submitted. See upload/StaticShift/qa/PLATFORM_PUBLISH_20261020.md. Earlier local-only statuses below are historical.

# Static Shift - review handoff

Built 2026-10-19, Asia/Taipei. Stone delegated design decisions, implementation and local packaging.

## Review

Open http://127.0.0.1:4198/review.html while the local server is running. It offers base play, forced collection, natural feature, both purchased-feature replays, max win and a 390x844 mobile frame. The review page and simulated wallet never enter production staging.

## Sources and decisions

Frontend: `/Users/stone/stake-engine/wp-banandit/apps/StaticShift`.
Math: `/Users/stone/stake-engine/math-sdk/games/StaticShift`.
Package: `/Users/stone/stake-engine/upload/StaticShift`.
Go Banandit remains untouched.

Claude reference: session `3c179dea-89ae-4777-8618-c283d85dfc03`, `wp/.claude/skills/game-reskin/references/stream-time-transcript.md`, and `research/stream-time`. Only technique and measured timings are referenced; no captured pixels ship.

Original radio studio world: tired engineer in MG, female host in FG; four crew portraits, five radio objects, Relay Wild, Signal Pack prize, Tape Deck Scatter. Frameless paper cards. Cast and portraits share a 2s nod clock; props idle still. Pigeon follows an independent 16.2s floor loop. Sign sweeps mode accents every 6s. Broadcast interference wipes the scene under full cover. Only the scene receives vertical heavy-landing impulses; HUD remains stationary. W/S heavy-landing rules are this game's design: the source film did not establish that rule.

## Exact game mechanics

5x4, 1,024 ways. All 200,000 published books and LUT weights match current Go Banandit byte-for-byte. Visual reskin, no resimulation. Base/bonus/superbonus RTP 96.05/96.07/96.09%; price 1/100/150x. Max 10,000x base stake in every mode. W on reels 2-5; each W collects sum(P) once, then the collection multiplier applies. Ways are added separately. FG W counts 4/8/12 add 10 spins and raise collection multiplier to 2/3/10. Superbonus opens at count4/mult2 with ten spins. No FG Scatters or Scatter retriggers. P values base1-50x, FG1-250x.

## Art and audio

Built-in imagegen produced original sources retained in `design/source`. `ART_BRIEF.md` and `design/generation.json` record the prompt set. Permanent Marker display, Archivo body, Anton digits; bundled local fonts. Original 92bpm MG /112bpm FG music and semantic cues are generated by `design/generate_radio_audio.py`. No source soundtrack ships.

Thumbnail and cover contain BG and true-alpha FG layers without baked title/provider text; provider logo is separate. Thumbnail one hero, cover two cast. At200px, thumbnail BG mean176.7 / dark2.9%; cover BG mean167.2 / dark4.7%; both pass.

## Verification

See `design/qa/` for final verdicts and evidence. All 200,000 math books checked with zero mechanic failures. Offline stakecli compliance passes. Asset, audio, social-copy and undefined-template guards pass. Cast/portrait geometry sampled every8ms: triangle area60.8-112.7%, no inversion; runtime and checker share the same deformation code. Plaque mesh gates run without skipping. All app-owned type errors were resolved; seven existing shared-package errors remain in the ratcheted baseline. Final browser verification and remaining platform-only gaps are recorded in design/qa/MANUAL_QA.md.

## Platform state

Local packaging only. Platform NOT created, uploaded, published or submitted. Real RGS sessions and platform rendering remain unverified until review and upload authorization. No zip generated: workspace packaging means the staged upload folder.

## Rebuild

Run `zsh design/ship.sh` from the app. It syncs math config, checks and builds, stages math, rebuilds local real-book data, and stages only reachable production assets. Thumbnail and cover stay in `upload/StaticShift` and have design copies. It never contacts the platform.

## Claude review pass (2026-10-19 afternoon)

Played base, collection (book 671), natural feature (book 11) at 1280×800, 1280×720, 1024×768 and 390×844, en / zh / fr. Fixed, rebuilt, restaged with `SKIP_STUB=1 zsh design/ship.sh` (math untouched; 108 checksums verified):

- Intro cards: the big tag (3 / 4 / 5, COLLECT X10, 10,000X) overlapped the body copy and the titles touched the figures' feet. Each line now has its own band on the plate's paper (x .18–.87 / y .09–.92), figures 0.70 of the card, long locales auto-shrink, CJK bodies break per glyph.
- Intro cards, bar line and transition caption were English-only (GoBanandit's are 16 locales). New `ss*` keys in `i18nText.ts` carry all 16; the unused en/zh-only keys were removed.
- Bar line wrapped mid-phrase ("READY TO / PLAY"); lines now carry their own break, and the text is set when its 5 s slot changes instead of every frame.
- Free spins: the ticket covered the studio sign for the whole feature, hiding the green ON AIR mode light. It now sits under the sign whenever the sign is drawn (layout wider than 1.3).
- Meter promotion was a plain rounded card; it now uses the same radio faceplate as the free-spins intro.
- Big-win / outro "PRESS ANYWHERE" sat on the bar's labels; it is now centred between the board and the top of the bar strip.
- Cast shout (SIGNAL! / ON AIR!) printed across the hair; it now sits above the head and pops with the reaction.

Backup of the previous staged package: `_upload_backups/StaticShift-before-claude-20261019.tgz`. Platform still NOT updated.

### Second Claude pass (same day): self-check, shared sync, languages

- Engine self-check run on the staged build → `qa/ENGINE_SELF_CHECK_20261019.md` (38 PASS · 0 FAIL · 2 AT RISK · 1 N/A).
- Shared packages compared with the main `wp` tree: only Capo Nostra's 10-14 "two decimals" rule was missing (`packages/utils-shared/amount.ts`, ported). This worktree's 10-15 balance guards are newer than main and were kept.
- Fixed: bar −/+ ink-centred (shared `UiButton.svelte`); Buy Bonus label one line and centred, phone plate ×1.7; "CHOOSE YOUR JOB" → "PICK YOUR BROADCAST".
- Win plaque titles (BIG/SUPER/MEGA/EPIC/MAX) and the loading column (spec line, LOADING %, six tips) now in 16 locales, auto-shrinking.
- Rules and pay table checked against the math (RTP, 10,000×, FS 45/40/30, all 27 pay values). Rules text stays English, as in Go Banandit.
- Open for Stone: JPY decimals (Capo review says 2, Engine's table says 0) and the stray second render in shared `Popup.svelte`.
- The two shared-package edits also reach Go Banandit / Sushi Monkey / Pickle Panic on their next build.

## Ink/contact revision

User approved the follow-up style and impact revision on2026-10-19. Repainted original background, both cast, twelve symbols and bright store backdrop; tightened the cool flat-ink medium, fixed sprite-sheet extraction boundaries, and gave assets content revision URLs. Added irregular textured paper cards. Reactions keep feet planted. Collection and upgrade now dispatch number/audio/scene contact together; win plaques have a short contact hold and stronger tier separation. Rotating gold sun, bokeh and glow bed removed for radio arcs/ink slashes. Detailed timing decisions and QA are in qa/RHYTHM.md and qa/INK_REVISION_QA.md in the upload package. Source backup lives at research/staticshift/before-impact-pass.

## Claude review of the ink pass (2026-10-19 evening)

Checked against the 14 AI tells in game-reskin `art-direction.md`.
- Brand look-alikes the model drew in removed by `design/retouch_brand_details.py` (idempotent; runs after `integrate_ink_pass.py`, before `build_store_v2.py`): MG sneakers' three stripes (Adidas), FG boots' yellow welt stitch (Dr. Martens), L5 sneaker's white ankle patch (Converse). Store layers rebuilt from the retouched cast. Originals: `research/staticshift/before-brand-retouch/`.
- `FxBurst` (Scatter landing, entry reveal) redrawn in the print medium: comic impact star, ink slashes, radio arcs. The soft glow, additive stars and Go Banandit leaves are gone (`fxLeaf` removed from the registry). Entry covers and landing dust lose the jungle green / soil brown.
- Remaining tells that need a redraw (code flattening tested and rejected): `design/ART_REQUEST_INK3.md` — Relay gold sheen/glowing core/nonsense pipes, chrome microphone, generic model faces on H2 and the FG host, H3's pointed ear.
- Dead code noted, not shipped visibly: `game/meshWin/winFx.ts` still describes Go Bananas' mining effects, but `isMeshWin` is false and `MESH_LANDS` is empty.
- Restaged with SKIP_STUB=1; 107 checksums, 0 mismatches; store gates pass. Platform not updated. Backup: `_upload_backups/StaticShift-before-claude-ink-review-20261019.tgz`.

## Ink3 implementation — 2026-10-19

Implemented ART_REQUEST_INK3.md mandatory redraws with the built-in imagegen tool: flat enamel Relay and microphone; older, specific Selector face; rounded Caller ear with exactly three hoops; expressive laughing FG host with freckles. MG shoes and L5 retain the earlier brand-detail corrections; the optional L5 redraw was not needed for this pass. Raw sources and prompt briefs: design/source-v3/generation.json. Re-export: integrate_ink3.py, then retouch_brand_details.py, build_store_v2.py, SKIP_STUB=1 zsh design/ship.sh. Re-running the v2 extractor now reapplies v3, preventing accidental rollback.

All five exports pass soft <=30%: W26.7%, L3 19.0%, H2 25.7%, H3 27.9%, FG26.9%. See qa/ink3-style.png for 180px/70px/greyscale comparisons. The host keeps a629x1122 canvas and existing normalized mesh anchors: sampled silhouette-boundary movement below0.96% of width. These samples establish close pose preservation, not pixel identity. Geometry checks pass with feet pinned during idle/reactions; no rig table changed.

Final build gates pass, including assets/audio/social/undefined references/motion/plaque mesh. Seven existing shared type errors remain at the established baseline. All107 staged frontend checksums match; all seven math files match publish_files and all five new runtime PNGs match source exports. New cover FG is built from the revised host; refreshed thumbnail and cover layers are included. Store brightness: thumbnail176.7 / dark2.9%; cover167.2 / dark4.7%. Main-game browser check confirms new H2/H3/L3 sprites load. Local review uses books and a simulated wallet; real platform/RGS remains unverified.

Backup: _upload_backups/StaticShift-before-ink3-20261019.tgz and research/staticshift/before-ink3. Local package: upload/StaticShift. PLATFORM NOT UPDATED.

### Claude review of ink3 (2026-10-19 late)

The five redraws fix their tells (Relay matte enamel, no glow core; mic without specular; H2 older and specific; H3 human ear; host laughing with freckles; boots without yellow welt). Three follow-ups, all code or flat-fill recolours:
- Mic L3: the requested #8294b6/#535e88 enamel (Claude's own brief) sat in the lavender card's colour family (38% of pixels within 1.5:1 of the card). Recoloured to paper #e5e2d6 with warm grey #a39882 shade.
- Host trousers: ink3 doubled their value (0.24 → 0.54) to a vivid violet, the loudest area on screen. Pulled back to plum (value 0.30).
- Relay W: the slim mast covered 40% of its tile, less than the low pays. New `WILD_SYMBOL_SIZE = 1.0` in `src/game/constants.ts` (S and P stay 0.86).
Both recolours are in `design/retouch_brand_details.py` (idempotent; originals in `research/staticshift/before-ink3-palette/`). Store layers rebuilt, restaged (107 files, 0 mismatches), store gates pass. Platform not updated. Backup: `_upload_backups/StaticShift-before-claude-ink3-review-20261019.tgz`.

## 圖騰動態優化 — 2026-10-29

12 種圖騰改為電台物件局部動態與各自中獎編排；固定人像 reaction 與共用低階彈跳已替換。來源、逐格證據及驗證限制見 design/qa/symbol-craft-20261029/REPORT.md。本機 upload/StaticShift 已同步；數學與本次前備份相同，平台未更新。

## 2026-11-10 人物放大＋動作修正＋下注列第三版（Claude，只到試玩版）

Stone：「人物太小隻、太瘦，動作很奇怪，伸出的手有很不自然的彎曲；UI 改成像酸黃瓜那樣」。

- **動作（r8）**：`design/cast_v2/spine_r8/狀態.md`。指盤面的手打直、出手改成先往下打開再甩上去、主持人指的手掌對齊前臂、大獎三段遠手留在腰上。圖層沒變（交件 r7／r7.1）。工具改在 `~/tools/spine-generator-ss`（未 commit）。
- **人物大小**：`Mascot.svelte` 改成用「身體寬度」決定大小（原本用最寬的伸手動作），伸手時人物往後退一步（`lean`），指尖停在盤面外框邊。16:9 人物高度由畫面的 44% → 60%。
- **下注列第三版**：`src/components/ui/MummyBar.svelte`（從酸黃瓜複製、換成 Static Shift 的皮）、`StaticUI.svelte`、`InlineBetMenu.svelte`、`mummyBarGeometry.ts`；盤面位置 `src/game/stageLayout.ts`（依螢幕與下注列實際形狀放大盤面，16:10／4:3 不再縮在黑邊框內）。規則頁的操作說明已照新下注列重寫。
- 試玩版：`dist/staticshift-ui1110`（launch `staticshift-ui1110` :4243）。證據 `design/qa/ui-cast-20261110/`。
- **沒做**：沒打包、沒上傳（平台仍是 front v12）。沒重跑官方 self-check、preflight。購買選單、規則頁、大獎牌、重播、餘額不足在新版面下還沒逐一截圖。「太瘦」是圖本身的體型，要重生圖（house-rules B14），還沒開單。4:3 人物仍偏小（側欄只有 24% 寬）。
- 11-10 晚：「太瘦」的生圖單開好了：`design/cast_v3_加粗_20261110/`（需求單.md、兩份提示詞、輸入圖、給Codex的訊息.txt）。第一階段只要兩位的全身定稿圖各 3 張候選；Stone 點頭後 Claude 才拆層。量到的問題：兩位前臂太細（DJ 55–63 px、主持人 47–54 px，身高 1365），主持人腰 145 px；腿和 DJ 軀幹不動。另修了押注清單關閉鈕用 Arial 的 preflight FAIL。

## 2026-11-19 — frontend-presentation（圖騰逐格接進遊戲，只到開發版）
**Did:** H1–H4、W、P、S 七個圖騰的手繪逐格（第 2–7 張）接進遊戲：停盤招牌動作、中獎開頭、W／S／P 落地各播一次（約 0.63 s，節奏 [5,4,5,12,6,6]，第 5 張小放大）。
**Found:**
- 換圖只換「人物層」(sub)：`src/game/symbolFrameAct.ts`（新）、`src/components/RadioSymbolArt.svelte`（逐格時換貼圖、網格扭曲停在原位、S 的轉盤蓋片藏起來；中獎時這七個不再做扭曲，S 中獎加轉從逐格結束才開始）、`src/components/Symbol.svelte`（落地一次性時鐘，轉輪一動就停）、`src/game/symbolIdleMotion.ts`（七個改 `frames: true`，保留原本的環境循環，舊的整片動作拿掉）。advisory。
- 圖：`design/圖騰逐格_20261119/export_game_frames.py` → `static/assets/sprites/staticShiftSymbols1113/frames/*_f{2..7}_sub.webp`（42 檔 2.33 MB，GPU 約 44 MB），`src/game/assets.ts` 登記且 preload。幾何證明：照抄的 build_game_B 流程對 1254 原圖重跑＝出貨 _sub 完全相同（差 0）；用 npz 的 768 靜止圖重跑對出貨 _sub 平均差 0.15–0.63/255、最佳位移 (0,0)、重心差 ≤0.4 px，差異只在去背邊緣（報告 `design/圖騰逐格_20261119/work/export/export_report.json`）。advisory。
- **blocking：H2、H4 的逐格圖本身畫大了**。第 2、7 張頭部寬度是靜止圖的 1.07（H2）／1.09（H4）倍、頭頂高 6–13 px（512 畫布），開始和結束那一下會看到人物「跳大／跳小」。H1 吻合（<1%）、P、S 吻合；H3 的第 7 張可能也大（1.12，但莫霍克髮型本來就會變，待確認）；W 每張多約 9% 面積，而且緞帶下面多一條細黑線。對照圖 `design/圖騰逐格_20261119/work/export/zoom_edges.png`、`f2_f7_vs_rest_alpha.png`，數字在 `landmarks.json`。匯出流程本身沒問題（照抄的流程對原圖重跑差 0），差在 npz 的圖：process.py 用卡框對位，但生圖端把框裡的人物畫大了。要在美術端重新對位（以肩膀等不動部位縮放），或請 Stone 決定先只上 H1、P、S。
- 起轉或中獎結束時，格子在動作中途重新掛上原本會直接切到中間某一張：已修（`RadioSymbolArt` 只播自己看到開頭的動作），重拍後每個動作都從第 2 張開始。
- 開發版主控台只有 LoadingScreen.svelte 261–263、376 行的 PixiJS v8 舊 API 警告（不是這次改的）。advisory。
**Verified:** 閘門 check_assets／audio／undefined_refs／social_words／types（7 個舊錯、都在基準）／comic_motion／cast_spine／mesh_wins／symbol_idle（含反向測試）／radio_symbols 全過。開發版 + 無頭 Chrome（`design/圖騰逐格_20261119/qa_film/film.mjs`，載入 stub RGS；證據在 `qa/1119-symbol-frames/out/`）：1920×1080 七個圖騰停盤動作逐張 strip（每張停的畫格數正好 5/4/5/12/6/6，之後回原圖）、H3 中獎、P 落地（S、W 落地也在紀錄裡從第一個停穩畫格開始）、390×844 直式 H2 動作；全程 0 錯誤。
**Unverified:** 打包版（沒 build）、turbo、免費遊戲裡的落地／中獎、S 三張觸發、直式七個全部、真機效能（42 張貼圖 44 MB GPU）。沒打包、沒上傳。
**Next:** 先處理 H2／H4（可能還有 H3、W）的比例和 W 的細黑線，再打包；之後用 dist 看停盤動作、turbo、免費遊戲。


## 2026-11-19 深夜 側邊人物大獎改逐格 → PUBLISHED front v17（math v1 不變，未送審）

**Did:** Stone「Static的右邊人物也改成逐格影片」→ 問答選只改大獎反應（骨架留待機、點頭、指盤面、聳肩）；「原本舉手有點不合理角度 … 用你自己的動作」→ DJ 雙拳 V「Yes!」、主持人對麥克風大喊＋空手舉拳。兩輪生圖（8 關鍵格 a 組＋7 中間格），影片給 Stone 看過說「接進遊戲 上傳發布」。全部紀錄在 `design/人物逐格_20261119/README.md`。
**程式：** `src/game/castBigWin.ts`（新）、`castSpine43.ts`（`useBigWin`，用原本的 win_big／win_big_loop／win_big_end 名字播逐格，`Mascot.svelte` 呼叫不用改；先骨架 0.2 s 混回 idle 再換第 0 張；mega 以上 5↔6 跟節拍循環，在循環前半段被叫停直接接收尾）、`CastFigure43.svelte`（圖集到了交給角色；`castBigReach`）、`Mascot.svelte`（範圍合併逐格圖）。開發版才有的 `window.__ssCast` 掛鉤給錄影用（正式版已確認沒有）。
**順手修的共用工具：** `wp/.claude/skills/game-reskin/scripts/frame_anim.py` 的去背會吃紫紅色衣服、會留下髮縫的亮洋紅（frame-animation.md 坑 12–14）。
**Verified:** build 閘門全過、對位（fit_check：最佳位移 0,0）、開發版錄影 1920×1080 big／mega、390×844 mega、免費遊戲主持人 big＋mega，打包版 mega。逐格圖都在骨架原本範圍內，角色大小不變。preflight 0 FAIL／2 WARN（舊的）。上傳 4.6 MB、scratch 206、front v17。
**Unverified:** turbo 時的大獎（節奏沒依 turbo 加速，大獎屬於 A7 要保留的期待點）、16:10／4:3 實際畫面、真機效能（多 27 MB GPU）、官方 self-check 沒重跑。

**v18（11-20 00:3x，math v1 不變）**：複查找到兩件事修掉再發布——(1) 逐格大獎時頭上的 SIGNAL!／ON AIR! 拿掉（壓在 DJ 左拳上；主持人那句本來就被右上標誌蓋住），指盤面照舊有；(2) 收尾途中又叫 win_big（大獎關掉緊接轉場的 mascotThrow）會先播完收尾回到靜止圖再重來，不再卡 0.2 s。重錄：DJ mega、主持人免費遊戲（1920×1080 與 390×844，一路點擊：一般、mega 提前收尾、出場轉場）、`qa/again_check.mjs`。preflight 0 FAIL／2 WARN；re-plan 0。
**frame_anim.py**：這次的兩條新去背規則改成 `FRAME_ANIM_KEY=costume` 才啟用（預設＝原本行為，Bounty／相撲猴的圖會差 0.1–0.5% 像素，相撲猴正在用）；本款重切要加這個旗標（加旗標重切＝已出貨的圖，0 差）。


# Static Shift v22 — 2026-11-29 大修發布

**平台已更新：front v22；math v1 不變。發布後 front 重新規劃 0 項，math 0 項。**

- Game Info 改為播音台式標頭、統計與 5 個圖解分頁；獎表同步新介面。
- Bonus 選單改為 Studio／Rooftop 頻道卡，Scatter／Relay 主圖、對比清楚的價格按鈕；保留獨立確認，不會選卡即下注。
- 七種主要圖騰分開中獎停格與重拍；卡框固定、卡內角色演出；最後亮起的輪也能播完 1.4 秒動作。
- 兩位角色指向／收手時序重排，主持人聳肩保留麥克風；大獎循環由 0.467 秒改 0.9 秒，轉場不再重複整段歡呼。
- 36 段新的原創音樂／音效，場景音樂交接、聲部上限與即時靜音追蹤。

驗證：完整 build、動作工具 77 測試、複查工具 36 測試、兩位各 0/1198 手腕旗標；14 組角色 API 演出與 15 項人工判讀；八尺寸 24 張選單；打包版最高獎 book 1875 完整結算 10,000×；社交購買／5 個規則頁／獎表稽核全 PASS。preflight 0 FAIL、2 WARN、1 INFO、33 PASS，逐條處置見 ENGINE_SELF_CHECK_20261129.md。

限制：實體手機、完整幣別／斷線／續局／所有 replay URL 本輪未重跑。API 的風格觀察保留原文，並不保證平台下一輪評審的主觀評價。審核單未開、未重送；Studio 商店縮圖與封面未更換。本機 upload 的 thumbnail/cover 已由 ship.sh 同步既有素材，這輪未重畫商店圖。

備份：`_upload_backups/StaticShift-before-overhaul-20261129/frontend/`。來源與完整證據：`wp-banandit/apps/StaticShift/design/qa/overhaul-20261128/`。Spine 工具的相容參數及測試在 `/Users/stone/tools/spine-generator-ss/`；Claude 實際逐格次序轉接在 `qc-hub/claude-review/runtime_actions.*`。
