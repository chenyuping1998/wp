# 2026-12-06 Engine live test：iPhone 12 開規則當機 → **PUBLISHED front v51**／math v4（送審串自動跟到 v51）
Engine Support（Math v4 · Front v50）：iPhone 12、iOS 18.6.2 一開遊戲規則就當。沒有真 iPhone；用 Mac WebKit 開成 390×844 3 倍量網頁行程記憶體（`wp/.claude/skills/game-reskin/scripts/phone_memory_probe.py`）。原因三個：圖解碼後 CPU、GPU 各留一份；共用 Popup 把規則面板畫兩次；規則捲動區 CSS filter＋22 張卡片各自動畫。
修法：`packages/pixi-svelte/src/lib/textureMemory.ts`（預設關，相撲猴在 stateApp.ts 開：圖上 GPU 一格後放掉 CPU 那份、GPU 掉線還原時重新解碼上傳、3 倍螢幕畫成 2 倍）；artFinish.ts 先檢查 isReleased／rehydrate；Popup.svelte 只畫一次；Modals 改 box-shadow、規則／賠率表卡片不各自動畫；assets.ts 拿掉 30 個沒用到的素材。
回收後 MB（v50 → v51）：閒置 1,357→996、開規則 1,452→1,088、賠率表 1,398→1,098、轉三手 1,540→1,199、玩後開規則 1,549→1,212；轉一手原始尖峰 1,849→1,378。上傳包 B16 PASS（997／1,097／1,101／1,173／1,229）；GPU 掉線還原 OK。
打包 design/stage_v51_20261206.py（5 改 3 刪；備份 _upload_backups/SumoMonkey-before-v51-20261206-042821）；preflight 0 FAIL（WARN A5／B11／B13 同前）；上傳 5 up／3 delete、replan 0、publish v51；get_conversation frontVersion 51。
新閘門：house-rules G10＋preflight B16（每次打包後要跑 phone_memory_probe.py，紀錄 design/qa/phone-memory.json 要對上上傳包指紋）。
打包版面板（深層路徑，design/ui_shots.json 三種尺寸都已修正點擊位置）：購買、選單、賠率表、規則、設定、下注選單都打得開，規則每個尺寸都是 1 個彈窗／185 個節點（design/qa/memory_1206/package_ui_v51/）。
共用檔影響：`packages/components-shared/src/components/Popup.svelte`（只畫一次）不是 opt-in，wp-banandit 的 Pickle Panic／Static Shift／Tunnel Teller／Starboard 下次建置都會帶到，那時要重拍面板（package_ui_shots）。textureMemory 預設關，其他遊戲不受影響。其他 worktree（wp、wp-bounty、wp-hypno、wp-pearl、wp-aurum、wp-delft）的 Popup 還是畫兩次。
H1c 還沒做：其他未上線遊戲的上傳包都還沒量（B16 對它們會是「缺紀錄」FAIL）；Tunnel Teller 12-06 04:20 的紀錄是舊版探針（用原始數字判），要用新版重跑一次。
注意：pixi-svelte 是吃 `dist/`（gitignore 只追蹤部分檔），commit 時 dist 新檔要 `git add -f`；src 與 dist 已確認一致。
待 Stone：真 iPhone 再確認一次；Studio 回覆 Engine／Mark as resolved。未 commit。細節 design/qa/memory_1206/README.md。
---

# 2026-12-04 FG 改每 100 手：**PUBLISHED math v4**／front v50（送審串跟到 math v4）
FG 平均 46.0×、層數比例不變、一般回報 0.500、SD 12.94。v3（120 手）當天被取代。細節 design/qa/fg_cycle_1204/README.md。

# 2026-12-04 FG 週期調短：**PUBLISHED math v3**／front v50（送審串跟到 math v3）
Stone 選每 120 手進一次 FG（原 253）、購買不動。FG 平均 93.9×→51.6×、層數比例不變、RTP 96.02%、SD 15.98→13.17。只換 base 機率表。細節 design/qa/fg_cycle_1204/README.md；工具 math-sdk/games/SumoMonkey/fg_cycle_profile.py。

# 2026-12-04 Engine Support 兩項 issue：**PUBLISHED front v50**／math v2（送審串自動跟到 v50）
送審串 12-04（v49）Engine Support 開兩項 issue（Stone 貼來「sumo」）：
- **219 幣別**：要照官方表顯示（只有 XGC／XSC／XEC 顯示成 GC／SC／SC）。wp-banandit 的 `packages/utils-shared/amount.ts` 還是舊表（EGP 顯示阿拉伯字 ج.م、DKK「KR」、PEN 放後面、缺 AUD…XCD／加密幣／XRC／WRW）→ 整份換成 Wild Alchemy／Delft 的表；12-04 在 Chrome 開官方文件逐列比對 85 種 0 差異（文件上 XRC、WRW 也是 SC）。這是共用檔：Pickle Panic／Static Shift／Tunnel Teller 下次建置也會帶到（已上線的 GoBanandit／Sushi 不重建）。
- **172 重播總贏分**：0.01 XEC × 0.5x 顯示 0.01 SC（應 0.005）→ `src/components/ui/ReplayIntro.svelte` 的 Total Win（卡片＋重播下注列）改用 `WIN_MAX_FRACTION_DIGITS`，押注列維持兩位。
驗證（打包版 dist/sumomonkey-v50，launch「sumomonkey-v50」埠 4281）：社交 XEC 重播 0.5x 本（stub book 13870，amount=10000）卡片與下注列都是 0.005 SC，800×600 與 400×225；EGP 餘額／押注／購買卡 1,000.00 EGP、100.00 EGP；PEN S/1,000.00；XRC 社交 1,000.00 SC；build 內 ج.م 0 筆。截圖 design/qa/review_1204/。
打包 design/stage_v50_20261204.py（3 改 1 刪，備份 _upload_backups/SumoMonkey-before-v50-20261204-084313）；preflight 打包前／後 0 FAIL，WARN A5 116／A9 6 檔／B11 同 v49，新 WARN B13＝X 宣傳包還沒做（12-03 新規則，核准前要補）。上傳 design/qa/review_1204/upload_publish_front.py：3 up／1 delete、replan 0／0、publish v50；get_conversation frontVersion 50（version_publish 事件）。
待 Stone：Studio 兩個 issue 按 Mark as resolved／回覆 Engine Support。未 commit。
---

# 2026-12-02 前手臂出拳換圖：**PUBLISHED front v49**／math v2（Stone 看過改前改後後說「可以，上傳發布」）
Stone 截圖「相撲猴手臂形狀好像怪怪的」＝MG 出拳停住那段：前手臂照彎著畫，出拳手肘打開到 50°（FG 64°）時上臂圖的手肘團垂在前臂下面。Stone 看診斷示意後選「A 伸直時換圖」（H6）。Codex 畫兩隻的出拳手臂（design/art_request_1202_arm，選 MG b／FG a），Claude 對位拆兩層 → design/sumo_cast/<c>/layers_ext；design/sumo_add_punch_arm.py 加兩個隱藏 slot＋punch 換圖時間（MG 0.325–0.787 s、FG 0.321–0.804 s；已接進 sumo_generate_motion.ts 與 build --check）；sumoMotionScene.ts／SumoFigure.svelte 支援 slot 顯示隱藏（mixAttachmentThreshold .5）；assets.ts 多 4 張；sumo_export_motion.ts 會烘焙隱藏 slot（hidden 清單），measure_cast_placement.py 跳過隱藏；sumoCastPlacement.json 刻意維持 v48 值（重量會因 11-12 之後的舊改動而變，不是這次）。
驗收：build PASS；其他動作與原部件姿勢差 0；silhouette_diff 只有 punch 有變（全為預期）；check_outline_ink PASS；補底／切口逐格不露；實機錄影＋直式／1920／中途打斷／小獎觸發截圖；Claude 複查 reports/sumo-monkey/20261202-090802-cc3df0 0 項（出拳段各抽 13 格）；preflight 打包後 0 FAIL／2 WARN（A5 116、B11 8 檔 1.7 MB，同 v48）。
打包 design/stage_v49_20261202.py（7 改 1 刪，備份 _upload_backups/SumoMonkey-before-v49-20261202-092343）；上傳 design/qa/arm_1202/upload_publish_front.py → 7 up／1 delete、replan 0／0、publish v49；approval 仍 closed/locked，未重新送審、商店圖未動。
已知／未做：新畫那段毛筆觸比原圖略軟（遊戲縮小後不明顯，Stone 已看過）；Spine `celebrate` 仍是彎手臂版（遊戲不播，qc-hub 修正器看得到）；upload/SumoMonkey 根目錄的 sumo-current-motion.gif 與 preview-*.jpg 是改之前的。細節 design/qa/arm_1202/README.md。
---

# 2026-11-30 A 版數學已發布：front v48／math v2
Stone 看完數學對照圖後選 A（保留事件頻率）。正式三模式標準差按各自成本正規化：base 13.318141→15.981769（+20%），bonus 1.660719→2.158935（+30%），superbonus 1.482440→1.927172（+30%）。RTP 仍 96.02%／96.05%／96.08%；零／有派彩、自然 FG 觸發、收集、最高升階等級聯合機率與封頂獎機率保持。至少回本／中位派彩會改變，具體比較與限制見 math_volatility_1130/README.md。

只上傳三張 LUT，book／index 逐位元不變；scratch replan 0/0，get_game 已確認 math v2／front v48。未更新送審版本、未重新送審、未更換商店圖。200,000 本規則、SDK 格式／SHA／派彩、冪等與核定 A 逐項相等均通過；compliance 2-/3-star 0 FAIL／0 WARN，正式分析與試玩加權資料已重建。

math-sdk/games/SumoMonkey/volatility_profile.py 與 run.py 已接入核定變更；重跑會識別已套用，不會疊加放大；來源／math v1 備份 `_upload_backups/SumoMonkey-before-math-A-20261130-202411/`。原有 run.py 效能修改保留。

打包前與上傳前 preflight 0 FAIL；3 個既有 WARN（A5既有美術／層級啟發式、A9內部舊名、B11既有未引用檔）逐項處置沿用本輪美術驗收。本次共用 Claude 複查工具更新導致舊報告失效，已以同一角色來源與原始錄影重查；為符合每段證據表上限，縮短診斷片停留與章節間隔，並明列剪接點，保留全部8骨架／4手繪演出，切段清單與原片均在證據內。最新報告：/Users/stone/stake-engine/qc-hub/claude-review/reports/sumo-monkey/20261130-225838-ffb6b6/index.html。逐項結果與確認依據見 design/qa/math_volatility_1130/character-policy-dispositions.json。

完整交付：design/qa/math_volatility_1130/、upload/SumoMonkey/art-source/math_20261130/；upload/SumoMonkey/math/ 與正式來源／核定 A 逐檔 SHA 一致；前端466檔與正式build相同。下文為歷史紀錄。

---

# 2026-11-30 美術更新已上傳發布：front v48／math v1
Stone 已明確要求「上傳發佈」。已把核定美術與 portrait 遮罩生命週期修正發布為 **front v48**，數學維持 v1。前端466檔：上傳7檔7,070,663 bytes，刪1個舊bundle，459檔不變；上傳後replan 0 upload／0 delete，get_game確認v48。縮圖與封面完整保留，平台商店圖未更動；approval仍closed/locked，未移動送審版本、未重新送審。

最新角色錄影已從修正後的正式build重錄：兩隻各8骨架動作＋4手繪演出，約30fps原片（MG1490格、FG1527格），無執行錯誤。已用來源SHA綁定後呼叫 after-render，報告 `/Users/stone/stake-engine/qc-hub/claude-review/reports/sumo-monkey/20261130-171856-2d1f6a/index.html`。本版3個待確認項目皆以密集原始格與來源程式逐項確認非缺陷：下蹲中間格被8fps抽樣略掉、回收時段實為legacy celebrate或drawn salt、腳下橢圓為650ms獨立塵土fx；舊6項也留處置對照，未靠忽略FAIL放行。驗收閘門passes，165張原生手繪素材前後輪廓對照0 LOST／0 GAINED，角色圖片44檔及骨架／動作／節奏未改。

打包前、上傳前preflight均0 FAIL；最終3 WARN（A5 116個既有啟發式提示，115張舊圖逐位元一致＋1條既有直式比例；A9六檔內部舊名；B11八個既有未引用檔1.7MB）均有處置。官方self-check delta、警告、最新原片、逐項證據、上傳與平台回讀在 `design/qa/release_1130/`。打包腳本 `design/stage_art_20261130.py`；備份位置見該目錄stage-result.json。

下文保留各階段的歷史紀錄；「未發布／角色複查未完成」是當時狀態，已由本段與最新證據取代。後續角色或玩法改動仍遵守先給示意，不把本次上傳授權擴成改新動作。

---

# 2026-11-30 Stone 指定先做美術：第一批原始樣張已出，待確認
Stone 看過第一組示意後說「先做美術」。本輪先做桌機、手機及五類符號的美術方向樣張，沒有改正式遊戲。位置 `design/qa/review_1130/art_v1/README.md`；選用桌機 `raw/desktop-art-styleframe.png`、手機 `raw/portrait-art-styleframe-final.png`、符號 `raw/symbol-styleproof.png`。手機初版保留了參考裡 J 牌翻側面的瞬間，另出單格回正版本；初版是中間稿。
Claude 已看實際參考並撰寫提示詞，Codex 用內建 imagegen 原文生成；四張原圖（含手機初版）均核對本聊天實際生成紀錄的提示詞、輸入路徑／指紋／順序，保存檔與工具原檔逐位元組一致。這是 style frame 候選，不是 sprite、角色分層或實機驗收；**待 Stone 看過確認後才進正式補畫／分層／整合**。平台、upload、數學、動畫均未動。

# 2026-11-30 已核定六步計畫，所有項目先給 Stone 看示意
Stone：「好 都要先給我看示意圖或示意影片」，後續「繼續」授權繼續製作示意。先做本輪六步的具體對照、配置與演出分鏡；未經 Stone 看過確認，不改正式程式、素材或數學，不打包發布。範圍記入正本 `game-reskin/references/house-rules.md` H6。示意需區分「現版／提案／既有動作借用／待製作」，不可把概念預覽說成已在遊戲裡完成。

第一組已製作：`design/qa/review_1130/previews/README.md`，包含 13 張圖、六段短片、39 秒合輯與逐頁預覽。角色新增動作先以意圖分鏡標示，片中只借用既有姿勢；新掛點與補底未做。**全部待 Stone 確認**。本輪只新增 QA 示意與文件，正式 src、素材、數學、upload 與平台均未修改。
新核對資料：用 staged math 三模式 200,000 本與權重串流精確加總，主遊戲無獎 71.0662%、收集 6.6883%（長期平均約 14.95 轉一次）、自然 FG 0.394809%（約 253.29 轉一次）；自然觸發 FG 至少升一級 67.6360%。完整數字、條件與指紋見 `previews/math-audit.json`，不能寫成固定間隔，也不能直接當作退件因果。

# 2026-11-30 退件診斷（尚未修改遊戲）
Stone 提供的新評語標籤為 **Limited gameplay depth / Low quality assets / Poor animations**，原文與診斷在
`design/qa/review_1130/退件診斷.md`，附本次回饋截圖、來源指紋和既有實機幀。唯讀 get_game 確認平台最新 front v47 / math v1、未核准；**評語截圖沒有審查引用版本，不能寫成已確認審的是 v47**。
已確認的現況：全盤待機週期 28 秒、每 1.4 秒僅一格；直式觀眾與旗幟關閉，390×844 的左右流蘇中心約在畫面外（x −11.9 / 401.9）；角色日常仍反覆 ready / ready_up，小獎與 feature 分級待重新對照。玩法深度／美術品質具體原因未明，需真 book 頻率與同尺寸比較，沒有據此改數學。
本輪只記錄與診斷，未改 src、素材、build、upload、平台；未新錄實機（swap 已用約 8 GB），未宣稱修正完成。下一輪從背景可見動態、角色日常動作、盤面節奏與玩法期待點一起處理；細節與驗收條件在診斷。

# Current package — crouch held while the reels run, PUBLISHED front v47 / math v1 (2026-11-26)
v46's 'ready' was a fixed 1.3 s one-shot: he stood up before the first reel landed (reels ~2 s). Now 'ready' is a 0.8 s
loop (one cosine pulse, keys every 1/60 s; the 1/30 s sin^2 version scored 0 on the kit's loop check) and 'ready_up' a
0.4 s stand-up; bookEventHandlerMap broadcasts mascotReadyEnd once the board spin resolves (all reels stopped). Measured
(console probe): a free spin that pays nothing starts the next on the same millisecond, so through a dead streak he
stays down; a 6 s fallback stands him up. Mixes: idle->ready .18 (the crouch-in), ready->ready_up .06, ready->punch .18.
Build chain: sumo_add_ready.py --check and sumo_crotch_specks_1126.py --check (not reverse-tested).
Checked on dist/sumomonkey-v47a: MG dead spin every 0.12 s (down at 0.27 s, up at ~2.35 s after the last reel), small
win (stand-up then punch at the board, continuous), turbo (crouch ~0.4 s, punch takes over), Space-hold and FG clip
sequences (probe2.mjs), pixi extract of the figure alone at rest and through the crouch: 0 detached components at
alpha>8 (MG); FG 33 frames: only 1-2 px components at alpha 9-10 (invisible), 0 at alpha>16.
Correction to v46's note: the thigh layers still carry detached fur specks OUTSIDE the crotch zone (MG 51+25 comps,
FG 40+26, alpha up to 255), not "alpha <= 8"; they stay covered by other parts in every filmed pose (extract above).
silhouette_diff.py was not run; the layer diff (50 px removed in the crotch zone, 0 other alpha / RGB changes) and
the extract counts stand in for it. Stage design/stage_v47_20261126.py (3 up / 1 delete), log upload_v47.log.

# Current package — spin crouch, PUBLISHED front v46 / math v1 (2026-11-26)
Stone 「用工具做新的蹲低」 (the option promised 「轉時蹲低」; v44/v45 had no spin-time move and idle_weave moves no more than
the idle: 0.52 px/frame each vs punch 2.33). design/sumo_add_ready.py writes animations.ready onto both rigs the way the
kit builds its jump crouch (root -42, foot IK +42 so the soles stay planted, chest -4 deg and squash .025, gloves draw
in), 1.3 s one-shot: crouch 0.2 s, two gathering pulses, rise with a 5-unit overshoot; the other six clips are
byte-identical (asserted); sumo_generate_motion.ts now runs it last. Director: 'ready' is the lowest beat (never waits,
never cuts; any other action takes over). bookEventHandlerMap reveal broadcasts mascotReady on every spin (base + FG).
The crouch spread the thighs and bared 50 px of DETACHED fur specks in the crotch gap (MG 41, FG 9; dots between the legs
at the lowest point) → design/sumo_crotch_specks_1126.py cleared only detached components ≤15 px in the crotch zone from
layer + Spine image + runtime crop (identical pixels; crops/rig/bake unchanged; backup design/_cast_backups/crotch_specks_*;
marked in review_1126b/ready/removed_specks_marked.jpg). (Corrected in v47: detached specks further from the crotch
remain, opaque, but covered in every filmed pose.) Acceptance on the packaged build (dist/sumomonkey-v46a):
MG dead spins every 0.12 s at 1:1 + 2-4x zooms (knees, crotch, gloves), FG 4 s of spins, 390x844; kit check ready 100/0/0;
check_sumo_motion OK; probe: cues unchanged, ready plays each FG spin. upload/SumoMonkey/spine43 synced (rig + 2 images).
Stage design/stage_v46_20261126.py (7 up / 1 delete), log upload_v46.log. Picture review_1126b/蹲低動作_v46.jpg.
Not resubmitted. Not checked: real phone, autoplay button.

# Current package — royal twirl re-registered, PUBLISHED front v45 / math v1 (2026-11-26)
v44 registered the royal drawings on the whole object (rope + plaque); the generator drew taller bows / loops, so the
plaque came out up to 43 px short (the 10; A K J 12-16 px) and jumped at the 7 -> rest swap in game (caught on a 3x crop of
the published build, design/qa/review_1126b/royal_swap_3x.jpg; in-game bounds act_bounds.mjs showed the sprite mapping
itself was right). process_royals.py now: card_box (the ivory face) fits sx per axis, place_split scales the rope / bow rows
and the plaque rows separately onto the shipped ones, every drawing stands on the plaque's bottom edge at the rope's x;
the ema (L1, SX_MEAN) meets halfway with its whole width (its drawn roof eaves are wider). Gate check_symbol_frames OK;
in game the 10 now meets its rest card at the swap (royal_swap_v45.jpg); Space-hold 66/66 acts complete. Stage
design/stage_v45_20261126.py (33 up / 1 delete), log upload_v45.log. Summary picture 對照_v45_1126.jpg.
Checks and the builds they ran on: probe cue timing + idle replay + 390 small/FG + buy path + audio + Space-hold 106/106
+ FG 84/84 = v44 final code (dist/sumomonkey-v44a, same code as v45 except the 30 royal files and FRAME_RECTS); turbo
through FG = v44b (before the twirls / cue guard). Not checked: real phone, autoplay button (Space-hold only), 320x568.

# Previous — review 11-26 "Poor animations" answered, PUBLISHED front v44 / math v1 (2026-11-26)
Review on v43 (Stone confirmed): tag Poor animations only — "Board/symbol animations could be improved. Character
animations could be improved." (Low quality assets gone.) Diagnosis design/qa/review_1126b/診斷_1126b.jpg: v43 filmed
beside v28 (11-23, no animation tag) with the same books. Found: (1) the v43 ivory rope ring vanished on the ivory tiles
(v28's copper frame read at once); (2) the win move ran at SWELL 0.3 (~1.1x) and the royals, nine wins in ten, only
flashed; (3) FS trigger: ~2 s still after the salt and ~2 s after the Scatter acts; (4) per the maths 97% of base spins
showed the cast only idle/sway (dead 71%, <1x 18.5%, 1-2x 7.4%; pump >= 2x 3.0%). Cast hand-over spikes v43 9 vs v28 79:
the cast did not regress, it reacted too rarely.
Changes (all code except the royal drawings):
- WinCellFrame: rope_ring.png = the same painted rope in the royals' salmon, RING_ROPE 22 / RING_KNOT 1.45
  (build_rope_frames_1126.py salmon(); Stone picked C of design/qa/review_1126b/選項_中獎框_1126.jpg). Teasing columns
  keep the ivory rope.
- SymbolWinAnim: own pop (dip .94 → PEAK 1.3 → HOLD 1.13 breathing → 1), k scaled down by stateGame.winLitCells (≤6 cells
  full, 16+ at .45, no heap on a 16-cell win); royals swing about their rope loop (pivot 0.42 of the art height above
  centre; 15° on a replay, 7° on a fresh win where the twirl plays), others rock 4°; paper flash off on a royal twirl
  (it turned the blank backs into white cards).
- SymbolSprite: royals swing ~6.5° about the loop as they land (1.1 s, does not hold the landing's completion).
- Royal frame acts L1-L5 (Codex, design/圖騰逐格_20261126_小圖: make_refs.py blank faces → build_prompts.py → codex_imagegen
  two passes, picks.json → process_royals.py): the plaque twirls once on its rope; the shipped face (letter, the 10's
  handprint) laid on drawings 2 and 7, squashed to the drawn face (board minus thickness strip); per-axis registration
  (the generator drew the plaques taller/narrower; L1 sx .97 / sy .73); files at half resolution (FILE_SCALE .5, 440 KB).
  FRAME_ACTS / FRAME_RECTS / FRAME_ACT_SYMBOLS now twelve; check_symbol_frames.mjs reads both export reports.
- FS trigger (bookEventHandlerMap freeSpinTrigger): Scatters pop at once + frame impact, second pass with burst; land →
  door ~3.8 s (was ~8.4 s), no still stretch.
- Cast (Mascot.svelte): mascotWinReact at winInfo — punch under 1x, drawn pump from 1x — unless the spin goes on to a cued
  move (cuedMoveFollows: big setWin, freeSpinTrigger, boardExpand, banditMeter rung/rows); setWin >= 2x adds a pump only
  if none in the last 6 s; idle shadow-boxing (punch / weave) every ~8.5-10.5 s after 6 s with no round.
Checked on the packaged builds (see the v45 section for which build each ran on): probe v43 vs v44 (review_1126b/probe): shiko, trigger salt, rung
punch, dohyo salt all on the same beat (shifted by the shorter trigger); actlog FG 84/84 + 9/9, Space-hold 106/106 acts
complete (royals included); buy path to TOTAL WIN; audio probe every beat sounds; turbo through FG; 390x844 small/big.
Stage design/stage_v44_20261126.py (34 up / 1 delete vs v43; first backup _upload_backups/SumoMonkey-before-v44-20261126-172554
holds the real v43), log design/qa/review_1126b/upload_v44.log. Not resubmitted (Stone's; the review lock).
Open: dead spins (71%) still show the cast only idle between rounds; real phone memory (+30 small royal textures).

# Current package — painted rope win ring + teasing reel, PUBLISHED front v43 / math v1 (2026-11-26)
Stone 「做 做到上傳發佈」 after the FS ticket. design/build_rope_frames_1126.py (card_rope tiled round a rectangle, copper
disc on each corner, S 1.25; ROPE 14 / KNOT 1.7 / INSET 7 mirrored in WinCellFrame.svelte and Anticipation.svelte) →
smRopeRing, smRopeCol4..7 (Anticipation picks by stateGame.rows, clamped 4..7), smRopeWash. WinCellFrame: rope sprite +
copper discs (smFsPipOn) chasing the perimeter, same snap/breath. Anticipation: wash (alpha pulse), rope column,
3 shide (v9Shide1/3/5) swaying from the top rope, copper discs above/below the reel. No code-drawn frame left per
check_review_tags; its flat-fill WARN on rope_* is a false positive (thin rope / translucent tint in the game's flat
screenprint copper). Evidence design/qa/review_1126 (框_改前改後_v43.jpg, film_v43, zoom_ring_v43.png, upload_v43.log).

# Previous package — painted FS ticket, PUBLISHED front v42 / math v1 (2026-11-26; v41 + pips pre-scaled to 64 px, title fit)
Stone picked option A of design/qa/review_1126/示意_FS計數牌_1126.jpg. FreeSpinCounter draws Sprite smFsTicketL /
smFsTicketP164 / smFsTicketP124 (+Lit at the top rung) and the pips smFsPip / smFsPipOn (64 px, Lanczos) from design/build_fs_ticket_1126.py (card_frame nine-sliced
around panel_paper; FRAME_MARGIN 23 / 15 / 13 game units must match `FRAME` in the component). Pips = smBtnDisc /
smBtnDiscOn in v41 (aliased at ~33 px) → smFsPip(On) in v42; title ink on paper, scaled to fit inside the frame (titleFit). The code-drawn rect, title band and copper top-rung outline are gone. Still flagged
as "border effects": WinCellFrame (win ring) and Anticipation (teasing column); Stone has not asked for those yet.
Evidence design/qa/review_1126 (film_v41*, portrait_ticket_v41.jpg, v41_lit_7rows.jpg, upload_v41.log).

# Previous package — ship weight, PUBLISHED front v40 / math v1 (2026-11-26)
Engine docs (read 2026-11-25) name bundle size / load time as review criteria. v39 downloaded 79.4 MB before the intro card,
103.3 MB before the first spin (pixi loads images in a worker → measure with a server-side request log, not resource timing:
design/qa/review_1126/tools/load_probe.mjs + scratch serve_log.py). design/slim_assets.py converts every static sprite PNG
over 1 MB to webp q90 and every sumo wav of 100 KB+ to AAC m4a 160 kbps (afconvert), moves the originals to
design/_png_sources/<path> and design/_wav_sources/sumo/, patches src refs + spritesheet json + Sound.svelte. Gate
`slim_assets.py --check` is in the build chain (fails on a heavy PNG/wav back in static or a sprite path that does not exist).
**Builders that WRITE one of those PNGs into static (build_door_1123, build_bar_beam_1124, build_board_wells_1124,
import_backgrounds, pack_banana_particles …) → rerun slim_assets.py afterwards; builders that READ them must read
design/_png_sources.** gbBgFeature preload removed (unused; Buy Bonus card loads bg_feature via CSS).
v40: 40.0 MB before the intro card, 47.6 MB before the first spin, frontend 113 → 58 MB. Evidence design/qa/review_1126
(報告.md, 診斷_1126.jpg, 對照_v39_v40.jpg, 畫質對照_webp_1126.png, films, audio_v40, mute_v40, buy_v40, upload_v40.log).
Open: the three code-drawn frames (WinCellFrame, FreeSpinCounter ticket, Anticipation) — Stone asked for an FS ticket mock first.

# Current package — bar controls that read at their real size, PUBLISHED front v39 / math v1 (2026-11-25)
Stone (crop of the v38 bar): 「UI Bar這樣讓按鈕都看不到了」. The whole Prize Medallion plate as every round control left a
paper face of 0.45 of the button; icons at 0.62-0.82 in the plate's ink sat on its black floral ring (autoplay arc =
part of the ring, turbo = hairline outline, Spin's white arrows on the ivory flowers); disabled = dark plate under dark
ink; the beam's 132/200 iron brackets covered both ends, so menu and turbo sat on iron (D7).
design/build_bar_buttons_1125.py → sumoUi/button_disc(_on).png (the medallion's rings, lathe-clean radial median, no
flowers; face .345 radius, art .47) and spin_disc.png (whole medallion x1.16 isotropic, copper face .27).
uiTheme.ts end block: betIconScale .18, iconScales per icon (ink radius <= .30), buttonPlateDisabledTint 0xb4aea2,
buttonIconDisabledAlpha .5; print block icons.turbo = smIconTurbo (sumoIcons/turbo.png, filled bolt).
SHARED components-ui-pixi: theme buttonPlateDisabledTint (0x6b6b6b) / buttonIconDisabledAlpha (1) — defaults = old
behaviour; UiButton reads them (icon alpha always passed). setUiTheme is a SHALLOW assign: never pass a partial
`sprites` / `icons` map in a later block.
build_bar_beam_1124.py: brackets S 76, iron() opened at source size (no hanging post outlines), beam ends inked; the old
medallion plates now go to design/_unused_static_1125. Gate design/check_bar_buttons.py (build chain, reverse-tested).
Evidence design/qa/review_1125/bar (cmp_1440.png, cmp_p390.png, v39_states.png, v39_drawer.png, v39_auto_bar.png,
v39_sizes.png). Stage design/stage_v39_20261125.py, log design/qa/review_1125/upload_v39.log.

# Previous package — warp in-betweening kept only where it beats v36, PUBLISHED front v38 / math v1 (2026-11-24)
v37 measured against what v36 really showed (hard swap PLUS its lean-in): summed swap jump 54-72 % of v36 per move,
but 9 swaps were worse. design/sumo_frames/warp_table.py drop_worse() now replays every swap as the game plays it
(tracks.mjs runs sumoFrameTimeline in node → _tracks.json) and drops a pair (both ways) whose warped swap jumps more
than 1.05x the v36 lean swap; it keeps its lean. 8 pairs dropped, 290 warps kept (`dropped` list in the json;
check_frame_warp.mjs accepts it). 3 swaps still 7-28 % above v36, all small (3.5-5.2 k px vs 35 k max), 1-frame holds.
CastFrames: a cheer release caught mid-push eases the push out over WARP_EDGE frames (residual) instead of snapping.
B3 preflight WARN on this upload is mtime only (export_frames rewrote identical meta/warp json after the build).
Stage design/stage_v38_20261124.py, log design/qa/review_1124c/upload_v38.log. Not resubmitted (Stone's call, 11-26 02:56).
Limits unchanged: stand<->crouch and arm swaps only drop to 75-90 %; stomp landing and salt throw stay a snap by design.

# Previous package — warp in-betweening of the drawn moves, PUBLISHED front v37 / math v1 (2026-11-24)
CastFrames draws the drawing as a Mesh (21x29) instead of a Sprite; sumoFrameTimeline.warpAt gives, per frame, how far
to push it toward the next drawing (last min(3, hold/2) frames) or pull it back toward the previous (first frames);
sumoFrameWarp.ts samples the displacement grid (sumoFrameWarp.json, 28x40 per pair, int8 x 0.5 px, base64) built by
design/sumo_frames/warp_table.py (DIS optical flow on the shipped atlases, median per cell, blur, scaled until no cell
squashes below 0.4); export_frames.py runs it; design/check_frame_warp.mjs (in the build chain) fails a stale table.
No pair for the swap into the shiko / salt cue drawing (snap kept). Lean only where no warp. Anchor read every frame
(a swap-only read left the first drawing half a body off its foot — caught in game before publish).
Evidence design/qa/review_1124c: morph_eval.py (offline, real holds), 相撲猴_程式補格對照.mp4, game_v37*/ films + chk_*.jpg.
Limits: swaps between very different drawings (stand<->crouch, arm swaps) only drop to 75-90 % of the hard swap.

# Current package — MG pump round 8, PUBLISHED front v36 / math v1 (2026-11-24)
One drawing e_r__q (design/art_request_1124h, pick b, finalize_round8.py) between the MG pump's rest pose and its first
in-between; export_frames.path() inserts e_<a>__q when present. Steps r->e 0.125, e->q 0.131 (later 0.086-0.134);
in-game entry swap 30.8 -> 23.4, exit 25.3 -> 19.8 (castfilm/energy, review_1124b/film_c). Only sumo_mg_pump changed.

# Current package — smoother everyday cast hand-overs, PUBLISHED front v35 / math v1 (2026-11-24)
Stone 「右邊角色平常動作銜接再順一點」. Measured, not guessed: design/qa/review_1124b/tools/probe.mjs logs per frame the
skeleton clip (SumoFigure root label now carries it), the cast's own part motion and the drawing on show;
castfilm.mjs + energy.py record the cast region at 60 fps. Changes: sumoMotionScene idle<->idle_weave mixes .32/.4
(per pair; defaultMix .12 kept for the cued punch); director: acknowledge 1.0 s, a sway within ACK_GAP_MS 1200 of one
ending is dropped (check_sumo_motion.mjs tests it); Mascot restMixFor: pump .3 / others .15, CastFrames REST_MS
316 / 160 to match; sumoFrameTimeline.retime borrows only when the lean is non-flat (only mg_pump r>q affected).
Left: the MG pump's first in-between (q_r__m_r_r1) is ~2x the later steps (rear glove ~50 px vs 10-25) — needs one more
drawing between r and q (art, offered to Stone); the drawn moves stay ~14-20 drawings/s by design.

# Current package — the bet bar from painted parts, PUBLISHED front v34 / math v1 (2026-11-24)
Stone picked 選項_下注列_1124.jpg (「照示意換」). design/build_bar_beam_1124.py → sumoUi/bar_beam.png (two planks from the
frame posts + iron corners, barSpriteSlice 150), bar_cell.png (slip 3.2:1), button_medallion(_on).png, spin_medallion.png.
uiTheme.ts 'print' block end: sprites bar / barCell / base_ticker (portrait readouts) / button / buttonActive / bet,
barCellPlates true, barCellInset 7, valueFontFamily GAME_FONT (dot-matrix receipt font no longer used by the bar).
SHARED (wp-banandit packages/components-ui-pixi): theme `barCellPlates` (default undefined = off), `barCellInset` 14,
sprites union + 'barCell'; LayoutBottomBar draws four always-mounted plate slots (a growing {#each} re-created its
items and pixi-svelte appended them LAST, covering the Bet readout) and drops the rules/breather when on; the bar
message scales to the plate height only when plates are on. Other games: no change (flag off).
i18n: collectTip shortened to two lines; heistOn / yokozunaOn / freeSpinsOn / introBanditTitle / introBanditBody and
new introCollectBody / introTierBody / introCapBody / waysTag in 16 languages; FeatureIntro reads them.
Checked: bar 1440 / 1024x768 / 800x450 en, 1440 de, 390x844 portrait, hover on every control (copper rim, no grey),
intro de + en at 1440 and 390. Stage design/stage_v34_20261124.py, log design/qa/review_1124/upload/upload_v34.log.

# Current package — v32 + skin robustness, PUBLISHED front v33 / math v1 (2026-11-24)
- Skin URLs absolute (new URL(base…, document.baseURI)) + preloaded; paper-colour gradient under the panel paper.
  Checked served from a sub-path (dist root on :4232, game at /sumomonkey-v33a/) and with the skin images blocked.
- Short screens (max-height 420): panel rim 3px, chip slips 2px (a later @media block so it beats the slip rules) —
  the layout at 400x225 now equals v29 (v29 already cut the bet-amount row there: pre-existing).
- Copper slips keep copper on :hover (hover selectors outranked the copper ones).
- fonts.ts: SumoReceipt loaded from new URL('fonts/sumo/…', document.baseURI) — '/fonts/…' 404'd under a sub-path, so
  on the platform the bar had been in a fallback face. Same bug in live Sushi Monkey (hands-off).
- i18n: firstSpin / nextSpins / plateUpgrade / chefMeter now 16 languages; FS ticket rowsCount / maxLevel / meterReward;
  each cut-in line and the ticket line shrink to their room (fitWidth / progressFit).
- Captured on the packaged build: menus 1440 (+ hover rest/hover), 390x844 pay table / settings / buy, 400x225 buy /
  bet / auto (vs v29), cut-in de/fr/ru/fi/pl/hi/ja, FS ticket de portrait, 7 rows 1440 + 390. Not captured: the
  insufficient-balance notice and the error dialog (MAX bet was affordable), 320x568, rules at 400x225.
  Stage design/stage_v33_20261124.py, log design/qa/review_1124/upload/upload_v33.log.

# Previous — board backing + painted panels, PUBLISHED front v32 / math v1 (2026-11-24)
After review 5.7 "Low quality assets" on v28 (v29–v31 not yet reviewed; resubmission unlocks 11-26 02:56, Stone's).
Stone 11-24 「照你的繼續做」. Only the game's own painted parts; no new generated art.
- Board (BoardFrame.svelte): gbFrameBg (flat cream square) replaced by smBoardPlanks (charcoal-stained planks from the
  frame posts) + smCellWell1-3 (one paper well per cell), in the board's own coordinates (same transform as
  BoardContainer) and masked like BoardMask, so wells follow the 140 grid at 4-7 rows and through the dohyo rise.
  Drawn under gbFrameEdge. frame_bg.png moved to design/_unused_static_1124 (the builders read it).
- Medallion value (SackBadge.svelte) and the Rikishi's collected-value tag (BanditCollect.svelte): painted paper slips
  (l2_k plaque with the K painted out): smSlipPaper / Copper (>=10x) / Red (>=100x), smSlipWide. Ink count digits.
  Builder design/build_board_wells_1124.py.
- Panels (Modals.svelte block "11-24 PAINTED PANELS" + ModalPayTable / ModalGameRules / ModalBuyBonus /
  ModalBuyBonusConfirm): reel housing frame as CSS border-image (sumoUi/panel_frame.png, slice 84, 52px / 30px on
  small screens, round), board paper ground (panel_paper.jpg), slips as border-images for buttons / rows / chips
  (sumoUi/slip_css*.png: the slip with a plain middle), buy cards in card_frame.png. URLs handed in as CSS custom
  properties (--sm-*) through $app/paths base. Builder design/build_menu_skin_1124.py.
- i18n: rowsChange / spinsBadge / dohyoRise keys (16 languages) for the cut-in and the rise caption.
- Checked on the packaged build (dist/sumomonkey-v32a, served by a ThreadingHTTPServer with a 256 queue: the plain
  http.server dropped connections and showed fake load failures): 1440 base + medallion round + FG to 7 rows, small win,
  JA cut-in, idle at 1024x768 / 800x450 / 400x225, 390x844 FG; menus at 1440 (all) and 390 (pay table, settings, buy). Frame-act webps are alpha-cut.
  Evidence design/qa/review_1124/ (mock_board.jpg, mock_medal.jpg, shots/). Stage design/stage_v32_20261124.py,
  upload log design/qa/review_1124/upload/upload_v32.log; v31 backup _upload_backups/SumoMonkey-before-v32-20261124-172718.
- Left: the bet bar (Stone 先不動; mock offered 11-24), store thumbnail / cover still the 11-10 art.

# Current package — v30 + painted transition doors, PUBLISHED front v31 / math v1 (2026-11-23)
FG transition (TransitionAnimation.svelte, keys smDoor / smNoren unchanged): door.png and noren.png rebuilt by
design/build_door_1123.py from sumoFrame/frame_edge.png (posts → planks, frame nine-sliced), sumoSymbols/p.png (half
crest on the meeting stile) and sumoV9/nobori_* + shide_rope (noren). Originals in design/_backup_door_1123. Checked in
the packaged build at 1440 and 390 (design/qa/review_1123/doors_*). gbShutter / gbFsSign (flat) are still in
assets.ts but never drawn.

# Previous — v29 + look options A/B/C, PUBLISHED front v30 / math v1 (2026-11-23)
Stone picked all three mocked options: A DOSUKOI cut-in (BanditMeter.svelte) on the painted board v9Dosukoi, content
laid into its well (wl/cutX/textLeft in the script), BoardScrim, no own SumoFigure (the side cast punches on
banditLevelUp), no extra どすこい! text; B Scatter layers smSPlate / smSRibbon in SymbolSprite + SymbolWinAnim (always
mounted; art + act in their own Container so the ribbon stays on top), paytable smSIcon
(design/build_scatter_badge_1123.py); C wells textured by design/texture_wells_1123.py (re-runs from
design/_backup_wells_1123). Checked: cut-in phases 1440 en + 390 ja (cutin_*), board/win/FG card (sweep30).
Left (doors done in v31): Medallion value pill, flat board backing, the bar;
cut-in "ROWS"/"SPINS" words are English in every language (pre-existing).

# Previous — review 5.7 code-only round, PUBLISHED front v29 / math v1 (2026-11-23)
Review on v28: 5.7/9, only "Low quality assets", no comments (animation tag gone). Bounty Blade passed 2★ after the
same 5.7 (its fix list = template). Diagnosis design/qa/review_1123/診斷_1123.jpg. Stone chose: code fixes + make the
drawn cast smoother in code; bet bar 先不動 (its dot-matrix digits too); no new art this round.
- Drawn moves (CastFrames.svelte, sumoFrameTimeline.ts leanAt/retime, sumoFramesMeta `lean`): over the last 4 frames
  of a hold the drawing squashes about the foot line / shears (feet fixed) toward the next drawing (65 % of the gap,
  pixel-clamped inside the move's union bounds offline by design/sumo_frames/lean_table.py — export_frames.py runs it);
  a 2-frame hold before a big step takes a frame from the next drawing. Stomp landing stays a snap. Never blends two
  drawings (double exposure). Offline prototype + mp4s: design/qa/review_1123/tools/proto_tween.py, tween/.
- Hand-over: the skeleton eases to the idle's first frame (= rest drawing; SumoFigure rest/restMix/restFreeze →
  sumoMotionScene.toRest) for 160 ms, the drawing fades in 90 ms, the move's clock starts after; at the end the
  skeleton is snapped to idle 0 under the drawing and the drawing fades out. shiko → cheer: no fades
  (director.nextDrawn). A plain crossfade at an arbitrary idle phase showed doubled gloves — don't go back to it.
- First drawing is placed synchronously at init (it used to render one frame at the parent origin).
- PromptTag.svelte (painted win_tag + ink text, measured fit, bigger in portrait) under the big-win plaque, the FG
  intro / total cards and on the intro screen; BoardScrim.svelte replaces the full-canvas 50 % black on FG cards.
- Paytable H2–H4 names; fonts/sushi → fonts/sumo (SumoReceipt; OFL files kept); Sushi sprites/spines moved to
  design/_unused_static_1123 (not shipped). Upload 3 + 179 deletes + 9 moved, re-plan 0; preflight 0 FAIL / 2 WARN.
- Checked on the packaged build: every frame MG big win 1440 (entry/exit sheets f29_entry/exit.jpg), turbo, FG moves,
  intro / big win / FG intro card at 1440, 1024×768, 800×450, 400×225, 425×812, 390×844, de + ja; menus no network
  errors. Pixel bounds of every lean ≤ union bounds (0 px).
- Open (need Stone): look options mocked in design/qa/review_1123/選項_外觀_1123.jpg — A DOSUKOI cut-in on the
  painted card (sumoV9/dosukoi.png, unused since 11-19; the cut-in is a code-drawn white quad + full-canvas dim),
  B Scatter star plate + SCATTER ribbon (C6), C paper texture in the flat plaque wells; also flat FG transition doors
  (sumoScene door/noren/shutter), Medallion value pill, flat board backing, the bar. The receipt font loads from an
  absolute /fonts/sumo/… path — not verified on the platform.

# Current package — FG opening row filled, PUBLISHED front v22 / math v1 (2026-11-16)

The expanded FG opening now renders its existing top-padding symbols instead of leaving the first row empty.
Rises by 2–3 rows also receive ordinary inter-spin preview symbols above that native padding. Masks reveal the
cells smoothly; the next authoritative reveal removes the extra preview. No paying board, book coordinate,
collection value, math, symbol art or character motion was changed.

Verified on desktop 1440×900 and portrait 390×844: complete 4/5/6/7-row layouts, real SUPERBONUS opening (5 rows,
4 source rows), then the first real FG reveal. All first-reveal symbols/prizes match the book, offset returns to 0,
and no preview cells remain. Console/HTTP errors: 0. Full build and partial-expansion coverage check passed.
Staged frontend: 433 files, 3 changes + 1 obsolete bundle removed; hashes match the tested build without the QA stub.
Math v1, audio and platform thumbnail/cover remain unchanged. Existing audio B10 remains explicitly authorized.
Platform frontend UPDATED: v22, confirmed by publish receipt and get_game. Math remains v1. No approval is open; no submission requested.
Evidence/source: art-source/fg-row-20261116/; screenshots: preview-fg-opening-desktop.jpg and preview-fg-opening-mobile.jpg.
Backup: /Users/stone/stake-engine/_upload_backups/SumoMonkey-before-fg-row-20261116-232429/

---

# Current handoff — Dragon Tide-inspired character playback, PUBLISHED front v21 / math v1 (2026-11-16)

Sumo Monkey now evaluates its existing official Spine 4.3 rig live, with bone/IK mixing, a 0.30s celebration entry,
0.12s action entry and 0.24s return. Punches finish, repeated rewards coalesce, small wins/collections use a short
planted-foot stance reaction, and line replays no longer trigger hit/recoil. Idle phase continues across actions.
The approved v20 source art, six authored clips, weighted shoulders, placement and punch reach are unchanged.
App-local official 4.3.13 runtime is isolated; shared 4.2 packages and Dragon Tide are untouched.

Verified: full build, director cases, all six native clips, 465 transition frames/cast, all shoulder geometry guards,
78 authored and 73 transition render samples/cast, grouped silhouette review, desktop MG/FG and portrait DOSUKOI,
and 16 actual game-renderer native captures with no errors or visible new fringe/gap.
Staged frontend: 433 files, 3 changes + 1 obsolete bundle removed; hashes match the tested build, without local QA stub.
Audio B10 is the existing explicitly accepted reuse; math v1 and thumbnail/cover remain unchanged.
Platform thumbnail/cover are not updated. Platform frontend UPDATED: v21, confirmed by publish receipt and get_game; math stays v1. No approval is open.
Current evidence/source: art-source/motion-dragon-20261116/; current playback preview: sumo-current-motion.gif.
Raw Spine clips remain in spine43/{mg,fg}; the extra 播放銜接.gif documents game mixing.
Backup: /Users/stone/stake-engine/_upload_backups/SumoMonkey-before-dragon-motion-20261116-224222/

---

# Sumo Monkey — shoulder connection repair, 2026-11-16 (PUBLISHED front v20 / math v1)

Stone: 出拳的手跟肩膀連接處非常分離感；完成後上傳發布。
The front upper-arm region was one rigid piece rotating over the chest. Its shoulder root now shares weights with
the chest only around their painted overlap, with a smooth spatial falloff; the distal upper arm, elbow, fist,
all original bones/constraints/animations/draw order, source pixels and character placement remain unchanged.
Both MG and FG are repaired. No new shoulder overlay and no reduction in the punch's reach.

Rebuild: `node design/sumo_generate_motion.ts --no-gif` → `node design/sumo_export_motion.ts` →
`/Applications/anaconda3/bin/python3 design/check_sumo_shoulders.py --prove-guard` →
`/Applications/anaconda3/bin/python3 design/sumo_preview_motion.py` → `pnpm build`.
The official spine-motion CLI still builds the existing rig; `sumo_skin_shoulders.ts` adds the source-configured
weighted mesh. The 4.3 runtime evaluates its actual vertices; SumoFigure draws and blends that bake as a Pixi mesh.
The kit report covers retained bones/motions; `geometry-check.json` covers the final weighted mesh.

Validation: 1,225 sampled poses and transitions per cast, no folded ink triangles; normalized triangle area
MG 0.504–1.190, FG 0.476–1.266. A deliberately damaged ink triangle was rejected. All 14 source PNGs per cast,
original motion and placement match v19; the other 13 layers retain their original affine bakes exactly.
78 rendered samples per cast cover all six clips at 0.12 s intervals and endpoints. Desktop 1440×900 MG/FG
punch/celebrate and portrait 390×844 DOSUKOI cut-in passed with zero runtime/HTTP errors.
Evidence: `design/qa/shoulder_20261115/` (task began 11-15); compiled QA shell `dist/sumomonkey-shoulder1116`.

Full build passed; 13 existing type diagnostics remain below baseline. The older symbol-mesh guard skips on the
missing Windows pngjs path; the new shoulder guard runs on this Mac and is part of the build chain.
Preflight retains the existing B10 (39/39 audio files equal SushiMonkey), explicitly accepted by Stone for this
release (「本次沿用既有音效並發布」). Existing audio is unchanged. The platform was read back as front v20 / math v1,
no approval open. Staging script:
`design/stage_shoulders_20261116.py`; frontend delta was 3 uploads + 1 obsolete bundle deletion, with 430 files reused.
Thumbnail/cover source drawing is unchanged; platform store images have not been updated.
Rollback source: `_upload_backups/SumoMonkey-before-shoulder-20261115-235625/`.


Release confirmed: uploaded 9,903,774 bytes; scratch 433 files; replan 0 uploads / 0 deletes. Publish returned
front v20 and get_game confirmed v20 / math v1. No approval was open, so no approval version was changed.
Receipts: design/qa/shoulder_20261115/{publish-log.jsonl,release-result.json}; packaged copies are in
upload/SumoMonkey/art-source/shoulder-20261116/.


2026-11-16 follow-up, Stone「有怪怪的毛邊嗎 有的話修一下」: audited both casts' source edges on light/dark
backgrounds, all six motion samples and 14 native Pixi extracts. No confirmed abnormal fringe, detached fragment
or joint exposure in the reviewed actual renders; normal short-fur ink/highlights retained. No art/code changes
and no new publication. Platform read back front v20 / math v1. Evidence: design/qa/fringe_20261116/.

---

2026-10-26 發布已驗證：frontend v5 / math v1；平台縮圖／封面未更新。

# Sumo Monkey — 手臂修正，2026-10-26

使用者指出 FG 前臂像腫一塊。原圖上下臂連續圓鼓塊造成輪廓不自然；MG 也有同類問題。本版重畫兩位角色前後側上下臂，共 8 層，改成連續、自然收窄的形狀，補齊肩、肘、袖口內的遮擋重疊。保留漫畫墨線、紙色、毛髮筆觸與 MG/FG 角色差異。

使用內建 ImageGen 產生來源，拒收仍分節腫大的 front 版本，採用每位角色連續的 back 版本再配準上下臂。generation/generation.json、registration.json 保留來源與變換；原圖、被拒候選是研究紀錄，不能當成現行成品。隱藏的上臂肩部重疊為 100px，未改動關節位置、動作幅度或人物尺寸。

以新的 spine-motion CLI 重建兩套 Spine 4.3，六個動作均 score100；idle 首格偏移仍有工具提示（MG18°/FG15°），遊戲維持 180ms 姿勢銜接。工具分數以外，已檢查 28 層亮暗底、兩套六動作五相位與臂部近照、401 格/角色轉場預覽，未見碎片、殘影、白邊、分離或關節露底。預覽使用真實裁圖及烘焙矩陣。unchanged-motion.json 證明骨架 bones 與 animations 完全未改。

實際本機遊戲測試：MG 桌機、FG 桌機、直式手機 cut-in 與結算；使用真實 bonus book28（本機 RGS stub），跑完25手、升至7排，總獎915.50，wallet/end-round 成功，console error 為0。手機平常隱藏側邊角色，角色在 cut-in 出現。runtime-qa/ 有實拍與console紀錄。這些截圖來自本機打包測試，並非平台上線畫面的聲稱。

完整建置通過，既有13項型別問題仍低於原baseline；資源、未定義參照與社交文案守衛通過。frontend419檔與正式 build 逐檔雜湊相同，未含stub或測試工具列。revision-consistency.json 核對來源層、全身合成、Spine images、runtime裁圖、build、staged包與bakes一致。數學7檔雜湊完全未改，FG每門檻+5手、4→5→6→7排維持現有真實數學。

當前正式來源：art-source/cast/、art-source/motion/、SumoMonkey-Spine43.zip；當前動作預覽：sumo-current-motion.gif。sumo-forearm-before-after.gif 與 preview-forearm-before-after.png 的左側明確為舊版、右側為新版。legacy/ 與較早 boxing/redissect-v2/polish/manga 內容為歷史紀錄。

本機 thumbnail/cover 已以當前角色重合成，亮度守衛通過且檢視200h構圖。依使用者要求，不上傳平台縮圖及封面；只更新遊戲frontend。發布結果見 platform-*.json。

---

以下為歷史交接記錄。

# Sushi Monkey — 交接文件

2026-10-05。本機可玩換皮版本，以使用者指定 GoBanandit 為模板。

## 使用者確認

- 名稱 Sushi Monkey／gameId SushiMonkey，5×4／1,024 Ways。
- 第七版日式漫畫墨線風格已核准；米灰主調、中低飽和暖磚橘、稀疏網點。
- 追加指示：盤面外框、Buy Bonus 框不做電腦視窗，改為壽司吧台木框與繩掛點單牌。其他獎勵面板仍採復古視窗。
- 兩隻不同的猴子師傅：MG 老練男師傅、FG 年輕女師傅；使用自有 #7 管線。
- 每隻 W 收集所有 P，固定 ×1。FG 師傅計數 4／8／12 各加 10 轉，之後依序移除整種 10／J／Q，替換成 P。
- Superbonus 起始計數 4、10 已換 P，沒有開場再加 10 轉。買入 100×／150×，Max 10,000×。

## 位置

- 前端：/Users/stone/stake-engine/wp-banandit/apps/SushiMonkey
- 數學：/Users/stone/stake-engine/math-sdk/games/SushiMonkey
- 暫存包：/Users/stone/stake-engine/upload/SushiMonkey/
- 離線預覽：http://localhost:4193/?rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en
- 預覽 fake RGS 只在 dist/sushimonkey-playtest；未送入上傳 frontend。
- node_modules 暫時連到同 workspace 的模板套件；未修改 shared packages。

## 實作

- 原創 H1–H4／W／P／S，兩套背景、兩位猴子師傅、木框與點單牌均用內建 imagegen 個別生成。沒有配送 Hacksaw 素材。
- 原稿：design/source、design/cast_delivery；核准概念：design/style_test_v7.png。
- 木框依實測透明開口九宮切片適配，底板與邊框分離，底排不被木樑蓋住。
- 角色依新圖重新切層／量關節與出手點；396 個加權頂點各角色檢查皆有效，九段動作保留。模式切換在丟盤完成及訊號遮罩時完成。
- 全畫面四通道 pixel／low-res／VHS／色差；CRT 開關存 localStorage。
- 原創合成音樂與瓷器／復古電子音效：36 cues、兩首 BGM。舊 heist audio 已移到 design/_template_reference。
- 生成時先將已刪除種類映射 P，再設 prize／reveal／Ways／collect，包含 padding；不改共享 reel strips。
- banditMeter 等 book 事件名稱保留相容，removedSymbols 可重建續玩 UI。en／zh／ja 新文案；其餘語系採 English fallback。

## 數學結果

- 正式生成及最佳化：base 100,000、bonus 50,000、superbonus 50,000。
- 實測三模式 RTP 均為 94.50%，每模式皆有 10,000× 封頂本。LUT 指標在 design/math_metrics.json。
- check_books.py 對全部 200,000 本通過，489,020 收集事件；三階替換的後續盤面都有樣本。check_plate_replacements.py 通過。
- 5,000×／10,000× 尾端機率已記錄；官方星級門檻未提供，沒有宣稱星級審核通過。

## 視覺與本機檢查

- Build 通過；59 個 asset paths、36 cues、undefined refs、social words、symbol/banner/sign mesh guard 通過。
- 型別檢查仍有模板／shared 已知 17 個 baseline issues，無新 issues；不宣稱全專案型別零錯誤。
- 瀏覽器離線檢查：主遊戲收集；4 scatter→12 spins；MG→FG 換人；第一／第二階加轉→22／32 spins；10／J→P 提示；大獎、32轉結算及換回 MG。檢查期間沒有 console errors。
- 桌面 1366×768 與手機 390×844 的木框確認不擋底排。截圖：design/sushi_counter_desktop.jpg、sushi_counter_mobile.jpg、sushi_freegame_desktop.jpg。
- 70px 符號表：design/style_delivery_sheet.png；個別資產 style gates 全通過，完整數值 design/style_metrics.txt。
- 縮圖 200px 目視完成：BG mean223.8／p10 190.6／dark0.5%；FG 真 RGBA、透明73.9%。

## 包裝與限制

- 暫存包包含 frontend／math／1024 BG+FG+provider logo／1920 cover BG+FG／README。
- 未產出 ZIP；未更新平台，未驗證正式平台 session。仍需平台端 integration／官方審核。
- 平台提交前依其要求跑完整認證檢查；本文件只列實際完成的本機與 book 檢查。

## 圖騰外框追加調整

2026-10-05：依使用者指示，A／K／Q／J／10 的外框改為手繪米色菜單紙籤。去除電腦標題列與控制按鈕；不規則墨邊、少量乾筆及折角，文字仍由程式置中。正式資產 low_label.png 已同步本機預覽與 upload/SushiMonkey；平台未更新。

## 全圖騰框與 FG 斬擊演出

2026-10-05：全部盤面圖騰加入共同紙籤底框，在 spin／land／win／static 都保留。FG 升級改為持刀師傅特寫、粉色斜斬、實際分割文字與紙籤的兩半遮罩、26片碎紙、盤子彈出及加轉重擊字樣。單階約3.57秒；一次跨多階依序表演每個新刪除種類，總加轉使用 book 原值。顯示「從下一轉開始生效」，不修改當前盤面或數學賠付。

新增師傅持刀原稿 design/source/ui/chef_cut_in.png，內建 imagegen；提詞同目錄 chef_cut_in_prompt.txt。音效使用本款原創 whoosh／瓷器重擊疊層。

本次 build 完成：61 asset paths、36 audio cues 與既有 guards 通過，type baseline 仍17。新持刀特寫 style gates 通過（colors95 65／soft47.2%／非強調色chroma9.6／fit65.5%）。本機在第一階10斬擊停格確認真實切半與碎片，恢復後觀察18/20轉繼續運作，無 console error。截圖：design/sushi_all_symbol_frames.jpg、sushi_chef_slice.jpg。已同步upload，預覽暫停功能僅在離線stub。


2026-10-06：開場已有替換的 Superbonus，在 FG 介紹關閉後、第一轉前播放 10 → 壽司盤斬擊。開場僅展示既有替換，不加轉；字幕改為「從第一轉開始生效」，結尾顯示更多壽司盤。一般 FG 起始計數仍0，後續收集升級照原規則。

開場改版 build 與 upload staging gate 通過；本機 Superbonus 介紹後停格確認切半 10、第一轉生效字幕、總轉數10。截圖 design/sushi_opening_slice.jpg。

2026-10-06：FG斬擊結果的大盤縮至86%並上移，與替換文字留白。箭頭和小盤以 CanvasTextMetrics 實際字寬共同置中，固定2.5%面板寬間距，支援10／10 J／10 J Q不同長度。前端build完成，已同步本機與upload，平台未更新。

2026-10-06：兩隻猴子的頭／軀幹接縫改為共同頸部權重場（頸點上65至下40px的smoothstep），頭24×28、軀幹24×72網格；袖口上緣沿用同一衣領變形。獨立頭轉限制idle3.2°／反應9°，頭位移55%，保留身體與手勢演出。generator備份為generate_monkey_spine.mjs.neck-backup，兩份runtime JSON和atlas已同步build／預覽／upload。

2026-10-06（風格對照）：依 Hacksaw 整套轉錄開第八版美術需求 design/ART_REQUEST_2026-10-06.md（A–H，採壽司店實物版）。程式端：body 底色由模板叢林綠改 #E4E0D4；載入頁改為單一 400×25 黑底橘條（無百分比／提示）；畫面字型統一 Bungee，數字暫留 Anton；開場說明格改米紙卡過渡版；大獎時長改 BIG 1.8／SUPER 3.6／MEGA 3.6／EPIC 7／MAX 9s，5×以下 0、5–15× 1.5s。轉輪錯開與音效擴充未動（理由見需求單）。Build 與內建 guards 通過；本機確認開場、底色、轉場與 FG 進場，大獎完整時長未在本機跑完。已同步 upload，平台未更新。

2026-10-07（轉場）：使用者要求改成像 Go Banandit 那樣「壽司店開門關門」。TransitionAnimation.svelte 改為木格拉門：等師傅丟盤 → 兩扇門從畫面兩側滑入（560ms，加速＋碰撞回彈）→ 暖簾從門楣落下並晃動 → 關住時換場（oncover）→ 拉開（620ms）。節奏與 Go Banandit 鐵捲門相同；舊的訂單終端 glitch 轉場已停用（原檔備份在 session scratchpad）。門與暖簾由 design/build_sushi_door.py 程式繪製（§0 墨線、木色取自盤框、米紙格、暖簾中央剖半海苔捲印記）。音效暫用既有 shutter_down／shutter_slam。本機確認 FG 進場時門關上、換成 FG 師傅後打開。未同步 upload。
2026-10-07（轉場音效＋美術需求）：新增原創合成木門音效 door_slide／door_clack／door_open（design/generate_door_audio.py，固定種子、32kHz），轉場改播這三個（關門、碰合、開門），不再借用 shutter_down／shutter_slam。音效 cue 36→39，check_audio 通過。手繪門與暖簾正式版的需求開在 ART_REQUEST_2026-10-06.md J 項。未同步 upload。

2026-10-20: Platform UPDATED — frontend v9 successfully published; get_game confirms v9 and approval conversation references frontend v9 / math v2. Post-upload plan: 0 actions. Approved math v2 retained (96.55%, 10,000× in all three modes). No reviewer reply was sent; issue closure remains with platform review.


2026-10-20 RTP retarget: base 96.02%, Dinner Service 96.05%, Omakase Course 96.08%. Only LUT weights changed; books/payouts/costs/10,000× cap preserved. Source mode targets and optimizer slices now agree, rules/menu/confirmation use correct per-mode figures. Backup: /Users/stone/stake-engine/_upload_backups/SushiMonkey-rtp9655-20261020-092440 (266 verified files, restore.py). Platform UPDATED: frontend v10 / math v3 published and verified; approval references v10 / v3. Both post-upload plans show zero actions. Prior frontend v9 / math v2 at 96.55% retained in the verified backup.

2026-10-20 (review: "Sushi Plate mechanic is unclear"): root cause — SackBadge drew the copper `plate` digit PNGs on a copper disc (same colour), so no value was visible and the disc, sat over the two maki, read as a coin. SackBadge is now a paper chit on the plate's lower rim (maki stay visible): copper digits on paper below 10×, charcoal `count` digits on a copper chit from 10×, thicker rim from 100×; same offset in BanditCollect hop/flight. Paytable P row: chit on the icon + every value listed (1,2,3,4,5,10,15,20,25,50×; FS also 100×, 250×, from game_config base_prizes/fg_prizes); rules paragraph lists them too and names the plate "with two tuna maki". Verified in playtest (book 18886: 2× and 25× plates). Frontend staged (backup _upload_backups/SushiMonkey-frontend-1020-1319.tgz) and uploaded to scratch (re-plan 0 actions); Platform UPDATED: frontend v11 published; approval references front v11 / math v3. Math unchanged.

## 2026-10-23 final character motion integration

User confirmed actual board expansion, 4→5→6→7 rows, +5 spins per meter rung.
MG and FG are different sumo monkeys. ImageGen created isolated-part atlases;
`design/sumo_build_layers.py` extracts padded connected shapes and aligns joints,
`spine-motion character` generates the delivered Spine 4.3 JSON and six clips.
Both final reports: PASS, scores95–100, no joint/seam warnings. The idle score95
includes a minor IK acceleration observation; it remains above the tool's80 gate.

Shared pixi-svelte Spine runtime is4.2.74. Rather than changing shared packages,
`sumo_export_motion.ts` evaluates the4.3 output including IK/physics at30fps;
SumoFigure draws those regional affine transforms and interpolates samples.
Runtime uses cropped textures (original full-canvas layer coordinates preserved).
New motion responds to transitions, meter rises, wins, and the animated FG cut-in.
Source rig, reports, both GIFs and reproducible scripts are in upload art-source.
`sumo_preview_motion.py` renders six-clip proof GIFs from the same game transforms.

## Final math and live-round proof

Final math contains100,000 base /50,000 bonus /50,000 superbonus outcomes.
Full200,000-book walk passed with73,425 expansion events, actual4/5/6/7-row
reveals and correct+5 spin accounting. Measured RTP96.02/96.05/96.08%.
Headful Chrome local stub replay using final real books completed base and full
bonus through /wallet/end-round with zero page errors; all four heights seen.
Growth is deduplicated when both meter and boardExpand report the same rung.
Old symbols stay on their floor as the frame opens upward; offsets clear on the
next actual reveal. FG cut-in punch is sampled on the tier's impact clock.

Standalone showcase snapshots are display evidence only; live-round proof above
is from actual complete event playback. Debug/stub/hook files remain outside
production frontend. Platform unchanged.

## 2026-10-24 03:00 scheduled manga revision

User explicitly requested the actual Sushi Monkey Japanese manga treatment.
Compared actual Sushi backgrounds, H1 and character cut-in before generating.
Built-in ImageGen restyled both articulated atlases, arena and all8symbols.
Dark ink/ivory/sparsehatching/low-saturation salmon replaces the colorfulposter.
Preserved source poses; grid extraction now uses .25cell padding and the central
substantial connected component to avoid both clipping and adjacent-part leaks.
New MG/FG full assemblies visually inspected; final new spine-motion runs PASS
all6motions (95–100 smoothness, no seam or joint warnings). Baked4.3 motion data
and game textures regenerated; GIFs use the same game transforms.
MG full style: colors95=42,soft40.7,chroma6.6,palettefit78.0%; FG45/45.1/8.9/74.2%.
Reference palette and gates from actual Sushi ART_BRIEF, not an invented gold theme.
Math source/books/LUTs are unchanged; hash record at
_upload_backups/SumoMonkey-before-manga-20261024/math.sha256.

Final illustration style gates: all8symbols+arena PASS with the unchanged
Sushi-reference limits (colors95<=100,soft<=50%,non-accentchroma<=20,
palettefit>=55%,salmonshare<=20%). W-only final ivory nameplate brings its
salmonshare to6.3%; fit89.3% andchroma5.0. H1fit85.6% (sourceSushiH1fit88.4%).
All seven staged math hashes match pre-restyle originals. Full real BASE+BONUS
playback finished /wallet/end-round with no browser orHTTP errors; all four board
heights observed. Final W change is texture-only; release build/guards rerun.
Local tests use final realbooks; no production platform changes performed.


## 2026-10-24 — boxing redraw final integration

MG/FG were redrawn as unified full-body manga illustrations before14-layer
extraction. Registered visible pixels, complete concealed head/chest anatomy,
wide textured knee/elbow/hip overlaps replaced the independent-part version.
Static exactness initially hid missing underpainting: real punch/celebrate
frames exposed head/chest holes and striped caps; these were explicitly repaired.
The final motion pipeline uses spine-motion character followed by the official
kit buildCharacter API for idle intensity0.80 MG/0.65 FG and swing30 celebration.
All12 animation checks score100, seams pass, no joint warnings; actual evaluated
Spine4.3 transforms baked at30fps. Six-motion contact sheets and comparison GIFs
were inspected. Root math's seven hashes remain unchanged.

Real-book BASE and BONUS playback both completed wallet/end-round with errors[]
and HTTPfailures[]. Rows4/5/6/7 and +5 EXTRA SPINS observed; clean5/6/7desktop and
portrait7 captured. All14parts in each cast change LOCAL and world transforms.
Responsive alpha-silhouette fit prevents the new wide stance clipping at the
right edge. FG cut-in punches left toward the card; final cut-in size/foot anchor
was reduced to keep feet clear of its explanatory text. Full round proof is
boxing-full-qa.json; focused final cut-in proof is boxing-cutin-release-qa.json.
Frontend build/types passed with13 inherited diagnostics and no new regressions.
Clean root upload frontend updated (no stub/observer hooks); new thumbnail and
cover staged, BG brightness PASS(mean212.6/190). Spine43 ZIP and motion GIF are
in upload/SumoMonkey. Platform was NOT uploaded/published/updated.

## 2026-10-24 23:45 new cast patch (sumo_patch_2026-10-24)

Applied 角色生圖_相撲猴/sumo_patch_2026-10-24.tgz (MG/FG 14 layers each, design rig,
sumoMotion_{mg,fg}.json); removed layers/celebrate.params.json. Pre-patch backup:
_upload_backups/SumoMonkey-cast-before-20261024.tgz. Re-ran
design/measure_cast_placement.py (celebrate now jumps; horizontal bounds ~same).
Build + all guards OK (196 assets, 39 cues, 13 type errors ≤ baseline). Local
playtest: MG idle/punch, FG idle/punch/celebrate, no console errors —
design/sumo_new_cast_check.jpg. upload/SumoMonkey/frontend restaged (backup
_upload_backups/SumoMonkey-frontend-1024-2342.tgz). Platform: game sumo-monkey
exists but has 0 versions and empty scratch (plan: front 419 files 49.6 MB,
math 7 files 214 MB). NOT uploaded/published — first publish needs math+front.

2026-10-25 00:00 seam/edge pass (user: 注意接縫處、邊邊不要有毛邊). Patch neck.png was
three small round caps; with the glove off the chin (FG idle, both celebrates)
the background showed between jaw, chest notch and nape. design/sumo_fix_neck.py
paints a tapered fur column (torso fur texture, 4px ink rim where it can show)
from inside the jaw to the chest notch and out to the nape, re-crops the runtime
neck texture and shifts the baked neck matrices by the crop change. Enclosed-hole
scan of every baked frame: neck holes gone (remaining marks are the natural
arm/body gaps); outer edges are clean ink, no light halo. Old neck files:
_upload_backups/SumoMonkey-neck-before-20261024/. Proof:
design/sumo_neck_seam_check.jpg, design/sumo_new_cast_check.jpg. Build + guards OK,
in-game FG idle/celebrate checked, no console errors. upload/SumoMonkey/frontend
restaged (prev backup _upload_backups/SumoMonkey-frontend-1025-0000.tgz).
Spine source in design/sumo_cast/*/*_spine and upload art-source still carry the
patch's original neck. Platform not uploaded.

2026-10-25 00:15 Platform UPDATED (user typed 發布): first publish of sumo-monkey (team silver-stars). Compliance PASS 2★/3★ (0 failures). Uploaded front 419 files 49.8 MB + math 7 files 214 MB, re-plan 0 actions both; published math v1 (check_compliance) and front v1; get_game shows both versions, approval none, image none (store thumbnail/cover not set via stakecli).

## 2026-10-25 02:00 UI aligned to approved Sushi Monkey (local only, not uploaded)

Stone: 按鈕裡面東西太小、換皮 UI 要跟過審的一樣；FG 開場盤面太小人物太大.
- Bar/Buy Bonus plates: Sumo's own plates drew a small salmon disc + diamond in
  the 256 canvas (buttons ~25% small, diamond hid -,+,menu,auto,turbo icons) and
  a square Buy Bonus slab. design/sumo_port_ui_plates.py copies Sushi's
  bar_strip/button_*/spin_plate/buybonus_plate(+lit), salmon b87b60→c47d60.
- Board (stateGame boardLayout): MG = Sushi (BOARD_SHRINK, centred). FG starts
  identical to MG; extra rows grow upward from a fixed floor and cells shrink
  only past the screen top (portrait keeps room for the counter). Previously FG
  pre-shrank to 7 rows (4-row board at 4/7 size).
- Mascot sizes/feet off the 4-row frame (boardLayout.baseScale) so the cast no
  longer grows as rows shrink the cells.
Proof: design/ui_vs_approved_{mg,fg_start}_{desktop,portrait}.jpg, _bar.jpg,
_fg_rows_desktop.jpg, _aspects.jpg (16:10, 4:3). Build+guards OK, no console
errors. Backup: _upload_backups/SumoMonkey-ui-before-1025-0143.tgz.
upload/SumoMonkey/frontend NOT restaged; platform unchanged (live front v1).

2026-10-25 11:40 UI package refreshed: approved Sushi-size button plates and FG
4-row opening board/cast scale now included in root upload/SumoMonkey/frontend.
Fresh build + guards PASS (13 inherited type diagnostics, no regression).
All419 build files match staged hashes. Fresh real BASE collection round reached
wallet/end-round; browser/network errors [], all14 local cast transforms move.
Desktop/portrait evidence refreshed; prior FG4-7/aspect comparison evidence copied
to art-source/ui-20261025. Thumbnail/cover retained. Math unchanged.
Platform NOT updated this pass; published front/math remain v1 per prior record.

## 2026-10-25 re-split v2 completed (local package; no platform update)

Implemented the 11:50 requirements and 重拆_v2/重拆單.md. Both casts now
have complete upper arms, clean torso/chest/armpits, smooth black-fur thighs,
painted overlapping round knees and clean wrist/cuff edges. Removed glove
cheek/chest fragments and pelvis leg fragments. All28 source PNGs are single
visible components; each full.png exactly matches its actual layer assembly.
The edited master is retained separately with honest target-difference proof;
registered generated parts are not mislabeled as pixel-identical to the master.
Source/provenance: 角色生圖_相撲猴/重拆_v2/交件/{MG,FG}. Original 交件
top-level files refreshed after backup; stale celebrate.params override removed.

Official spine-motion CLI regenerated both Spine4.3 rigs: all12 clips score100,
seams/flips/joints PASS. Original joints and recipe animations/bones unchanged;
idle first-frame rear-shoulder18°MG/15°FG reminders remain. Trim -> actual
Spine4.3 bake -> alpha placement -> game-transform previews. Generator now reads
the installed recipes instead of obsolete October24 staging/hard-coded params.
Historical neck painting and atlas extraction must not regenerate this cast.

Style PASS at unchanged Sushi thresholds: MG colors50/soft39.9/chroma7.6/fit75.5%;
FG67/48.6/8.7/65.6%. Final FG front-thigh ink revision preserves alpha byte-for-
byte, all other13 layers and all baked matrix bytes unchanged. Final real-book
BASE+BONUS reached two wallet/end-rounds, errors[]/HTTPfailures[], rows4/5/6/7,
+5 EXTRA SPINS,14LOCAL+WORLD parts moving per cast; desktop and portrait7 checked.
Build/guards pass with13 inherited type diagnostics (no regression).

Root upload/SumoMonkey refreshed: all419 build files match stage,28 cropped
textures/source match,7 math hashes unchanged, new thumbnail/cover exposure PASS.
Current active artifacts: SumoMonkey-Spine43.zip, sumo-redissect-motion.gif,
art-source/redissect-v2 (including runtime QA, v2/Bandit comparison GIFs, prompts,
raw sources and release-manifest.json). Earlier cast/motion/ZIP retained under
art-source/legacy/before-redissect-v2. No debug/stub observer in production.
Platform was NOT uploaded/published/updated in this pass. The revised user brief
records previously published front v2; platform version was not queried here.


## 2026-10-25 presentation polish (local package; no platform update)

Portrait now uses a wide compact progress ticket, with a clear next reward and
space above the frame. The seven-row board has larger cells and prize labels;
labels use ink on paper/copper for contrast. A completed tier prominently shows
the actual row transition and +5 spins. Removed the stamp's distracting diamond
and prevented a translucent duplicate character beneath the result stamp.
Background plates are printed at84% opacity over ivory for clearer foregrounds.

Kept both official spine-motion 4.3 rigs, six recipes, source layers, runtime
crops and baked transforms byte-identical. Reactions now keep the same character
instance and blend evaluated poses over180ms instead of destroying/recreating
sprites. No art crossfade, reduced action amplitude, smaller actor or seam cover.
Six motions plus transition/intermediate frames inspected for both casts;
401 frames/cast rendered into art-source/polish/motion. Original art acceptance
proof remains in redissect-v2. Runtime transition previews are separate from
raw Spine previews because the latter do not implement game clip switching.

Final production build/guards passed (13 inherited type diagnostics, no regression).
Final real-book BASE+BONUS completed2 wallet/end-rounds: no browser/HTTP errors,
4/5/6/7rows and all three +5/row-transition results observed. Actual desktop and
portrait390x844 checked, plus seven-row320x568 and430x932. Fourteen cast parts
move in LOCAL and WORLD matrices per cast; payouts unchanged from prior run.
Additional result-only presentation test is explicitly separate from real books.

All staged frontend files match the production build. All7 math hashes and28
character crop hashes unchanged. Existing current thumbnail/cover retained;
this pass changes presentation, not store art. Fresh screenshots, runtime
transition GIFs, QA results and final manifest under art-source/polish.
No local stub/debug observer in frontend. No platform upload/publication/update.
Previous local frontend and sources backed up under
_upload_backups/SumoMonkey-before-polish-20261025/.


## 2026-10-25 platform publication — frontend v3 / math v1

User explicitly authorized upload and publication. stakecli validated the staged
frontend, uploaded31 changed files (7,782,711 bytes), removed1 obsolete bundle,
and retained388 files. Exact post-upload re-plan:0 actions. Frontend publish
returned published=true, changed=true, version3; fresh get_game confirms front3
and math1. All7 local math files match platform scratch; no math upload or new
math version was necessary. Math compliance PASS:96.02/96.05/96.08%,0 failures,
0 warnings.419 staged frontend hashes match the final tested polish release.

User will upload store art personally. Thumbnail/cover were NOT modified on
platform. No approval-version change, new review submission or reviewer message.
Approval currently null. Publication does not claim Stake approval or live listing.
No live RGS session was exercised in this pass. Direct public CDN probe returned
403; platform publication is verified through publish result + get_game, not a
claimed byte comparison against public CDN. Local full real-book mock evidence
and honest certification gaps are in publish-20261025/self-check.md.

Publication receipts, exact upload plan and compliance retained in
art-source/publish-20261025/.


## 2026-10-25 Auto Spins visibility fix — published front v4 / math v1

Reproduced the user's v3 screenshot on the exact staged build: unselected round
labels were ink on ink. Final manga selectors lacked html[data-ui-skin] and lost
to the older platform selectors. Selected10 remained salmon and visible, while
25/50/75/100/250/500/1000/infinity and the close glyph disappeared visually.

Only authored change: src/components/ui/Modals.svelte. Final styles now override
at the correct platform scope: ivory panels, ink text, salmon selected chips and
a legible close glyph. Modal titles use the game's face; control labels use its
local body face. Portrait advanced-limit options use3 columns instead of6 tiny
chips. No shared package files edited by this fix. Existing duplicate out-of-flow
shared Popup render is inherited; probes explicitly inspect .pop-up-wrap, not
hidden duplicate content. It is not the cause of this contrast defect.

Final build/guards pass with13 inherited type diagnostics, no regression.
CUA tested production-build local real-book mock shell: USD desktop1280x720,
XSC/social390x844 and320x568, small400x225 including scrolling. Round25 and
infinity selection, advanced loss10x selection and close button work. Chips have
12.2669:1 unselected and4.5279:1 selected contrast. No browser errors or play
requests occurred while opening/selecting/closing confirmation. Desktop amount
menu also inspected. Six visual snapshots retained; two detailed DOM records
retained. No complete gameplay/replay/currency certification rerun claimed.

419 staged files match build. All existing art/audio assets and7 math hashes
unchanged; no character/artwork/math changes. Root upload package refreshed.
User authorized continuing game updates/publication; store art remains untouched.
Uploaded5 files, removed3 obsolete bundles, retained414; re-plan0 actions.
Publish returned front4 and get_game confirms front4/math1. No approval-version
change, reviewer message or approval submission. Platform publication confirmed;
not a claim of game approval. Receipts and screenshots: art-source/auto-modal-fix/.


## 2026-10-27 — v5 detail brief implemented; local package only

Implemented the five items in 角色生圖_相撲猴/補畫_v5/補畫單.md from installed v5 sources: smooth knee silhouettes, consistent FG thigh hatching, concealed seam repair, disconnected speck removal, and MG elbow taper. Exactly11 listed layers per cast changed; head/neck/fist_front unchanged. Original joints/order/params are byte-identical. Official4.3 CLI reports100/seams/flips pass for all6 clips/cast; actual bakes and180ms transitions rendered and inspected. All28 layers connected; source/full/Spine/crop/build revision checks pass. Rebuilt419-file staged frontend;7 math files unchanged. New thumbnail/cover reflect this exact revision.

Final production real-book local mock completed BASE+BONUS2 end-rounds, all4/5/6/7rows and three+5 awards;0 browser/HTTP errors. Desktop and portrait checked, with a separate labelled presentation-only mobile cut-in probe. Full replay/social/currency certification and live RGS were not exercised. Build retains13 inherited type diagnostics; no increase. No platform upload, publication, approval change or store-art platform update.

Evidence and Chinese acceptance report: upload/SumoMonkey/art-source/v5-detail-20261027/. Current GIF/Spine archive in root upload/SumoMonkey. Requested patches delivered to 補畫_v5/交件/{MG,FG}. Backup: _upload_backups/SumoMonkey-before-v5-detail-20261027.

## 2026-10-28 — latest-requirement check and current preview refresh

Latest local brief remains 補畫_v5/補畫單.md; its five items and the later MG
front-knee crack are already implemented. Fresh platform get_game reports
front v6 / math v1, approval null; get_conversation returns 404. Frontend
plan_upload reports zero actions. Earlier local-only notes describe their
historical pass, not the current platform version. No further requirement found
in the inspected local briefs, handoffs or platform snapshot.

Fixed an actual delivery mismatch: the active GIF still predated the knee repair.
Rendered all six current baked motions (131 frames/cast) and the existing 180ms
transitions (401 frames/cast), inspected all motion contacts and 28 individual
layers on light/dark backings, and refreshed the active combined GIF, individual
Spine previews and ZIP. Source art, joints, recipes, bakes, frontend and math
unchanged. Refreshed local thumbnail/cover from current full assemblies; visual
inspection and brightness guard pass. Current source/Spine/crop/build/stage/ZIP
identity checks pass; all419 frontend and7 math files match the pre-pass hashes.

Evidence and reproducible preview staging script: art-source/current-20261028/.
Source helper: design/refresh_current_previews.py. Previous deliverables backed
up in _upload_backups/SumoMonkey-preview-refresh-20261028/.

No fresh gameplay or live RGS test performed in this preview-only pass. Existing
after_knee_fix desktop/portrait gameplay proof remains in design/v6_check;
its local font404 remains recorded. No platform upload/publication, store-art
platform update, approval change or messages in this pass.

## 2026-10-29 — FG calf restoration (local package only)

Stone spotted "something cut off" on the FG legs. Cause: 補畫_v5 knee fix trimmed both FG
lower-leg layers down to a narrow tube (calf muscle gone, angular notches ~100 px below the knee).
design/sumo_restore_calf.py restores each row's silhouette from 重拆_v2 below the knee (smoothstep
from the thigh bottom), keeping v5's knee tuck and v5 fur where solid; 1 px hair at the top removed,
transparent RGB zeroed. Only fg leg_back_lower / leg_front_lower changed (copies in
角色生圖_相撲猴/小腿修正_20261029/FG). Spine CLI 6×100 both casts; MG bake byte-identical, FG bake
changes only by crop origin. All six FG clips checked every 0.12 s on paper/dark + max-bend zooms;
in-game desktop 1440×900 FG bonus and portrait 390×844 DOSUKOI cut-in checked; fresh load 0 console errors.
Staged by design/stage_calf_fix.py: frontend 423 files (2 pngs + bundle), cover FG refreshed (thumbnail
unchanged, brightness PASS), Spine zip/GIF/art-source updated, math unchanged. Evidence:
upload/SumoMonkey/art-source/calf-fix-20261029/. Backup: _upload_backups/SumoMonkey-before-calf-20261029.
Platform NOT uploaded/published.
Same day, buy screens: ModalBuyBonus cards still used sushiBackground scenes + sushiSymbols/p.png (sushi
plate) → sumoBackground bg_base/bg_feature + sumoSymbols/p.png (Prize Medallion), heroes now sized by
scene height (h%) so the medallion never clips at 1440×900 / 1280×600 / 390×844 / 320×568. Dohyo Clash
buy button and its CONFIRM button were ink text on the ink accent (blank black bar) → paper text.
ModalGameRules controls guide pointed at sushiIcons / sushiUi plate → sumoIcons / sumoUi (what the bar
draws). No sushi* sprite path left in src. Restaged (frontend 423, cover/thumbnail as above). Not uploaded.
Known, pre-existing (also in v7): a second .wp-rules copy renders off-screen below the viewport while the
rules popup is open; invisible unless the page is scrolled programmatically. Not fixed.
Platform: 2026-10-29 15:2x UTC uploaded (7 files + 3 deletes, replan 0) and PUBLISHED front v8 (math stays v1, no approval open). Receipts: _upload_backups/SumoMonkey-publish-v8-20261029.
2026-10-29 (later 2): intro MAX WIN card — 10,000× moved off the trophy onto clear paper below it (all layouts). Restaged; platform still front v8 until uploaded.
Platform: 2026-10-29 15:50 UTC uploaded (3 files + 1 delete, replan 0) and PUBLISHED front v9 (intro MAX WIN off the trophy; math v1, no approval). Receipts: _upload_backups/SumoMonkey-publish-v9-20261029.
2026-10-30: MG+FG all four leg layers — 補畫_v5 straight chord cuts undone (outline blended back to 重拆_v2 away from the knee; v5 knee tuck kept). Copies 角色生圖_相撲猴/腿部重修_20261030/. Staged 423 files; cover/thumbnail refreshed. Platform still front v9 until uploaded. Backup _upload_backups/SumoMonkey-before-legfix2-20261030.
Platform: 2026-10-30 03:00 UTC uploaded (11 files + 1 delete, replan 0) and PUBLISHED front v10 (MG+FG leg fix; math v1, no approval). FG checked in-game desktop + portrait 390×844 cut-in before upload. Receipts: _upload_backups/SumoMonkey-publish-v10-20261030.


## 2026-11-02: Neon spin-feel local trial

Stone requested the same GoBananeon spin treatment used on corrected Turf and Pickle trials. Added ReelMotion/reelMotion velocity sampler with padding identity rebase,45ms build/24ms sharpen and smaller bounce blur. Removed SymbolSprite's two translucent ghosts,30% vertical stretch and15% opacity reduction. Both games use140px cells, so the normal profile matches Neon directly: pre2.8px/ms, sweep4.2, brake2.8, settle0.22, normal padding1, start stagger100ms, rebound0.12cells. Sumo's anticipation/turbo profiles, art, rigs, feature presentation, audio and math remain unchanged.

Full build and guards PASS (13 existing baseline type errors; no new per-file errors). Added Neon behavioral blur check to build. Actual production Chrome:3 complete normal spins, median stop gap200ms and first-to-last800ms. Desktop moving frame viewed (stopped left reel sharp, remaining reels blurred), settled desktop and390x844 portrait play viewed. Caught window errors empty. Explicit labelled-reel scene check at rest: all5 reels stopped with empty filters. This is a base-game presentation trial, not full bonus/physical-device/platform acceptance.

Preview http://localhost:8020/?rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en ; output `dist/sumomonkey-neon-motion/`, build log/timing/screenshots/source hashes in `evidence/`. No upload staging or platform upload/publication; thumbnail/cover unchanged.


## 2026-11-02: Neon motion uploaded and published

Stone requested publication of all3 new trials. Uploaded the exact tested frontend to silver-stars/sumo-monkey; publish success **front v11**, get_game confirmed **math v1** unchanged. Plan3 uploads +1 obsolete-bundle deletion; post-upload replan0 actions, math replan0 actions. Existing thumbnail/cover retained; no platform store-art replacement, approval-version update or new review submission. Build/source hashes and incremental official checklist (with inherited coverage gaps clearly marked) are in `design/qa/neon_release_20261102/`; release receipt and self-check copied to `upload/SumoMonkey/`. No ZIP produced.


## 2026-11-04 — Review 5.3 art brief B1–B4 implemented (local package)

Implemented design/ART_REQUEST_2026-11-03.md with twelve new built-in ImageGen PNGs:
1280-square timber/tawara frame plus washi liner; five independent 512-square
brush-letter tags; 1600×600 main and 800×200 simplified wordmarks; three 640×400
intro scenes. Exact frame opening remains [140,140,1141,1141), with 76px ring.
Removed runtime low-letter overprint in both static and win paths. Wired the logo
to loading/intro/header; kept code-rendered 10,000× in the reserved paper strip.
Fixed desktop intro top clipping and compacted the left logo to clear the FS card.
Preserved all existing 11-03 animation/review work and included its four updated
high-symbol paper tiles when staging the tested build. No shared source edits.

Final build and guards PASS (198 assets/keys,39 audio, reel motion, symbol idle;
13 inherited type diagnostics, no new regressions). Headful production Chrome
with local fake RGS and real published books: BASE collect + BONUS level3 both
completed wallet/end-round;4→5→6→7 observed, desktop1440×810 and portrait390×844
captured each row count, plus400×225. Runtime/console/HTTP errors empty. Final
screenshots include the smaller left logo; source art, bakes, crops and placement
of the animated cast are unchanged. All twelve assets have light/dark exports
and a96px low-symbol contact; main logo's generated haze was removed before use.

Delivery+prompts+raw images: 角色生圖_相撲猴/交件/美術_20261103/.
Evidence/report: design/qa/art_20261103/. Reproducible export, QA and staging:
export_review_art_20261103.py, qa_art_20261103.cjs, stage_art_20261103.py.
Local observer helper now accepts '$' in minified identifiers (diagnostics only).
Staged root upload/SumoMonkey/frontend with nineteen changed files and one old
hashed-bundle deletion; twelve delivery/static/build/stage hashes match.
Art source and QA archived under upload/SumoMonkey/art-source/review-art-20261103/.
Backup: _upload_backups/SumoMonkey-before-art-20261103/.
Math, thumbnail and cover hashes unchanged; no new store-art request.
No platform upload/publication/review submission. This is local-book validation,
not a live RGS session. Preview localhost:8023 with normal stub playtest params.


## 2026-11-07 — Thick-limbs request + UI check (scheduled task, no file changes in the game)

Stone 11-07: limbs too thin for sumo; polish details; check UI. Measured every limb layer every 5% along the
bone (design/qa/thick_limbs_20261107/measure.py → 量測_現況.json): MG upper arm 0.34 head width, forearm
0.19–0.22, thigh 0.67, calf 0.34–0.41; FG 0.27/0.17/0.44–0.49/0.34–0.37, FG torso only 0.74 head. Pixel widening
prototype (widen.py, ink band kept) smeared the fur hatching, widened toes and doubled muscle lines → not
acceptable, so no layer was touched. Generation request (Codex generates only, Claude splits/QA):
角色生圖_相撲猴/四肢加粗_20261107/需求單.md with target ratios, both casts' joint points, refs in 參考圖/.
UI reviewed from 11-04 v13 screenshots only (swap 7/8 GB → no build; preview server start was declined):
A/J tags narrow in the art itself (A 146 px vs K 430 px wide), two header logos (GameNameClock 128×32 +
Game.svelte 200×50), intro tagline low contrast, portrait intro body text ~7 px. Nothing fixed, nothing
staged, platform untouched (front v13 / math v1). Report: design/qa/thick_limbs_20261107/報告.md.


## 2026-11-10 — Thick-limb cast integrated, PUBLISHED front v14 / math v1

Source: 角色生圖_相撲猴/四肢加粗_20261107 (Codex generated the two full bodies + stage-2 repaints only; Claude split
them into the existing 14 layers, assembled, patched and QA'd — scripts in 拆層/, progress in 進度_20261109.md).
FG front thigh uses the re-generated repaint (補畫/FG/leg_front_upper_補畫_重生.png; v1 kept as _v1.png).
Assembled vs master: alpha diff 0 px for both casts; colour diffs are only the deliberate ink lines.

Install: design/sumo_install_thicklimbs.py (backup → _upload_backups/SumoMonkey-before-thicklimbs-20261110/cast.tgz),
then the usual pipeline: sumo_trim_layers.py → sumo_generate_motion.ts --no-gif → sumo_export_motion.ts →
measure_cast_placement.py → pnpm build (all guards PASS). joints.json / layers.json / motion.params.json unchanged
(same rig and motion recipe). Kit report MG/FG 「可以用」 (six motions 100, no seams, no flips).

Motion QA: every 3rd frame (0.12 s) of all six motions rendered at 2× (拆層/motion/<C>_frames) and gap-scanned;
remaining openings are the natural silhouette notches of the master (chin, hair, crotch) plus 1–2-frame
thumb/forearm wedges (MG f066/f069/f201/f216, FG f210) — small, transient, left as is. In game (local playtest
shell dist/sumomonkey-thicklimbs, stub RGS): desktop MG + FG, portrait base + FS, portrait DOSUKOI cut-in
(forceBook 37026, paused via qa_slice) and the 4→5-row expansion — no gaps/fragments, cast faces the board and
stays off it. Screenshots: design/qa/thick_limbs_20261107/ingame_20261110/.

Build vs staged v13 = 28 cast crops + bundle/index/version only. Source check: LoadingScreen/Game/FeatureIntro/
GameNameClock/Symbol/assets.ts identical to the 11-04 staged copies; config.ts is regenerated by sync_math_config
(no git diff); shared LayoutBottomBar/theme gained Pickle's opt-in barHideCapRule (undefined for Sumo → no change).
Staging: design/stage_thicklimbs_20261110.py (asserts 交件 == design/sumo_cast == Spine images, static == build ==
upload; math/thumbnail/cover hashes unchanged; frontend backup frontend.tgz). Old-cast previews + SumoMonkey-Spine43.zip
moved to upload/SumoMonkey/archive-before-thicklimbs-20261110/; new previews sumo-current-motion.gif,
preview-thicklimbs-before-after.png, preview-current-desktop(-fg).jpg, preview-current-portrait-cutin.jpg;
current Spine 4.3 projects in upload/SumoMonkey/spine43/{mg,fg}/ (folders, no zip); sources/evidence in
upload/SumoMonkey/art-source/thicklimbs-20261110/.

Upload (Stone 11-09 21:45: go through upload + publish without asking): design/upload_publish_front.py —
plan 31 uploads + 1 obsolete bundle delete (402 unchanged), scratch 433 files, replan 0/0, publish → **front v14**;
get_game: math v1 unchanged, approval not open (no approval-version update, no review submission). Log:
_upload_backups/SumoMonkey-before-thicklimbs-20261110/upload_log.json.

Not done: thumbnail/cover still show the earlier (thinner) figures — not re-made, platform store art untouched.
UI nits from 11-07 (A/J tag width, two header logos, intro tagline contrast, portrait intro text size) not fixed.
The 01:12 / 06:15 scheduled continuations both stopped at permission prompts; this session finished the work.


## 2026-11-10 (later) — 11-07 UI nits fixed + wide A/J tags, PUBLISHED front v15 / math v1

Stone 「第二點先修」 = the UI items from design/qa/thick_limbs_20261107/報告.md §5.
- U5 bar dots: the three squares under the strip's top-right edge were Sushi's retro-window title-bar buttons, carried over
  by design/sumo_port_ui_plates.py. That script now paints them back to the strip's paper (drop_window_buttons, 150 px,
  alpha untouched); re-running it reproduces every other plate byte-identically.
- U2 two logos: one wordmark on screen at a time. Landscape ≥760 px: only the top-right one, now 200→260 px wide with the
  window (Game.svelte wideHeader/headerLogoW); portrait, narrower windows and the 400×225 pop-out: only the small one
  beside the clock (GameNameClock showLogo). Desktop modal open: neither (top-right hidden as before, × sits there).
- U3 intro tagline: ink on a paper slip with the cards' ink edge + salmon offset, min 14 px (was salmon on the dimmed
  scene, ~2:1, 8 px on a phone).
- U4 portrait intro card text: body min 12 px (was ~9 px font / 7 px caps), title/body moved up, column centred between
  art and frame (x .205 cardW); all three cards' text stays inside the frame at 390×844.
- Extra: Buy Feature subtitle "CHOOSE YOUR MENU" (Sushi leftover) → "CHOOSE YOUR BOUT".
- U1 A/J tags narrow: new art. Codex generated 3 candidates each (角色生圖_相撲猴/AJ牌加寬_20261110/生圖/); Claude cut
  out and exported all six with export_aj.py (same fit/clean rule as export_review_art_20261103.py, 84 % of 512) and
  picked A_2 (wide hinoki ema plaque) + J_3 (wide hexagonal plaque) → static/assets/sprites/sumoSymbols/l1_a.png,
  l4_j.png (visible 430 px wide, like K). J idle swing pivot −0.45 → −0.37 (cord top of the new plaque).
  NOTE: re-running export_review_art_20261103.py would put the OLD narrow A/J back — A/J now come from export_aj.py.
Backups: _upload_backups/SumoMonkey-before-ui-nits-20261110/. Evidence: design/qa/ui_nits_20261110/ (1440×810, 1024×768,
1280×800, 760×428, 700×400, 400×225, 390×844 intro + base, desktop Buy Feature open, new A/J in base and in
the forced level-3 bonus up to 7 rows on desktop and portrait).

Stone 「要」 (stage + upload + publish): design/stage_uinits_20261110.py (asserts the delta vs v14 is exactly bundle +
index + version + l1_a + l4_j + bar_strip; math/thumbnail/cover unchanged; frontend.tgz backup) → design/upload_publish_front.py
with SUMO_UPLOAD_LOG=_upload_backups/SumoMonkey-before-ui-nits-20261110/upload_log.json: plan 6 uploads + 1 delete
(427 unchanged), scratch 433, replan 0/0, **published front v15**; get_game: math v1, approval not open.


## 2026-11-10 — Store art re-composed with the thick-limb cast (upload folder only)

Stone 「做」: design/build_sumo_store_20261110.py re-uses build_sumo_store.cast() (same arena BG, same heights) but
writes only thumbnail/ + cover/ and refreshes upload art-source/cast to the current cast (put() replaces the
read-only joints.json). Cover: MG x .59 / FG x .835 (was .61 / .82) so FG is not half hidden by the thicker MG.
check_thumbnail.py --upload PASS (thumbnail BG mean 212.6, cover BG 190.0). Before/after 200 h + 540 h:
design/qa/store_20261110/. Backup _upload_backups/SumoMonkey-before-store-20261110/store.tgz.
Not on the platform: stakecli has no store-image upload — BG + FG go up through the Stake Engine dashboard.


## 2026-11-10 night — armpit "怪東西", punching-glove fringe, bigger/higher cast, PUBLISHED front v16 / math v1

Stone: 「腋下怎麼有怪東西」「出拳的那隻手好像怪怪的有點毛邊」「角色太小隻放大一點，往上一點，腳要切齊盤面下緣」.
Cause: parts hidden at rest got uncovered in motion with unfinished shapes. Fixed in the delivery layers
(角色生圖_相撲猴/四肢加粗_20261107/拆層/fixes_<C>.json, new ops in fix_layers.py, both casts):
- front armpit: the torso lobe under the upper arm hung down as a pointed "tongue" when the arm lifted →
  new body side line (fill_behind + clip_side + hidden-only ink), MG 745..764 / FG 688..684 contours;
- hidden torso/neck spikes and islands removed (smooth_hidden), hidden torso top rounded (round_hidden),
  MG light/dark mix cleaned (clean_mix), MG neck light strokes → dark fur (clean_light);
- throat opened when the head tips back (celebrate) and the paper background showed as white scraps →
  solid neck column behind head/torso (fill_behind * on neck), FG neck trimmed at the trapezius line;
- gloves carried stuck fur (thumb tuft, cuff fringe) that hung off in punch → glove_outline keeps the light body
  + its own dark line within 7 px (no recolour), seal_rest makes the rest pose solid again where a removed tuft
  had covered an anti-aliased edge (no new holes; rest alpha differs from the master only by the removed tufts).
Pipeline re-run (install → trim → generate → export → placement → build PASS), kit 「可以用」 both.
Placement (src/components/Mascot.svelte): band starts at .60 of the board width (was .64), margin 6 (was 16),
soles on the frame's visible bottom edge (FRAME_RING .084 of the 4-row opening; was 0.14 → feet below the frame);
height also capped so the deepest reach of any animation stops at the reel opening (punch may cross the wood as
before, never the symbols). 1440×810: rig height ≈440 (was ≈408, +8%). Checked 1440×810, 1280×800, 1024×768,
punch at 1440 and 4:3, FG in free spins. Evidence: design/qa/armpit_placement_20261110/.
Backups: _upload_backups/SumoMonkey-before-armpit-20261110/ (fixes, fix_layers, 交件 layers, cast_v15.tgz, Mascot.svelte).
Stone 「上傳發布」: design/stage_armpit_20261110.py (delta = 13 cast crops + bundle/index/version; math/thumbnail/cover
unchanged; frontend_v15.tgz backup) → upload_publish_front.py: 16 up + 1 delete (417 unchanged), scratch 433,
replan 0/0, **published front v16**; get_game: math v1, approval not open.


## 2026-11-11 — armpit "leaf", punching-glove wrist tuft, FG shoulder box (built + QA'd, NOT staged/uploaded)

Stone (in-game screenshot): 「還是有啊 腋下處有一片葉子形狀的東西」. Cause: the 11-10 MG front-armpit fix cut the torso side
with a near-straight clip line (clip_side 745..770) ending in a pointed tip over the background notch under the elbow — a
chord cut, against the no-chord-cut rule. Fixed in 角色生圖_相撲猴/四肢加粗_20261107/拆層 (new ops in fix_layers.py):
- side_outline (new): one smooth organic outline through a spline, body inside, hidden pixels outside removed, inside gaps
  filled with the layer's own fur, a band re-cloned (old heavy ink / light specks go), ink with an anti-aliased edge;
  `rest_zone` = where the rest pose may change on purpose; `ink_mix`/`fade_y` = soft dark edge; `fill_holes`.
  "Hidden" = front layers' composite alpha ≥ 0.98 (an anti-aliased rim of a front part keeps what it showed).
  MG torso: armpit → flank in one line; the small background notch under the elbow is now body (the ONLY intended
  rest-pose change: 1052 px at 738..768 × 661..732).
- merge_into (new): pixels of one layer composited into a neighbour in stacking order (rest identical, they move with the
  part they sit on). MG: wrist fur drawn between the glove's bottom outline and the cuff → fist_front; its left end and the
  tuft under the thumb → arm_front_upper; detached forearm specks along the thumb (= the upper arm's own pinholes, moved
  there by the 11-10 glove_outline) → arm_front_upper. arm_front_lower is one piece again; its crop top moved 389 → 490.
- MG forearm inner edge beside the cuff (fur on the upper arm at rest, bare fuzzy edge when the elbow opens in celebrate):
  side_outline with ink_mix .55 fading out at y 575..606 (at rest only a faint shading arc, 998 px of fur-on-fur change).
- FG (same parts checked): armpit and cuff were fine; the front shoulder under the deltoid was a box (rectangular hidden
  fills from 11-09 ops 20/21) that showed as a flat top + vertical side when the arm went up → side_outline on torso
  (fill_holes) and neck along one trapezius curve (625,429)…(695,535). FG rest pose unchanged (0 px).
- Reproducibility: fix_layers.py `borrow` and assemble_layers.py read the old layers from design/sumo_cast/<c>/layers,
  which every install overwrites, so each rebuild borrowed from the previous one (hidden pixels drifted). Both now read the
  frozen copy 拆層/old_game_layers_v15/<c> (= cast_v15.tgz); without the new ops the rebuild reproduces v16 byte-for-byte
  (0 px both casts).
Pipeline: install → trim → generate (kit 「可以用」 both, six motions 100) → export → placement (sumoCastPlacement.json
unchanged; MG motion json differs only in arm_front_lower's baked translation, from the new crop) → pnpm build (guards OK).
QA: every 3rd frame of all six motions at 2× for both casts (armpit/cuff/shoulder sheets; gap scan vs v16: no new holes
except the narrower elbow V notch); in game via headless Chrome on dist/sumomonkey-thicklimbs (stub RGS): 1440×810 MG + FG
celebrate/punch mid-motion, 390×844 base + FS (no side cast in portrait, as before). Portrait DOSUKOI cut-in (FG punch)
not re-shot this round (needs a bought bonus); FG punch checked in renders + desktop. Evidence:
design/qa/leaf_cuff_shoulder_20261111/ (01–08 + sumo_cast_cdp.mjs, headless 1× capture; 2× hangs on swiftshader).
Backups: _upload_backups/SumoMonkey-before-leaf-20261111/ (fixes, fix_layers, assemble_layers, 交件 layers tgz,
cast_v16.tgz). Not staged, not uploaded: platform still front v16 / math v1. Store art unaffected (built from master full.png).
Stone 「好了的話上傳發佈」: portrait DOSUKOI cut-in now shot too (headless, BASE.levelUp book via __stub.force +
qa_slice pause → design/qa/leaf_cuff_shoulder_20261111/09_*): FG punch clean. Official motion frames re-rendered
(拆層/motion/<C>_frames). STAGED with design/stage_leaf_20261111.py (9 changed + 1 bundle removed; math/thumbnail/cover
unchanged; frontend_v16.tgz backup; MG desktop preview replaced, FG preview kept — FG rest pose identical). Upload dry run:
9 up + 1 delete, 424 unchanged. Preflight: 1 FAIL [B10] all 39 audio files byte-identical to SushiMonkey (pre-existing,
live since v1) + WARNs A5 flat-fill scene art, A8 "young champion" wording in ART_BRIEF.md:43, A9 Sushi identifiers in
8 src files, B9 three duplicate audio pairs — all pre-existing. Upload held for Stone's call on the B10 FAIL.
Stone 「先上傳發佈」 (accepts the B10 audio FAIL for this upload): upload_publish_front.py with
SUMO_UPLOAD_LOG=_upload_backups/SumoMonkey-before-leaf-20261111/upload_log.json — 9 up + 1 delete (424 unchanged),
scratch 433, replan 0/0, **published front v17**; get_game: math v1, approval not open, nothing submitted.
Audio still Sushi's (B10) — needs its own task before any review submission.


## 2026-11-11 evening — MG elbow notch bared by the v17 armpit fix (staged, NOT uploaded; platform front v17)

Stone (in-game screenshot): 「不對啊 變成手有缺角 不要再發生這種事」. The upper arm's underside at the elbow had a notch +
hanging strip from the 11-09 clip_side/move (ops 24–26); the torso "leaf" used to sit in front of it in punch, so it showed
once the leaf was gone. Fix: side_outline on arm_front_upper (convex elbow line (742,600)…(868,688), fill_holes behind the
forearm); rest pose 0 px change. Pipeline re-run, kit 「可以用」 both, build OK; only mg/arm_front_upper crop changed (crop
origin same → baked motion identical). New check: 拆層/motion/silhouette_diff.py (also wp/.claude/skills/game-reskin/scripts/):
v16 vs new per-frame silhouettes, 22 MG clusters / 3 FG clusters all reviewed (all intended: armpit, glove tuft, elbow,
FG shoulder). In game: headless 1440×810 punch/celebrate v17 vs new. Rule written to house-rules B9, spine-character
SKILL.md, AGENTS.md. Staged with design/stage_elbow_20261111.py (4 changed + 1 bundle removed). Dry run 4 up + 1 delete.
Preflight: pre-existing B10 audio FAIL only. Waiting for Stone's upload go-ahead. Backups: _upload_backups/SumoMonkey-before-elbow-20261111/.
Stone 「上傳發佈」: upload_publish_front.py (log _upload_backups/SumoMonkey-before-elbow-20261111/upload_log.json) —
4 up + 1 delete (429 unchanged), scratch 433, replan 0/0, **published front v18**; math v1, approval not open, nothing submitted.


## 2026-11-11 night → 11-12 — arm joints rebuilt, MG + FG (PUBLISHED front v19, math v1)

Stone (in-game screenshot, MG celebrate frame 7): 「相撲猴手還是有怪怪的邊啊 尤其是連接處 整個修好打包上傳發布」.
Cause: rigid arm parts not shaped for the angles they really turn through. MG: forearm's inked proximal end = seam + step
under the elbow (celebrate), forearm inner bulb swung out at −36 (punch wind-up), upper arm lateral side (under the glove at
rest) had a step at y 520 + a straight x=900 cut, shoulder cap = the 11-09 straight move/ink line (flat top + vertical wall in
punch), slits between glove outline and cuff = white chips, wrist tuft between thumb and cuff = spike on the punch's top
line. FG: upper arm stopped short of the elbow pivot (tail at −36, straight wedge at +46), lateral notch, straight x=600
edge + jags at the shoulder/pec, thumb rim with no ink.
New tooling in 角色生圖_相撲猴/四肢加粗_20261107/拆層/joint_1111/: canvas_motion.py (game motion in canvas space; T = baked
matrix × translate(−crop) is crop-independent, so edited full-canvas layers preview exactly as the game will show them),
sweep.py / sweepcmp.py (child rotated about the pivot through the real angle range), exposure.py / visany.py (edges or
pixels hidden at rest that show in motion), compare.py / gamecmp.py / zoomcmp.py / semi.py (layer of semi-transparent
pixels per frame), render_frames.py + ../motion/silhouette_diff.py, try.sh (apply ops_<C>.json to a base copy).
New fix_layers.py ops (appended to fixes_MG/FG.json; FIX_LAYERS_DIR/FIX_CFG env for trial runs): ball_joint (parent owns
disc R round the pivot, hidden end trimmed/rounded; child keeps its side ∪ disc, inner side cut along a drawn inner_line;
cut pixels go into the parent where backed with the old overlap line re-furred; cut edge feathered where the parent covers it
at every angle of `range`, inked where it does not; islands merged), drop_islands, fill_gaps, light_specks, edge_ink,
ink_holes, rim_ink, retexture (MG throat: one continuous fur texture on neck + torso hidden fills), side_outline
near_line_only. R: MG 58 (52 made a two-ball elbow at rest), FG 50. Shoulder cap MG: arc round shoulderF R 105.
Rebuild reproduces the trial byte-for-byte; only arm_front_upper/lower, fist_front (both), MG neck/torso/fist_back changed.
Pipeline: install 14 layers → trim → generate (kit 可以用 both) → export (canvas transforms = v18 within 0.01 px) →
placement (unchanged) → pnpm build OK. Playtest shell dist/sumomonkey-joints1111 (launch config, port 4196); headless
capture design/qa/joints_20261111/sumo_cast_cdp.mjs (--port, --cutin forces BASE.levelUp and clicks through the FS intro).
QA evidence design/qa/joints_20261111/ (00–14). Left as is: MG elbow tip shows as a small rounded point at +54 (anatomical,
outline continuous); MG throat rest-visible drawn patches (visible at rest, not part of this fix).
Staged with design/stage_joints_20261111.py (12 changed + 1 bundle removed; math/thumbnail/cover unchanged; backup
_upload_backups/SumoMonkey-before-joints-20261111/). Preflight: pre-existing B10 FAIL only (audio = SushiMonkey) + old WARNs
A5/A8/B9. Uploaded 12 + 1 delete (421 unchanged), scratch 433, replan 0/0, **published front v19**; math v1, approval not
open, nothing submitted.

## 2026-11-19 — Review 5.3/9 rework (static background, symbol wins, character animation): PUBLISHED front v25 / math v1
Review (on v23/v24): Low quality assets ×2, Poor animations ×2 — "background too static, symbol win animations could be
improved, character animations could be improved". Stone: code + Codex art together, frame-by-frame big moves, cast not
dimmed, sumo audio, upload + publish without asking (front only).
- Background: new MG/FG plates + portrait plates (v9*), moving objects in plate pixels (SumoArenaObjects.svelte: tassels,
  lanterns, crowd over the rail that cheers on 2x+, two rippling nobori meshes NoboriMesh.svelte, shide, sparrow).
- Wins: WinCellFrame (ink/salmon frame with running beads, symbol snaps inside it), small-win wooden tag, painted plaques
  BIG…MAX and FG intro/total cards (amounts in the painted wells), big-win scrim on the board only (cast keeps celebrating).
- Cast: director actions jab (2–15x), hold (celebrate while the plaque is up), shiko (big win) and salt (FS trigger, dohyo
  rise) as hand-drawn frames (CastFrames.svelte, sumoFrameTimeline.ts, sumoFramesMeta.json; design/sumo_frames). Portrait
  now shows the cast waist-up behind the board.
- Frames: keys round 1 (art_request_1119), 27 in-betweens round 2 (art_request_1119b; specks dropped, tone-matched to keys,
  _raw_m backups), shiko peak + its in-betweens redrawn round 3 (art_request_1119c) because MG's back left the screen and FG's
  foot went behind the big-win plaque. Measured on screen: MG within 1–2 px of the right edge at 1440/1280/1024, FG foot clear
  of the plaque.
- Audio: sumo set in static/assets/audio/sumo (Sushi audio removed; preflight B10 now PASS).
- Evidence: design/qa/review_1119/film_v25final (5 sizes, all beats, 0 console problems) + final_sheets/, 決策_踩地超出範圍.jpg.
- Staged design/stage_review_20261119.py (backup _upload_backups/SumoMonkey-before-review1119-20261119-155911; 134 changed,
  42 removed; math/thumbnail/cover unchanged). Preflight 0 FAIL; WARN A5 (old flat transition art door/fs_plate/noren/
  shutter) and A9 (Sushi in font paths/comments) are pre-existing. Uploaded 521 files, **published front v25**; nothing
  resubmitted. Not done: DOSUKOI card c3 unused (cut-in layout differs), painted titles are English-only like before.

## 2026-11-19 evening — after v25: 「有點卡」+「慶祝還是原本的動作」 → round 4–6 (IN PROGRESS, not uploaded)
Measured: the game holds 60 fps; the drawn moves changed drawing only every 67–167 ms (~10/s). Stone chose (both
recommended): double the in-betweens + code micro-motion on holds; drawn sumo cheer for the big-win plaque and a drawn win
pump for 2–15x (idle stays on the skeleton).
- Code: sumoFrameTimeline (holdsFor picks the table by the non-q count, q_ in-betweens split the previous slot; holdBreath
  moving holds about the pinned foot; cheerTrack/pumpTrack from key-to-key segments), CastFrames (track mode, release exit =
  the current cycle walked back with loops erased, falls back to the skeleton when an atlas did not load), director
  (DRAWN/RANK, queue so shiko→cheer both survive, release drops a stale shiko+cheer, punch cuts a pump or a releasing cheer
  because the medallion leaves on the transition clock; check_sumo_motion updated: celebrate = drawn pump), Mascot (landscape
  placement = v25; a drawn move may only use the 6-px margin, step-in beyond it), assets.ts v9Frames{Mg,Fg}{Cheer,Pump}.
- Art: round 4 (art_request_1119d) keys picked mg c1c2=b,c3c4=b,pump=a; fg c1c2=a@0.87 (head drawn 5% big, matched on the
  body), c3c4=b, pump=b (sumo_frames/finalize_cheer_keys.py), tone-matched to the rest render (tone_keys.py, _pre_tone/).
  54 doubling in-betweens cut (finalize_dbl.py, _raw_q/). Size: the generator draws the middle figure 1–5% small →
  fit_scale.py (head SIFT when both neighbours agree, else silhouette) refitted the round-2 mids (_pre_fit_m/) and all q_.
- Round 5 (art_request_1119e, 12 mids of the cheer/pump segments) sent to Codex; finalize with
  `art_request_1119e/finalize_round.py art_request_1119e`. Round 6 (art_request_1119f): build_round6.py (24 quarters, needs
  round-5 mids) + build_redo.py (9 doubling in-betweens that came back lopsided, already built in redo_*/); finalize with
  `finalize_round.py art_request_1119f`. Then export_frames.py, build, film 5 sizes, stage (new stage script after
  stage_review_20261119.py), preflight, upload + publish front (v26).
- QA so far (keys-only cheer): placement identical to v25 at 5 sizes (probe_cast_fit vs a v25 stub on :4201); MG shiko
  right edge 1439.98 at 1440; portrait/FG moves on screen and under the FS ticket; exit ends on r then skeleton. Note: the
  cast atlases decode to ~118 MB (was ~52 MB), ~145 MB after round 6; not tried on a real phone yet.

## 2026-11-20 — rounds 5–6 cut in + symbol frame acts: PUBLISHED front v26 / math v1
- Rounds 5 (12 mids) and 6 (24 quarters + 9 redrawn doubling in-betweens) cut with the costume key
  (`art_request_1119f/finalize_v26.py`, FRAME_ANIM_KEY=costume: the 11-19 round-5 cut had left 3–110 magenta px per drawing
  in hair gaps); then `depink_v26.py --all` recoloured the few magenta pixels trapped inside figures (crotch / cuff pockets;
  keys had alpha-1 residue too). Previous drawings kept in `sumo_frames/<action>/_pre_v26/`; backup of all frames + meta +
  atlases: `_upload_backups/SumoMonkey-before-v26-frames-20261120/`.
- Spacing (silhouette t, as build_redo.py): every redo is closer to the middle than the round-4 drawing it replaces (kept all
  9). One quarter dropped: `fg_cheer/q_m_r_c1__c1` (t=0.17, near-copy of m_r_c1; the FG crouch r→c1 still drops in the last
  step because the generator kept every in-between standing) → `fg_cheer/_dropped_v26/`. Sizes checked by foot width (constant).
- export_frames.py: cheer 17/16 drawings, pump 9/9; bounds unchanged except cheer (inside the shiko's) → placement identical to
  v25 at 1440/1280/1024/390/425 (probe_cast_fit vs v25pub). Atlases ≤ 2048×3232; cast drawings ~148 MB GPU in all.
- Packaged build (dist/sumomonkey-v26): pump changes drawing every 33–50 ms (top hold 266 ms), cheer every 50 ms (roar hold
  433 ms by design), no long frames; film_v26 at 5 sizes 0 console problems; FG shiko/cheer in free games stays right of the
  reels (min x 1057 vs reel right 1039 at 1440). Symbol frame acts on the packaged build (`design/qa/1120-symbol-frames/
  packaged_v26`, actlog.mjs + analyze.py): FG 22/22 ×2 sizes, hold 94/94 and 39/39, win + settled 19/19 (+1 open at log end);
  Buy Bonus path (`review_1119/tools/probe_buy.mjs`) played through, drawings 2–7 seen. Comparison:
  design/qa/review_1119/v26_對照_慶祝與舉拳.jpg.
- Staged `design/stage_v26_20261120.py` (61 changed + 1 removed), preflight 0 FAIL / 2 WARN (A5, A9 pre-existing), uploaded
  via `design/upload_publish_front.py` (now takes SUMO_MAX_UP / SUMO_MAX_DEL), re-plan 0, **published front v26**. Not
  resubmitted. Not verified: real phone memory, turbo at 390 on the packaged build.
- **v27 (same day, PUBLISHED front v27 / math v1)**: five MG drawings back to their cut size (`art_request_1119f/unfit_v26.py`:
  mg_cheer q_m_c1_c2__c2 and q_r__m_r_c3, mg_pump m_r1_r2 + its two quarters). fit_scale's head read fails when the head is
  thrown back roaring or an arm crosses it; the stance of the planted feet showed the raw cut was right (pump r1–r2 path
  549,568,561,565,556 fitted → 549,558,551,556,556). Lesson: check fit results against a second measure (stance / foot width)
  before accepting. FG pump seen in free games on the packaged build (book 25757: x 1103–1416, reels end 1039). Previews in
  upload/ refreshed from film_v27; comparison design/qa/review_1119/v27_對照_慶祝與舉拳.jpg; crouch question picture
  design/qa/review_1119/v26_蹲下一步到底.jpg (FG r→c1 / MG r→c1 still drop in the last step — round 7 or accept: Stone).
- **Round 7 requested (Stone 11-20 「補第 7 輪」)**: `design/art_request_1120g/` — half-crouch redraw of q_m_r_c1__c1 for FG and MG,
  2 candidates each; message in MESSAGE_to_codex.txt (copied to Stone's clipboard). On delivery: pick per cast (head top
  nearest FG ~820 / MG ~822, stance within 2 %), `finalize_round7.py <fg> <mg>`, export, build, packaged checks, stage v28
  (copy stage_v27_20261120.py), preflight, upload + publish without asking.
- **v28 (11-20 evening, PUBLISHED front v28 / math v1)**: round 7 delivered (a/b per cast), picked b/b — FG q_m_r_c1__c1 head
  top 835 (t 0.48), MG 846 (t 0.42, stance 593 vs 611/596); `finalize_round7.py b b` (costume key, clean_match, no head fit,
  depink). FG cheer has 17 drawings again. Placement = v25 (1440, 390), cheer gaps 33–100 ms, FG cheer in free games right of
  the reels. Staged stage_v28_20261120.py (7 + 1 delete), preflight 0 FAIL, published v28. Evidence v28_蹲下段落.jpg.


## 2026-11-30：核定美術套入本機遊戲（尚未發布）

Stone 看過 art_v1 美術樣張後要求「美術套進遊戲」。四張獨立 MG／FG 橫直底圖已套入；原圖與原始提示詞保留在 design/qa/art_integrate_1130/raw/、prompts/，實際輸入路徑／指紋／順序均與原生 imagegen 紀錄核對。背景保持原比例 cover，不裁整張樣張當素材。

符號靜態與所有逐格圖、框、格底、背景物件用同一組米紙 RGB 算式。第一版即時濾鏡在 FG 留下 intro 殘影；最終改為獨立材質快取套色（src/game/artFinish.ts、components/InkFinish.svelte），alpha、UV、trim 與原圖保持一致，文字與角色不套色。另修 Mascot portrait 遮罩卸載後仍被 Pixi 引用而在轉橫式停格的問題：遮罩維持掛載、以 isMask 切換，不改動作、尺寸、振幅或節奏。

完整 build 通過。最新實機 QA 在 390×844／1440×900 跑小獎、收集、完整 FG、橫直切換後再轉，無執行錯誤，約 60 fps；桌機 FG 另行確認。Claude 美術複查 accepted=true；四場景、原始紀錄與所有限制見 design/qa/art_integrate_1130/integration-result.json、art-acceptance.json、final-evidence/、fade-current-desktop/。44 個角色素材檔與現有發布版逐位元一致；數學與商店圖未改。

**未打包／未上傳／未發布，平台維持 front v47、math v1，未動 approval、未重新送審。** Preflight 為 1 FAIL／4 WARN：A16 缺最新角色動作複查，不能越過。改遮罩前的完整動作錄影與 API 報告已有 6 個待確認項目（MG 起跳、shiko 抬腿、腳邊特效／碎片、出拳，FG ready_up／出拳收勢），且該錄影不再是修遮罩後的最新驗收證據；留到先看動作示意、核定角色階段後處理，不擅自改新動作、不當作已通過。A5／A9／B11／B3 的逐項處置已記 integration-result.json。手機 FG 右下原按鈕部分裁切也保留為既有 UI 待查項。

本機可玩預覽：http://127.0.0.1:62949/?rgs_url=stub.local&sessionID=playtest&device=desktop&currency=USD&lang=en 。預覽使用原數學 book 的 local stub，正式 build 無 QA observer／stub。
