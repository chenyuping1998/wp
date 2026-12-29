# 2026-12-29 front v27（程式改好，**還沒打包、還沒上傳**；平台仍是 front v26／math v3；沒提交 git）
v26 第七次退件（動畫 ×2、素材、下注列；2027-01-01 01:32 解鎖）。Stone：BUY BONUS 移到盤面左邊（12-29 選 A）＋官方自查五件一起修，修好驗過就發布 v27；送審 Stone 自己按。
- **卡在**：動作複查的 API 金鑰失效（401，Static Shift 同一把）。要 Stone 雙擊 `qc-hub/設定Claude金鑰.command` 換新的。`Cast.svelte` 有改（直式車手讓開牌子），所以一定要新報告；不要繞過這關。
- **換好後照順序**：① `pipeline.py after-render hairpin-heat --retry`（兩支新錄影 `new-games/hairpin-heat/spine-1226/films/{driver,rival}-1229.mp4` 已綁好；`src` 的人物程式或貼圖再改就要重錄重綁）→ ② `verify_package.py … --ship` → ③ 對最後那包重看規則表、重播卡、拒絕下注、購買選單 → ④ `new-games/hairpin-heat/qa/upload/upload_publish.py --only front`（先 `--dry-run`；預期會多補傳 `assets/sprites/hairpinHeat/hud_1206/slices.json`，平台暫存區掉檔）→ ⑤ 更新 `upload/HairpinHeat/README.md`。
- **BUY BONUS 牌**：`mummyBarGeometry.ts` 的 `buySignBox`。橫式在招牌和下注列之間、盤面左邊；直式在 WIN 右邊那欄、車手旁。選單／自動轉／押注面板蓋到時淡出，轉動時整塊壓暗（不透明）。直式選單鈕移到 WIN 左邊（我加的重排，要告訴 Stone）。16 語規則頁的位置文字同步。
- **長金額（直式）**：WIN 牌變寬時停在 BUY 牌左邊，選單鈕往左讓（`MummyBar.svelte` 的 `plateFit`）。`signPx` 只能讀 `group.G`，讀 `G`／`PANEL` 會變成循環，遊戲直接起不來（svelte-check 抓不到）。
- **五件自查**：矮橫式購買選單 BUY 不再被「SCROLL FOR MORE」蓋住；伺服器拒絕下注後放回上一手盤面（`actor.ts`、`createBountyReel.svelte.ts`）；360 px 以下規則表不出界；重播開始卡換成手繪面板；`SUBMISSION_TEXT.md` 拿掉 RTP／Max Win 段。
- 閘門輸入改了一處：`design/motion_boxes.json` 的 `solid` 多了牌子的框；`design/ui_shots.json` 的點擊座標重量、多三個矮橫式尺寸。
- 改之前的檔：`_upload_backups/HairpinHeat-1229-pre-v27/`。改前改後圖：`new-games/hairpin-heat/qa/buy-move-1229/`。
- **沒處理**：動畫 ×2、素材兩個標籤；X 宣傳包（B13）。

# 2026-12-27 front v26／math v3 已發布（男、女車手完整 Spine；沒送審、沒提交 git）

**2026-12-28 停畫面實測（front v26，沒改程式、沒重發）**：Pixi 清閒置圖時若同組有被銷毀的圖，畫面會停住（Rap Sheet v38、One Part Missing 開發中都中過；house-rules A39）。這款 `src/game/castFilm.ts` 的 `texture.destroy(true)` 會留下那種空位，但用 `freeze_probe.mjs` 量兩次（英文 1280×720、中文 390×844，各 220 秒、每種事件都播到）都是 0 停格、0 錯誤；圖源銷毀 2 次，閒置清圖 0 次。同組的圖被清掉或換尺寸都會觸發，換尺寸工具沒有計數，也沒測轉向／縮放視窗。工具判「證明不了」，不是通過。要不要補上防護重發 v27，或等下次改版，**等 Stone 決定**；補法：把 `wp-lake/packages/pixi-svelte/src/lib/bindGroupGuard.ts` 放進本款 `src/game/` 並在 `EnableTextureMemory.svelte` import（共用套件和已上線的 Bounty Blade 同一份，不要改那邊）。結果檔：`new-games/lake-thing/qa/freeze-1228/HairpinHeat-v26*.json`。

Stone 對兩個人物都回「可以」，12-27 回「好 上傳發佈」。`upload/HairpinHeat/` 就是平台上的 v26（再比對 0 差異）；12-25 被退的那個「v26」從沒上傳過，備份在還原點。
- 和 v25 比：人物、開場卡等圖載完、地區社交用語、turbo 與自動轉進行中的鈕面改青綠（D12，16 語規則文字同步；顏色 Stone 還沒看）。數學、縮圖、封面沒變。
- preflight 0 FAIL／3 WARN（A21 三個程式畫的小圖示、A9 內部檔名、B13 X 宣傳包還沒做）。A17 走新的「網格手臂」例外（`design/swap_pose_overrides.json`，house-rules B8）；改骨架或手臂圖要重跑。
- 手機記憶體鎖屏量：回收後 800–904 MB（鎖屏讀數可能偏低 15–140 MB，加上去仍在預算內）。
- 平台暫存區又少了 10 個 12-02 的舊素材，這次一起補傳。
- **官方自查 12-27 做完（v26）**：36 PASS／**1 FAIL**／3 要人看／1 不適用。報告 `new-games/hairpin-heat/qa/1227-selfcheck/REPORT.md`。只查沒改，等 Stone 決定要不要修：
  - FAIL [193]：1024×576、844×390、667×375 等矮橫式，購買選單的 BUY 被「SCROLL FOR MORE」蓋住（D9 沒量這些尺寸）。
  - 另四件：伺服器拒絕下注後盤面變空（`actor.ts:67`，共用範本都這樣）；360 px 以下規則表最高獎那欄超出面板；重播開始卡還是舊的深色卡；`SUBMISSION_TEXT.md` 還有 RTP／Max Win 段（G11）。
- **送審前還欠**：上面五件、在平台上實際轉幾局（12-27 內建瀏覽器沒登入 Studio，沒做）、X 宣傳包。
- 重做人物的細節在下一節。

# 2026-12-26 男、女車手重做成完整 Spine（男 12-26、女 12-27 Stone 都回「可以」；12-27 已隨 v26 發布）
Stone 退掉 v26（「骨架都分離的」），選「重做成完整 Spine，但要保留還原空間」。（當時平台是 front v25／math v3。）
- **開關**：`src/game/castSet.ts` 的 `ON = { driver: true, rival: true }`；開發版網址加 `?cast=v25` 看舊的。哪一個改成 false，那個人就回到 v25（轉輪裡的疊放順序例外，見還原說明）。
- **人物來源**：`new-games/hairpin-heat/art/2026-12-26-spine-cast/driver/`（圖層、`tools/cast_set.ts` 動作、`tools/build_rig.py` 重建骨架）→ `design/build_cast_spine.py` 打包到 `static/assets/castSpine/driver/`。骨架每次重建後兩支都要跑。不可手改 JSON。女車手在隔壁 `rival/`，做法相同（動作在 `tools/cast_base.ts`＋`cast_new.ts`，旗子在 `tools/flag.py`）。
- **關卡**：`new-games/hairpin-heat/spine-1226/tools/all_gates.sh <暫存> driver|rival`。
- **改過的程式**：`castSet.ts`、`castFilm.ts`（新）、`castSpine43.ts`、`castRig43.ts`、`assets.ts`、`cardCast.ts`（`cardReach`）、`CastSpine`／`CardCast`／`DuelReel`／`SlashReel`／`Win.svelte`。`DuelReel`、`SlashReel` 另外改了一處 Stone 沒要求的：轉輪裡的人物站到金框細線前面（原本線會切過手肘和旗子）。v26 專用檔（`castLive*`、`reelFigure`）已移出。
- **還原**：`_upload_backups/HairpinHeat-還原點-1225/`；步驟在它的 README 和 `new-games/hairpin-heat/spine-1226/還原說明.md`。
- 做了什麼、量測、還沒做的：`new-games/hairpin-heat/spine-1226/進度.md`；影片與關節放大表在同一個資料夾的 `films/`。
- **12-26 晚：第一版被 Stone 退（抬手放手時接縫分離），手臂已重做**：補了兩個彎肘姿勢的圖，抬手時袖子＋前臂是同一張、和身體共用同一套網格。原因與新檢查（`bend_gate.py`、`wrist_gate.py`）見 `進度.md` 最後一節。第一版備份 `_upload_backups/HairpinHeat-還原點-1225/driver-1226-第一版/`。
- 已知限制：`cast_gate.py`、`check_limb_pose.py`、`pose_dump.mjs` 讀不懂網格骨架（標「未涵蓋」），改用自己的 `bend_gate.py`／`wrist_gate.py`／`fold.py`／`scan_frames.py`／`ends.py`／`closeup.py` 逐格看。
---

# 2026-12-24 長按空白鍵誤下注＋共用修正移植（來源 Sold to the Swan，`wp-earlybid`）：**PUBLISHED front v25（12-24；math v3 不動；未送審，Stone 12-24 22:46 解鎖後按）；程式沒提交**。驗證：`/Users/stone/stake-engine/new-games/hairpin-heat/qa/heldspace-1224/README.md`
- **長按空白鍵**：下注列選單開著時長按空白鍵，關掉選單後鍵盤的重複會直接下注；回合中開選單再長按，會在選單後面一直轉。`packages/components-shared` 的 `types.ts`、`EnableHotkey`、`OnHotkey`、`EnableSpaceHold` 已改，v24 有這個錯，v25 已修。
- 同一批：放開空白鍵還原玩家原本的加速、買特色後回到原本的模式、下注被拒不停在購買價、已結束的上一局不帶回注額與模式、登入 15 秒沒回應跳通知、讀圖失敗重試（`pixi-svelte` 的 `src`＋`dist`）、注額與餘額用百萬分之一比較、下注列與快捷鍵照地區開關（加速／自動轉／購買／停輪／空白鍵）。
- 驗證與還沒驗的：見 `/Users/stone/stake-engine/docs/held-space-port-1224/README.md`（含移植前的檔案備份）。
---

# 2026-12-21 第六次退件（審 front v21／math v3：Low quality assets ×3、Poor animations ×3，無評語；解鎖 12-24 22:46 台北）→ 連線＋圖騰中獎加料＋字母中獎放大＋大圖改回無損：**PUBLISHED front v22 → v23（12-21 深夜；math v3 不動；未送審，Stone 12-24 22:46 解鎖後按）**

Stone：「來優化連線動畫跟圖騰動畫 可以參考協作者推的 fangfrenzy 或是英雄小隊」。協作者分支 `origin/wip/20261129-wp-updates`（12-21 31ddb87e）讀過：Fang Frenzy 實際上場的是 Spine 中獎（這台 Mac 重建不了，缺 spine-generator `src/rig`），Hero Squad 是從本款分出去的舊版；兩款都沒過審。所以只挑手法、不整份搬。

- **逐輪升音**（`WinLines.svelte` `hitNote`，Fang 的音階做法）：線點亮每一輪響一聲 `meter_fill`（鐘琴 C），音高 0／4／7／12／16 半音（playbackRate），每種圖騰一組、最後一輪音量 0.5 其餘 0.38；turbo 只留頭尾；閒置重播不響。
- **沿線小車殘影**（`WinLineRunner.svelte`，Hero 的做法）：每 34 ms 一張、透明度 .55／.35／.2／.12、每張小 8 %、染線色。
- **最大那條線的金額牌**（`WinLines.svelte` `topLine`）：牌後開一次放射光（`hhWinBurst`，0.75 s 轉開淡掉），彈出幅度 .45 → .62。位置不變。
- **亮著等待時跟拍彈跳**（`SymbolWinAnim.svelte` `beat`，Fang 三拍彈跳的壓扁／拉長）：自己的動作演完（970 ms）後還亮著的格子（第二種圖騰的線還在長時）每 430 ms 腳底固定跳一下；feature ×1.1、大圖騰 ×1、字母 ×0.35（C7）。單一種圖騰的中獎 970 ms 就放開，看不到這段。
- 節奏：`winLinesShow` 的等待長度沒動。
- 驗：svelte-check 0 錯、check_symbol_motion／check_sounds OK；開發版無頭實拍 line63927、line912（1440×900，`new-games/hairpin-heat/qa/review-1221/`：`sheet_*.jpg`、`zoom_1to1.jpg`、`film/*.json`；工具 `tools/win_film.mjs`）：0 錯誤、WIN 欄對、音高 1／1.26／1.5／2 依序、殘影與放射光看得到、彈跳用像素差確認有動（1050–1350 ms）。**沒驗**：turbo、直式、FG、打包版、聲音沒人聽過、after-render 複查、preflight。改前備份 `qa/review-1221/backup_pre/`。
- 12-20 的續玩防呆也還沒出包，下次打包會一起帶出去。
- **Stone 12-21 問答**：字母「中獎時放大」→ `symbolWinMotion.ts` L1–L4 hitScale 0.8 → 1（彈出 1.24 → 1.3、停 1.10 → 1.12），跟拍彈跳字母也用 ×1；待機、落地仍退後（C7）。素材「改回無損再量包大小」→ 34 張原本有損 q90 的大圖改無損 webp（+9.5 MB，前端包 43 → 52 MB，低於 60 MB），`design/slim_assets.py` `LOSSY_FROM` 改成全部無損。「兩題定了就出」。
- **打包／發布 v22**：after-render 複查 `qc-hub/claude-review/reports/hairpin-heat/20261221-230924-ecde92`（人物全沿用）；`verify_package.py --ship`：ship、下注列、打包版截圖 OK；手機記憶體第一次**又沒帶 `--intro-click`** → 寫進 `design/verify.json`（以後自動帶）重量：回收後 886／934／953／979／1019 MB PASS；preflight 0 FAIL／2 WARN（A21、B13 既有）。plan：傳 34 webp＋bundle＋index.html＋version.json、刪舊 bundle，和改動相符；`new-games/hairpin-heat/qa/upload/upload_1221_v22.log`。v21 前端包備份 `_upload_backups/HairpinHeat-frontend-v21-before-1221`。
- **v22 → v23（同晚）**：v22 的跟拍彈跳有漏洞（複查時讀程式發現）：一般中獎時先亮的格子已過 970 ms，會在全部放開那一刻才起跳、跳到一半淡掉。改成 `winShow.holdUntil`（WinLines 把這次 show 的等待加總）＋ `beatsFit`：整拍（300 ms）放得下才跳、show 以外的格子（Scatter 慶祝）不跳。結果：單一圖騰與兩種圖騰的中獎都沒有彈跳，三種以上或帶倍數的線才有一拍，實際很少出現。重跑 verify_package --ship 全 OK（B16 877／930／953／983／1024 PASS、preflight 0 FAIL／2 WARN）；**打包版實拍** `qa/review-1221/film_v23/`（play_matrix `plan_v23.json`，book 297＝A 三連 0.1×，1440×900 慢動作：0 錯誤、0 缺回應、WIN $0.10、放射光有出；390×844 與字母書 2860 沒拍成，2860 已不在試玩資料的 BASE）；plan 3 傳 1 刪、publish v23、再 plan 0（`upload_1221_v23.log`、`upload_1221_replan.log`）。
- **12-22 補拍（Stone「補拍」；v23 上傳包，play_matrix `qa/review-1221/plan_v23b.json` → `film_v23b/`）**：0 頁面錯誤、0 缺回應。直式 390×844 小獎（book 297 慢動作）：線、放射光、金額牌、WIN $0.10、閒置重播都對；turbo 小獎（1440×900 慢動作）：照常演完、WIN 對；免費遊戲整場（cat:trigger＝book 1，0.6×，14 手含一次再觸發）：觸發→方格旗→開場卡→14 手→結算卡→回主遊戲，再觸發的 Scatter 慶祝沒有方框、沒有半拍彈跳（`fg_win_v23.jpg`）。多線中獎第一輪沒拍成（book 912 不在試玩資料的 BASE），同日第二輪補上（`plan_v23c.json` → `film_v23c/`，選書用 `find_multi` 式的掃描：6241＝兩條線 L2＋L1 0.2×、76968＝五條線 H4＋L4＋L3 3.1×＋車輪 WILD ×5）：桌機兩段、直式一段，0 頁面錯誤、0 缺回應、failed 0；五條線的金額牌 0.50／1.50／0.10／0.50／0.50＝$3.10 與 WIN 一致、最大線（$1.50）牌後有放射光、沿線小賽車有殘影、牌互不相疊、字母放大、閒置重播照演（`five_lines_zoom_v23.jpg` 原尺寸）。跟拍彈跳（這本是允許跳的情況）逐格 33 ms 看了第一格油桶與第 4 列 J：各跳完整一拍後站定，放開前十幾格都靜止，沒有 v22 那種放開瞬間起跳。免費遊戲裡的線獎也放大逐格看了一手（油桶三連 $0.50，`fg_line_a_v23.jpg`）：線、小賽車、金額牌、WIN 累加都正常。
- **仍沒驗**：聲音沒人聽過（新的逐輪升音請 Stone 聽；和 TITLE CHASE 的 meter_fill 會不會同時響沒查）、12-20 續玩防呆沒在打包版跑、官方 self-check 沒重跑、turbo 多線與直式兩條線小獎沒單獨拍。
---

# 2026-12-20 續玩防呆移植（Tan Lines 12-18 自查）：只改原始碼，沒打包、沒上傳
`src/game/utils.ts` convertTorResumableBet：authenticate 交回沒有 `event` 欄位的未完成局時 `Number(undefined)`＝NaN，每個事件都被前後兩個篩選丟掉，這局沒演就直接結算付分。改成沒有可用的事件編號就從第 0 個事件開始演（同 wp-tanlines b8a9ebf8）。真 RGS 多半會給 event 或 null（null 本來就是 0），屬防呆；平台上的版本不變，下次出包才生效。驗證：讀程式（函式與 Tan Lines 範本同邏輯）＋邏輯單元測試（undefined／null／'abc'／'-2'→0、'3'→3）；沒重建、沒用 qa_resume 實機跑。
---

# 2026-12-17 快捷鍵修正（Static Shift 官方自查 [171]／[222] 移植）：**PUBLISHED front v21**（數學 v3 不動；未送審，Stone 12-18 15:18:19 解鎖後**送 v21**）

起因：Static Shift 12-17 官方 self-check 兩項 FAIL——[222] 確認框開著按 Shift+↑ 改了下注、送出的價錢和畫面不同；[171] 重播播完按 Shift+B 打開購買。Stone 選「全部移植，Hairpin 先」，在這個工作階段做。

- **v20 實機重現**（上傳包深路徑＋stub，`new-games/hairpin-heat/qa/shortcut-1217/runtime/`，`out_repro/`）：[222] 本來就擋住（確認框後 ↑／↓ 送出仍是 `1000000:BONUS`、$1）；**[171] 重現**：重播後 Shift+B／F 打開購買選單；Shift+A、空白鍵按住／點一下本來就沒反應。
- **修法**（共用 `packages/components-ui-pixi/src/components/EnableShortcuts.svelte`；這棵 packages 和已上線 Bounty Blade 共用，只改原始碼、Bounty 不重建）：`betKeysLive = isIdle && stateModal.modal == null && !stateReplay.enabled`，Shift+↑／↓ 改注、Shift+A 自動轉、Shift+B／F 開購買都要它；Shift+B 關已開的購買選單、規則／賠率表／turbo／音量／停自動轉照舊。送出前用模式全價比餘額本來就有（`realCost`），沒動。確認框的價錢列（A14）這次不加，送審前改動越少越好。
- **閘門**：preflight 新增 A24（原始碼）＋B19（上傳包），house-rules H1c 一條；反向測試修前樹／v20 包都 FAIL。
- **v21 驗**：`verify_package.py --ship`：ship OK、B17、D9 OK；螢幕鎖著 → B16 用 `new-games/yacht-party/qa/tools/locked-screen-probe/probe_occ.py --intro-click` 量：回收後 885／934／924／987／1005 MB PASS（v20 解鎖量 886／952／1022／976／1007），五張截圖看過；preflight 0 FAIL／3 WARN（同 v20）、A24／B19 PASS。實機（`out_hairpin_repro`、`out_hairpin_regress`、`out_hairpin_btb`，0 錯誤、0 缺 RGS 回應）：重播 USD 1440／社交 XSC 1440／390 三種，B／F／A 都不開、空白鍵只重播；確認框＋↑／↓ 仍送 $1 BONUS；空盤面 ↑／↓ 改注、B 開關購買、A 開自動轉（對照組）都照舊；買 GREEN FLAG 打完回主遊戲（餘額 $20）按住空白鍵送 5 手 BASE、沒有餘額不足；餘額 0 按空白鍵不送。
- **上傳**：plan 只有 bundle＋index.html＋version.json（刪舊 bundle 1）；審核單 open:false；publish front v21、再 plan 0。紀錄 `new-games/hairpin-heat/qa/upload/upload_1217_v21.log`。

# 2026-12-16 第五次退件（v19：Poor animations ×2）後的程式小改＋瘦包：**PUBLISHED front v20（12-17）**（數學 v3 不動；未送審，Stone 12-18 15:18:19 解鎖後按）

診斷 `new-games/hairpin-heat/qa/review-1216/`（README、診斷_1216.jpg）：找不到單一原因，每條都是弱證據。Stone 選「程式小改、用現有圖」兩項：

- **小獎人物**：主遊戲 <1 倍的線獎（佔小獎 94 %）原本只有骨架 win_small 點頭；現在送新 cue `winShort`（`bookEventHandlerMap.ts`、`stateGame.svelte.ts`），`CastSpine.svelte` 放手繪舉拳同 14 張、同順序、短 hold（`castBigTimeline.ts` `WIN_SHORT_HOLDS`：67 → 54 格、1.12 → 0.90 s；不跳張，換圖頭尾和完整版同一張），最高點音效用 cast_nod（不是群眾 "hey"）。沒有手繪表的人物退回 winSmall。1 倍以上照舊 winDrawn 完整版；FG 照舊。
- **賽車**（`carTimeline.ts`、`CarRun.svelte`）：一般速度每格 0.14 → 0.20 s（同盤第二台 0.08 → 0.14；turbo 不動）；**煙（尾煙、起步噴煙、每格留煙）全部畫在車子底下**（原本整個蓋在車上）；最多鋪 1 格的車（最下排）在起步第 5 步後**原地甩尾** `CAR_FISHTAIL`：0.6 s（turbo／第二台 0.4），起步表的轉速對 2↔3 張交替、以前輪接地點為軸 ±0.14 rad 2.5 Hz（整數個半擺、結束回正），噴煙同時開始；之後照原本 step 6 起步往下開。`carBeats` 多回傳 `burn`、`burnAt`、`launchClock`。
- **瘦包（Stone 12-16 選「照 Tunnel 的做法瘦身再上傳」）**：當天 Tunnel v35 被標 Performance issues 後，preflight B11 改成整包 >60 MB 就 FAIL，本款 62 MB。`design/slim_assets.py`（Tunnel 版移植）：`static/assets/sprites/hairpinHeat/**/*.png` 239 張全改 webp——≥300 KB 有損 q90（34 張：hud 板、卡片底、場景），其餘與 `people/` 無損；PNG 搬到 `design/_png_sources/`（**要讀原圖的 builder 從那裡讀；寫 PNG 進 static 的 builder 跑完要再跑一次 slim_assets.py**，build 鏈的 `slim_assets.py --check` 會擋）。29.9 → 11.5 MB。改了 assets.ts／assetsBounty.ts／htmlKit.ts／assetsScene.ts 的路徑和 check_transition_cover.mjs 讀煙圖的位置。cast43、castbig、car／flag、symbolFrames 本來就是 webp 或角色驗收件，沒動。最差的幾張（board_frame 29 dB、title_super、logo）放大 3 倍和原圖並排看不出差別。
- **打包／發布 v20**：Claude 動畫複查 `qc-hub/claude-review/reports/hairpin-heat/20261216-204855-b0849e`（28 項沿用、待確認 0）；`verify_package.py --ship`：ship.sh、手機記憶體、下注列、打包版截圖 OK，preflight 0 FAIL／3 WARN（A21 程式小圖示 3 處、A9 內部識別字、B13 X 宣傳包，都是 v19 就有）；上傳包 62 → 43 MB。plan：刪 239 PNG＋舊 bundle、傳 239 webp＋新 bundle＋index.html＋version.json，和這次修改相符；publish 後再 plan＝0。紀錄 `new-games/hairpin-heat/qa/upload/upload_1217_v20.log`。
- **發布後補驗（12-17）**：v20 上傳包實拍（play_matrix，1440／390）小獎短版與最下排甩尾都對、0 錯誤；小獎中途再按轉不跳（下一手 ready 排在動作後）、按鍵到開轉 0.44–0.54 s 和 v19 的完整版一樣；直式放短版；FG 不變；打包版 9 張 UI 總覽全看過（彈窗手繪框都在）。前後對照 `new-games/hairpin-heat/qa/review-1216/v20_前後對照.jpg`、細節同資料夾 README。**官方 self-check 這版沒重跑**（只動人物動作、賽車時間、圖檔格式；規則、文字、下注、幣別、RGS 都沒動）。
- 驗：svelte-check 0 錯；開發版無頭實跑 baseCar1／baseCar4／baseCarTwo（一般）、baseCar1／baseCarTwo／buyCar（turbo）、baseCar1（390×844）全部跑完、WIN 欄＝book；逐格（2/60 s）看過甩尾、煙在車後、出框；小獎 baseWin（0.1×）cue 流程 ready → winShort → ready_end → 手繪 0–13（0.91 s）→ idle，換圖頭尾沒跳；turbo 0.82 s；1.6× 照舊完整版。工具 `new-games/hairpin-heat/qa/review-1216/tools/cast_short.mjs`、`qa/1123d/tools/car_cdp.mjs`；結果 `review-1216/fix/`。v19 原檔備份在本輪 scratchpad（會清）。

# 2026-12-14 轉輪動態＋車手蓄力照相撲猴、盤面簡化收格子圖：**PUBLISHED front v18 → v19**（數學 v3 不動）

Stone「幫我轉輪動態像相撲猴那樣 然後轉輪時人物也要有蓄力動態向相撲猴」。量測、片子、對照都在 `new-games/hairpin-heat/qa/reel-1214/README.md`。

- **轉輪**（`src/game/constants.ts` 轉輪那一段，改成以格／秒、秒寫）：五輪間隔 0.1 s 依序起轉（turbo 同時）、全速 30 格／秒、落下前減速到 20 格／秒、多衝 0.12 格後以 1.57 格／秒慢慢回正（原本整格回彈；`createBountyReel.svelte.ts` 的 `removePaddingAndBounceBack` 加回正那一段）、停輪間隔 0.3 → 0.2 s、`FIRST_STOP_LEAD = -0.1`。實拍：第 1 輪約 1.24–1.28 s、第 5 輪約 2.03–2.06 s 停（相撲猴 v51 1.19–1.26／1.99–2.02 s）。turbo：35.7 格／秒、回彈 0.05 格、一起停。聽牌每輪多 1.5 s（turbo 0.9 s）照舊。
- **蓄力**：`castReaction` 新 cue `ready`（`stateGame.svelte.ts`）；reveal 每手（SLASH SPIN 那盤除外）原本送 `watch`，改送 `ready`（`bookEventHandlerMap.ts`）。`CastSpine.svelte`：ready → ready_loop 循環、和 watch 同一家族（`FAMILIES`、`endClip()`、`inFirstClip()`），watchEnd／中獎／聽牌都先播 ready_end 再接；賽車與對決的 watch 在蹲著時不打斷。骨架三段動作由 kit 加在兩位車手上（`art/2026-11-23-side-cast/*/狀態.md` 12-14 段；舊 7 段逐位元不變，遊戲匯出圖集不變）。起蹲在按下後約 0.45 s，和相撲猴一樣（兩款都在 reveal 送出）。
- **盤面格子圖**：Codex 重畫的平塗格（`art/2026-12-14-board-simplify/README.md`「格子收圖」）裝進 `cards/`、`cards_dark/`。
- 驗收：check_limb_pose PASS、check_swap_pose 0 FAIL、Claude 動畫複查待確認 0 項（風格意見處理寫在 qa README）；實機死局／小獎／聽牌／賽車／turbo／免費遊戲都拍過，0 錯誤；手機記憶體（`--intro-click`）與下注列重量 PASS；preflight 0 FAIL、4 WARN 皆既有。12-15 00:5x 上傳發布 front v19（44 傳、5 刪）。
- 發布後補驗（12-15 凌晨）：1.6× 中獎接手繪舉拳、免費遊戲連續 10 手女車手每手都蹲（除錯版記 cue 確認，站起途中再轉會直接再蹲）、主遊戲連續 13 手每手都蹲、直式 390×844 蹲站正常、起轉盤面上下緣沒黑格、開轉卡頓 20 手 0 次 ≥100 ms（v18 1–2 次）。不用改，v19 不動。

# 2026-12-04 相撲猴審核問題移植：**PUBLISHED front v12 → **v13****（數學不動）
amount.ts 換官方幣別表（EGP 原本顯示阿拉伯字 ج.م、缺 AUD…XCD／加密幣／XRC／WRW）。只換 index.html／version.json／bundle，規範化後 bundle 差異只有這次修改；preflight 0 FAIL（新閘門 A18／A19／B14 PASS）；plan 3 傳 1 刪、replan 0。做法與紀錄 `/Users/stone/stake-engine/docs/review-port-1204/`，規則 house-rules H1c。未 commit。
---

# Hairpin Heat — handoff

## 現況（2026-11-24）——從這裡接

**11-27 更新**：11-26 送審 v3 退件「Poor animations」→ 兩位車手手繪大獎動作，**PUBLISHED front v7**（math v2），見文末「1127」節。11-30 00:26 起才能重送（Stone 送）。

**11-25 更新**：側邊角色 1125G 已接上男車手（主遊戲）；FG／SFG 等女車手骨架，現在不顯示人物（見文末「1125G」節）。下面這段說的「`<Cast />` 仍隱藏」已過時。

下面「現況（2026-11-23）」那一段已經過時（那時畫面還是 Bounty Blade）。現在：數學定版（SPEC 1.6 節，`config.ts` 已同步）；前端驗過的最新一輪是 **1123E**（文案＋16 語＋社交，本檔最後兩節；1123D 在它前面）。Stone 11-24 定：賠率表 KILL 叫 EXTRA LAP、VS 叫 WHEEL TO WHEEL（不另取名）；波動度改 **5/5**（`IntroFeatures.svelte`，已改、桌機與直式看過）。要請母語者看的語言見 1123E 節。圖騰逐格招牌動作八個已接上（1124F 節＋其後「主線」節：VS 第 2–7 張重出、動作中陰影截在盤框）。~~還沒做：側邊角色（`<Cast />` 仍隱藏；男車手補畫已進 rig，舊缺陷 1–8 未修、女車手未開工）、音效（全是借 Bounty 的）、刪沒引用的舊素材（含 `symbolFrameData.ts`）、商城圖、打包（`design/ship.sh` 仍鎖）。~~ **11-26 更正（1126J）**：側邊角色已接（1125G 男車手；女車手 11-26 02:10 由另一輪匯出進 `static/assets/cast43/index.json`，sha1 `a4cc385d…`，遊戲裡還沒驗）；音效已換成錄音（1125I，沒人聽過）；商城圖已做（`new-games/hairpin-heat/art/store-1125/`，還沒放進 `upload/HairpinHeat/`）；`design/ship.sh` 11-25 重寫、不再鎖，但還沒跑過。仍然沒做：刪沒引用的舊素材（`src/game/symbolFrameData.ts` 還在）、打包。開場／結算卡與大獎卡的人物、轉場見文末 1126J。

## 現況（2026-11-23）——從這裡接（已過時，見上一段）

**Step 0：這個資料夾還是 Bounty Blade，只改了套件名（`hairpin-heat`）和埠（3065）。** 開得起來（launch 設定 `hairpinheat-dev`，要帶 `?rgs_url=stub.local&sessionID=playtest`；11-23 開過一次，畫面是 Bounty Blade、console 0 錯誤）。還沒有任何 Hairpin Heat 的規則、事件或美術。

- 企劃書：`/Users/stone/stake-engine/new-games/hairpin-heat/SPEC.md`（v0，等 Stone 回「對」；第 7 節是待確認清單）。
- 數學：`/Users/stone/stake-engine/math-sdk/games/hairpin_heat/`（從 `bounty_blade` 分出來，連擲換成賽車）。`design/regress_reference.py` 284/284（來源參考局裡不含連擲的全部重現）；`design/check_car.py` 賽車規則斷言全過；`design/measure_raw.py` 是第一版原始數字。**還沒跑全量模擬、沒有 books、沒有調 RTP**（全量要先問 Stone）。`design/weigh_books.py`、`calib.py`、`measure_published.py`、`natural_stats.py`、`make_dev_books.py`、`sfg_shape.py` 還是 Bounty 的內容，跑全量那一輪再改。
- 繼承清單：`design/INHERITED.md`，全部未處理。來源的交接檔 `design/HANDOFF_BountyBlade_source.md`（查來源怎麼做用，不是這款的現況）。
- 這款和 Bounty Blade **同一棵樹**（`wp-bounty`，分支 `bounty-blade`，兩個 app 都還沒 commit），共用 `packages/`。Bounty Blade 11-22 拿到 2★、還在審核流程：**不要動 `apps/BountyBlade`、`math-sdk/games/bounty_blade`、`upload/BountyBlade`**；改共用 packages 前先確認不影響它。
- `design/ship.sh` 還是 Bounty 的，開頭已加 `exit 1`；改好之前不要拿掉。
- 平台 slug `hairpin-heat` 11-23 下午 Stone 建好（team silver-stars，`list_games` 查得到）；還沒上傳任何東西。
- 美術（11-23 下午）：生圖單 1 收圖驗收完、畫風通過（Stone：「背景跟人物不要混淆顏色」→ 男車手連身服改深綠）；定稿在 `new-games/hairpin-heat/art/2026-11-23-styleframe/picked/`（紀錄在該資料夾 README 末段）。生圖單 2 的 k1、k2（賽車起步 8 關鍵格）訊息已給 Stone 貼；k3（行駛循環）等 k2 的第 8 張。

## 下一步

1. Stone 對 SPEC 回「對」（或用問答對完第 7 節）。
2. 收 k1、k2 → `frame_anim.py split`（錨點＝兩前輪接地點中點；比例用前輪距量）→ 存 `k2-frame8.png` → 發 k3 → 12 張排節奏，在完整盤面上做試作影片（開 1／4／5 格、一般與 turbo）給 Stone 判斷看不看得出破綻 → 過了才補 7 張中間格。畫風已通過，可以問 Stone 要不要跑全量模擬。
3. 前端：~~`fireReel` 換成 `carReel` 過渡版~~（1123A）；~~逐格圖接上＋路面跟著車尾鋪~~（1123B，見該節）。接著：文案重寫；音效；全量跑完重同步 `config.ts`。
4. 數學：Stone 點頭後跑全量（4 threads × 1250）、改 `weigh_books.py`、調到 96.00–96.10、compliance。

## 1123A（2026-11-23）賽車過渡版——前端

**做了**：數學的 `fireReel`／`FIRE` 換成 `carReel {reel,row,multiplier,cells}`／`CAR`，畫面上走完整條賽車線（簡報 `design/FRONTEND_BRIEF_1123A.md`）。
- 新檔：`src/components/CarRun.svelte`（演出）、`src/game/carTimeline.ts`（時間常數、位移曲線、逐格圖集介面 `hhCarLaunch`／`hhCarDrive`，有圖集就改播逐格、沒有就用靜態圖）。過渡圖 `static/assets/sprites/hairpinHeat/interim/{car,road_tile}.png`。
- 改：`typesBookEvent.ts`、`bookEventHandlerMap.ts`（`carReel` handler；賽車不走 `specialReveal`，預兆紅框在 `CarRun` 裡；線上倍數＝`reelMultipliers` 相加）、`FeatureReels.svelte`（`carPlay`；`featureReelsClear` 清 `carCells`）、`stateGame.svelte.ts`（`carCells`）、`ReelSymbol.svelte`／`SymbolWrap.svelte`／`ReelMotion.svelte`（`CarRun` 接手的格子透明度 0、不卸載，中獎的 oncomplete 照常；落地的車 zIndex 1 壓在鄰格上）、`constants.ts`、`assets.ts`、`config.ts`（**手改**）、`betModeMeta.ts`、`featureRules.ts`（`slashStep` 10）、`SlashMeter.svelte`（程式畫 10 格，解鎖倒數總長照舊 3.75 s）、`symbolFrameAct.ts`／`symbolIdleMotion.ts`／`symbolLandMotion.ts`／`symbolWinMotion.ts`／`SymbolSprite.svelte`（FIRE→CAR）、`rulesText.ts`、`ui/ModalBuyBonus`／`ModalPayTable`／`ModalGameRules`／`IntroFeatures`（鍵名與圖示）、`dev/mockRgs.ts`（ORDER 換新鍵）、`design/check_symbol_idle.mjs`（清單 FIRE→CAR）。`design/INTERIM.md` 重寫、`design/INHERITED.md` 對應列已更新。
- 節奏（相對 `carReel` 開始＝停輪）：+0.2 紅框 0.6 s → +0.8 原地起步 0.9 s → +1.7 往下開（第一格由靜止加速，之後每格 0.14 s；車尾過格子中央再 1/4 格時那格翻成路面磚＋3 團煙、一聲）→ 出框（盤面遮罩切掉）→ +0.2 倍數牌砸在路面中間、停 0.6 s → 畫線。第二台（我定的）：沒有前導、紅框 0.3 s、起步 0.5 s。turbo：前導 0.1、紅框 0.4、起步 0.5（第二台 0.35）、每格 0.08、倍數牌那一拍 0.7 倍。
- **實測**（獨立 headless Chrome，`new-games/hairpin-heat/qa/1123a/tools/car_cdp.mjs`；`carReel` 進入 → `winInfo` 進入）：開 4 格 3.25 s（turbo 2.01）、3 格 3.12（1.94）、5 格 3.40（2.09）、兩台各 1 格 4.77（3.13）、買賽車兩台各 4 格 5.60（3.61）；沒有線獎的開 1 格，handler 2.83 s（1.77）。數字是最後一版程式乾淨重跑一輪的。
- **驗過**：`baseCar1/3/4/5`、`baseCarDry`、`baseCarBigMult`、`baseCarTwo`、`buyCar`、`superSlash1`、`baseDuelShown`、`baseWin` 一般與 turbo 各一手（最後一版程式，截圖資料夾清空重拍）：全部跑到 `finalWin` 結束、沒有卡住的 handler、console 與網路 0 錯誤、WIN 欄＝finalWin（例 baseCar4 畫面 WIN $8.00＝800÷100×$1）。截圖 `new-games/hairpin-heat/qa/1123a/{normal,turbo}/`（`_0reel`＝轉輪上的車、`_1land`＝CarRun 接手後、紅框／起步／開到一半／倍數牌／畫線／結束；`superSlash1_m*` 是里程條；`baseCar1`、`baseCarDry`、`baseCarBigMult` 沒有線獎所以沒有畫線那張）。轉輪上的車與 CarRun 接手後差 2–3 px、少了符號的陰影（接手那一下有一點點跳），落地的車壓在下一格上面（zIndex 有效）、`buy_menu_30x.jpg`。購買選單顯示 30×、按下送出 `mode: BUY_CAR`；賠率表列出 CAR 圖示。里程條 10 格一格一格亮、滿 10 解鎖、倒數後停在 14 % 10＝4。畫線時路面磚：踩到的那格亮、其他退暗。`run_svelte_check` 0 錯誤（1 個 tsconfig 舊警告）；`check_sprite_keys`／`check_assets_exist`／`check_symbol_idle`／`check_symbol_motion` OK。

**沒做／佔位**（`design/INTERIM.md`）：起步與行駛逐格（現在是程式的縮放抖動）、煙、倍數牌、里程條都是程式畫；**音效借來源的檔**（`wild_charge`、`volley_expand`、`wild_pop`、`volley_multiplier`）；購買卡、規則、賠率表、開場卡的賽車項目**文字還是 VOLLEY 的**（含購買確認框的 RTP 96.04%＝Bounty 的數字）；`config.ts` 是手改的，gameID／RTP／max_win 還是 Bounty 的——**全量跑完要用 `sync_math_config.py` 重新同步**。`VolleyReel.svelte`、`volleyTimeline.ts`、`bbFIRE*` 資產鍵已沒有引用但還沒刪。下一手開轉時路面清掉、底下的 W 會隨轉輪捲走（看得到 Bounty 的 W 木牌一瞬間）。

**沒驗**：直式手機與其他尺寸（只看 1440×900 桌機）；音效有沒有真的播（headless 靜音）；×200 級倍數牌（只在 `wincap` 那本，沒重播）；盤框震動只從程式確認有送出 `boardFrameImpact`，靜態截圖看不出震（×50 級：牌子與字都比 ×4 大一級，`baseCarBigMult_r3_4plate.jpg`）；逐格圖集播放路徑（`hhCarLaunch`／`hhCarDrive`，用圖集自己的錨點＋整組同一比例）還沒有圖、**從沒跑過**，假設每張畫在和第一張同大小的畫布上；Browser 窗格 console 有一筆 authenticate `Failed to fetch`，是 `preview_start` 開的不帶參數網址造成的，headless 在 mock 網址上 0 錯誤；免費遊戲（`bonus`、`naturalFg`）、`superSlash2/3`、`wincap`、續局（createBonusSnapshot）沒重播；Browser 窗格會降速，時間全部以 headless 量的為準。

## 2026-11-23 下午：Claude 看過 1123A 之後要接著做的

（只看了代理的截圖 `new-games/hairpin-heat/qa/1123a/`，沒有自己開遊戲重驗。）
1. **路面改成跟著車尾鋪出來**：Stone 看過並同意的試作影片（`new-games/hairpin-heat/art/2026-11-23-car-frames/review/build_trial_video.py`）是路面沿著車尾往下鋪、鋪的邊緣藏在跟著車尾走的三團煙後面；現在 `CarRun.svelte` 是整格翻＋小煙，要改成那樣。
2. 接手時車跳 2–3 px、符號陰影消失：修。
3. 第二輪逐格圖（`art/2026-11-23-car-frames-r2/`）回來後：起步圖集＋行駛循環圖集接上（逐格播放路徑從沒跑過）；前輪會離地，錨點用後輪。
4. 數學改了（起伏「中」、買賽車 30×、FG 每 250 手）：`config.ts` 等全量模擬後用 `design/sync_math_config.py` 重新同步；`src/dev/devBooks.json` 是改倍數表之前產的，重產（`math-sdk/games/hairpin_heat/design/make_dev_books.py`）。
5. 直式與其他尺寸、音效、×200 牌、`bonus`／`superSlash2/3`／`wincap` 都還沒驗。


## 1123B（2026-11-23）賽車逐格接圖＋路面跟著車尾鋪——前端

**做了**（簡報 `design/FRONTEND_BRIEF_1123B.md`；規格＝試作影片 `art/2026-11-23-car-frames-r2/review/car_trial_r2_b.mp4`／`build_trial_video.py`）：
- 圖集登記 `hhCarRest`（`car/car_rest.png`，轉輪符號、賠率表、購買卡、開場卡）、`hhCarLaunch`、`hhCarDrive`；`hhCar`（`interim/car.png`）鍵移除，檔案沒刪。
- `carTimeline.ts` 重寫：`CAR_SHEET_TIMELINE`＝`car_timeline.json` 的副本（`static/` 不能 import；`design/check_car_timeline.mjs` 對照）；起步順序 `[0,1,2,3,2,3,4,5,6]`、各停 `[8,10,5,5,4,4,6,7,5]` 格；turbo 與第二台每步 ×0.55（最少 2 格）、每格 0.08 s；第 7 步（index 6）起位移，最後三步等加速到等速；出框點與倍數牌時刻照影片（`t_exit − 0.25 + plateAfterExit`），但**不早於車頂整個出盤面下緣**（turbo 只用影片公式會砸在還在盤面上的車上，自查抓到後修）；預兆紅框、倍數牌的停留照 1123A。15 張的 `hold15`、縮放抖動常數已刪。
- `CarRun.svelte` 重寫：每張圖用自己的地面線錨點、同一比例（1.2 格高÷308）；車帶和 `SymbolArt` 一樣的陰影＋描邊；整條路面事先疊好、遮罩從落地格頂露到「車頂往下 26」；車尾三團煙（±74、每 3 格抖）、起步車尾三團往上散、每格中線留一團 0.45 s；格子完全露出才把那格設成 W（`onCell`）；畫線時沒中獎的磚用暗色調（不半透明）。圖集載入失敗退回靜態第 1 張。煙是照影片 `B.smoke` 烤成 4 張貼圖。
- 接手不跳：`SymbolSprite.svelte` 的 `CAR` 在回合進行中不跑待機呼吸／抖動；`CarRun` 等轉輪停、落地彈跳完才接手；預兆紅框不早於接手。
- QA 用（預設關）：`window.__HM_CARLOG__`（每格實際畫哪張）、`window.__HM_CAR_CLOCK__`（腳本步進時鐘拍連續格）；`carBeat` 多了 `step`（帶 `drawing`）、`cruise`。

**實測**（獨立 headless Chrome，`new-games/hairpin-heat/qa/1123b/tools/car_cdp.mjs`，60 fps，最終版程式整批重跑）carReel 進入 → winInfo 進入：開 4 格 2.78 s（turbo 1.69；1123A 3.25／2.01）、5 格 2.92（1.79）、兩台 3.77（2.67）、買賽車 4.43（3.16）；開 1 格無線獎 handler 2.33（1.46）。直式 390×844 開 4 格 2.77（1.71）。
- 每一步實際畫的圖（`__HM_CARLOG__`，`qa/1123b/tools/check_logs.mjs` 全部 OK，含倍數牌出現那一格車頂 ≥ 735＝已出框）：一般全部 0,1,2,3,2,3,4,5,6 各 8/10/5/5/4/4/6/7/5 格；turbo／第二台 0,1,2,3,2,3,4,5,6 各約 4/6/3/3/2/2/3/4/3 格（2 格的步偶爾 1 或 3 格，是 60 fps 相位，沒有一步被跳過）；之後行駛 4 張循環。
- 接手：接手那一格（換手前）與下一格比，車的區域差平均 0.3–1.5 灰階、無位移。
- `baseCar1/4/5`、`baseCarTwo`、`buyCar`、`baseDuelShown`、`baseWin` 一般＋turbo，`superSlash1`（含 FG 裡 4 台車）一般：全部跑到 finalWin、0 卡住、console／網路 0 錯誤、WIN＝finalWin。擋掉圖集（`--blockSheets`）：靜態第 1 張照跑完一手（console 只有故意造成的載入失敗）。
- 截圖：`qa/1123b/{normal,turbo,portrait,nosheet}/`（`_0pre` 接手前、`_1take` 接手後、`_2stepN_dM` 每一步、`_3drive`、`_4plate`、`z_5lines`）；連續格總覽 `qa/1123b/contact/*.jpg`（每 2/60 s 一格，步進時鐘）；與試作影片同一時刻並排 `contact/sidebyside_baseCar4_vs_trial.jpg`。`run_svelte_check` 0 錯誤（1 個舊警告）；`check_sprite_keys`／`check_assets_exist`／`check_symbol_idle`／`check_symbol_motion`／`check_car_timeline` OK。

**還是佔位**：煙、倍數牌、預兆紅框、WILD 字、路面磚、里程條是程式或過渡圖；音效借來源；文案還是 VOLLEY；轉輪上的車沒有落地招牌動作（待機仍是程式細抖，只在回合外）。

**沒驗**：音效（headless 靜音）；×200 牌（`wincap` 沒重播）；`bonus`／`superSlash2/3`／續局；其他尺寸（只看 1440×900 與 390×844）；`superSlash1` turbo（前一輪跑出來時間和一般一樣，FG 裡 turbo 開關似乎沒作用到，沒查、不算 turbo 驗過）；turbo 下 `carPlay` 進來時轉輪畫面還在模糊，接手要等約 0.26 s，預兆紅框實際只剩約 0.28 s（可能是共用 reveal 時序，沒動）；真機與 Browser 窗格（只用 headless）。`devBooks.json` 時間戳 12:40（簡報的 13:00 條件以前），依指示沒重產。

**下一步**：煙／倍數牌／WILD 字圖；車的落地招牌動作；下一手開轉時路面清掉、底下 W 隨轉輪捲走（1123A 起就有，沒動）。

## 1123C（2026-11-23）換皮：Bounty 的圖與顏色全部換成 Hairpin Heat——前端

**做了**（簡報 `design/FRONTEND_BRIEF_1123C.md`＋主對話補充兩條）：
- 素材路徑：`assets.ts`／`assetsBounty.ts`／`assetsScene.ts` 全指 `sprites/hairpinHeat/`（`grep -rn "bountyBlade/" src`＝0）；鍵名 `bb*` 留著（INHERITED 記一筆）、新鍵 `hh*`（煙 12、火花 6、倍數牌 3、WILD 字、終點線／布條、方格旗轉場、金幣 8、彩帶／紙花、星、兩位車手、藍車三組、直式場景底圖、亮版鈕、`_light` 圖示）。沒有對應檔的（duel/、slash/、volley/、symbolFrames/、people 海報、petal/leaf/splinter/kunai/impact_star、`bbFIRE`、cast43 兩組 atlas＋大反應）全部從登記拿掉。`VolleyReel.svelte`、`volleyTimeline.ts` 刪掉（搬到 scratchpad，無引用）。`interim/` 兩個檔沒有登記、檔案沒刪（禁區）。
- 色票：`palette.ts` 換成定稿 12 色（常數名沿用；新增 SKY/GRASS/ASPHALT/SAND/LEATHER/WARM_GREY；CSS 變數同步）；`uiTheme.ts` 註解與顏色改寫；元件裡寫死的 Bounty 色（0x1b1a1f、0xf2e8d5、0xd9a441、0xd7362b、0xf2e4c4、0x2b3a67、0x121733…、CSS #hex、`BarIcon` 的整組 sepia）改從 palette 取。紅色只剩：車、WILD 路緣／預兆路緣、倍數牌數字、Spin 圓鈕。FS 計數 `+N`、大獎 SUPER/MEGA 字、里程條就緒字、解鎖面板 `+N`、買入卡價格原本是紅的 → 改藍／米白。
- 下注列（`MummyBar.svelte`）：底板 NineSlice 左右 150、上下 100（`NineSlice` 加 `sliceY`；兩個 150 會超過 263 高）；選單鈕與餘額往右 16（新底板圓頭的鉚釘會壓到三條線）；auto／turbo 改畫 `button_disc.png`、hover 換 `button_disc_lit.png`、墨色圖示；Spin hover 換 `spin_plate_lit.png`（`ROUNDEL_EDGE` 1、`WELL` 0.8）；BET 框深賽車藍；選單面板（深色）用 `_light` 圖示；買入鈕的圖示＝方格旗（`buyIcon.ts`，金色旗桿頭，不用紅）。
- 盤面：卡片／盤框／盤底換新；W 的卡片畫滿整格（`CARD_FILL_BY_NAME`），和 CarRun 鋪的路面同寬同路緣、上下相連無縫（`qa/1123c/w_pair_closeup.jpg`、`w_pair_end.jpg`：天然 W 在路面正上方＋旁邊）；S 不放卡片、比例 1.04（1.08 在最下列會被盤面遮罩切掉約 3 px 緞帶底）；盤底 backing 改米白、暗場色改柏油灰藍（`SymbolSprite.DIM_TINT`）。程式沒有在排 SCATTER 字（找過，沒有）。
- 圖騰招牌動作：`symbolFrameAct.FRAME_ACTS` 清空（引擎留著），`symbolIdleMotion.ts` 的 H1–H5、W、VS、KILL、S 改成程式動作（`check_symbol_idle` 過，14 個各不相同）。
- 賽車（`CarRun.svelte`）：只換貼圖，`carTimeline.ts` 的時間常數沒動。路面 `fx/road_tile.png`；煙 `fx/smoke_00..11`（一般混合，`SMOKE_FIT` 0.68 對到原本烤的煙團大小）；起步煙 `fx/burnout_0..7`（底邊對齊、一般混合、12 張/秒）；倍數牌 `multiplier_plate_0/1/2`（高 0.42/0.44/0.46/0.5 格；數字賽車紅＋墨邊在素面上）；WILD 字 `wild_wordmark.png`（0.6 格寬，平常置中、牌子伸進來的那格才讓開）；預兆＝紅白路緣框（`featureStage.drawKerbFrame`，會爬動）＋四角火花。`flameFrame.ts`（聽牌、SLASH 線、得分預告）同樣改成路緣＋火花、一般混合。
- 對決 `DuelReel.svelte`／額外一轉 `SlashReel.svelte`：佔位（路面＋兩車並排一進一退＋倍數牌／路面＋終點線＋布條＋紅車衝線，衝線那一下是金色掃光）；事件、時間常數、音效 cue 名、ondone 都照舊。里程條改 `meter_holder.png`＋10 顆 pip（manifest `sockets`）；解鎖獎勵面板改 `unlock_panel.png`（「SLASH SPIN ＋3」排在牌面上）。
- 場景：`sceneLayout.json` 由 `new-games/hairpin-heat/qa/1123c/tools/build_scene_layout.py` 產（照 `layout_proposal.json`；`no_valid_spot` 的船／pine_01 不放；看過遊戲後再拿掉：下注列那一排的 pennants_01 與 crowd、沒有身體浮在半空的揮手 wave_*、被 Logo 蓋住的 mg 旗子）。新增動法 `float`（飄）、`cheer`；擺＝swing／flutter；橫移＝drift。直式用 `base_portrait.jpg`（`SceneLife` 依方向換底圖與座標空間）＋天空帶 5–7 件。右側米白漸層 `veil_right.png` 照舊（橫式）。
- `GoldText` 的預設色（Wild Alchemy 的 sepia）、FG 開場卡的局數與結算卡的總額（原本 `0xb02a20` 紅）改成 palette（賽車藍）；規則頁控制說明的圖示（`BarIcon`）在藍底上改用 `_light` 版。50× 以上比一格寬的倍數牌在第 0／4 輪會往盤內收，不壓盤框。
- 其他畫面：開場／FG 開場卡與結算卡人物＝`people/rival.png`（結算不再「砍海報」，改成星星＋小跳）；大獎三級＝driver/rival/driver；金幣 `coin_0..7`；`Petals`＝紙花＋彩帶；轉場＝方格旗 `transition_flag.jpg` 由右掃到左；網頁標題 Hairpin Heat；favicon 用 `icon_car.png` 做（嵌在 `static/favicon.svg`）。側邊角色隱藏（`Game.svelte` 不掛 `<Cast />`，位置計算照舊）。

**實測**（獨立 headless Chrome，`qa/1123b/tools/car_cdp.mjs`，最終版程式）carReel handler：開 4 格 2.75 s（turbo 1.71；1123B 2.78／1.69）、兩台 2.33＋1.43（1.47＋1.20；carReel→winInfo 3.78／2.66，1123B 3.77／2.67）、開 1 格 2.35（1.46；同 1123B）。`check_logs.mjs` 6 本 8 台車全 OK（每步張數與 1123B 相同、倍數牌出現時車頂 ≥ 735）。同時刻並排 `qa/1123c/sidebyside_baseCar4_vs_trial.jpg`、連續格 `qa/1123c/contact_baseCar4.jpg`：車的位置與 1123B 那張逐格一致。
- 自己開遊戲看（`qa/1123c/tools/tour.mjs`）：
  - 桌機 1440×900（`qa/1123c/desktop/`、`desktop2/`）：待機、baseWin、baseCar4、baseCarTwo、天然 W＋鋪路並排、baseDuelShown 0/1/2（紅車勝與藍車勝都有）、baseCarBigMult（×50 牌）、superSlash1（轉場、FG 開場卡、里程條、大獎、結算卡）、**superSlash2（額外一轉 `SlashReel` 實際出現：路面＋終點線＋車衝線＋×4/×7/×2 牌；解鎖面板）**、bonus（FG 髮夾彎場景）、superWin（BIG→SUPER）、買入選單、選單面板、規則、賠率表、載入／開場卡、hover 五個鈕。
  - 直式 390×844（`qa/1123c/portrait/`）：待機、baseWin、baseCar4、baseCarTwo、baseCarBigMult、baseDuelShown、superSlash1、bonus、選單、買入、規則、賠率表、hover。
  - 全部跑到 finalWin、console／網路 0 錯誤。總覽 `qa/1123c/overview.jpg`（桌機）、`overview_portrait.jpg`。規則／賠率表 `_1.._4` 的重影是我的捲動腳本捲到錯的元素造成，`_0` 那張乾淨。
- `run_svelte_check` 0 錯誤（1 個舊警告）；`check_sprite_keys`、`check_assets_exist`、`check_car_timeline`、`check_symbol_idle`、`check_symbol_motion`、`check_undefined_refs` OK。`check_ui_palette.mjs` 本身壞了（讀不存在的 `featureTiers.ts`，繼承來的），沒跑成。

**看圖發現、還沒處理的**：
- 文案全是 Bounty 的（VOLLEY、BOUNTY HUNT、Oni Mask…、規則標題「BOUNTY BLADE — GAME RULES」、SLASH SPIN、MAX WIN 20,000×）——1123D。
- 直式：側邊角色隱藏後盤面下方一大片空柏油（Bounty 是站角色的地方）。FG 結算卡（直式）女車手站在卡片上方、計數牌貼著她頭頂。
- 里程條在 1440×900 只有約 190 px 寬、pip 約 13 px（holder 比原本扁，`hudLayout` 給的框沒改）。
- 倍數牌是細長橫幅：50× 以上那張比一格寬，左右各伸出約 35 單位壓到鄰輪邊。
- 對決佔位的兩台車只有半輪寬，很小；勝方最後回到路中間停住。
- 預兆／聽牌／得分預告都用同一種紅白路緣：紅色規則裡「WILD 路緣」我延伸解讀成所有路緣；要不要讓聽牌改金色，請 Stone 定。
- `w_pair_end.jpg`：天然 W 的 WILD 置中，CarRun 鋪的在牌子那一格會讓開（上移）——同一條路，字的位置不一定同高。
- FG 左下的旗子與松樹、SFG 左下的方格旗有一角伸到買入鈕／下注列左端後面（沒拿掉，物件在列的後面）。
- `hud/amount_plate.png` 沒用（不確定「金額框」指哪一格）。
- 揮手 wave_* 六張沒有身體（只有手臂從下緣切直），放在 MG 會浮在半空，這輪沒用。
- 轉場方格旗是一張 jpg 硬邊整片推過去，旗緣是直邊。

**沒驗**：音效（headless 靜音；對決／額外一轉／煙借的是 Bounty 的 cue 名）；`naturalFg`／`superSlash3`／`wincap`／續局；×200 牌；直式的 superSlash2（額外一轉）；改了顏色但沒開來看的：autoplay 面板、下注金額選單、設定、錯誤視窗、重播列；1440×900 與 390×844 以外的尺寸；真機；Browser 窗格（只拿來開 dev server，所有畫面用 headless 看——兩個瀏覽器同時開著）；`pnpm build` 與 `dist` 內容（依指示沒跑）——**`static/assets/sprites/bountyBlade/`（整個資料夾）和 `static/assets/cast43/` 還在這個 app 的 `static/` 裡，build 會把它們整包複製進 dist**，程式已不引用，但檔案要誰刪要 Stone 定（禁區）。SFG 女車手站天藍前的退色效果：角色隱藏，沒得看。

**下一步**：見 `docs/handoff/hairpin_heat.md` 1123C 節的 Next。

## 2026-11-23 傍晚：Claude 看過 1123C 之後

- **自己開遊戲看過**（內建瀏覽器 1440×900，`baseCar4`、`baseDuelShown`、`baseCarTwo` 各一手＋待機）：畫面是 Hairpin Heat，賽車路面整條相連、WILD 字與倍數牌都在；沒有載入任何 `bountyBlade`／`wildAlchemy`／`cast43` 的檔。內建瀏覽器被隱藏時會降速，結束畫面殘留的一團煙是降速造成的（代理的 headless 截圖 `qa/1123c/desktop/baseCarTwo0_08.jpg` 沒有）。只看了這三手，其餘畫面看的是代理的總覽 `qa/1123c/overview*.jpg`。
- **刪了 `static/assets/sprites/bountyBlade/`**（39 MB；先 `diff -rq` 確認和 `apps/BountyBlade/static/assets/sprites/bountyBlade/` 逐檔相同；刪後遊戲照常載入、0 個 404）。`static/assets/` 底下還留著 `cast43/`（`castRig43.ts` 還指著它，等新角色骨架換掉）、`castSpine43/`、`sprites/wildAlchemy*`、`sprites/coin`、`audio/`（音效還是來源的）：打包前要清，`preflight.py --source-names` 會擋。
- 看圖發現、排進 1123D：一格路面上的倍數牌蓋住 WILD 字下半；直式盤面下方一大片空柏油（角色之後站那裡）；里程條太小；文案全是 Bounty 的（機制英文名定了才寫）。
- 下一輪簡報：`design/FRONTEND_BRIEF_1123D.md`（對決＝兩台車並排對飆、額外一轉＝衝過終點線、方格旗、版面問題）。


## 1123D（2026-11-24 續做）對決對飆、額外一轉衝線、方格旗、版面——前端

（11-23 16:40 的代理 16:53 被切斷、沒留紀錄；它改到一半的 12 個檔備份在 `new-games/hairpin-heat/qa/1123d/pre_resume/`。這一節由 11-24 接手的代理寫。簡報 `design/FRONTEND_BRIEF_1123D.md`＋`FRONTEND_BRIEF_1123D_RESUME.md`。）

**上一輪「寫了沒跑過」的處理**
| 檔 | 結果 |
|---|---|
| `DuelReel.svelte`（整份重寫） | **保留＋修正**：車放大、倍數牌改騎在最高那張圖上、領先幅度 0.4 格 |
| `SlashReel.svelte`（整份重寫） | **保留＋修正**：車的站位往下（車尾 15 % 在布條下）、終點線 0.36 輪高；燒胎煙原本畫在車和布條下面、完全看不到（步進截圖查到），改畫在上面 |
| `FlagRun.svelte`／`FlagWave.svelte`／`flagTimeline.ts`／`assets.ts` 新鍵 | **保留**（只改 `flagTimeline.ts` 註解，指到真的步進截圖）；52 個鍵與 5 組圖集都在 `loadedAssets` |
| `CarRun.svelte`／`carTimeline.ts`（一格路面牌與 WILD 位置） | **保留**；`featureStage.WILD_WORD` 寬 0.52→0.6（回到 1123C 大小，一格時仍讀得到） |
| `featureStage.ts`／`flameFrame.ts`（舊金路緣） | **保留**；`flameFrame.ts` 沒有被切斷的字串；`createStage` 的 QA 時鐘修正（中途開時鐘不再讓已在跑的演出從 0 重播） |
| `Game.svelte`／`FeatureReels.svelte`（16:49） | **保留**：`BoardFrame` 下多一層 `<FlagWave />`（旗在框後、手臂被框蓋住）；多一個 `flagWave` 事件型別 |
| `flag_sequence_strip.jpg` 沒寫結論 | 補了結論（下方「方格旗」） |

**做了**
- 對決（`DuelReel.svelte`）：進場→停進起跑格（`grid_slot`）→蓄力（起步圖集 0–5 步＋燒胎煙）→1.2 白閃＝起跑→1.25 GO（起步 6–8 步、路面往上捲、速度線）→兩車交替領先→分勝負（11-24 起 1.95，原 1.6；白閃＋震＋方格旗；勝方衝出輪底、敗方打滑＋`skid_*`＋大團煙退出輪頂、它的牌淡出）→路面減速停在格線上→3.18 每格 WILD、勝方倍數牌砸在中間那格下三分之一。時間軸（`duelTimeline.ts`、`refTiming.ts`）與音效 cue 時刻照來源沒動。
  - **紅／藍對應**：書裡沒有誰贏的欄位；`bookEventHandlerMap.duelReel` 用 `pickDuelWinner(stateGame.spinRandom)`（種子＝本，重播相同）抽 `top`／`bottom`，**`top`＝紅車（左車道）、`bottom`＝藍車（右車道）**；`multiplier`＝勝方的牌，輸方的牌是 `pickLoserMultiplier` 抽的。`baseDuelShown:0` 紅贏（×4，輸 ×10）、`:1` 藍贏（×5／×4）、`:2` 藍贏（×2／×7）、`baseDuelTwo:0` 一盤兩場（藍贏×5、紅贏×2）、`buyDuel:0` 兩場藍贏。對決只在有線經過時展開，所以每一場都是有贏的盤；不展開的（`baseDuelIdle`）不演。
  - ~~沒達到的：對飆只有 GO→分勝負 0.35 s~~ → **Stone 11-24 看了 `qa/1123d/duel_timing_decision.jpg`，選「分勝負往後挪」**，已做（見下方「11-24 追加」）。
- 衝線（`SlashReel.svelte`）：路面＋輪頂布條＋0.36 輪高的終點線；起步時燒胎煙從車尾往上冒、留在原地（`qa/1123d/burst/slash_burnout_final.jpg`）；**SFG 裡畫藍車**（`gameType === 'freegame'`，女車手場景；主遊戲不會有額外一轉）。起步圖集→加速→車頭在 1.55 白閃那一格過線（金色掃線、震、方格旗、彩帶紙花從線兩端噴）→約 2.3 出輪底→2.42 每格 WILD、倍數牌砸在中間格、布條升走→+0.56 下一輪。
- 方格旗：`flag_wave` 圖集，盤框右上外側，手套停在框上緣、前臂與旗桿下端藏在框後；對決分勝負／衝線過線時升起、揮、降回框後。**定案順序**（`flag_timeline.json` 沒改，請 Stone 改）：`00 01 02 03 06 05 06 03 02` 循環，各停 `6 4 5 5 5 5 5 5 5` 格（60 fps，0.75 s 一輪）＝拿掉原本順序裡的 `04` 和緊接在它後面的那個 `05`（json 的第 7、8 個，0 起算 index 6、7）：`05→04→05` 布從旗桿上方翻到下方再翻回，一張一跳。循環接縫 `02→00` 旗桿擺幅和 `01→02` 差不多，看起來是下一下揮，保留。`07`（兩根旗桿）照舊不用。
- 賽車：一格路面 WILD 在上、牌在下三分之一；≥50× 牌寬上限 0.96 格（上一輪做的，驗過保留）。
- 版面：
  - 里程條（`hudLayout.ts`）：橫式右側帶裡寬度＝整條帶寬（最多外框寬 42 %），1440×900 從約 190 px 變約 285 px（外框 37 %，帶寬只有 289 px，到不了 40 %），pip 約 13→22 px；直式那一排里程條吃掉剩下的寬度（最多設計寬 1.7 倍），390×844 約 215 px（盤寬約 57 %），pip 約 16 px。高度不變，不壓盤面與計數牌。
  - 直式盤面與 Logo：和 Bounty Blade 直式並排量過（Bounty `qa/review-1117/paths/390x844/390x844_board.png`），Logo 中心約 y 140、盤框約 y 262–517（390×844 CSS px），**兩款本來就相同，沒改**。**角色預留區**＝`Cast.svelte` 直式那段的範圍：盤框墨線下緣＋主畫面高 1.2 % 到 Spin 圓鈕頂－0.4 %，橫向主畫面寬 12 %–88 %；390×844 約 x 47–343、y 527–682（截圖量的）。橫式照舊站右側帶。
  - FG 結算卡（直式，`FreeSpinOutro.svelte`）：女車手腳收在卡片後 18 % 身高，身高上限＝卡片頂到 FG 計數牌底之間（含小跳、留 18 單位）；`qa/1123d/portrait_outro.jpg` 頭頂離計數牌約 50 CSS px。
  - FG／SFG 左下場景物件：改 `qa/1123c/tools/build_scene_layout.py`（`MOVE`／`SKIP`）重產 `sceneLayout.json`、`assetsScene.ts`（改之前先確認原腳本產出和現檔逐字相同）：SFG 方格旗兩支往左上、縮 0.8，最靠下注列那支小旗拿掉；SFG 兩條彩帶從下注列旁移到左側氣球下；FG 松樹縮 0.6 往左、靠下注列的小旗拿掉（`hhSceneSfgFlag02`、`hhSceneFgFlag03` 兩個鍵不再登記，檔案沒刪）。
  - 聽牌／得分預告／SLASH 線的路緣：舊金＋米白（上一輪改的，保留）；紅白只剩賽車預兆一處；三處註解改對。
  - `hud/amount_plate.png` 不用、`scene/mg/wave_*` 不放（INTERIM）。

**實測**（獨立 headless Chrome，一次一個；`qa/1123d/tools/stage_cdp.mjs`＝新寫的，handler 進出時間取 `__HM_TRACE__`）
| | 一般 | turbo | Bounty（同一組常數算／1114 實測） |
|---|---|---|---|
| 對決一場 duelReel handler | 5.30 s（桌機、直式） | 2.95 s（桌機、直式） | 5.3（0.2 漩渦＋5.08）／2.94 |
| 對決兩場（`baseDuelTwo`、`buyDuel`）duelReel→winInfo | 10.8 | 5.98 | 10.8 |
| 額外一轉第一輪（含 0.4 前導）／之後每輪 | 3.38–3.40／2.98–3.00 | **同一般**（3.40／3.00） | 3.38／2.98 |
| carReel 開 4 格／兩台 carReel→winInfo／開 1 格 | 2.76／3.77／2.35 | 1.71／2.66／1.46 | 1123C 2.75／3.78／2.35（turbo 1.71／2.66／1.46） |
- **FG 裡 turbo 沒作用**（`superSlash2` turbo 量出來＝一般，桌機與直式都是），照指示沒追；可能和 `actor.ts:61` 的 `forceNormalPreSpin` 或 FG 裡 `isTurbo` 被重設有關。
- 全部跑到 finalWin、0 個沒結束的 handler、console／網路 0 錯誤、WIN 欄＝finalWin：桌機 `baseDuelShown:0/1/2`、`baseDuelTwo`、`buyDuel`、`superSlash2`（一般、turbo、步進）、`superSlash1`、`baseCar1:0/1`、`baseCar4`、`baseCarTwo`、`baseCarBigMult`（一般；1/4/Two 另跑 turbo）、`wpair`；直式 `baseDuelShown:0/1`、`superSlash2`（一般、turbo）、`baseDuelShown:1` turbo、`superSlash1`、`baseCar4`、`baseCarBigMult`、`bonus`、待機。`check_logs.mjs` 10 台車全 OK。
- **逐格總覽**（步進時鐘每 2/60 s 一格；`stage_cdp.mjs --burst`、`contact2.py`）：`qa/1123d/burst/duel0_race.jpg`（紅贏）、`duel1_race.jpg`（藍贏）、`slash_cross_final.jpg`（衝線，最後一版程式）、`duel0_result.jpg`（結果段：中間那格 WILD 上移、牌在下三分之一，兩者都讀得到）、`flag_duel0.jpg`（旗）；修之前的在 `burst_pre_fix/`。藍贏那場紅車打滑時貼近左路緣，沒有被輪邊切到。直式 SFG 結算卡（`qa/1123d/portrait_sfg_outro.jpg`）車手頭頂也離計數牌與里程條有距離。自己逐格看到：車沒有跳格、兩車沒有重疊或穿過、路面捲動沒有接縫、倍數牌沒有蓋到車、旗的手臂沒有浮空；分勝負後敗方那團煙很大、蓋住右（或左）車道約 0.6 s（照簡報「一大團煙」）；勝方出輪底後到結果 3.18 有約 0.5 s 空路面（減速中、速度線漸停）。
- 靜態：`run_svelte_check` 0 錯誤（1 個舊警告）；`check_sprite_keys`（194 個登記）、`check_assets_exist`、`check_car_timeline`、`check_undefined_refs`、`check_symbol_idle`、`check_symbol_motion` OK。

**沒被 `src` 引用的舊素材**（沒刪，交 Stone）：`static/assets/castSpine43/`（alchemist、homunculus＝Wild Alchemy 的）、`static/assets/sprites/coin/`、`static/assets/sprites/wildAlchemy/`、`wildAlchemyFx/`、`wildAlchemyHud/`、`wildAlchemyScene/`、`static/assets/audio/wild_alchemy/`、`static/assets/sprites/hairpinHeat/interim/`。**還有引用的**：`static/assets/cast43/`（`castRig43.ts:32-33`，`<Cast />` 沒掛，換新角色骨架時一起拿掉）；`static/assets/audio/` 的 `sounds.json`（`assets.ts:127`）與 `bounty_blade/`（`Sound.svelte` 音效與 BGM，借來源的聲音）。

**沒驗**：音效（headless 靜音；對決／衝線仍借 Bounty 的 cue 名）；1440×900、390×844 以外的尺寸（場景旗子另看了 1920×1080、1024×768 的靜態畫面；方格旗只看了這兩個尺寸）；直式 `baseCarTwo`；`baseCarBigMult` 的 turbo、直式任何賽車本的 turbo；`superSlash1` turbo；×50 牌在畫線時退暗的樣子（`baseCarBigMult` 沒有線獎，不會退暗）；×200 牌；`superSlash3`、`wincap`、續局；真機；Browser 窗格（只拿來開 dev server，停在空白頁）；`pnpm build`（依指示沒跑）。對決／衝線的白閃那幾格（約 0.1 s）在步進總覽裡看得到，即時截圖不一定抓到。

**11-24 追加：對決分勝負往後挪（Stone 選）**
- `DuelReel.svelte`：新增 `tDecide = strike + RACE.race`（`race: 0.7`），分勝負那一拍（白閃＋震、方格旗、`sword_cut` cue 在它前 0.1 s、`duel_fall` 在它後 0.5 s、勝方加速、敗方鎖死打滑、敗方的牌淡出）從 1.60 挪到 **1.95**（duel 時鐘；turbo 同一個時鐘跑 1.8 倍＝GO→分勝負約 0.39 s，原本 0.19）。`tCut` 只留來算結果拍 `tPort`（3.18，不變）。
- 對飆：`lead` 改成 `leadHalves: 3` 個半波（勝方領先→敗方領先→勝方領先，換兩次，分勝負時並排），幅度 0.4 格不變。
- 退場壓縮（時間從兩車離開後的空路面借）：勝方出輪底 `winOut` 0.7→0.6 s、敗方退出輪頂 `loseOut` 1.1→0.85 s、大團煙 `cloud` 6 團間隔 0.09→0.07 s、壽命 0.9→0.75 s、胎痕 0.8→0.65 s、路面減速 `roadBrake` 2.45→2.5（停在 3.05 不變）。一般速度：勝方約 2.55 出輪底、敗方約 2.85 退乾淨、最後一團煙約 3.10 散完，3.08 起 WILD 字浮上來時輪上沒有車、也沒有大團煙。
- 量（獨立 headless，一次一個）：duelReel handler 一般 **5.30 s**（桌機、直式）、turbo **2.95 s**、一盤兩場 10.8——和改之前、和 Bounty 相同；WILD 出現與倍數牌砸下的時刻沒動。console／網路 0 錯誤、WIN＝finalWin。
- 逐格（步進時鐘每 2/60 s）：`qa/1123d/burst/duel0_race_v2.jpg`（紅贏）、`duel1_race_v2.jpg`（藍贏）、`duel0_turbo_v2.jpg`、`duel1_turbo_v2.jpg`、`flag_duel0_v2.jpg`（旗在分勝負升起、降回框後）、直式 `duel0_portrait_v2.jpg`（即時截圖）。看到：一般與 turbo 都換兩次領先；兩車沒有穿過；牌沒蓋車；旗的手臂藏在框後；WILD 浮上來前約 0.1 s 輪上已是乾淨路面。舊的總覽留著（沒有 `_v2` 的那些）。原始逐格在 `burst/v2/`。拍步進那兩輪時 Browser 窗格還停在遊戲頁（之後改停在 favicon），步進畫面不受影響；量時間的幾輪是停好之後跑的。
- `flag_timeline.json` 已由 coordinator 改成定案順序，和 `flagTimeline.ts` 的 `FLAG_SEQUENCE`／`FLAG_HOLDS_60FPS` 逐項相同（比對過）。
- **Stone 11-24 同意**：聽牌、得分預告（和 SLASH 線）的路緣用舊金＋米白；紅白只留給賽車預兆。

**下一步**：刪上面那份沒引用的舊素材；~~1123E 文案~~（11-24 已做，見 1123E 節）；車與旗的音效。

## 2026-11-24：Claude 看過 1123D 之後

- **自己跑過**（獨立 headless Chrome，`qa/1123d/tools/tour.mjs`，最後一版程式）：桌機 1440×900 `superSlash2`、直式 390×844 `baseDuelShown:0` 與 `superSlash2`，三手都跑到 finalWin、沒有問題回報。總覽 `new-games/hairpin-heat/qa/1123d/claude_check/{desktop_sheet,portrait_duel_sheet,portrait_sfg_sheet}.jpg`。逐格看了代理的 `burst/duel0_race`、`duel1_race`、`duel0_result`、`slash_cross_final`、`flag_duel0`：兩車沒穿過彼此、牌沒蓋到車、旗子只露手套、前臂藏在框後；額外一轉畫的是藍車；1440 的里程條確實約 285 px（代理的 `burst/superSlash2_flag_full.jpg` 裡還是約 195 px 的舊尺寸，那張不能當證據）。
- **`flag/flag_timeline.json` 已改成定案順序**（`00 01 02 03 06 05 06 03 02`，停 `6 4 5 5 5 5 5 5 5`，`04` 列為不用）：看過 `flag_sequence_strip.jpg`，`04` 是布垂在水平旗桿下方的那張，夾在兩張 `05` 中間會一翻下去又翻回來。改前的檔在 `qa/1123d/pre_resume/flag_timeline.before_1124.json`。
- **待 Stone 決定**：對決 GO 到分勝負只有 0.35 s（圖 `new-games/hairpin-heat/qa/1123d/duel_timing_decision.jpg`）。聽牌／得分預告改舊金＋米白路緣是 1123D 簡報定的，不是 Stone 選的（圖 `qa/1123d/claude_check/tease_check.jpg`）。
- **看到、沒處理的**：直式 FG 開場卡（`claude_check/portrait/superSlash20_07.jpg`）女車手站在盤面格子上的一顆星上、卡上的大「10」壓到 FREE SPINS 字（這張是動畫中間格，沒確認停住後的樣子）；超級免費裡的大獎 BIG WIN 用男車手、SUPER WIN 用女車手（1123C 照級距配人，不照場景）；衝線過線時彩帶紙花會噴到隔壁輪的格子上（一下子就散）。都等角色與文案那幾輪一起看。


## 1123E（2026-11-24）文案全部改寫成 Hairpin Heat（規則、賠率表、買入卡、開場／結算卡、計數牌、16 語、社交模式）——前端

（簡報 `design/FRONTEND_BRIEF_1123E.md`。邊做邊記，截圖在 `new-games/hairpin-heat/qa/1123e/`。）

**進度**
- [x] 規則與賠率表（`rulesText.ts` 整份重寫 16 語、`rulesCommon.ts` 買入鈕那一句 16 語、`ModalGameRules.svelte`、`ModalPayTable.svelte`）——程式改完，還沒在瀏覽器看
- [x] 買入卡（`betModeMeta.ts` 標題、`ModalBuyBonus.svelte` 註解）——程式改完，還沒看
- [x] 開場卡（`IntroFeatures`）／載入提示（`i18nText` tipCar／tipDuel／tipAdd／tipScatter／tipExtraLap，16 語）／FG・SFG 開場與結算卡／計數牌／里程條與解鎖面板——程式改完，還沒看
- [x] 16 語（同上；`qa/1123e/tools/validate_copy.cjs`：16 語 × 17 段、佔位字和英文一致、沒有來源殘字）
- [x] 社交模式（稽核＋反向測試）
- [x] 驗收（瀏覽器文字搜尋、截圖、數字對照表、svelte-check、console）——11-24 18:03 全部跑完

**做法（11-24 上午，寫到這裡時）**
- 名稱集中在 `featureRules.ts` 的 `FEATURE_NAMES`（game／car／duel／extra／fg／sfg）；文案用 `{car}` `{duel}` `{extra}` `{fg}` `{sfg}` 佔位字，`featureTextVars` 一起帶出去。新增數字 `maxCars 2`、`buyCars 2`、`buyCarCells 3`、`buyDuels 2`、`sc2`／`sc3`（加局的 Scatter 數，取自 `retrigger` 的鍵）；拿掉 `maxThrows`。
- 賠率表名稱：H1 Leather Helmet、H2 Steering Wheel、H3 Stopwatch、H4 Fuel Can、H5 Spark Plug、CAR Racing Car、S Trophy — Scatter（各語翻譯）；`VS` 標 WHEEL TO WHEEL、`KILL`（方格旗徽章）標 EXTRA LAP（不翻，像來源 DUEL／SLASH 的做法；顧問建議不要自創 Finish Flag，避開 Checkered Flag）。
- 拿掉 `?? 20000`、`?? 6` 這種手寫的備用數字（`ModalGameRules`、`ModalPayTable`、`IntroFeatures`）。
- `design/check_social_words.mjs` 換成 DragonTide 的新版（連字號斷字、動詞變化、反引號字串、`text="…"` 屬性、不再豁免 Stake Engine），再加 rule 6：掃 `rulesText.ts` 的 `COPY.en`、`SYMBOL_NAMES.en` 和 `i18nText.ts` 社交版會讀到的 en（舊版的 rule 4 指向不存在的 `featureTiers.ts`，規則英文等於沒人掃）。反向測試：在 COPY.en 塞「pay-anywhere」、在 tipAdd.en 塞「PAY OUT」都抓到，還原後 `cmp` 相同。
- 改之前的檔備份在 `new-games/hairpin-heat/qa/1123e/pre/`。

**開工前查到的事實**
- `config.ts` RTP：base 96.03／buy_car 96.04／buy_vs 96.05／bonus 96.06／super_bonus 96.08，買價 30／60／100／200×，最高 20,000×，19 線，5×5——和簡報相符，沒改 config。
- 線上倍數：`devBooks.json` 全部 365 筆線獎用「連線範圍內踩到的賽車格倍數＋有展開且在連線範圍內的整輪倍數，相加；沒有就 ×1」重算，365/365 和 `meta.multiplier` 相同；其中 9 筆有賽車在連線範圍外、沒算進去（規則要寫「連線範圍內」）。`baseCarTwo` 第 1 本：L4 三連踩到 ×4 與 ×2 兩格 → 0.1×(4+2)=0.6×（書 60）。
- `KILL` 符號的圖是桂冠裡的方格旗；名稱表沒給它名字。~~原打算叫 Finish Flag~~ → 最後在賠率表與規則裡標 EXTRA LAP（不翻），見下方「做法」。

**驗（進行中，11-24）**
- `run_svelte_check` 0 錯誤（1 個舊警告）。`node design/check_social_words.mjs` OK。
- 英文桌機 1440×900 靜態（`qa/1123e/tools/text_tour.mjs … static`：開場卡→盤面→規則捲到底→賠率表捲到底→買入選單→STRAIGHT DASH 確認框，DOM 文字＋屬性＋pixi 文字＋標題全收）：140 段文字，簡報 regex 0 筆、加字界 0 筆、各語來源字（苦無、Wurfklinge…）0 筆、沒填的 `{…}` 0 筆、console／網路 0 錯誤。截圖 `qa/1123e/shots/en_1440900_*.jpg`。
- 看圖修的：開場卡第四格「STRAIGHT DASH 30× · WHEEL TO / WHEEL 60× · … TITLE / CHASE 200×」名字被拆行 → 每個「名字 價格×」改用不斷行空白，只在「·」後換行（`IntroFeatures.svelte`）。
- 確認框（共用 `ModalBuyBonusConfirm`，字由 `betModeMeta.buyDialog` 組）：「STRAIGHT DASH 30× = $30.00. RTP 96.04%. One spin with 2 guaranteed Racing Cars, each covering at least 3 cells. MAX WIN 20,000×.」
- Turbo 說明「按了變深色、金色閃電」對過 `MummyBar.svelte` turbo 開的畫法（墨色圓面＋GOLD_LIGHT 閃電），保留。

**數字對照表**（規則畫面上看到的數字 → 程式來源 → math／SPEC；全部 ✓，英文桌機規則畫面逐格看過）
| 規則裡的數字 | 畫面 | 程式取自 | math `game_config.py`／SPEC |
|---|---|---|---|
| 盤面 5×5、19 線 | 5×5、19 | `config.numReels`／`numRows`／`paylines` | SPEC §1 ✓ |
| RTP base／STRAIGHT DASH／WHEEL TO WHEEL／GREEN FLAG／TITLE CHASE | 96.03／96.04／96.05／96.06／96.08 %（範圍 96.03–96.08） | `config.betModes.*.rtp` | SPEC 1.6 ✓（簡報要的數字也一樣） |
| 買入價 | 30／60／100／200× | `config.betModes.*.cost` | SPEC §1 ✓ |
| 最高獎 | 20,000×（每個模式） | `config.betModes.*.max_win` | `wincap 20000` ✓ |
| WILD 五連 | 10× | `config.symbols.W.paytable` | SPEC 1.1 ✓ |
| 倍數範圍（賽車、對決、EXTRA LAP） | ×2–×200 | `FEATURE_RULES.multipliers` | `MULTIPLIERS (2…200)` ✓ |
| 每輪最多 1 台、每轉最多 2 台 | 1／2 | `FEATURE_RULES.maxCars`（新） | `LAYOUTS_*` 只有 CAR1／CAR2；books 190 盤 0 例外 ✓ |
| 免費遊戲局數、觸發 Scatter 數 | 10 局；3 個 GREEN FLAG、4 個 TITLE CHASE | `freeSpins`、`triggerScatters`、`superTriggerScatters` | `FS_START 10`、basegame_type {3,4} ✓ |
| GREEN FLAG 加局 | 2 個 +2、3 個 +4 | `retrigger`（`sc2`／`sc3` 取鍵） | `FG_RETRIGGER {2:2, 3:4}` ✓ |
| 里程條 | 每 10 格一次 EXTRA LAP、+3 局 | `slashStep`、`slashSpins` | `DUEL_STEP 10`、`DUEL_ADD_FS 3` ✓；books：15→1 次、29→2 次、34→3 次 |
| EXTRA LAP 次數、符號數 | 最多 4 次（最多加 12 局）；2 個起、每次 +1、最多 5 個 | `maxSlashSpins`、`firstSlashKills`（`maxKills`＝2+4−1） | `MAX_DUEL_SPINS 4`、`MAX_KILLS 5` ✓；books：kills＝count+1 |
| 買賽車保證 | 2 台、各至少 3 格 | `buyCars`、`buyCarCells`（新） | `force_layout CAR2`、`min_cells 3` ✓；buyCar books 2/2 |
| 買對決保證 | 2 個 WHEEL TO WHEEL | `buyDuels`（新） | `force_layout VS2` ✓；buyDuel books 2/2 各 2 個 VS |
| 線上倍數相加、只算連線範圍內 | 文字 | — | books 365/365（`rules_vs_books.cjs`） |
| 免費遊戲「賽車更常出現、平均開得更遠、倍數較高」 | 文字 | — | `LAYOUTS_FREE` 賽車 190‰（主遊戲約 73‰）、`DRIVE_FREE` 平均 3.2 格（主遊戲 2.64）、`MULT_FREE` 平均 ×9.25（主遊戲賽車 7.34、對決 4.06） ✓ |
| 買的 GREEN FLAG 賽車與對決更常出現 | 文字 | — | `LAYOUTS_FREE_BUY` CAR 240、VS 110 對 `LAYOUTS_FREE` 190、90 ✓ |
- 第一輪靜態（en／zh／de／ja／ru／pt × 1440×900、390×844，社交 en × 兩尺寸）：每一組簡報 regex 0、字界 0、各語來源字 0、沒填的佔位字 0、console／網路 0 錯誤；社交 13 個畫面 `social_text_audit.js` 全 PASS（GET A FEATURE、PLAY 30×、WIN TABLE、PLAY BONUS 都在）。
- **runtime 反向測試**：在 `COPY.en[0]` 塞「Hairpin Heat is a pay-anywhere test.」→ 社交桌機規則頁 `social_text_audit` FAIL（抓到 pay），還原後 `cmp` 相同、檔裡 0 個 pay-anywhere。紀錄 `qa/1123e/logs/reverse_social.log`、`qa/1123e/reverse/`。
- 看圖再修的兩件（之後全部重跑）：① 賠率表特殊符號那幾列（Racing Car、WHEEL TO WHEEL、EXTRA LAP、Trophy — Scatter）名字被擠成一字一行（「Trophy / — / Scatter」、日文「トロフィ / ー —」）→ `ModalPayTable.svelte` 那幾列名字不換行，窄螢幕（≤560 px）說明改排在符號下面整列寬。② 德／法／西／葡／波／越／印地／阿拉伯／日／韓的里程條描述，「格」和盤面的格子用同一個字 → 里程條改用「段／刻度」類的字（Segment、segmento、nấc、目盛り、눈금…）。
- 正在跑（11-24 17:13 起，背景、一次一個 Chrome）：`qa/1123e/tools/batch_all.sh` = 全部靜態重跑 → SFG 開場卡逐 0.25 s 取樣（直式 en／ru／de、桌機 en）→ `bonus` 與 `superSlash2` 兩本 × en／zh／de／ja／ru × 兩尺寸＋社交 en × 兩尺寸。輸出 `qa/1123e/shots/`、`qa/1123e/rounds/`、`qa/1123e/logs/`。
- **直式 SFG 開場卡「10」壓到 FREE SPINS？**（Stone 補充 2）：直式 390×844 en `superSlash2` 開場卡出現後每 0.32 s 取樣 19 次（`qa/1123e/tools/text_tour.mjs intro10`），停住後含心跳放大最大那幾格，「10」字形和 YOU HAVE WON、FREE SPINS 都沒碰到（放大圖 `qa/1123e/intro10_portrait_en_zoom.jpg`：上下各約 6／12 CSS px 空隙；pixi 文字框因為含行高留白，框和框重疊 1–4 px，字形本身沒碰）。只有落下那 0.3 s（3 倍縮到 1 倍的砸下動畫）會蓋過上下兩行——`claude_check/portrait/superSlash20_07.jpg` 就是這一格。**判定：停住後沒壓到，沒改。**（同一張卡上看到、不歸文案的：女車手站在盤面格子上、紙花飄過她臉——1123D 已記，等角色那一輪。）
- 第二次重跑前又修兩件小的：③ 中文／日文 GREEN FLAG 卡片兩句之間多一個半形空白（「加 4 局。 從功能選單…」）→ `rulesText.ts` tiers 對 zh／ja 不加空白。④ 買入卡標題 STRAIGHT DASH／WHEEL TO WHEEL（13、14 字）被 `.long`（>12）縮小一號，四張卡兩種字級 → 門檻改 >14，四張同字級（`ModalBuyBonus.svelte`）。
- 11-24 17:19 停掉第一個 batch（為了套上 ③④，開著跑會被 HMR 重載打斷）。停的時候發現機器上**另外有一個不是我開的 headless Chrome**（profile `bb-rc1117-…`，port 9804，看名字是 Bounty Blade 那邊的 QA），沒動它。
- 重跑（套上 ③④ 後）：靜態 en（兩尺寸）、zh、ja（兩尺寸）、de 直式、社交 en 桌機重跑，結果同前（0 命中、0 錯誤、社交 PASS）；zh／ja 的 GREEN FLAG 卡兩句之間已無空白；四張買入卡標題同字級（`shots/en_1440900_buy_0.jpg`、`en_390844_buy_0.jpg`）。
- SFG 開場卡取樣補齊：直式 en／ru／de、桌機 en 各 20 格，四組都一樣——砸下那一格（t≈8.7 s，字高 2–3 倍）會蓋過上下兩行，之後停住含心跳最大格字形都沒碰到（桌機最大格放大 `qa/1123e/intro10_desktop_en_peak_zoom.jpg`；俄文 БЕСПЛАТНЫЕ ВРАЩЕНИЯ 那行自動縮字，`intro10/ru_390844_superSlash20_052.jpg`）。

**驗收結果（11-24 18:03，最後一版程式）**
- `bonus`（GREEN FLAG）＋`superSlash2`（TITLE CHASE、兩次 EXTRA LAP）兩本，en／zh／de／ja／ru × 1440×900、390×844，加社交 en × 兩尺寸，共 24 局：全部跑到 finalWin、console／網路 0 錯誤；每 1.2 s 抓一次全部文字（DOM＋pixi＋屬性），簡報 regex 原樣 0、加字界 0、各語來源字 0、沒填的佔位字 0。社交兩尺寸 `social_text_audit` 共 298 個畫面 0 FAIL、0 EMPTY。畫面上看到：開場卡標題 GREEN FLAG／TITLE CHASE、計數牌「GREEN FLAG 2 / 10」「TITLE CHASE 7 / 10」、里程條標籤 EXTRA LAP、解鎖面板「EXTRA LAP +3」、結算卡標題（總表 `qa/1123e/rounds_en_desktop_sheet.jpg`、`rounds_en_portrait_sheet.jpg`、`rounds_zh_portrait_sheet.jpg`、`rounds_de_desktop_sheet.jpg`、`rounds_ru_desktop_sheet.jpg`、放大 `hud_en_desktop_zoom.jpg`；逐張在 `qa/1123e/rounds/`）。
- 靜態最後一輪：en／zh／de／ja／ru／pt × 兩尺寸＋社交 en × 兩尺寸，14 組全 0 命中、0 錯誤（`qa/1123e/shots/`、`logs/static_*.log`）；其中 ru×2、pt×2、de 桌機、社交直式 6 組在 ③④ 之後 18:09–18:11 重跑過，14 組都是最後一版的截圖。
- 檔案層：`validate_copy.cjs` 16 語 × 17 段 OK；`rulesText`／`rulesCommon`／`i18nText`／`src/i18n/*` 的字串字面值 grep 簡報 regex（加字界、去掉佔位字）0；`check_social_words` OK；`rules_vs_books` 365/365、buyCar 2/2、盤面 190 個 0 例外；`run_svelte_check` 0 錯誤；`check_sprite_keys`、`check_undefined_refs` OK。
- 不算數的：`design/check_rules_match_wins.mjs` 預設讀 `upload/WildAlchemy/math`、模型是別款的規則，沒拿來當證據。
- dev server 與 headless Chrome 都關了。

**放不下／被截斷**：最後一輪沒有。（修過：開場卡第四格名字拆行、賠率表特殊符號名字擠成一字一行、買入卡兩種字級。）規則與卡片內文裡兩三個字的名字照一般斷行規則可能在行尾斷開（例如「TITLE / CHASE」在句子中間），沒有改成不斷行。

**母語者要看的**：有把握：en、zh、ja、de、fr、es。大致有把握但請看：pt（沿用來源的歐葡寫法，但共用字串裡混了巴葡）、ru、ko（英文名後的助詞照發音選的：GREEN FLAG를、EXTRA LAP이）、pl。沒把握、一定要母語者看：ar（數字＋名詞的數格、名字前後 RTL 排列）、hi、fi（英文名後加「-ominaisuus／-kierros」避開格變化）、tr（同樣用「turu／özelliği」避開後綴）、vi、id。

**沒驗**：ko、fr、es、pl、tr、fi、id、vi、hi、ar 只在檔案層驗（佔位字、來源字），沒開畫面看排版；重播卡只看了 BONUS 模式（其他三個買入模式沒開）；載入提示第 6 條（TITLE CHASE 里程）在 14 秒取樣窗裡沒輪到；續局；`naturalFg`／`superSlash1`／`superSlash3`／wincap 本；餘額不足提示、autoplay 面板、設定（這輪沒改它們的字）；1440×900、390×844 以外尺寸（含 pop-out S）；真機；音效；`pnpm build`（依指示沒跑）。

**寫死在 `packages/` 的字串**：沒有遊戲專屬的玩家字串（只有三處註解提到 Bounty Blade：`components-shared/Authenticate.svelte:145`、`utils-xstate/createPrimaryMachines.ts:41`、`utils-sound/createSound.svelte.ts:33`）。共用的 INFO／PAYTABLE／SETTINGS、CONFIRM、餘額標籤是通用字。

**留給 Stone 決定**：① `KILL`（方格旗徽章）在賠率表叫 EXTRA LAP、`VS` 叫 WHEEL TO WHEEL（沿用來源 DUEL／SLASH 的做法，沒有另取符號名）。② 賽車符號在各語譯成「賽車／Rennwagen…」，Scatter 叫 Trophy（各語翻譯）＋「— Scatter」。③ 開場卡波動度仍是 4／5（來源的判斷，沒重評）。④ 中文規則共用段落（`rulesCommon`）把 Scatter 寫成「分散符號」，本款段落寫 Scatter，兩種並存（來源就這樣）。

**18:05–18:13 補驗（顧問點出的三個缺口）＋第 ⑤ 修**
- 確認框：WHEEL TO WHEEL／GREEN FLAG／TITLE CHASE 三張，de 與 ru 直式、de 桌機、社交 en 直式各開一次——最長的 GREEN FLAG 那段整段放得下、沒截斷（`qa/1123e/confirms_portrait_sheet.jpg`、`final/*_confirm_*.jpg`）；社交 3 畫面 PASS。
- 載入提示：之前每輪都帶 `skipLoading=1`、開場卡又蓋著，**提示其實沒上過畫面**。改開重播（`replay=true&mode=BONUS`，重播保留自己的 pixi 載入畫面）抓到：en／de／社交 en 都看到前 5 條提示＋重播卡（模式欄＝GREEN FLAG）。**⑤ 發現並修：三行的提示（de、ru 直式的 STRAIGHT DASH 那條）往上長、壓在進度條上**（`qa/1123e/tips_de_zoom.jpg`）——提示原本以中心對齊在進度條下 30 px，改成從進度條下 16 px（還在載入中時 46 px）往下排（`LoadingScreen.svelte` `tipY`），面板高度跟著算。修後 de／ru 直式、de 桌機再看一次：不再壓到，第三行在面板內（`tips_after_fix.jpg`、`tips_de_desktop_full.jpg`）。來源 Bounty 的三行提示應該也有同樣問題（沒去看，不動）。
- 主遊戲：en 桌機 `baseCarTwo`、`baseDuelShown` 兩本跑到 finalWin、0 錯誤、0 命中。
- 之後：`run_svelte_check` 0 錯誤、`check_social_words` OK、`validate_copy` OK、`check_undefined_refs` OK；dev server 與 headless Chrome 都關了。拿掉了沒人用的 `RULES_COPY_FOR_QA` 匯出。

## 2026-11-24：Claude 看過 1123E 之後

- **自己再抓一次字**（`qa/1123e/tools/text_tour.mjs … static`，一次一個 Chrome）：代理沒開過畫面的 fi、ko、tr、vi、pl、es、id 直式，ar 桌機＋直式，fr、hi 桌機，共 11 組，再加 320×568 的 fi／de／pt。簡報 regex 加字界、各語來源字、沒填的佔位字全部 0，console／網路 0 錯誤。pl、es 原樣 regex 命中的 `oni` 是 sonido／stronie 裡的字母，不是殘字。原始碼 grep 舊字只剩內部識別字（`ronin`、`kunai`、`createBountyReel`、音效鍵）和註解。
  - 工具改了一處：`text_tour.mjs` 原本只把 390 寬當手機（`startsWith('390')`），320×568 會用桌機模式跑。現在改成「寬 <700 且直的」就是手機，備份在 `claude_check/pre/text_tour.before.mjs`。
- **數字抽查**：`config.ts` RTP 96.03／96.04／96.05／96.06／96.08、買價 30／60／100／200×、最高 20,000×。`FEATURE_RULES` 和 math `game_config.py` 對得上：`FS_START 10`、`FG_RETRIGGER {2:2,3:4}`、`DUEL_STEP 10`、`DUEL_ADD_FS 3`、`MAX_DUEL_SPINS 4`、`MAX_KILLS 5`、倍數 2–200。
- **直式 SFG 開場卡「10」**：自己看了 `intro10/en_390844_superSlash20_033–052`，只有第一格（砸下、卡片還在轉進來）蓋到上下兩行，之後每一格都清楚（`claude_check/intro10_en_portrait_strip.jpg`）。`rounds_en_portrait_sheet.jpg` 裡兩張蓋字的剛好是砸下那格。**代理判斷屬實。**
- **社交**：自己看了 en 直式社交的開場、買入、確認框、WIN TABLE、規則（`claude_check/social_sheet.jpg`）。也對過反向測試紀錄：抓到的就是塞進去的「pay-anywhere」（`reverse/texts_en_1440900_social.json`；正式那份 0 個）。runtime 稽核是代理跑的，我沒有重跑。`check_social_words` 改完重跑 OK。
- **看圖修兩件**（備份 `qa/1123e/claude_check/pre/`）：
  1. **賠率表**：葡文直式「Lata de combustível」那列，三個賠率小框被擠成兩行（5×3 掉到下一行）。
     - 第一版改成「小框不縮、名字換行」，320 寬時 fi「Polttoainekanisteri」、de「Benzinkanister」這種單字名就壓到小框上。這一版已撤掉。
     - **定案**（`ModalPayTable.svelte`）：三個小框算一組，不拆開；名字和小框並排放不下時，整組移到名字下面靠尾端。換行的名字靠左。
     - 結果：桌機不變；390 寬只有葡文那列變兩層；320 寬芬蘭文全部兩層、德文和葡文混著；阿拉伯文由右往左正常（`claude_check/paytable_wrap_fix.jpg`）。
  2. **韓文**：會從字中間斷行（買入卡「1회 / 전」）。`Modals.svelte` 在 ko 時給 html 加 `hh-keep-all`（`word-break: keep-all`），改成照詞斷。html 的 lang 一律是 en，所以用 class，只套在 ko（`claude_check/paytable_ko_fix.jpg`）。
  - 改完：`run_svelte_check` 0 錯誤，`check_social_words`、`validate_copy` OK，上面各組重拍都是 0 命中、0 錯誤。
- **看到但沒改**，留給母語者：
  - 越南文開場卡寫「ĐƯỜNG THANH TOÁN」，賠率表寫「DÒNG THANH TOÁN」，同一個「賠付線」有兩種說法。
  - 阿拉伯文確認框裡夾著英文名，句點被雙向排版挪到行首。
  - 阿拉伯文直式開場卡上，英文功能名靠左，第四格的阿拉伯文標題和說明靠右（`claude_check/ar_sheet.jpg`）。
- **還是沒在畫面上看過的**：
  - 每種語言只看過一種尺寸：fi、ko、tr、vi、pl、es、id 只看過直式，fr、hi 只看過桌機。
  - 實際玩一局只在 en、zh、de、ja、ru 跑過。
  - 重播卡只看過 BONUS。
  - pop-out S 沒看過。
- **Stone 11-24 問答**：符號名照現在（KILL＝EXTRA LAP、VS＝WHEEL TO WHEEL）；波動度 4/5 → **5/5**（`IntroFeatures.svelte` `VOLATILITY = 5`；en 桌機、de 直式看過五格全亮、0 命中、0 錯誤，`claude_check/vol5_check.jpg`；aria-label 讀「Volatility 5 of 5」）。寫進 SPEC 第 3 節表格。
- dev server 與 headless Chrome 都關了。截圖都在 `qa/1123e/claude_check/`。

## 2026-11-24：圖騰逐格（處理完、等 Stone 看影片）與男車手補畫單

- **圖騰逐格**：32 張原圖處理完，八個各 6 張。腳本、選用和每一步的理由都在 `new-games/hairpin-heat/art/2026-11-23-symbol-frames/README.md` 末段。
  - 預覽影片：`review/hairpin_symbol_acts_a.mp4`、`review/hairpin_symbol_acts_b.mp4`；總覽：`review/hairpin_symbol_acts_overview.jpg`。
  - 還沒匯出、還沒接進遊戲：`symbolFrameAct.ts` 的 `FRAME_ACTS` 仍是空的。
  - 接的時候：H4、H5 的畫布是 640（四邊各多 128），要新增一個畫布規格。之後照 frame-animation.md 跑「必查六件事」。
- **男車手補畫單**：閉眼、握拳兩張，11-24 在對話裡給 Stone 貼了。
  - 輸入圖改成放大的局部圖（臉 ×5、手臂 ×4），原尺寸的眼睛只有 28×12 px，生圖端改不動。
  - 說明在 `art/2026-11-23-side-cast/driver/狀態.md` 末段；收圖後照兩張單裡的「收圖後」做。
- **11-24 晚：補畫收圖、接進男車手骨架**：閉眼用 a、握拳用 b。待機 2.6 s 眨眼，`win_big` 0.22–1.24 s 握拳。
  - 握拳的檔名在 `driver_set.ts` 載入時登記，沒改 stand34 樹。
  - 驗收：limb PASS、輪廓比對只有預期的兩處、外輪廓描邊 PASS。
  - 細節在 `art/2026-11-23-side-cast/driver/狀態.md` 末段。
  - 男車手還沒做：舊缺陷 1–8、放進遊戲。


## 1124F（2026-11-24）圖騰逐格招牌動作接進遊戲——前端

簡報 `design/FRONTEND_BRIEF_1124F.md`。截圖 `new-games/hairpin-heat/qa/1124f/`。（邊做邊記，進行中）

- 開工：讀完簡報、frame-animation.md「圖騰也可以用」、`SymbolArt`／`SymbolSprite`／`symbolFrameAct`／`symbolIdleMotion`、Bounty 的寫法。匯出還在跑（開工時 36/48 張）。
- 開工時看到：`symbolFrameAct.ts` `frameActAt` 還留著 Bounty 鬼面的流蘇（`name === 'H1'` 時加 `bbH1TasselL/R`，這款沒有這兩個鍵）——H1 一有逐格就會報「key not found」，要拿掉。
- 開工時看到：所有圖騰的落地、待機、中獎都畫在有遮罩的那層（`SymbolWrap` `animating` 只看 `animationName`，這款的圖騰都沒有），最上排／最下排伸出格子的動作會被 `BoardMask` 切平。
- **改程式（第一段，完成）**（改前備份 `qa/1124f/pre/`）：
  - `src/game/symbolFrameAct.ts`：`FRAME_ACTS` 八個（`hh<碼>f2…f7`、`holds [5,4,5,12,6,6]`＝633 ms、`peak 3`、`tailMs 0`）；新增 `BIG`（640/384）給 H4、H5，其他 `WIDE`；拿掉 Bounty 鬼面流蘇（`bbH1TasselL/R`、`symbolFrameData` 不再引用）和 `TALL`；開頭註解改成這款。
  - `src/game/symbolIdleMotion.ts`：八個改回 `drawn(...)`＋`frames: true`，`actMs` 710（633＋77 讓頂點的 pop 收掉）；pop／shake 不超過 Bounty 同一格（H1 0.06、H2 0.05、H3 0.04、H4 0.05、H5 0.06、VS 0.07＋0.012、KILL 0.06＋0.01、S 0.05）；每個註解寫實際畫的動作；H1 不再寫成方格旗花圈。W、CAR、L1–L4 不動。
  - `src/game/assetsBounty.ts`：48 張登記（`hh<碼>f2…f7`，preload）。
  - **新** `src/game/frameActLive.svelte.ts`＋`ReelSymbol.svelte` `liftForAct`＋`SymbolSprite.svelte`：逐格畫面在播時（待機、落地、中獎）那格改畫在不遮罩的那層，最上／最下排伸出去的不被切、往下伸的不被下一格的卡片蓋住。換層會重掛元件，所以落地動作的起點、待機動作「可以開始」的判斷改成按格子記在 `frameActLive`，另一層接手照同一個時刻演下去；`dimAmount` 一掛上就等於目前的暗度（換層時不閃）。只在輪子 `stopped`、狀態 `static`／`postWinStatic`（有動作在播）或 `win` 時換層；`land` 不換（回彈會衝到休息位上方 0.22 格，而且重掛會重演落地擠壓）。
  - `design/INTERIM.md`：圖騰招牌動作那列改成現況（W 仍程式）。
  - 匯出結果（我量的）：48 張、36 張 512²＋12 張 640²、共 3,024,954 bytes；GPU 512²×36＋640²×12＝57.4 MB（54.8 MiB）。
  - 各張超出 384 方框（原圖 px）：H4 上 117；S 上 43（只有第 5 張；第 2–4 張 0–1）；H5 下 64、上 12；H3 下 30；VS 下 10；H1 上 10；KILL 右 19。
  - gates：svelte-check 0 錯誤（1 個警告是 tsconfig 原有的）；`check_symbol_idle`、`check_assets_exist`、`check_sprite_keys`（242）、`check_symbol_motion`、`check_undefined_refs`、`check_idle_breathe`、`check_car_timeline` 全 OK。
- **驗收第二段：盤面靜置逐格（桌機 1440×900，完成）**。工具 `qa/1124f/tools/acts_cdp.mjs`（頁面時鐘改成腳本一格一格推，60 fps 每格都看得到；遊戲自己的 settle 擺測試盤面：最上排 S、H4、VS、KILL、H1，最下排 H5、H3、KILL、VS、S，中間 H2、H4、H5、H3）＋`analyse.py`（換圖前後在「不動部位」的色差、寬高各用兩塊不動部位量比例）。結果 `qa/1124f/desk_custom/`：
  - 14 格都演完 2→7，每張停的格數正好 `[5,4,5,12,6,6]`；動作中三個複本（陰影、描邊、圖）都在不遮罩層，靜止時都在遮罩層；每一步每格正好 3 個 sprite（換層那一格沒有空白、沒有疊兩份）。console 0 錯誤。
  - 最上排 H4 的蓋子＋油滴、S 的獎盃、最下排 H5 的火花都畫到盤框上，沒有被切平（`_peaks_edges_x3.jpg`）。蓋子的描邊／陰影看起來是外框，不是第二個蓋子。
  - 大小：逐格 sprite／靜止 sprite 的寬、高比＝1.3333（WIDE）或 1.6667（BIG），中心差 ≤0.08 px（那 0.08 是 KILL／VS 的 shake）。
  - 換圖：H4、S、KILL（無損）不動部位的變化＝前一格對照（例 S 平均 0.83／p99 8 對 0.87／9）；兩塊不動部位量的寬、高比例 1.000、位移 0.00 px。H1、H2、H3、H5（有損 q92）換圖那一格不動部位平均差 2–9 階、p99 7–17 階（對照 ≈0）：是有損壓縮的色差，不是位移。
  - **VS 有問題（圖，不是程式）**：第 2–7 張的牌上半邊框和遊戲圖對齊（±2 px），下半不對：牌的下尖角第 2 張比遊戲圖高 14 px、第 7 張高 5 px（原圖 px）；車也比遊戲圖小很多。1440 上換圖那一格牌下半跳約 3.8 px（1→2）、1.4 px（7→8），兩台車同時一縮一放（`desk_custom/_vs_texture_check.png`、`_vs_edge_x6.png`、`_swap_H1_VS_KILL.jpg`）。依限制沒改圖，回報主線。
- **驗收第三段：actlog（被動記錄、不截圖）**。dev server 上用 `new-games/_symbol-frames-rollout/actlog.mjs`，加 `qa/1124f/tools/endround_log.js`（mock RGS 在頁面內回 end-round，不發網路請求，actlog 看不到回合結束；這個 preload 包一層 fetch 印出來，不改請求）。
  - 修正前，整場免費遊戲（`book=bonus`，1440×900）：31 格有動作，27 完整；回合中被切 2 次，另 2 次是記錄結束時還在演（不算）。
    1. 觸發那一手最後落地的 S：落地動作演到第 5 張（284 ms），`freeSpinTrigger` 的 scatter 中獎閃光（`animateSymbols` → 中獎動作）從第 2 張重播。
    2. 免費遊戲最後一手的 VS（沒中獎、沒展開）：演到第 5 張（257 ms），下一手的 reveal 就開轉了。用 `tools/probe_vs.mjs` 逐 tick 看那格狀態確認（`qa/1124f/probe_bonus.txt`）。
  - **修**（`src/game/bookEventHandlerMap.ts`，備份 `qa/1124f/pre/`）：加 `landActsDone()`（等 `landActsRemainingMs()`，最多一個動作），放在三處：免費遊戲第二手起的 `reveal` 開轉前、`freeSpinTrigger` 的 scatter 中獎閃光前、`freeSpinRetrigger` 的 scatter 飛向計數牌前。玩家按的局不等（照舊只有 actor.ts 的自動／按住空白鍵會等）。
  - 修正後重量（都是 actlog 被動記錄，frame ms 中位 16.7、p95 ≤18.5、>70 ms 的長格 0–1）：
    - 整場免費遊戲 `bonus`（1440）：**31/31 完整**，0 切。
    - 按住空白鍵 30 s（預設牌本順序，11 局）：27 格，25 完整；1 次被切＝H4 **中獎**動作（line win，turbo 時鐘 `featureTimeScale`）演到第 6 張被下一局切掉——中獎動作不在落地等待的範圍內，和 Bounty 一樣；另 1 次是記錄結束時還在演。
    - 中獎後靜置（`baseWin` 第 0 本，tail 40 s）：修 gate 前 14 格 13 完整，1 格從第 3 張開始（見下）；修後 **11/11 完整**，沒有被中獎線輪播切。
    - 沒中獎靜置（`baseNoWin`，hold 3 s＋tail 40 s）：**140/140 完整**（沒中獎的局不呼叫 end-round，所以 actlog 的「回合中／後」分法在這組沒意義）。
    - SFG 直式 390×844（`superSlash1`）：36 格（含 KILL 落地 2 次、S 8 次）全部演完；summarize 列的 1 個「67」是中獎動作的閃光複本只在第 6–7 張出現，主體三個複本都有 2→7。
  - **再修一處**（`SymbolSprite.svelte`）：待機動作開始的條件 `frame.actT < 100` 改成 `< 50`。這款第 2 張只停 83 ms，格子在視窗開了 83–100 ms 才回到待機（中獎輪播後回 postWinStatic）時，動作從第 3 張開始（中獎後靜置那組 1/14）。
  - 第 6 件（待機動作什麼時候開始）：回合中開始的待機動作 0 次（bonus、hold 兩組按複本數分類：回合中的 H 動作都是 4 個複本＝中獎；唯一 3 個複本的 H5 在 end-round 前 49 ms，演完）；看得到開頭：修後全部從第 2 張開始；中獎線輪播：中獎後靜置 11/11 沒被切。
  - 第 5 件（短動作）：上面全是被動記錄（不截圖），沒有短動作；逐格推時鐘那組每張停的格數正好等於表。
  - 輕重：48 張 3,024,954 bytes；GPU（不含 mipmap）512²×4×36＋640²×4×12＝57.4 MB（54.8 MiB），比 Pickle 的 36 MB 大，和匯出時估的 56 MB 一致。
  - 最後 gates：svelte-check 0 錯誤（1 個 tsconfig 原有警告）、`check_symbol_idle`、`check_assets_exist`、`check_sprite_keys`、`check_symbol_motion`、`check_undefined_refs` OK。console／網路：所有 headless 執行 0 問題；dev server 只有 `/favicon.ico` 404（Browser 窗格第一次開遊戲頁時，dev 才有）。
  - VS 的跳：Stone 看過的總覽 `art/2026-11-23-symbol-frames/review/hairpin_symbol_acts_overview.jpg` 裡第 2、7 欄的牌就比第 1 欄小、車也小——所以是核可時就有的樣子，但不符第 3 件「不動的部位不能跳」。要不要重出（下半邊框改用遊戲圖，pitfall 21 的做法）由主線／Stone 決定。
  - H1、H2、H3、H5 的換圖：重疊圖看出第 2、7 張整個物件就已經動了（盤面上是整個物件位移／變形），所以換圖那一格的色差 2–9 階分不出是壓縮還是動作，不拿來當「要不要無損」的依據。H4、S、KILL 不動部位是遊戲原圖像素，換圖＝0 跳。
  - 再補一處（`frameActLive.svelte.ts`、`SymbolSprite.svelte`、`ReelSymbol.svelte`）：按格記的「待機動作可以開始」只在 1 秒內有效、轉輪時清掉（待機時鐘每 520 s 繞回，舊的判斷可能在很久以後對上同一個視窗、跳過 isIdle 檢查）。svelte-check 0 錯誤。
- **收尾（顧問複查後補的三件）**：
  1. 最上排 S 落地：原本要等轉輪 `stopped`（落地後約 280–300 ms）才換層，頂點那張（233 ms 起）在遮罩下被切約 3 格才跳出來。改成落地狀態一結束（240 ms，`static`，轉輪離休息位 ≤9 px、往下收）就換層；中獎仍等 `stopped`（`ReelSymbol.svelte`）。重量（`tools/probe_vs.mjs`，bonus 觸發那手最上排 S）：第 2–4 張在遮罩層（沒超出方框）、第 5 張第一格就在不遮罩層；同一份記錄也看到 scatter 中獎閃光在最後一個 S 第 7 張結束後才開始（5625→5730 ms）。
  2. 中獎畫面：`baseCar1` 第 1 本最上排四個 H4 連線，第 5 張的蓋子都畫到盤框上、沒切，中獎光點在格內（`qa/1124f/win_h4_top/_winH4_720_1_x2.jpg`）。
  3. 修完再量：整場免費遊戲 31/31 完整、0 問題（`actlog/bonus_1440_final`）；逐格推時鐘桌機 14 格全部 `[5,4,5,12,6,6]`、動作中不遮罩、靜止遮罩、每步 3 個 sprite（`desk_custom_final/`）。gates 全 OK、svelte-check 0 錯誤。
  - 新的等待的代價：一般約 350 ms（落地到停輪約 280 ms 之後還要演完 633 ms）；turbo 沒有回彈，最多接近 633 ms，只在那手有 S／VS／KILL 落地時。turbo 沒量。這是簡報檔案清單以外的改動（`bookEventHandlerMap.ts`），主線可以決定留或退。
- **沒驗**：`freeSpinRetrigger` 的等待（沒跑 bonusRetrigger）；turbo；1440×900、390×844 以外的尺寸；實機；`pnpm build`／dist（照簡報不跑）；回放／續玩時動作演到一半。
- **還要主線處理**：本檔最上面「現況（2026-11-24）」那段仍寫「圖騰逐格招牌動作（32 張原圖已收）」為未做，要改成已接上（1124F）；VS 第 2–7 張要不要重出；`symbolFrameData.ts`（Bounty 鬼面流蘇資料）已沒有任何引用，可刪。
- dev server、headless Chrome 都已關（見最後一步）。

## 1124F 之後（主線，2026-11-24 夜）——VS 重出、動作中的陰影

**VS 第 2–7 張重出**（代理回報的換圖跳動）：
- 原因：生成的牌窄約 6%、左右角高約 12 px，第 3 張是歪的；舊合成把生成圖自己的下半邊框當成「車子」，蓋掉了遊戲的邊框。
- 新做法在 `new-games/hairpin-heat/art/2026-11-23-symbol-frames/vs_sign.py`（README 末段、frame-animation.md 第 21 條）：四邊對齊到遊戲牌，邊框只用遊戲圖，只有車子用生成圖。
- 只重匯出 `VS_f2…f7.webp`。
- 量測：
  - 第 2、7 張牌尖和遊戲圖同一列；
  - 最終檔（同晚再補：交界移進紅線內、權重滿的地方直接用遊戲像素）：
    - 第 2、6、7 張邊框 99.9% 和 `VS.png` 逐像素相同；
    - 遊戲裡 1→2 不動部位的差＝前一格對照：桌機 `qa/1124f/desk_final3/` 2.12 對 2.11、直式 `port_final3/`，比例 0.999–1.000、位移 ≤0.01 px；
    - 7→8 換圖格和對照格互有高低（VS 待機晃動的相位），比例 0.999–1.001、位移 ≤0.1 px。
  - 車子大小每張不同是畫的動作。

**動作中陰影跑出盤框**（1124F 把演動作的格子搬到不遮罩層帶出來的）：
- 現象：最下排 S、KILL、VS 一開始動作，盤框下的金色條多一條陰影，結束又消失（`qa/1124f/bottom_edge_shadow.png`）。
- 修：
  - 新檔 `src/components/ActShadowClip.svelte`；
  - 動作畫的陰影和靜止陰影都套：中獎停 970 ms、逐格只有 633 ms，演完後中獎格還在上層，用的是靜止陰影；
  - `frameActLive.svelte.ts` 加 `ACT_SHADOW_CLIP`；
  - `ReelSymbol.svelte` 在搬層時放一個盤框大小的遮罩（左、右、下緣，上緣不截），`SymbolArt.svelte` 只拿它遮陰影副本。圖和描邊照樣伸出去。
- 改前備份 `qa/1124f/pre_shadowclip/`。
- 試過「挖掉後畫的卡片」：同一輪的格子轉過後不是由上往下畫（`qa/1124f/tools/order_probe.mjs`），反而讓最上排 S 多出 500 px 差異，已撤回。
- 量測（`qa/1124f/tools/spill2.py`，格子正下方 14 px）：
  - 桌機 2137→338（最終 `desk_final3`）、直式→268；最下排 KILL、VS 0–9 px。
  - 剩下的：
    - 最下排 S 緞帶描邊多 1–2 px，壓在盤框深色邊線上；
    - 中間列 VS 陰影蓋到下一格卡片上緣約 50 px：看掛載順序，已知殘差。
- 迴歸：
  - 整場免費遊戲 actlog 回合中 10/10、回合後 3/3 完整，影格中位 16.7 ms、長格 0（`qa/1124f/actlog/bonus_1440_shadowclip/`）；
  - 逐格推時鐘桌機與直式各 14 格都演完、problems 0；
  - svelte-check 0 錯誤；check_symbol_idle、assets_exist、sprite_keys、symbol_motion、undefined_refs、idle_breathe OK。

**`bookEventHandlerMap.ts` 的等待（代理加的，簡報外）**：先留著。
- 理由：和 Pickle v21、Bounty v15「等動作演完」同一規則。
- turbo 的代價和再觸發的等待 11-25 量了，見本節末「11-25 量 turbo／再觸發的落地等待」；Stone 同意留著。

**沒驗**：
- turbo、再觸發（11-25 已量，見本節末）；
- 最下排中獎時的陰影：程式已套，牌本裡沒有最下排的 S，沒截到；
- 其他尺寸、實機、build。

**證據圖**：最終版動作最大格 `qa/1124f/final_peaks_desktop.jpg`、中間列殘差 `qa/1124f/residual_midboard_VS.png`、VS 動態對照 `art/2026-11-23-symbol-frames/review/VS_1124_before_after.mp4`。

**Stone 看的預覽影片和總覽**還是舊 VS；新對照圖 `art/2026-11-23-symbol-frames/review/VS_1124_before_after.jpg`。

**11-25 Stone 定案**：看了 VS 修前／修後並排影片，回「VS 這版可以」。VS 照現在的 `VS_f2…f7.webp` 留著，不再改。

**11-25 量 turbo／再觸發的落地等待**（`new-games/hairpin-heat/qa/1125-waits/`，程式沒改）：
- 方法：`tools/waits_cdp.mjs` 在瀏覽器載入時改寫 `bookEventHandlerMap.ts`、`actor.ts`（CDP Fetch，原始檔不動），每次等待記下要等幾 ms；`--skip` 只記不等，看等待保護了什麼。逐格動作完整度 `tools/acts.py`（同一格的幾份副本合一組；從第 2 張重來算新動作）。1440×900，一次一個無頭 Chrome。
- 結果（整輪時間是我每 3 s 點一次畫面推進的牆鐘，含開場／結算面板，只當參考）：

| 牌本 | 速度 | 整輪 | 等待合計 | 觸發 | 下一手（非 0 的） | 再觸發 |
|---|---|---|---|---|---|---|
| bonusRetrigger #0 | 一般 | 62.9 s | 0.40 s | 342 | 27 | 0, 0 |
| bonusRetrigger #0 | turbo | 34.5 s | 1.07 s | 630 | 183 | 0, 201 |
| bonusRetrigger #1 | 一般 | 50.0 s | 1.50 s | 330 | 350, 49, 352 | 337 |
| bonusRetrigger #1 | turbo | 25.3 s | 2.27 s | 629 | 177, 182, 182, 175, 174 | 633 |
| bonus | 一般 | 47.1 s | 0.74 s | 346 | 362 | — |
| bonus | turbo | 25.3 s | 0.84 s | 628 | 182 | — |
| superSlash1 | turbo | 40.7 s | 0.84 s | 628 | 181 | （SFG 再觸發不等） |

- 觸發：從最後一顆 Scatter 落地到閃光，一般和 turbo 都是整段動作 0.63 s（turbo 輪子停得快，所以等得多）。A7 說期待點 turbo 最多快到 0.6–0.8 倍，保留全長不違反。
- 下一手：turbo 每手之間本來停 0.45 s（`freeSpinGap`）；最後幾輪落了 S／VS／KILL 的那手多等約 0.18 s，盤面停約 0.63 s。14 手裡 1–5 手。
- 再觸發：Scatter 飛去計數器前，一般 0–0.34 s、turbo 0.20–0.63 s。
- 有等待：9 輪的逐格動作都演完；不完整的只有兩種：玩家按下開轉時正在演的待機動作（按的那一輪本來就不等，同 Bounty），和我記錄停在回合後 2.5 s 被截斷的最後一個。
- 關掉等待（turbo，兩輪）：每輪都有一個 VS 落地動作被下一手切在第 5／6 張；觸發時最後一顆 Scatter 先演完中獎閃光，接著又跳回落地動作的第 6、7 張（`runs/bonus_turbo_skip`，2552–3202 ms）。→ 我建議留著，待 Stone 決定（和 A7「turbo 每手停頓總長約 0.5 s、不要再疊」有衝突：落了 S／VS／KILL 的那手停約 0.63 s）。**11-25 Stone：「照你建議的」→ 等待留著**，這款 turbo 落了 S／VS／KILL 的那手停約 0.63 s 是定案，不算違反 A7。
- 另外看到：turbo 先開好再進免費遊戲，整段約快一半（bonus 47→25 s），之前記的「FG 裡 turbo 沒作用」至少這情況不成立（沒追是不是中途切換才沒用）。
- 長格：每輪 0–4 個（>70 ms），影格中位 16.7 ms；console／網路錯誤 0。
- 觸發閃光開頭有一格重掛（一般速度、turbo、關掉等待都有，和等待無關）：三顆 Scatter 的動作物件拆掉、下一格換一批新的再從第 2 張開始。抓了那一格（`runs/bonus_turbo_snap/`，`--snap`；對照圖 `qa/1125-waits/trigger_remount_cells.png`）：不是空格，是中獎彈跳第一格（放大約 1.6 倍）用原圖畫，下一格接第 2 張；原圖和第 2 張幾乎一樣。實際速度只有一格（16 ms）。不改。
- 沒涵蓋：自動轉／按住空白鍵＋turbo（`actor` 那個等待沒跑到）、1440×900 以外的尺寸。

## 1125G（2026-11-25）主遊戲側邊角色：男車手接進遊戲——前端

（簡報 `design/FRONTEND_BRIEF_1125G.md`。QA 全部在 `new-games/hairpin-heat/qa/1125G/`，工具在其中 `tools/`。）

**接的版本**：`driver_spine/images/*.png`（照檔名排序）＋`driver.json` 的 sha1 開工、收工都是 `4b16d9fa12337bd6ee5f3030765aa6cb2b088c7a`（＝狀態.md 的最終版；`cast.json` 的 `castPack.sha1` 也寫著這個值，遊戲裡 `__HH_CAST__.sha1` 讀得到）。

**改了哪些檔**
- `design/build_game_cast.py`：讀這款的兩隻（`driver/driver_spine/driver.json`；`rival/rival_spine/rival.json` 沒有就跳過），首碼 `hh43mg_`／`hh43fg_`，輸出 `static/assets/cast43/<who>/`。另外寫 `static/assets/cast43/index.json`（有匯出的角色清單）。每次跑都檢查：裁切角點位移 ≤ 0.01 px（沿用），**加上逐像素**：從存好的 atlas 讀回每一格，和 kit `images/` 的裁切逐 RGBA 比對、裁切外不可有 alpha > 0 的像素；不合就停。`cast.json` 寫 `castPack.{prefix, source, sha1}`（sha1＝images 排序後＋json，和狀態.md 同算法）。一個指令重跑：`/Applications/anaconda3/bin/python3 design/build_game_cast.py`，重跑後程式不用改。
- `src/game/castRig43.ts`：`CastWho = 'driver' | 'rival'`；新增 `CAST_MIRROR`（兩隻都 false）與 `boardDir(who)`（不鏡像時朝盤面＝rig −x）；`CAST_PREFIX` 改新首碼；`toward`／`away` 依方向量。**不再用寫死的 `RIG_URL`**：先讀 `index.json`（一定在），清單上有的才去抓 `cast.json`＋用 pixi `Assets.load` 抓 atlas；清單沒有的 `loadCast` 回 `null`、什麼都不抓（所以 FG 沒有 404，女車手一匯出就自動出現）。atlas 因此**不在資產表**（資產表登記不存在的檔會被 `check_assets_exist` 擋、載入會 404）。
- `src/game/castSpine43.ts`：讀 `castPack.prefix`（原本 `bountyBlade.prefix`）；`reachX()` 換成 `reachAlong(dir)`。
- `src/components/CastSpine.svelte`（重寫）：方向一隻一個（`boardDir`），`scale.x` 不鏡像為正；`enter` 閘門量「朝盤面那側」的伸出；Bounty 的大反應特效（刀光、苦無、`bbKunaiSide`）全部拿掉，手繪大反應路徑保留但登記是空的 → `winBig` 直接播骨架 `win_big`；**影子跟著腳走**（自己看逐格時抓到：`enter` 滑進來時影子先停在定位點、人還在右邊）；`win_big` 正在播時再來的 `winBig`／`winSmall` 丟掉（不重播）；QA 用的 `window.__HH_CAST__`（只在 dev）：`state()`、`band()`、`manual(true)`＋`step(秒)` 可以逐格推人物自己的時鐘。
- `src/game/castBigTimeline.ts`：浪人／女忍者的表全拿掉，`CAST_BIG` 空，只留通用的播放函式和登記格式。
- `src/components/Cast.svelte`：主遊戲 `driver`、FG／SFG `rival`；兩隻都先載（沒匯出的回 null）。版面常數沒改（`MAX_HEIGHT 0.6`、`GAP_SHARE 0.03`、直式站在盤框和轉盤之間），和 Bounty 同一套。
- `src/components/Game.svelte`：掛回 `<Cast />`（Bounty 的位置：在 `FlagWave`／盤框之前）。
- `src/game/bookEventHandlerMap.ts`：**反應對應改一處**——有賽車或對決（VS）的盤，連線 < 10× 時播 `winBig`（原本是 `winSmall`）；≥ 10× 的盤照舊由 `setWin` 的數字播 `winBig`（第一版兩處都播，`bigWin` 牌本量到 win_big 連播兩次、中間只隔 0.15 s，已改）。其他照 Bounty：聽牌／賽車／對決開始 `watch`→`watch_loop`，最後一個演出結束 `watch_end`；FG 結算 ≥ 10× `winBig`；換場後 `enter`。註解跟著改。
- `src/game/stateGame.svelte.ts`：`CastCue` 說明。
- `design/INTERIM.md`：側邊角色兩列（主遊戲過渡、FG 佔位）、角色事件音效、角色大反應。
- 事件 `nod`／`pump`／`land`：這款沒有對應的音效檔（音效全是借 Bounty 的），**沒接**，記在 INTERIM。

**不再被引用、沒有刪（Stone 決定）**：`static/assets/cast43/ronin/`、`cast43/kunoichi/`、`cast43/bigwin/`（Bounty 的浪人、女忍者、大反應逐格）。build 會把它們整包複製進 dist；打包前要清（`preflight.py --source-names` 會擋）。

**實測**（dev server `hairpinheat-dev`＋獨立 headless Chrome，一次一個；人物逐格用 `__HH_CAST__.manual/step` 推人物自己的時鐘，0.12 s 一格、實際大小，`tools/motion.mjs`；整輪用真時間，`tools/rounds.mjs`，每個 tick 記下哪隻、哪段、淡入值、換場遮蓋、遊戲型態）

| 尺寸 | 站姿高（佔畫面高） | 包絡（所有動作，含 win_big 最遠格）到盤框墨線最近 | 到側欄內緣 | 壓到下注列／Logo／計數牌 | 逐格（7 段，每 0.12 s） |
|---|---|---|---|---|---|
| 1440×900（16:10） | 483 px（53.6%） | 67 px（4.7% 寬），`win_small` 0.12 s 垂手外擺 | 24 px | 0 | 92 格 |
| 1280×960（4:3） | 430 px（44.7%） | 60 px（4.7%），同上 | 21 px | 0 | 92 格 |
| 1920×1080（16:9） | 644 px（59.6%） | 89 px（4.7%），同上 | 32 px | 0 | 92 格 |
| 390×844（直式） | 151 px（17.9%） | 盤框在上方，左右離側欄邊 118 px；腳底離轉盤頂 3 px | — | 0 | 92 格 |

- 包絡是「關掉遮罩、同一個 tick 有人／沒人各畫一次相減」得到的墨跡框，每 1/60 s 一格（idle 1/30 s）。**每一段朝盤面最遠的都是靜止站姿那條垂著的手（1440×900 約 x 1206），`win_small` 外擺只再多 1–3 px**；`win_big` 是握拳收到胸前、手橫過身體，不往盤面伸，所以表上 `win_big` 的距離和待機一樣——不是漏量。遮罩從沒切到任何部位（墨跡最左也在側欄內緣右邊 21–32 px）。
- 賽車／對決盤實際走的路徑（`watch_loop` 中同一個 tick 收到 `watchEnd`＋`winBig`／`winSmall`：win 直接蓋掉 `watch_end`，從前傾姿勢 0.16 s 混接出去）另外逐格看了：1440×900、390×844，前 0.5 s 每 1/30 s、之後每 0.12 s（`qa/1125G/trans/<尺寸>/sheet_*_mix.png`），沒有跳動；`win_big` 0.22 s 換握拳落在手橫過皮帶那段。
- 面向：四個尺寸的逐格都是臉朝畫面左（盤面），沒有鏡像。
- 版面：1440×900 和 Wild Alchemy 並排（`compare_wa_1440.jpg`；簡報指的 `wild-alchemy/qa/runs/built_1113_desk/00-board.png` 不存在，用的是 `bounty-blade/qa/1115g/compare_1440.jpg` 裡的 WA 面板）：WA 約 0.52 高、離盤框約 3%；車手 0.536、靜止離盤框 4.7%（側欄內緣在 3%，人在側欄置中、留給 `win_small` 外擺）。**常數沒改**。1920×1080 是 59.6%（高度上限 0.6 在作用），比「約一半」高，和 Bounty 同一套設定，要不要壓低請 Stone 決定。直式和 Bounty 11-19 直式並排（`compare_bounty_portrait.jpg`）：同一個位置。
- 背景：橫式沿用 1123C 的 `veil_right.png`（米白漸層 0.08→0.52，靠右多，無貼圖、無板子）；直式沒有退色（Bounty 也沒有），車手深綠站在柏油灰上讀得出來。
- 總覽 `qa/1125G/overview.jpg`；每段逐格表 `qa/1125G/<尺寸>/sheet_<段>.png`；單格 `qa/1125G/<尺寸>/<段>_<毫秒>.png`；數字 `<尺寸>/envelope_summary.json`、`motion.json`。

**整輪（真時間，最終版程式；`qa/1125G/rounds/<尺寸>/<牌本>/`：`report.json`＝事件、反應時間線、淡入是否來回跳、每次 `enter` 有沒有演完；`castlog.json`＝每個 tick 的狀態；`t*.jpg` 每秒一張、`flag_*.jpg`＝方格旗第一個看得到的格、`cover_*.jpg`＝換場遮蓋開／關那一刻）**

| 尺寸 | 牌本 | 跑完 | 卡住的 handler | console／網路 | 反應（時間線） |
|---|---|---|---|---|---|
| 1440×900 | baseWin | ✓ | 0 | 0 | win_small |
| 1440×900 | baseScatter2 | ✓ | 0 | 0 | 聽牌 watch→watch_loop → win_small |
| 1440×900 | baseCar4 | ✓ | 0 | 0 | watch→watch_loop → win_big（賽車盤 < 10×） |
| 1440×900 | baseCarDry（賽車沒線獎） | ✓ | 0 | 0 | watch→watch_loop→watch_end，沒有獎的反應 |
| 1440×900 | baseCarTwo | ✓ | 0 | 0 | 兩台車一路 watch_loop → win_big 一次 |
| 1440×900 | bigWin | ✓ | 0 | 0 | watch_loop → watch_end → setWin 的 win_big 一次（修前連播兩次） |
| 1440×900 | baseDuelShown #0、#1 turbo | ✓ | 0 | 0 | watch_loop → win_big；方格旗在盤框右上，不碰人物 |
| 1440×900、1920×1080、390×844 | bonus（主遊戲→FG→主遊戲） | ✓ | 0 | 0 | 見下 |
| 1920×1080、1280×960、390×844 | baseDuelShown #0 | ✓ | 0 | 0 | watch_loop → win_big；方格旗不碰人物（`flag_and_cover_1280_390.jpg`） |
| 1280×960 | baseCar4 | ✓ | 0 | 0 | watch_loop → win_big |

- 換場（三個尺寸 bonus 都一樣）：方格旗開始蓋（`sceneCovered`）時車手還站著（淡入值 1）→ 約 0.4 s 後旗子全蓋住，遊戲切到 FG、車手那一份被換下（女車手沒匯出：什麼都不畫、不抓檔）→ FG 期間沒有人物、cue 照發但沒人接 → 回主遊戲時車手在遮蓋下掛好（淡入值 0、等 `enter`）→ 旗子退開時 `enter` 開始，0.85 s 交給 idle（剩下 0.15 s 是 0.16 s 混接），淡入 0→1 一路往上。**淡入值來回跳 0 次**（每個 tick 檢查）；`enter` 每次都演到交給 idle，沒有停在半路。
- **女車手一匯出就自動出現（已實測）**：`tools/sim_rival.py on` 用車手的圖冒充女車手跑一次真的匯出（只把匯出腳本的來源指到 scratchpad 的複本，美術資料夾沒寫），`index.json` 列出 rival → 程式不改，bonus 與 superSlash1 裡 FG／SFG 都出現她（`qa/1125G/rounds_simrival/`；計數牌與里程條在她頭上方、沒蓋到，`superSlash1_1440/t015.jpg`），換場進出都有 `enter`，0 錯誤。測完 `sim_rival.py off`＋重跑真的匯出，`index.json` 只剩 driver，`static/assets/cast43/rival/` 已刪。
- 角色圖本身（狀態.md R1–R6）：1920×1080 遊戲大小 1:1 看不出；肩下、垂手袖口、扶皮帶捲袖、圍巾 V 缺口放大 3 倍也沒看到明顯台階（`qa/1125G/1920x1080/winbig_0360.png` 等）。`win_big` 0.36–0.48 垂手前臂朝內時，捲袖開口裡看到補畫的圓手肘，1:1 讀得出是手肘，3 倍看像一顆膚色圓頭——不是這輪造成的，交主線判斷。沒修任何圖。
- 閘門：`run_svelte_check` 0 錯誤（1 個 tsconfig 原有警告）；`check_undefined_refs`、`check_assets_exist`（245）、`check_sprite_keys`（242）、`check_symbol_motion`、`check_symbol_idle`、`check_idle_breathe`、`check_car_timeline` 全 OK。`check_cast_motion.mjs`、`check_fg_cast.mjs` **不適用、跑了會當掉**（exit 1：讀 `src/game/castMotion.ts`、`design/_incoming/fg/`、`static/assets/castLayers/warden`，是 Hard Time 系網格人物的閘門，這款沒有那些檔；裡面沒有 Bounty 角色名可改）。沒有改它們，也不在 build 鏈裡。

**沒驗**
- `pnpm build`／dist（依指示沒跑）：`index.json`、`cast.json`、atlas 在 build 後的相對路徑沒在打包版驗過（dev 下 0 個 404）。
- 方格旗只抓了「第一個看得到的格」，沒逐格看它揮最開時會不會碰到人物的頭（四個尺寸的第一格都離人物很遠）。
- 音效（headless 靜音；事件也沒接音效）。
- 2560×1440、21:9、1366×768、手機橫式（844×390）等其他尺寸；真機。
- 直式 `enter` 不是從螢幕邊進來：直式側欄是盤面下方整條，滑進距離約 0.36 身高，從畫面中間偏右滑到中間（有淡入）。
- turbo 只跑了 baseDuelShown #1；FG 裡 turbo、wincap、續局、superSlash2/3 沒跑。
- 真女車手（骨架還沒有）：她的圖、大小、朝向、動作都沒驗；冒充測試只證明「出現」這條路。
- `silhouette_diff`／`check_limb_pose` 是角色圖那邊的工具，這輪沒有改圖，沒跑。
- 側邊角色的 qc-hub 登記（house-rules B18）沒做。
- **讀檔後第一次出場**：每個記錄都是等車手已經站好才開始，沒有確認第一次是播了 `enter` 還是 2.5 s 後備直接顯示。
- **網路慢時會晚出現**：車手的 atlas（約 0.66 MB）和骨架是在讀檔畫面結束、`Cast` 掛上之後才開始抓（不在資產表、讀檔畫面不等它），慢網路下盤面出來時他可能還沒到，到了才補 `enter`。dev 本機沒量到延遲，沒有在慢網路下試。

**下一步**
- 主線：男車手修 R1–R6 後只要重跑 `design/build_game_cast.py`（會印 art sha1、逐像素比對），再跑 `qa/1125G/tools/motion.mjs <尺寸>`＋`sheets.py` 看逐格。
- Stone 決定：刪不刪 `static/assets/cast43/ronin|kunoichi|bigwin`；1920×1080 人物 59.6% 高要不要壓到約一半；要不要畫車手的手繪大反應；`win_big` 用的是「握拳到胸前」，沒有往盤面舉手。
- 女車手骨架來了：放到 `rival/rival_spine/rival.json`＋`images/`，重跑匯出，照本節的必驗重量（FG 有計數牌、SFG 有里程條）。
- 角色事件音效（`nod`／`pump`／`land`）。
- B18：兩隻加進 `qc-hub/games.json`（遊戲用的骨架是 `static/assets/cast43/driver/cast.json`，但它是匯出產物，入口改它會被重跑匯出蓋掉——要決定入口寫哪一份）。

## 1125H（2026-11-25）圖騰程式動作與相位表——前端

**做了**：兩件繼承下來的問題，build 鏈裡的 `check_symbol_motion`、`check_idle_breathe`、`check_symbol_idle` 三支由紅轉綠。
- 改的檔：`src/game/symbolWinMotion.ts`、`src/game/symbolLandMotion.ts`、`src/game/idleBreathe.ts`；`design/INHERITED.md` 兩列。
- 改前備份：`new-games/hairpin-heat/qa/1125h/pre/`。
- 三支檢查、`KNOWN_INHERITED`、`HOLD_MS`／`LAND_MS`、地板、`boostToFloor`、hitScale、export 名稱都沒動。

### 一、圖騰程式動作（中獎 14 個、落地 13 個重寫；落地 CAR 是 1123B 的，沒動）

規則：
- 27 個新動作在 0 ms 正好靜止，在 970 ms（中獎）／240 ms（落地）也正好靜止，之後一直靜止（沒動的 CAR 落地不是，見「下一步」）。中獎只有 `Board.svelte` 一條路會把格子設成 win，970 ms 後就放回 postWinStatic，所以一次演完、不循環是夠的。
- 28 個都沒有被 `boostToFloor` 放大（gain 全 1.000），原始碼寫的數字就是出貨的數字。
- 只動符號本身，底下的卡片（`SymbolCard`）不動：皇家是灰色板子上的字母，W 是路面磚上的 WILD 字。
- 沒用疊圖（overlay）。最短的擺動週期約 110 ms，turbo 由 `featureTimeScale` 照比例壓，程式路徑沒改。
- 有逐格動作的八個（H1–H5、S、VS、KILL），中獎時逐格是在同一個 Container 裡換圖、跑同一個 `t`。所以程式的拍點改從 `symbolFrameAct.ts` 讀頂點（233 ms）與畫完（633 ms），`symbolWinMotion.ts` 因此 import `./symbolFrameAct.ts`（和 `symbolIdleMotion.ts` 同寫法，node 檢查照樣能載入）。

皇家四張＝維修看板上的插字牌，每張掛法不同：

| 符號 | 中獎（970 ms） | 落地（240 ms） |
|---|---|---|
| A（L1） | 掛在上緣掛勾，被風吹得擺盪，0.43 s 一擺、漸弱停住（7.5°，繞上方 0.42 格的點） | 落到掛勾上擺一下，下緣先往右甩（12.4°） |
| K（L2） | 腳下是彈簧夾：陣風把它壓彎（7.4°，繞下方 0.42 格），停一下，放開後彈過頭再停 | 夾子一沉，往右彎，再小幅回彈（12.6°） |
| Q（L3） | 繞直軸轉身（寬縮到 72%）再轉正，轉正時反一道暖白光（0.47–0.77 s） | 落下時側一下身（寬 84%）再轉正，尾段一點反光 |
| J（L4） | 上緣是鉸鏈：風把下緣掀起兩次（高縮 17%，上緣不動） | 被推進插槽：往後陷、整體縮 15%，再往前彈一點 |
| H1 皮盔 | 逐格畫護目鏡落下、耳罩甩開；程式在頂點讓頭盔往下一縮（8.5 px），再往上回一點 | 軟皮落下壓扁（寬 +15%、高 −15%），再微微彈高 |
| H2 方向盤 | 逐格畫左拉右打；畫完（0.633 s 起）方向盤自己回正：先往左擺過頭（7.6°），再回來停正 | 落下時左右各打一點方向（12°，越來越小）回正 |
| H3 碼錶 | 逐格畫按錶冠、指針掃一圈；程式在 0.233／0.433／0.633／0.833 s 各「滴答」一下（放大 8.5%） | 鋼殼彈兩下（往上 14 px，第二下較低） |
| H4 油桶 | 逐格畫蓋子彈開；程式讓蓋子彈開時桶往上頂（8.8 px），0.43 s 落回後油晃得一寬一窄（±8.5%）到停 | 裝滿的重桶，油晃寬窄兩趟（±14.7%）停住 |
| H5 火星塞 | 逐格畫尖端噴火花；程式在每次火花閃一道藍白光（0.6、0.45），往上跳一下（8.1 px，第二下較小） | 尖端先著地，電流把它拉高（高 +15%），閃一下藍白光 |
| S 獎盃 | 逐格畫獎盃舉高搖擺；程式在舉起期間讓徽章跟著觀眾放大（+10%，0.06–0.70 s），畫完後徽章自己左右搖一下（7.3°） | 放下時徽章往下沉（13 px），再隨逐格舉杯回來；不加反光 |
| VS（備用） | 兩台車並排互撞，徽章被推右、左、右（8.8 px） | 兩台車並排到，徽章橫向撐寬（+15%），往左擠一下再回；不加反光 |
| KILL（備用） | 旗手繼續揮旗，徽章繞旗桿腳左右搖兩次（7.4°） | 跟著逐格的甩旗往右啪一下，繞旗桿腳抖兩次（12°）；不加反光 |
| W（備用） | 柏油熱浪把 WILD 字往上拉高、微微晃（+9.5%），路緣紅、白、紅閃三下 | 像兩個輪胎壓過，字被蓋印兩下（+15%，第二下小一點） |
| CAR | （備用）引擎轟油，車在彈簧上抖（7.9°，0.11 s 一抖），接著往前、也就是往下一衝（8.8 px）再退回 | 沒改（1123B：落到輪子上，彈簧彈一下） |

落地的 px 是表裡的數字；遊戲裡再乘 `ReelSymbol` 的 `LANDING_IMPACT`：皇家 0.7，H 0.95–1，S 1.25，其餘 0.9。

**哪些看得到（照程式讀的，不是照簡報的前提）**：
- 中獎：`SymbolWinAnim` 把表的變形套在包住 `SymbolArt` 的 Container 上，逐格只是在裡面換圖。所以 H1–H5、S 的程式中獎動作一定和逐格一起播：前 633 ms 疊在逐格上，之後在原圖上。
- 落地：`SymbolSprite` 也一樣。
  - H1–H5 落地**不播逐格**：`LAND_FRAME_ACT` 只有 S、W、VS、KILL。簡報寫的「idle、land、win 都播」只有 S、VS、KILL 是對的；H1–H5 落地時看到的只有程式動作。
  - S、VS、KILL 落地時，程式動作疊在第 2–4 張逐格上。落地的反光是用原圖畫的，會在逐格上留殘影，所以這三個不加反光。
- 看得到：中獎 A K Q J、H1–H5、S（三顆 S 觸發時的閃光）；落地 A K Q J、H1–H5、S、VS、KILL、CAR。
- 只是備用：
  - W 中獎與落地：數學說 W 不在輪帶上。`reels/*.csv` 0 個 W；`devBooks.json` 190 個 reveal 盤面也是 0 個 W。前端只有 `carReel` 的 `onCell` 會把格子設成 W，而那些格子 `carCovered` 透明度 0，由 CarRun 自己畫路面。
  - CAR 中獎：車開過的格子已經變成 W，又被 CarRun 蓋住。
  - VS／KILL 中獎：只有展開的 VS／KILL 會在中獎線上（數學：有中獎線碰到那輪時 `expanded` 才是 true）。展開後 `DuelReel`／`SlashReel` 的路面一直蓋到下一手（`FeatureReels` 畫在 `Board` 上面）。

**量的**：
- `qa/1125h/tools/harness.mjs`：把 `BASE_*` 匯出到 scratch 副本，比基礎與出貨的峰值，得到 gain、起點、終點、最大斜率；再用檢查的同一個切塊法確認兩張表各切出 14 塊。
- 中獎峰值：旋轉 7.3–7.9°、位移 8.0–9.2 px、縮放 8.5–10%（Q 28%、J 17%）。
- 落地峰值：12.0–12.6°、13.2–14.1 px、14.7–16%。都在檢查的格子範圍內（縮放 0.5–1.8、位移 ≤0.25 格、旋轉 ≤0.6 rad）。

**不開瀏覽器的看法**（照簡報不開 dev server）：
- `qa/1125h/tools/export_frames.mjs` 以 60 fps 取樣出貨的表。
- `render_motion.py` 用真的符號圖、卡片、陰影／描邊（皇家加亮邊），疊上共用的 hit（0.86 → 200 ms backOut 過衝 → 240 ms 收到 settled）、白閃（0.5 → 0，320 ms）、反光，以及逐格圖（`symbolFrames/*_f2..f7.webp`，照 `[5,4,5,12,6,6]`）。落地再乘 `LANDING_IMPACT`，S／VS／KILL 從著地開始播逐格。
- 輸出：
  - 膠捲：`win_{royals,premiums,features}.jpg`（每 80 ms 一格）、`land_*.jpg`（每 20 ms 一格）；
  - 動圖：`win_realtime_30fps.gif`（實速）、`land_halfspeed.gif`（半速）。動圖做好了，但我這邊看不到播放，沒有逐格檢查過。
- 我看了膠捲：
  - A 的擺、K 的彎與回彈、Q 轉身與 0.57–0.63 s 的反光、J 的兩次掀，都讀得出來；
  - H2 在 0.633 s 後回正、H4 落回後晃、H5 第二道光、S 畫完後搖一下、KILL 繞旗桿腳搖，都在；
  - 落地 H3 彈兩下、H4 寬窄晃、H5 拉高帶藍光、S 下沉再舉杯，都在。

### 二、相位表 5×5

- `PHASES` 改成用步數寫（`PHASE_STEP_TABLE` × 2π/25）。列＝看得到的 5 列（上到下），欄＝5 輪：

```
 6 12 17 23  3
20  0  5 11 16
 9 14 19 24  4
22  2  8 13 18
10 15 21  1  7
```

- 鄰格（含斜）最小差 **5 步＝1.2566 rad**。窮舉（固定一格為 0，`qa/1125h/tools/phase_exact.mjs`）證明 6 步無解，所以 5 步就是最大。
- 5 步的解共 7512 個（`phase_enum.mjs`）。挑的是：
  - 上下鄰格 ≥11 步（2.76 rad，列距 147 px 比輪距 224 px 近）；
  - 斜 ≥6 步；
  - 只有 14 對左右鄰格在 5 步，是所有 5 步解裡最少的。
- 上下全部 12 步也做得到，但只有純格子排法（每列每輪 +5，同一符號的待機動作會沿著列一格一格掃過去），所以沒選。
- 只改相位資料：排程、`idlePhase` 的列對應、待機動作本身都沒動。`check_symbol_idle` 最多 6/25 格同時動（W，900／4000 ms），上限 7。

### 三、檢查結果（最後一行）

- `node design/check_symbol_motion.mjs --report` → `OK: 14 win motions (closest 1.10/0.9), 14 land motions (closest 1.02/0.9)`
  - 同一符號落地對中獎最近 1.36（門檻 0.75）。
  - 和 Bounty 原始碼的相似度最高 0.36 `win:L3`（門檻 0.6；是共用的 hitScale 0.8 和鍵名的 3）。
- `node design/check_idle_breathe.mjs` → `OK: idle breath 0.9% over 2600ms, 25 cells all out of phase`
- `node design/check_symbol_idle.mjs --report` → `max simultaneous acts on a single-symbol board: 6/25`／`check_symbol_idle OK — 14 symbols, each its own idle act`
- `node design/check_undefined_refs.mjs` → `OK: no undefined template references`
- `node design/check_sprite_keys.mjs` → `OK: every static sprite key resolves (242 registry entries)`
- 另跑 `check_car_timeline`、`check_assets_exist`：OK。
- 型別：只對改的檔和它們 import 的檔跑 `tsc --noEmit --strict`（`symbolWinMotion`、`symbolLandMotion`、`idleBreathe`、`symbolFrameAct`、`symbolIdleMotion`；bundler、`allowImportingTsExtensions`、`verbatimModuleSyntax`）：0 錯誤。照簡報沒跑 svelte-check、`pnpm build`、`vite build`。

### 沒驗

- **沒開瀏覽器、沒在遊戲裡看過任何一個新動作**，只有上面的離線渲染。渲染器是照程式重做的近似：加色混合、遮罩、`ActShadowClip`、盤框都沒有。
- 只有在真的渲染器裡才判斷得了的：
  - H1–H5、S 中獎時程式拍點和逐格疊在一起，是幫忙還是搶戲；
  - S／VS／KILL 落地時程式動作和第 2–4 張逐格疊在一起；
  - 最上排 H4 中獎往上頂 8.8 px，加上逐格的蓋子（畫布上方 117 px）會不會頂到盤框外更多；
  - 落地是在 `BoardMask` 底下、疊在轉輪停下的回彈上演的，渲染圖兩樣都沒有。風險在最邊的兩排：最下排 S 往下沉約 16 px（13.2 × 1.25），它的緞帶本來就貼著遮罩邊（`constants.ts` 註解）；最上排 H3 往上跳約 13 px（14 × 0.95）；
  - A、K、Q 落地和中獎是同一種掛法的動作，只是比較短。A 的「落地對中獎」分數從 0.80 拉到 1.36 以上，是靠把落地的擺動方向反過來；中獎看起來像不像第二次落地，檢查分不出來，要看實物；
  - 皇家在一般連線與 turbo 下的樣子；
  - 桌機與直式。
- 5×5 相位表在遊戲裡的樣子（1% 呼吸和待機動作的先後）沒看。
- 備用判斷沒涵蓋的兩種情況：
  - 續玩（bonus snapshot）回來的盤面若帶 W、`carCells` 是空的，W 會不會露出來（沒追）；
  - VS／KILL 中獎時會被搬到不遮罩那層（`liftForAct`），還是在 `FeatureReels` 下面；超出那一輪範圍的部分（最上排上方、最下排下方）會不會露在盤框上（沒看）。

### 下一步

- 主線／Stone 整合時看：連線上的 A K Q J、H1–H5，S 觸發閃光，S／VS／KILL 落地；各看一般與 turbo、桌機與直式。
- `design/INHERITED.md` 的「`package.json` 的 `build` 鏈」那列還寫著 `check_symbol_motion` **FAIL 27**、相位兩支 **FAIL**。照簡報只改了兩列，那列由主線更新。
- 建議（不擋）：
  - CAR 的落地（1123B，沒動）在著地那一刻不是靜止的：dy −0.09 × 0.9＝約 12 px 跳一下。
  - `SymbolWinAnim.svelte`、`SymbolSprite.svelte` 的註解還在講 Neon Frames、Hot Miami、公事包。

## 1125I（2026-11-25 夜）音效：整套換成錄音——素材管線

### 做了什麼

- **工具** `new-games/hairpin-heat/audio/tools/build_hairpin_audio.py`。
  - 全部用錄音做：Freesound CC0 39 檔用了 38 檔，Kenney CC0 用了 16 檔。程式只剪接、移調、疊層、等化、包絡、聲像；沒有合成的聲音層。
  - 唯一程式產生的東西是房間殘響的脈衝響應（指數衰減雜訊，效果器；記在 `授權.md`）。
  - 長錄音的段落用分析挑：音量、起音、諧波往上或往下、W125 經過的最近點、觀眾的「單一說話者」分數。挑到的秒數寫在 `audio/sources.json` 的 `picks`。
  - 固定種子 20261125。連跑兩次，110 個輸出檔（音檔、預覽、sources.json、授權.md、試聽頁）md5 全同。
  - 單一程序，最高 RSS 0.79 GB（footprint 0.97 GB），約 32 s。
  - 這台 anaconda 沒有 soundfile，又不能下載，所以 WAV 用 scipy 讀、AIFF 用 aifc 讀，FLAC／Ogg 由 ffmpeg 解碼。ffmpeg 只用來壓 AAC。
- **檔案** `static/assets/audio/hairpin_heat/`：49 個 WAV（16-bit／44.1 kHz／立體聲）＋ `bgm_base/feature/slash.m4a`（AAC 96 kbps），共 9.94 MB。
- **`Sound.svelte`**：
  - 全部路徑改 `hairpin_heat/`，註解改寫。
  - 遊戲沒播的鍵指到最接近的新檔，沒有自己的檔：`reel_stop`→`clapper_1`（`playReelStop` 一定換成 clapper_N）、`transition`→`slash_cut`（沒人廣播 `soundNeonZap`）、`reel_tension`→`duel_expand`（沒人廣播 `soundReelTensionStart`）、`win_tier_epic`→`win_tier_mega`、`win_cap`→`win_tier_max`（沒人廣播 `sfx_winlevel_epic/_end`）。
  - `kunai_throw`、`kunai_hit_1..3` 沒有任何發送點，鍵名又會被 `ship.sh` 的污染字（kunai）擋，所以**刪掉**。
  - 新增 `cast_nod`、`cast_pump`、`cast_land`。
- **`CastSpine.svelte`**：`mounted.onEvent` 把骨架事件 `nod`／`pump`／`land` 轉成 `soundCue`。音量 0.45／0.5／0.55，只在 `props.visible` 時播。
- **舊檔搬走**：`static/assets/audio/bounty_blade/`（58 檔）原路徑搬到 `new-games/hairpin-heat/_removed_from_app_1125/static/assets/audio/bounty_blade/`。沒刪，搬前搬後 md5 全同。
- **新閘門** `design/check_hairpin_audio.py`，由 `check_bounty_blade_audio.py` 移植：
  - 已接進 `package.json` 的 `build` 鏈和 `check:win-audio`。
  - `check_sounds.mjs`、`check_reel_stop_sound.mjs` 只改了訊息與註解裡的舊名字（沒有寫死 `bounty_blade` 路徑）。
- **`design/ship.sh`**：`AUDIO_TODO_TOLERATE=""`，TODO 說明換成一句「保持空的」。
- **其他**：`INHERITED.md`「音效與 BGM」「來源的來源留下的資料夾」兩列、`INTERIM.md` 四列已更新。授權 `new-games/hairpin-heat/audio/授權.md`、試聽頁 `audio/audition-1125/index.html`、整段預覽 `audio/preview_1125.m4a`（＋`.txt` 時間表，照遊戲順序、照遊戲音量）。

### 音樂

F 大調，同一個動機：小號「C-D-F、G-A」，再接它的回答句。1950 年代輕搖擺。

| 檔 | 速度 | 長度 | 編制 |
|---|---|---|---|
| `bgm_base` | 112 bpm，搖擺 0.64 | 32 小節 AABA，68.57 s | 第一段 A 低音提琴走二拍。其餘：刷子小鼓與刷子腳踏鈸在 2、4 拍，大鼓很輕的四拍，K Zildjian 疊音鈸，鋼琴 Charleston 伴奏。弱音小號吹動機，第一段 A 只吹一半，B 段吹長音。最後一段 A 鐘琴疊兩小節 |
| `bgm_feature` | 140 bpm | 32 小節，54.86 s | 第一段 A 開放小號＋長號（低六度）齊奏動機。第二段 A 弱音小號吹，銅管在第 4 拍後半拍應答。B 段銅管打和弦換點。最後一段 A 小號、長號（低八度）、鐘琴三層。各段開頭有鈸，最後一小節小鼓滾奏回到開頭 |
| `bgm_slash` | 168 bpm，搖擺 0.56 | 16 小節，22.86 s | 音樂會大鼓每拍，爵士大鼓 1、3 拍，小鼓 2、4 拍。銅管在反拍刺。小號吹動機前半，長號低八度吹後半，第二段鐘琴疊高音 |

- 和弦：A＝F6 D7｜Gm7 C7｜F6 D7｜Gm7 C7｜F7｜Bb7｜F6 D7｜Gm7 C7；B＝A7 A7 D7 D7 G7 G7 C7 C7。
- 音高用**實測的根音**，不是標題：
  - 「OldTrombone G2」實際是 G3（196 Hz；midi 標籤 44 也錯）；
  - 「Glockenspiel C5」實際是 C6 +15 cents（1053 Hz）；
  - 低音提琴、鋼琴、兩支小號和標籤一致。
  - 每支樂器移調後量過：誤差在 ±0.2 半音內。
- 不連發同一個樣本：
  - 爵士大鼓從多擊錄音切出 6 個 take；
  - 其他鼓有 4 個變體（起點、±1–2 % 音高、音色），同一個變體不會連兩下；
  - 每個音有自己的力度（音量＋亮度）和幾 ms 的時間差；
  - 鋼琴和弦有琶音式的錯開。

### 驗了

- `check_hairpin_audio.py --report` OK：
  - 52 檔都過。
  - 爬升：
    - scatter_1..5 integrated −19.0／−18.2／−17.5／−15.2／−13.3 LUFS；
    - 大獎照播放音量算 BIG／SUPER／MEGA／MAX integrated −16.0／−14.9／−13.0／−11.5，momentary −13.2／−12.4／−11.5／−8.0，手機高通 −14.6／−13.4／−12.2／−8.3；
    - 連線中獎 momentary −21.4（在 BIG 下 8 LU）；
    - 計分底 −21.6 integrated（在 BIG 下 5.6 LU）；
    - score_preview_big 比 score_preview 高 RMS +3.0 dB、+3.9 LU；
    - clapper 主峰 327→406 Hz 逐輪升、音量差 0.4 dB。
  - 拍點：sword_cut 換檔在 +0.115 s（要 +0.10）；slash_cut 從開頭就響（0–50 ms 已在最大值 0.9 dB 內，不是量到「最近點」）；duel_flash 的帆布啪在 +0.020 s，poster_tear 在 +0.045 s。
  - 手機喇叭（350 Hz 高通）：每個單發音效 momentary 損失要 ≤ 10 dB 才過。最差 score_preview 9.3、cast_land 8.5、wild_pop 7.6、reel_stop_block 7.5、duel_fall 7.4 dB，中位數 1.3。引擎類加了 450–3000 Hz 的並聯提升；wild_pop 的輪胎吱聲調大。
  - 原創性：和 6416 個其他遊戲音檔比 md5，0 個相同（排除這款自己的 app 與 `upload/HairpinHeat`）。同名檔波形相關最高 0.41（`reel_stop_block` 對 Wild Alchemy 的，兩個都是低頻悶響；門檻 0.5）。
  - 音樂：解碼長度剛好到取樣點；循環接縫 0.00–0.05 步；峰值 −2.9 dBFS 以下；m4a 的 moov 在檔頭（faststart，和姊妹作的 afconvert 檔一樣）。
- 反向測試：
  - 把 Bounty 的 `btn.wav` 蓋到 `hairpin_heat/sfx/btn.wav` → FAIL（md5 和 `upload/BountyBlade/…/btn.wav` 相同；xcorr 1.00）；
  - 在 `static/assets/audio/` 放一個多的檔 → FAIL；
  - 兩次都還原，md5 對過，之後重跑 OK。
- build 鏈裡能跑的閘門全部 OK：`check_undefined_refs`、`check_assets_exist`、`check_sprite_keys`、`check_social_words`、`check_symbol_motion`、`check_reel_motion`、`check_anticipation`、`check_symbol_idle`、`check_idle_breathe`、`check_car_timeline`、`check_sounds`、`check_reel_stop_sound`、`check_hairpin_audio`。
- `CnSfxName` 聯集（54 個）和 `CN_SFX_FILES` 的鍵一一對上。`SPRITE_TO_CN` 和所有 `soundCue` 發送點用的名字都在聯集裡（用腳本比對，不是型別檢查）。
- 每個輸出都畫了頻譜圖看過（引擎諧波往上爬、輪胎尖叫線、銅管和弦、兩塊牌子的時間差、回火被濾掉的高頻）。

### 沒驗

- **沒聽過**任何一個檔，只看了測量與頻譜圖。
- **沒在遊戲裡播過**：拍點對不對畫面、turbo 時的重疊，都要 Stone 或無頭重播。
- 型別：照簡報沒跑 `svelte-check`／`pnpm build`／`vite build`。`CastSpine.svelte` 的新 import（`../game/context`）和 `onEvent` 沒經過型別檢查。
- 瀏覽器 `loop` 播 m4a 時接縫有沒有小空隙：檔案本身是無縫的，HTMLAudio 的 loop 行為沒量。
- 女車手骨架還沒匯出，她的三個事件沒跑過。

### 要 Stone 用耳朵判斷

1. `slash_startle` 的回火聽起來是車還是槍？試聽頁有備案 `slash_startle_alt`（換檔＋收油，完全沒有回火）可以對照。
2. 觀眾層有沒有聽得出字或單一個人的聲音：
   - `scatter_4`、`scatter_5`、`sword_cut` 的驚嘆，264376 的 0.80–1.60 s，單人分數 0.43；
   - SUPER／MEGA／MAX、`duel_winner` 的吹口哨歡呼，365132 的 2.0–4.0 s，分數 0.00–0.19。
   - 其他觀眾層用 397434／500977，分數 0。
3. 音樂的搖擺感、和聲、移調後的樂器音色自不自然。鋼琴最多降 10 半音，小號最多升 12 半音（高音小號）。
4. `wild_pop` 每 0.14 s 連五下同一個檔，會不會像機關槍。
5. `score_preview_big` 加了一台高八度的車，會不會太尖。

### 下一步（給其他人）

- **前端（大獎音效重複，建議修）**：`bookEventHandlerMap.ts:83` 的 `winLevelSoundsPlay` 在 `setWin`（:358）先播「最終等級」的 sting，同一刻 `Win.svelte:114` 又播 level 0 的 `sfx_winlevel_big`。
  - BIG 獎：同一個檔疊兩次（約 +6 dB）。
  - MEGA 獎：MEGA＋BIG 一起響，6 s 後 MEGA 又響一次。
  - 爬升聽起來會被打亂。這不在素材管線範圍，沒改。
- **前端**：
  - 聽牌沒有底音：`Anticipations` 發 `soundLoop sfx_anticipation`，`Sound.svelte` 吞掉了；沒人發 `soundReelTensionStart`。
  - 轉場本身沒有音：沒人發 `soundNeonZap`；目前蓋上那刻是 `poster_tear`。
  - 要加的話，`reel_tension` 需要一個真的循環檔，跟素材管線要。
- **前端**：turbo 時賽車在 +0.33 s 就動，`volley_expand` 的尖叫在 +0.55 s，會晚約 0.2 s。要對齊的話 turbo 用 `delay` 或另一個檔。
- **主線**：`design/check_bounty_blade_audio.py`、`generate_bounty_blade_audio.py` 還在 `design/`（不在鏈裡），可以搬到 `_inherited_unused/`。
- **QA**：無頭重播對時間（賽車起步、倍數牌、對決分勝負、衝線），錄有聲試聽影片給 Stone（音效需求單 §4 最後兩項）。

### 1125I 補（11-26 凌晨）：聽牌底音

- **新檔** `hairpin_heat/sfx/reel_tension.wav`（1.60 s 循環，275 KB；整套變成 50 個 WAV＋3 個 m4a，10.22 MB）。
  - 內容：kyles 性能車在高轉速等待的那段（450774 的 1.05–3.10 s），低通到 1.4 kHz 成為低鳴；疊上很輕的小鼓滾奏（373487 的 2.0–4.05 s，−15 dB）。
  - 做法：兩層各多切 0.4 s，尾巴等功率交叉淡入到頭上，所以第 1.6 s 直接接回第 0 s。
  - 音量：file −20 LUFS，遊戲以 0.7 播。
- **`Sound.svelte`**
  - `soundLoop sfx_anticipation` → `playCnLoop('reel_tension', 0.7, 1, 0.6)`。`playCnLoop` 多了 `fadeIn` 參數，循環是從波形中間開始的，所以 0.6 s 淡入，不會「啪」一聲進來。
  - `soundStop sfx_anticipation` 原本就接 `stopCnSfx('reel_tension')`（60 ms 淡出）。
  - 保險：`soundScatterCounterClear`（`reveal` 在全部轉輪停完後發）也停它，所以底音不會活過那一手。
  - `reel_tension` 不再是別名。
- **`Anticipations.svelte` 的播停時機**（讀程式確認，沒改）：
  - `teasing` = 有一輪 `anticipating` 且還沒 `stopped`。它變真時掛上 `OnMount` 發 loop；變假（最後一個聽牌輪停住，quick-stop／turbo 跳過也一樣會走到 `stopped`）時 unmount，發 soundStop。
  - 下一輪是在上一輪開始回彈時就被設成 `anticipating`，所以連續聽牌中間不會停了又起。
- **檢查器**
  - `reel_tension` 加進 `LOOPS` 和 `LENGTHS`（1.2–2.0 s）。
  - 循環另加「接縫音量」：最後 100 ms → 開頭 100 ms 的變化，不得大於循環內相鄰 100 ms 的 90 百分位＋1 dB（至少 3 dB）。
  - 結果：reel_tension 接縫步 0.51、音量 −19.8 → −19.2 dB；coin_shimmer 是 +3.4 dB，它自己的節奏允許 7.3 dB。
  - 反向測試：把 reel_tension 後半壓 12 dB → FAIL（接縫步 4.70×、音量 +12.7 dB）；還原，md5 對過。
- 重建 112 個輸出 md5 全同。預覽 41.50–42.80 s 在第 3 到第 5 個 Scatter 之間放了這段底音。
- **沒驗**：遊戲裡沒聽過、沒看過播停。淡入有沒有被 `soundFade` 或音量同步打斷也沒驗：音量同步的 `$effect` 會直接設值，只有在聽牌中途調音量時才會發生，影響是淡入被跳過。

## 1126J（2026-11-26）規則倍數、卡片人物、轉場——前端

（主線 11-26 指派：self-check 1126 的 [26]、H2、H3＋小清理。改前備份 `new-games/hairpin-heat/qa/1126j/pre/`；工具與離線圖在同資料夾。**照指示沒開 dev server、沒開瀏覽器、沒跑 `pnpm build`／`vite build`／`svelte-check`**；下面凡是「看起來怎樣」都要 Stone 整合時在瀏覽器判斷。）

**開工中發現**：11-26 02:10 另一輪重跑了 `design/build_game_cast.py`，**女車手已匯出**進 `static/assets/cast43/index.json`（rival sha1 `a4cc385d…`；男車手重匯出、sha1 仍是 `eaff097b…`）。所以下面的卡片現在用的是**兩隻的骨架**，不是靜態圖；FG／SFG 側邊也會出現她（那一輪的事，這輪沒驗）。

### 一、規則倍數（[26] AT RISK）
- `src/game/featureRules.ts`
  - `FEATURE_RULES.killHi = { fromKills: 4, multipliers: [2, 4, 5, 6, 7, 8, 9, 10] }`：照抄數學 `game_executables.py:88-89`（盤上 ≥4 個 KILL 改用 `duel_hi`）與 `game_config.py:127` `MULT_KILL_HI` 的鍵；註解寫了出處與 wincap 例外（`game_config.py:155`，已發布的 wincap book 沒有一本走到第 3 次）。
  - `multipliers` 註明出處 `game_config.py:64`、敗方牌（`duelPick.ts`）也從這 15 個值抽。
  - `featureTextVars` 加 `hiKills`（4）、`hiLap`（＝fromKills − firstSlashKills + 1＝3）。新函式 `multiplierList(lang, values)`：「×2, ×4, …」，中日用「、」、阿拉伯文用「، 」。
- `src/game/rulesText.ts`
  - 16 語各加兩格，**加在最後**（第 17、18 格），舊格的位置都沒動：
    - 17：倍數只有這 15 個值（`{multList}`）→「Multipliers」段第二段；
    - 18：每場從第 3 次 EXTRA LAP 起（4 個以上符號）只有那 8 個值（`{hiLapOrd}`、`{hiKills}`、`{hiList}`）→ EXTRA LAP 段第二段。
  - 序數由 `lapOrdinal(lang, n)` 依語言產生（en 3rd、zh 第 3 次、ja 3回目、ko 3번째、de／fi／tr／pl 3.、fr 3e、es／pt 3.ª、id ke-3、vi thứ 3、ru 3-го、hi तीसरे、ar رقم 3），句子裡沒有打任何數字。
  - 原本三句「×2 到 ×200」（賽車、對決、EXTRA LAP）保留，確切值放在新句。清單用「逗號＋一般空白」，320 px 會在逗號後換行（沒有不斷行空白）。
- 工具（`new-games/hairpin-heat/qa/1123e/tools/`）
  - `validate_copy.cjs`：KNOWN 加 `multList`／`hiList`／`hiLapOrd`／`hiKills`；新規則：任何一句出現「×＋數字」就 FAIL（倍數一律走佔位字）。
  - `rules_vs_books.cjs` 加 5–7 條：
    - ⑤ 鏡像：`FEATURE_RULES.multipliers`＝`MULTIPLIERS`、`killHi.multipliers`＝`MULT_KILL_HI` 的鍵、`fromKills`＝`game_executables.py` 的 `>= N`、`duelPick` 敗方牌值都在 15 值內；
    - ⑥ books 裡每個賽車／對決／EXTRA LAP 倍數都在 15 值內；
    - ⑦ EXTRA LAP 盤（duelSpin 之後那個 reveal）有 ≥4 個符號時只出 8 值，而且「≥4 符號」⇔「第 3 次以後」（`duelSpin.level`），`duelSpin.kills`＝盤上 KILL 數；一盤都沒查到＝FAIL；
    - `--published`：串流 `books_super_bonus`、`books_base`（`zstd -dc` 一次一本，3.9 s）。
- 結果（最後一行）：
  - `validate_copy.cjs` → `OK: 16 languages x 19 slots, placeholders match English, no source residue`
  - `check_social_words.mjs` → `OK: no restricted words in social-facing copy`
  - `rules_vs_books.cjs . --published` → `1126J OK: multiplier sets mirror the math; every book multiplier is in {multList}; EXTRA LAP #3 on (>= 4 symbols) only 2/4/5/6/7/8/9/10`
    - 原本 1–4：365/365、buyCar 0 錯、190 盤 0 例外（不變）。
    - dev books 只有 1 盤符合（superSlash3 第 3 次，4 輪：×5、×2、×4、×4）。
    - 已發布：super_bonus 1,178 盤／4,744 輪、base 181 盤／728 輪，全部在 ×2–×10，8 個值都出現過；第 1、2 次 EXTRA LAP 最高到 ×200。數字和 self-check 的 4,584＋160、708＋20 一致。
- 反向測試（scratchpad 複本，app 檔案沒動，最後 `cmp` 相同）：第 3 次某輪改 ×15 → FAIL；`killHi` 多一個 15 → MIRROR FAIL；拿掉 superSlash3 → VACUOUS FAIL；英文賽車句手打「×2 to ×200」→ TYPED MULTIPLIER FAIL；都 exit 1。原檔 exit 0。
- 320 px 寬沒量（`text_tour.mjs` 要瀏覽器）。靜態替代證據：每種語言新兩句裡最長的「不能斷的一段」都不長於該語舊的 17 格（1123E 在 320 px 看過 fi／de／pt）。韓文原本「LAP부터(EXTRA」較長（韓文開了 `keep-all`），已在括號前加空白，之後也不長於舊句。
- `tsc --noEmit`（單檔，strict）：`rulesText.ts`、`featureRules.ts` 0 錯（只有 packages 裡的 `$state`／`$app/state` 在單檔模式解析不到，和這次無關）。
- **新句子（給母語者看；每語兩句，數字已填好）**：`new-games/hairpin-heat/qa/1126j/new_sentences_1126j.txt`。名單同 1123E：ar、hi、fi、tr、vi、id 一定要看；pt、ru、ko、pl 建議看。特別要看：ru「不少於 4 個符號」的格、fi 用 `vähintään … -symbolia` 避格變化、ar 用「رقم 3」避開序數的陰陽性、ar 清單在 RTL 段落裡「×2」會不會被排成「2×」。

### 二、卡片人物（H2）
- 新 `src/game/cardCast.ts`（邏輯）＋`src/components/CardCast.svelte`（畫）。
  - 用 `castRig43.loadCast`（本來就每隻只載一次、和側邊角色共用同一份 atlas），每張卡自己建一個 `CastSpine43`。`castRig43.ts`、`castSpine43.ts`、`cast43/`、`build_game_cast.py` 都沒改。
  - **位置、大小、朝向照原本的靜態圖**：靜態圖就是骨架母圖的「頭頂到腳底」裁切。`(x, y)`＝靜態圖框的底邊中點、`height`＝它的高。骨架的站姿（idle t=0）照實量的墨跡高縮到那個高、腳踩在那點。
    - node 實量匯出的骨架：男車手站姿墨跡 0…1330.0、x −270…264；女車手 0…1329.1、x −267…264。靜態圖裁切是 0…1330、±263，所以一樣大。
    - `win_big` 最高 +1.3%、最寬 ±274，不會跑出原本的框。
    - 不鏡像（`CAST_MIRROR` 兩隻都 false），兩隻都面向左，和靜態圖一樣。
  - **時鐘**：骨架照卡片自己的時鐘走（開場／結算卡 × `featureTimeScale`，turbo 一起快；大獎卡用真時間，turbo 只縮每一級的長度）。沒有任何東西等動作演完，START、略過、turbo、自動都和原本一樣。骨架的音效事件**沒接**（不改音效）。
  - **半透明**：人物約 20 層疊在一起，祖先的 alpha（FadeContainer、卡片自己的淡入、大獎收尾）會透出被遮住的手腳。所以 holder 抵銷祖先 alpha（設成 1／乘積；pixi 8.8.1 `updateRenderGroupTransforms.mjs:98-100` 會把乘積夾到 1），再把整個人當一張圖用 AlphaFilter 淡入淡出（和 `CastSpine` 同一條路，resolution `inherit`）。
  - **骨架或靜態圖在卡片出現那一刻就決定**：沒匯出、載入失敗、或還沒載完（慢網路下第一次大獎）就整次用原本的靜態圖，不會中途換。三張卡在 init 都先 `preloadCardCast`。
- `FreeSpinIntro.svelte`（女車手）：飛進來的動作照舊（0.25 s 起、0.28 s 落地、腳下星星）。`win_big` 的開始時間由骨架裡 `pump` 事件的時間（0.36 s，從骨架讀，不是打進去的）倒推，讓握拳正好落在「10」砸下（LEAD_S＋SLAM_S＝0.72 s）：所以 0.36 s 開始預備、0.53 s 落地、0.72 s 握拳，之後 `idle` 等 START。
- `FreeSpinOutro.svelte`（女車手）：滑進來時 `watch`→`watch_loop`（數錢時看著），總額落地（爆光＋震）時 `win_big`（從前傾 0.16 s 混接），之後 `idle` 等 BACK。原本靜態圖的小跳只留在備用的靜態圖裡。
- `Win.svelte`：`LEVEL_WHO = ['driver', 'rival', 'driver']`（BIG／SUPER／MEGA，MAX 沿用 MEGA）。
  - 每一級出來（`burstKey`）播 `win_big` 再 `idle`。保留從腳底慢慢推近（`winFigureMotion.pushAt`），滑入、震動、收尾照舊。
  - `WinFigure`（靜態圖網格變形）只當沒骨架時的備用。
- 註解更正（`FreeSpinIntro.svelte:84` 附近）：原本寫「Cast.svelte 會用 `featureSplashShow` 讓側邊那份退場」，實際上沒有任何地方把它設成 true（這檔只會把它設 false）。
- 檢查：
  - 五個改過的 svelte 用 svelte 5.20.5 compiler 單檔編譯，0 錯、0 警告（不是 svelte-check）；
  - `tsc --noEmit` `cardCast.ts`、`transitionFlag.ts` 0 錯；
  - node 實測 `cardClipChain`（缺 win_big 退 win_small、缺 watch 退 idle）、`clipEventTime`（pump 0.36、enter 的 land 0.54）；
  - `check_undefined_refs`、`check_sprite_keys`（242）、`check_assets_exist`（245）OK；
  - 程式裡組出來的鍵（`hhTransitionFlag`、`hhSmoke00..11`、`hhRival`、`hhDriver`）手動對過資產表。

### 三、轉場（H3）
- 新 `src/game/transitionFlag.ts`（純數字、沒 import），`TransitionAnimation.svelte` 改用它畫：
  - 方格旗 `fx/transition_flag.jpg` 變成一塊布（自建網格 24×36）。兩條自由邊各兩道不同長度的波在飄（不像一條乾淨的 sin），描墨線，布面有一道波紋往後跑。
  - 進場時 5 團煙（`fx/smoke_00..11`）被推在前緣前面、邊推邊散；出場時留在後緣後面、慢慢變薄。煙整層一起淡（AlphaFilter），每團的墨線不會互相透出（離線圖上看到後改的）。交錯的煙水平翻面，所以那排不是五個同一張圖。
  - 布比原本大（`COVER_SCALE` 1.12→1.24），掃的距離也長一點，所以會飄的邊在 hold 期間和頭尾都在畫面外。
- **時間沒動**：`TRANSITION_MS` 400／400／400（`featureScaled`，turbo 減半）。`onblack` 在 IN（呼叫端在這刻換場，墨色底此刻全不透明）、`onclear` 在 IN＋HOLD（`sceneCovered` → false，開場卡和側邊角色的 `enter` 從這裡開始）、`oncomplete` 在 TOTAL，三個 if 原封不動。等它的是 `Transition.svelte`（`transition` 事件在 `onblack` resolve）。音效沒動（`poster_tear` 在呼叫端）。
- 新閘門 `design/check_transition_cover.mjs`（已加進 `package.json` 的 `build` 鏈，在 `check_car_timeline` 後面，另有 `check:transition`）：
  - 跑遊戲同一份幾何：11 種尺寸（1920×1080、1440×900、1280×960、1366×768、1024×576、800×450、400×225、2560×1080、390×844、320×568、844×390）× 一般／turbo；
  - 從 IN 到 IN＋HOLD 每 1 ms，畫面上 33×21 個取樣點都在布裡面，墨色底＝1；
  - 整段每 5 ms 沒有三角形翻面；
  - 掛上與拿掉時畫面上沒有布、沒有看得見的煙；換場前最後一個 60 fps 格沒有煙（它們在 IN 消失）。
  - 結果：`check_transition_cover OK — 11 sizes x normal/turbo, 6622 hold frames fully covered (cloth edges >= 7.0 % of the short side off screen), no folds, nothing on screen at mount / unmount`。
  - 反向：布縮回 1.0 → 21,368 個點沒蓋到 FAIL；飄動 ×6 → 有洞＋翻面 FAIL；`onblack` 改在 HOLD → FAIL；煙不淡 → FAIL（它抓到過一次真的：寬螢幕上煙在換場前還在畫面上，所以加了淡出）。舊的 1.12 也會過，只是邊只剩 1.4%。
- 離線圖（cv2 照同一份幾何貼圖、墨線、煙，**不是瀏覽器**）：`new-games/hairpin-heat/qa/1126j/transition_offline/sheet_1440x900.jpg`、`sheet_390x844.jpg`、兩張原尺寸。

### 四、小清理
- `static/assets/sprites/hairpinHeat/interim/road_tile.png`：先證明 0 引用：
  - `src`、`design` 腳本、`package.json`、`static` 的 json 裡，`interim/` 0 筆；
  - 所有 `road_tile` 都指 `fx/road_tile.png`（活的 WILD 路面）；
  - manifest 裡的「interim」只是人物靜態圖的備註。
  - 搬到 `new-games/hairpin-heat/_removed_from_app_1125/static/assets/sprites/hairpinHeat/interim/`，前後 md5 `98cab818…` 相同；空的 `interim/` 資料夾一起拿掉。
- 過時文件：`HANDOFF.md:7`（加刪除線＋11-26 更正）；`design/INTERIM.md` 第 17、19 列，以及 33–35 列（卡片人物、大獎人物、轉場）；`design/INHERITED.md` 商店圖、動作修正入口兩列。
- **沒改**：`INTERIM.md` 第 30 列「FG／SFG 不顯示任何人」現在也過時了（女車手 02:10 已匯出），留給做匯出的那一輪寫實測結果。

### 只能在瀏覽器判斷的（這輪一個畫面都沒看過）
1. 三張卡的人物：
   - 實際位置、大小、腳底對不對（尤其直式結算卡的頭和計數牌、橫式開場卡人物和卡片邊）；
   - 握拳有沒有落在「10」砸下；
   - 結算卡 `watch` 面向左（離開卡片那側，和靜態圖同向）看起來怪不怪；
   - 每一級換人時有沒有閃一格；
   - turbo、略過、自動。
2. 淡入淡出時人物有沒有透出被遮住的手腳：結算卡滑入（`posterIn` 0.15–0.45 s，和 FadeContainer 的 400 ms 淡入重疊）、大獎收尾（0.25 s）。這是 alpha 抵銷＋AlphaFilter 的做法第一次用在有祖先 alpha 的地方（`src`、`packages` 裡沒有任何 render group／`cacheAsTexture`，所以抵銷的算法成立）。開場卡收起時**不會**淡：`freeSpinIntroHide` 的 `stopNumberAnim()` 把 `animT` 設成 −1，她當下就拿掉（和原本的靜態圖一樣），卡片自己再淡出。
3. **兩個女車手**：側邊角色現在 FG 也有她，`featureSplashShow` 從來沒被設成 true，所以開場卡和結算卡時，她在側邊（被半透明黑幕壓暗）和卡片旁各一個。
   - 建議的修法（沒做，因為會改側邊角色的進場時序，要在瀏覽器驗）：
     - `FreeSpinIntro.svelte` 的 `freeSpinIntroUpdate` 把 `stateGame.featureSplashShow = false` 改成 `= isEntry`（hide 時已會清掉）；
     - 結算卡 show 時設 true，`bookEventHandlerMap.ts` `freeSpinEnd` 在換回主遊戲那行之後清掉（在結算卡關掉時就清的話，側邊的她會在轉場蓋上前淡回來一下）。
4. 轉場：
   - 布的飄動、墨線、煙的大小與疏密是不是 Stone 要的樣子（離線圖上煙是一整列五團，可能太整齊或太大）；
   - 實際 fps 下網格夠不夠細；
   - 和 `poster_tear` 音的對點。
5. 規則畫面：320 px 寬實際換行（`qa/1123e/tools/text_tour.mjs` 要瀏覽器）；阿拉伯文清單的 RTL 順序。
6. `CastSpine` 自己的 AlphaFilter 用預設 resolution 1（HiDPI 上淡入那 0.35 s 會略糊）；這輪沒動它，只記下。
7. 型別：五個 svelte 只用 compiler 單檔編譯過，**沒跑 svelte-check**；若有型別錯，Stone 的 `pnpm build` 會停在 `check:types`。
8. `CardCast` 用 pixi mesh 量站姿高（`cardCast.inkTop`）這條路沒實跑過；1330 是用 spine 算的（pixi 換成假的）。
9. 同一份 `SkeletonData` 同時建兩個 `CastSpine43`（側邊的她＋卡片上的她）從來沒跑過（程式上各有自己的 Skeleton／AnimationState，應該沒事）。

### 下一步
- Stone 整合時：上面 1–5；決定兩個女車手怎麼處理。
- 母語者：`qa/1126j/new_sentences_1126j.txt`。
- 數學若重跑：再跑一次 `rules_vs_books.cjs . --published`（wincap 那條路的 ×100／×200 例外要確認仍沒有 book 走到）。

## 1126L（2026-11-26）整合 QA 1126K 的修正——前端

（主線指派：QA `docs/handoff/hairpin_heat.md`「2026-11-26 — game-qa」、證據 `new-games/hairpin-heat/qa/1126k/`。改前備份 `new-games/hairpin-heat/qa/1126l/pre/`；**照指示沒開瀏覽器、沒跑 build／svelte-check**。主線先改過的：開場／結算卡時側邊女車手退場（`FreeSpinIntro` `featureSplashShow = isEntry`、`bookEventHandlerMap` `freeSpinEnd` 前設 true、換回主遊戲時清掉），女車手骨架重匯成 `aae93d51…`。）

**必修**
1. **大獎卡略過連跳**（`src/components/Win.svelte`）
   - `:81` `animate` 多一個 `skippable` 參數（預設 true）。
   - `:120-145` 重寫每一級的迴圈：先算出總額停在哪一級（`last`）；點擊略過時直接 `arrive(last)`，也就是直接出最後一級的卡、只響那一級的音效。原本剩下的每一級各演一格，SUPER 閃一格、SUPER／MEGA 的音效相隔 31 ms。
   - `:126` 每一級進場的 380 ms 撞擊、`:149` 0.25 s 收尾改成不可略過，所以跳過去的最後一級還是撞進來、淡出，不會一閃就沒。
   - `:148` 跳級後停 450 ms（原本 300 ms，要等撞擊演完）。
   - 驗：`qa/1126l/tools/skip_sim.mjs` 把 `Win.svelte` 裡真的迴圈抽出來、用虛擬時鐘跑：
     - MEGA 不點 → BIG 0 s／SUPER 3.0 s／MEGA 6.0 s（和原本一樣）；
     - BIG 時點 → BIG、0.8 s MEGA，沒有 SUPER；
     - SUPER 時點 → 點的那刻出 MEGA；
     - SUPER 為止、BIG 為止的獎都只出到該級。
2. **FG 結算卡星星在女車手前面**：`src/components/FreeSpinOutro.svelte:195` 的 `hhStar0` 加 `zIndex={-1}`。星星在總額落地才掛上、排在她後面加入；pixi 8.8.1 的 `addChild` 對 zIndex 不是 0 的子物件會要父層重排（`Container.mjs:295-297`、`sortMixin.mjs:44-52`），所以不管何時掛上都畫在她後面。註解同步。
3. **[219] 長金額**（不動 `packages/`；`InlineBetMenu.svelte`、`MummyBar.svelte` 的這幾段和 BountyBlade 一字不差，Bounty 自查的 [219] 只用一般金額跑過）
   - 下注選單（`src/components/ui/InlineBetMenu.svelte`）：
     - `:299` `overflow-wrap: anywhere` 改成 `white-space: nowrap`，數字裡不再斷行；
     - `:295` 字級改讀 `--amt-size`；
     - `:90` 新 `fitAmounts`：量最寬的金額，放不下時整張清單一起縮字（一個字級，最小 11 px），放在原本的墨跡置中之前，所以置中量的是縮完的字。
     - 400×225 一格約 150 px 寬，MX$1,000,000.00 約縮到 17 px。
   - 下注列（`src/components/ui/MummyBar.svelte`）：
     - `:283` 新 `stacked`：只在 pop-out S（tiny 橫式）而且有 WIN 時，若改成兩列（每列「標題＋金額」，金額 34×1.35）明顯比並排大（>1.15 倍），BALANCE、WIN 就排成兩列，`:941`／`:970` 兩組字都常駐、用 `visible` 切換，寬度一直量得到；一旦排成兩列就維持到這次贏分結束（WIN 數字跳動時不會來回切換）；
     - `:292-301` BET 框的金額如果會比左邊讀數還小，框就**往左長**：從 BAL_X 到框右緣這段由讀數和 BET 共用同一個縮放。框的右緣、上下箭頭、下注選單的位置（量的是框本身的範圍、靠右對齊）都不動；一般金額時框還是 164；
     - `:1050` 附近：BET 的標題與金額改成「不縮放的 Text 放在縮放的 Container 裡」。原本 `scale` 直接放在 Text 上，pixi 的 `text.width` 會含上一次的縮放，連續兩個長金額時會一次對、一次溢出（Bounty 也一樣）。
   - 估算（Saira 粗體近似字寬，**不是實測**）：
     - 400×225 只有 BALANCE＋BET MX$1,000,000.00：BET 字從 18 → 38 單位（約 4 → 9 px），BALANCE 56.7 → 44（約 13 → 10 px）；
     - 400×225 贏分後：BALANCE／WIN 30 → 34 單位，BET 18 → 36；
     - 1024 類：BET 字加倍，BALANCE 不變；
     - 一般金額（$1.00）：完全不變；
     - 所有情況都不重疊。
4. **FG／SFG 女車手的進場看不到**：`src/components/CastSpine.svelte:423` 收到 `enter` 時，如果蓋著**或人物沒顯示**（`props.visible` false：開場卡用 `featureSplashShow` 讓她退場，或側帶太窄）就先記著；`:491` 等到沒蓋、而且會顯示（按 START 收起開場卡）那一刻才播 `enter`，`cast_land` 也就會在看得到時響。沒有任何東西在等 `enter`，所以重播、續局不會卡；沒收到 `enter` 的 2.5 s 備援照舊（記著時不觸發）。註解同步。

**順手改**
5. `src/components/Win.svelte:176-178` 免費遊戲裡的大獎卡（BIG／SUPER／MEGA／MAX）都是女車手（`stateGame.gameType === 'freegame'`），主遊戲照舊（男／女／男）。`:308` 用 `scene.who`。
6. `src/game/bookEventHandlerMap.ts:527` wincap 結算卡 `winLevelSoundsPlay(winLevelData, { sting: !capped })`：MAX 卡已響過 MAX，結算卡不再響第二次（金幣循環照舊）。
7. **卡片上女車手的朝向**（`src/components/CardCast.svelte` 新 `facing` 屬性 `:56`、`:139-141`）：
   - **橫式改成面向卡片**：她站在卡片左邊（`x = -cardW*0.5 - w*0.12`），鏡像後就看向卡片中央。
     - 開場 `FreeSpinIntro.svelte:222`、結算 `FreeSpinOutro.svelte:120`。靜態傾斜**沒有**跟著翻號：試算翻成 +0.13 時，結算卡她的帽子右緣到她中心右邊約 0.16w，卡片左緣在 0.12w，帽子會有約 0.04w 進到卡片後面（卡片畫在她上面）；保留 −0.13 時離卡片邊約 0.12w。所以鏡像後她是微微往後仰，要不要改成往前傾＋把她往左挪，請 Stone 在瀏覽器看了再定。
     - 理由：她身上沒有字、沒有標誌（護目鏡、頭巾、皮帶扣、手套），骨架的墨跡以兩腳中點為軸左右對稱到 ±4 單位，鏡像不會移位；結算卡的 `watch` 前傾也就變成朝卡片。
   - **直式不變**（`:217`、`:114`）：她站在卡片正上方中間，鏡像不會讓她面向卡片，就照靜態圖的朝向。
   - 備用靜態圖用外層 Container 鏡像（pixi 的 width setter 會沿用目前縮放的正負號，負的 width 下次同步會翻回去）。
   - 側邊人物沒動。

**檢查（最後一行）**
- `check_undefined_refs` OK、`check_sprite_keys` 242 OK、`check_assets_exist` 245 OK、`check_social_words` OK、`check_car_timeline` OK、`check_transition_cover` OK（全部 exit 0）。
- 改過的 7 個 svelte（Win、FreeSpinOutro、FreeSpinIntro、CardCast、CastSpine、ui/InlineBetMenu、ui/MummyBar）用 svelte 5.20.5 compiler 單檔編譯：0 錯、0 警告。
- `tsc` `cardCast.ts` 0 錯。

**沒驗（要在瀏覽器看）**
- 全部：這輪沒有一個畫面。
- 下注列的實際字寬（我的數字是近似字寬估的）：BET 框往左長的樣子（金色框變寬）、兩列 BALANCE／WIN 會不會碰到下注列上下緣（兩列中心 ±25、金額 46 單位高，BET 框高 110）、`ui_center_audit`。
- 阿拉伯文時兩列的標題和金額順序（照原本的並排一樣沒有翻轉）。
- 女車手的進場：按 START 後 `enter` 從右邊滑進＋淡入，和開場卡 400 ms 淡出同時；續局、重播進 FG 的實際樣子。
- 卡上女車手鏡像後的光影方向、站在盤面左欄上的問題（QA H4，這輪沒動）。
- 大獎卡收尾 0.25 s 側邊人物透出（QA advisory，沒處理）。
- `svelte-check`：新的 `$derived.by` 和 `facing` 屬性沒經過型別檢查。

**下一步**
- QA：重跑 `qa/1126k/tools/allbooks.mjs` 的 megaWin 略過、bonus 結算、wincap；`selfcheck/amounts` 的 MXN／CAD 400×225、1024×576、425×812；FG 進場逐格。
- QA 1126K 其他 advisory 沒處理：買入的 GREEN FLAG 會聽牌、續局在 EXTRA LAP 盤丟 `duelSpin`、FG 結束時大獎音效重響（非 wincap 的那種）、H4 中獎動作超出盤框。

## 1126N（2026-11-26 下午）Stone 四點回饋：對決同倍數、開場人物慢、對決倍數看不清、賽車 < 對決——主線

Stone：「1.對決不要有一樣倍數的對決 2.開場不知道為什麼人物很慢才出現 3.對決的雙方倍數不夠明顯 加速時看不出來 4.理論上強度是一般賽車圖騰<對決」。

**1. 對決兩邊不會再同倍數**（`src/game/duelPick.ts`、`bookEventHandlerMap.ts` duelReel）
- 輸方倍數是前端自己抽的（book 只有贏方的）。抽表和主遊戲對決表同形（約一半 ×2），而主遊戲對決的贏方約 68% 是 ×2，所以約三分之一的對決是 ×2 對 ×2。
- `pickLoserMultiplier(random, winnerMultiplier)`：抽之前先把贏方的值從表裡拿掉，仍然只呼叫一次 `random()`，重播抽到的一樣。
- 驗：15 個贏方值各抽 2 萬次＋兩端（random 0／0.9999999）→ 0 次相同（`scratchpad/duel/pick_test.mjs`）。

**2. 開場人物慢**（`src/game/castRig43.ts` `preloadCast`、`LoadingScreen.svelte` onMount）
- 原因：骨架 cast.json（217 KB）＋圖集（665 KB）要等盤面出來、`CastSpine` 掛上才開始下載。量（開發版、按 START 後限速 5 Mbps／150 ms）：盤面 0.96 s → 人物掛上 1.95 s → 完整出現 2.21 s（盤面後 1.0／1.25 s）；平台走 CDN 會更久。不是 2.5 s 備援、也不是進場動作本身（enterGate 15 ms 內就放開）。
- 改：載入畫面一出現就先下載男車手、接著女車手（共用同一個快取；下載失敗就忘掉，讓人物自己再載一次）。
- 改後同條件：盤面 0.99 s → 掛上 1.07 s → 完整 1.35 s（盤面後 0.07／0.35 s，0.35 s 是原本的淡入）。

**3. 對決雙方倍數**（`src/components/DuelReel.svelte`）
- 原本：長條桂冠牌塞進半個輪寬，只有 28 單位高（1440×900 數字約 13 px），兩塊牌幾乎相連看起來像一條；turbo 整段 1.8 倍速，兩個倍數只停 0.44 s 就被起跑白閃蓋掉。
- 改：每台車頭上一塊小牌（車道寬 90%、0.44 格高、米白面＋墨邊＋內圈用自己車的顏色：紅車賽車紅、藍車賽車藍）；「×」縮成 0.62、數字吃寬度；兩塊牌用同一個縮放（×10 不會比旁邊的 ×4 小）；兩塊牌畫在框線與白閃上面（起跑白閃時也看得到）；贏方的牌在碰到下框線前淡掉。1440×900 數字約 24 px，直式 390 寬約 12 CSS px。
- turbo：從倍數牌砸下到起跑白閃這一段改用 1.25 倍速（其餘仍 1.8）：兩個倍數停 0.64 s（原 0.44 s，house-rules A7 的 0.6–0.8 倍）。**turbo 對決總長 2.95 → 約 3.15 s**（11-24 Stone 定的 2.95 s 因此多 0.2 s）；一般速度完全不變。
- 證據：`new-games/hairpin-heat/qa/1126k/burst/1440x900/n_duel_t_before`／`n_duel_t_after2`（turbo 逐格）、`390x844/n_duel_p_after`。

**4. 賽車 < 對決（math v2）**——Stone 問答選「對決變少變強」；數學細節在 SPEC 1.7 節。
- 數學：對決倍數從 ×5 起（`game_config.py` `DUEL_MIN`／`from_x5`／`MULT_VS_BASE`），對決展開每 30 手、平均 5.5×（原每 12 手、2.0×），賽車每 14 手、平均 4.19×（原 4.5×）。RTP 不變。
- 前端跟著改：
  - `featureRules.ts` 新增 `duelMultipliers`／`duelMultMin`。
  - `duelPick.ts` 輸方抽表改成 `MULT_VS_BASE` 的形狀（×5 起）。
  - `rulesText.ts`：16 語的對決段改用 `{duelMultMin}`，新增第 19 格「對決倍數只有這些值：{duelList}」，放在對決那一節第二段。
  - `config.ts` 由 ship.sh 同步。
  - `devBooks.json` 重產（舊版備份在 `scratchpad`，已無用）。
- QA 工具：
  - `qa/1123e/tools/rules_vs_books.cjs` 新增對決 ×5 檢查（拿舊牌本反向測試會抓到 7 個）。
  - `validate_copy.cjs` 認得新佔位字。
- 驗：
  - 16 語＋社交模式的對決段都有 ×5 和清單、沒有沒填的佔位字。
  - 開發版 turbo 對決：×15 對 ×9。
- ship.sh 用 SKIP_STUB=1 跑，之後另外重產 playtest 的 stub 資料（`build_playtest_stub_data.py` 現在是串流讀，18 秒、只留約 3,500 本；ship.sh 註解說它吃記憶體已過時）→ `dist/hairpinheat-playtest/stub-data.js` 是 v2 牌本。

**打包上傳（11-26 14:27）**：ship.sh（SKIP_STUB=1）exit 0：measure_published／feature flow／stakecli compliance 2★3★ PASS、build（svelte-check 0 錯）、all clean；preflight 0 FAIL、2 WARN（A5＝GoldText 陣列填色＋SpecialReveal 描邊框，都是 Bounty 繼承、v1 就有；A9＝src 註解裡的來源遊戲名，staged frontend 檢查 PASS）。計畫：數學傳 6 檔（base／bonus／buy_vs 的牌本＋權重表；buy_car、super_bonus 逐本相同沒傳）、前端換 bundle＋index.html＋version.json、刪舊 bundle。**PUBLISHED math v2＋front v2**，重新計畫 0 動作。紀錄 `new-games/hairpin-heat/qa/upload/upload_1126n_v2.log`。正式建置（playtest、4G 限速）量開場：人物檔在載入畫面時就下載完（14.9–15.3 s），盤面出現的第一格男車手已在。

**front v3（11-26 14:42）**：規則「倍數」那節原句「賽車、{duel} 與 {extra} 的倍數只有 ×2…×200」會讓人以為對決也有 ×2 → 16 語都拿掉 {duel}（第 17 格只講賽車與 EXTRA LAP，對決在自己那節列 ×5 起的清單）；法文改「voitures de course et {extra}」、韓文「레이싱카와」。validate_copy／rules_vs_books OK。ship（SKIP_STUB=1 SKIP_MATH_CHECKS=1）exit 0、preflight 0 FAIL；計畫只換 bundle／index.html／version.json；**PUBLISHED front v3**，重新計畫 0。
正式建置（playtest，v2 牌本）實玩：BASE 第 68159 本（同盤兩場對決 ×10、×6，付 16×）桌機／直式 × 一般／turbo 四種都跑到 end-round、餘額 1000−1+16＝1015、0 個 console 問題（`qa/1126n/prod/`、`qa/1126n/prod_duel.mjs`）。買對決走 hook 沒進得去（`__HM_BETMODE__` 設了但 play 仍送 BASE）→ 三位數牌用 `__HM_EMIT__` 直接放 ×200 對 ×100、×100 對 ×75（turbo）、×25 對 ×200，桌機與直式都放得下（`qa/1126n/prod/plate3_*`）。之前 burst.mjs 同一手第二場對決的 burst 會卡住，是工具問題（正式建置同一本兩場都跑完）。
沒驗：pop-out S 尺寸、FG 進場女車手（這輪沒動她的程式，但 preload 改了載入順序）、官方 self-check 與 social audit 沒重跑、SDK `rgs_verification` 沒跑（stakecli compliance 2★3★ PASS）。新倍數牌是程式畫的（其他牌都是手繪圖），要不要開手繪小牌單待 Stone 決定。

## 1127（2026-11-27）退件「Poor animations」→ 兩位車手手繪大獎動作——主線

**退件**：11-26 22:30 送審 front v3／math v2，11-27 回來只有「Poor animations」標籤（3 位評審，看不到分數、沒評語；11-30 00:26 起才能重送）。

**診斷**（`new-games/hairpin-heat/qa/review-1127/診斷_1127.jpg`，打包 v3 對打包 Bounty v16〔過 2★〕同類時刻、110 ms 拍；工具 `qa/review-1127/tools/film.mjs`、`hitch.mjs`、`cast_freq.py`）：
1. 車手大獎反應只是拳頭到腰（骨架 win_big；需求單本來就規定扠腰手不離腰、另一手不過肩），側邊、FS 開場／結算卡、大獎畫面全用它。Bounty 是手繪 14 張（浪人拔刀、女忍擲苦無）。
2. 賽車一格大、開下去約 0.35 s 又被煙蓋（Bounty 連擲是整輪高人物＋飛刀打中多格）。
3. 對決兩台小車並排（直式約 10 px 寬）；Bounty 是兩個整輪高人物對砍。
4. 最常見的小獎（每 4–5 手）亮格暗格都是淺色、線細淡；Bounty 深底＋金框金線。
- 不算差距：大獎畫面人物兩款都幾乎不動；額外一圈牌兩款差不多。不是掉幀：打包版冷啟動、CPU×4 最長停 83 ms。
- 數學算的人物動作頻率（math v2 base）：65.5% 沒中只待機、22.1% 小獎點頭、7.4% 大反應（賽車／對決中獎或 ≥10×）。
- **Stone 11-27 只選①、手繪逐格**（②③④不修）。

**做法**（美術 `new-games/hairpin-heat/art/2026-11-27-big-reactions/`，照 frame-animation.md／Bounty 11-15）：
- 生圖單 `build_order.py`（每張兩個姿勢、8 個關鍵姿勢；第 2 張起帶第 1 張當參考），`codex_imagegen.py` 直接叫 Codex；補間 14＋2 張（`inb/`、`inb2/`、`inb3/`）。
- 男車手：摘帽→高舉→往左往右揮兩下→戴回（14 張、18 步、1.52 s）。女車手：背後抽方格旗→高舉→往外側揮兩下→塞回背後（12 張、18 步、1.42 s）。
  - 女車手原本往盤面那側揮（r5），側邊遮罩在盤框切掉旗面只剩棍子 → 改成只在頭頂朝上與外側之間揮（`m_r4_r6`）；結尾原本旗子在最後一張憑空消失 → 補 `m_r7_r2`，再倒播開頭兩張（手從背後回來）。
- `build_frames.py`：第 1 張和最後一張用骨架自己的靜止圖；比例用靴子外緣距離（每張生成圖兩個姿勢同一比例；女車手中間兩張被畫小 11%）；對色到靜止圖色票；清洋紅與粉紅口袋（下巴和肩之間的去背殘塊）。`export_atlas.py` 出 `static/assets/sprites/hairpinHeat/castbig/{driver,rival}_win_big.{json,webp}`（0.75 倍，11.1／11.6 MB GPU）。
- **踩到的坑**：引用 `2026-11-23-symbol-frames/process.py` 的對色函式時，那支是腳本、import 會把圖騰逐格整套重跑（只寫它自己的 work/）。重新匯出 48 張和遊戲檔逐像素相同，遊戲沒受影響；函式已抄進 `clean.py`。

**程式**：
- `game/castBigTimeline.ts`：登記兩張圖集（`sequence` 播放順序、`holds`、`peakS` 高點時間）；新增 `castBigSequence`（揮手兩張來回播不必重複打包）。
- `components/CastSpine.svelte`：照播放順序播；`place: 'clip'` 的手繪最高點只對真的天花板（`topLimit`）算。
- `components/Cast.svelte`：直式的 `topLimit` 設為盤框底（女車手舉旗不蓋盤面，直式她因此小約 15%）。
- `components/CardCast.svelte`：卡片人物也能播手繪動作（同一張圖集與對位）；`again` 秒數後再播一次；動作中再收到 win_big 不從頭重來。
- `Win.svelte`（大獎畫面 `again 0.9`）、`FreeSpinIntro.svelte`（`again 1.4`；開場卡數字砸下對到 `peakS`）、`FreeSpinOutro.svelte`（`again 1.4`）。
- `game/assets.ts`：`hhCastBigDriver`／`hhCastBigRival`（preload）。

**驗**（開發版）：`qa/review-1127/castcheck/`（`cast_check.mjs`、`cast_sheet.py`）1920×1080／1280×800／1024×768／390×844 兩位都播完、骨架↔手繪切換位移 0 px（男車手原本 1 px，`fit {dx 8, dy -2}` 修正）；直式舉帽舉旗都在盤框下；`cardcheck/`（`card_check.mjs`）大獎畫面、FS 開場卡、結算卡都播到手繪；每張手繪圖單一連通、亮邊 ≤3 px（深色底看過）。審核影片 `art/2026-11-27-big-reactions/review/big_reactions_1127.mp4`。

**打包上傳（11-27）**：v3 前端備份 `_upload_backups/HairpinHeat-frontend-v3-20261127`；ship.sh（SKIP_STUB=1 SKIP_MATH_CHECKS=1）exit 0、all clean；preflight 0 FAIL／2 WARN（A5 GoldText 陣列填色＋SpecialReveal 描邊框、A9 src 註解裡的來源名，都和 v3 相同）。開發版 6 類 20 局（一般＋turbo）全跑完、WIN 對、0 問題（`qa/review-1127/ab/`）。打包版重拍和 v3 並排 `qa/review-1127/對照_v3_v4.jpg`。上傳計畫 7 檔（bundle、index、version、castbig 4 檔）刪 1 檔，**PUBLISHED front v4**（math v2 不變），重新計畫 0。未重送審（11-30 00:26 起，Stone 送）。
直式 FS 開場／結算卡與大獎畫面（開發版 `qa/review-1127/cardcheck/390x844/`）：旗子、帽子不碰計數牌與金額框，大獎畫面重播有作用。沒驗：真手機、turbo 下卡片重播的觀感。

**front v5（11-27 下午）——女車手低揮旗版**：v4 在直式免費（盤框底）與超級免費橫式（圈數條）把女車手縮小約 16% 讓高舉的旗子放得下；Stone 問答選「補畫低揮旗版」＝大小回 v3、那兩處改播旗子在身體前面揮、不高過頭巾。
- 美術：`art/2026-11-27-big-reactions/k9-rival-flaglow-4to5.txt`（`delivery_low/` 選 a）＋補間 `inb4/`（r3→L4 a、L4→L5 b、L5→r7 a）；同一張女車手圖集多 5 張（17 張、16.9 MB GPU）。低版每張不高於站姿（最高 0.99 倍）。
- 程式：`castBigTimeline.ts` `low`（自己的播放順序與 holds）；`CastSpine.svelte` 先照 v3 只用骨架算大小，高舉版放不下天花板時改播 `low`（有 low 的才這樣；男車手只高 1.2%，沒做低版）。卡片仍播高舉版。
- 驗（開發版 `castcheck/`）：直式免費 148 px、超級免費 1920 636 px、1280×720 354 px（v4：127／544／305），三處都播 12–16 號；一般免費橫式仍高舉。bonus／superSlash1 牌局 6 局跑完 0 問題。打包版重拍 `qa/review-1127/對照_v3_v5_女車手.jpg`。
- v4 前端備份 `_upload_backups/HairpinHeat-frontend-v4-20261127`；ship exit 0、preflight 0 FAIL／2 WARN（同前）；上傳 5 檔刪 1，**PUBLISHED front v5**，重新計畫 0。未重送審。

**front v6（11-27 傍晚）——顧問複核後兩個修正**：
- 手繪大反應時骨架停在 idle（隱藏），原本 win_big 裡 `pump` 事件觸發的拍擊＋喊聲（cast_pump）不響了 → `CastSpine.svelte` 在播到 `peakS`（高點）時自己送一次 `soundCue`。
- 動作中再收到 winBig 原本「從頭重來」（從舉帽中途跳回站姿；turbo 免費遊戲約 1 秒一手會碰到）→ 改成讓它演完（同一次慶祝）。
- 驗（開發版 `qa/review-1127/cuetest/cue_test.json`）：winBig 單獨／中途 watch＋watchEnd／中途 watch 結束後才 watchEnd／中途 winSmall／中途再 winBig／中途 enter，六種都回到 idle、手繪圖隱藏，每次大反應一聲 cast_pump；baseCar1／bigWin／bonus 8 局跑完 0 問題。
- 大獎畫面 1920 上手繪圖（圖集 0.75 倍、放大約 1.5 倍）比骨架稍軟；改 1.0 倍 GPU 會從約 28 MB 變約 50 MB，先不改。
- v5 前端備份 `_upload_backups/HairpinHeat-frontend-v5-20261127`；ship exit 0、preflight 0 FAIL／2 WARN（同前）；上傳 3 檔刪 1，**PUBLISHED front v6**，重新計畫 0。未重送審。
- 上面「1127」節裡「12 張」「女車手直式小約 15%」是 v4 的描述，已被 v5（17 張、大小回 v3）取代。
沒驗：真手機、turbo 下的觀感、多出約 28 MB 預載 GPU 紋理對手機記憶體的影響；男車手直式比 v3 小約 1%（舉帽高出 1.2%，沒有低版）。

**front v7（11-27 晚）——Stone 問「遊戲裡面夠順嗎」**：
- 量法（`qa/review-1127/tools/step_size.py`、`smooth/step_size.json`）：每次換圖畫面變動的比例，Hairpin 男 0.51／女高舉 0.50／女低揮 0.35，介於過審 Bounty 浪人 0.35 與女忍 0.56 之間；不動的腿部線條抖動也在 Bounty 範圍內（0.18–0.33 對 0.23–0.35）。
- 遊戲內逐格 60 fps 錄影（`cast_check.mjs --every=1`）找到兩處跳動：男車手最後一張手繪（膝蓋微彎）切回骨架站姿時頭一格往上跳約 18 px、表情瞬換，開頭手臂一張就從垂下到摸帽；女車手最後一張手還握旗棍，下一格站姿旗棍消失。
- 修：補 3 張中間張（`art/.../inb5/`：男車手開頭 1／結尾 1、女車手空手從背後回來 1），結尾幾張以腳底為基準垂直拉高 1–2.6%（`export_atlas.py` `STRETCH`，原圖在 `frames/<who>/_orig/`；生圖的中間張一直把膝蓋畫彎、站不直）。男車手 16 張 20 步 1.6 s、女車手 18 張 18 步 1.45 s。收尾頭頂高度每格 2–4 px（原本一格 18 px）。
- 影片 `qa/review-1127/smooth/遊戲內逐格_修正前後_1127.mp4`（v6 與修正後並排，實速三次＋0.5 倍）。
- v6 前端備份 `_upload_backups/HairpinHeat-frontend-v6-20261127`；ship exit 0、preflight 0 FAIL／2 WARN（同前）；打包版賽車中獎重拍 OK；上傳 7 檔刪 1，**PUBLISHED front v7**，重新計畫 0。GPU：男 16.4 MB＋女 16.9 MB。

## 1201（2026-12-01）打擊感：對決定格＋震動（採用，PUBLISHED front v8）；車手最高點拉伸試過不採用

**起因**：Stone 問 patch-gg/pixelfx 有沒有用；結論是特效本身像素風不合，但它的「預備 → 1–2 格白閃 → 擊中定格 0.14–0.2 s（全部停）＋震動 → 收招」值得試。Stone「試試看」。

**改了什麼**（強度全在 `game/hitFeel.ts`；`HIT_FEEL_OFF`＝v7 原樣。試做時預設關；Stone 採用後 `hitFeel()` 的底已改成 `HIT_FEEL_ON`，開發版網址加 `?hitfeel=0` 是改前，正式建置忽略這個開關）：
- `DuelReel.svelte`：分勝負（`tDecide`）後 0.05 s（`duelStopAfter`：剛好在分勝負那一格兩車還並排、看不出誰贏；0.05 s 後輸方第一團煙出來）對決時鐘停 0.14 s（turbo 0.10 s，A7）。切換白閃 0.55 → 0.8（從分勝負起 3 格）；輪內震動從定格開始算、用牆上時間（定格中照樣震），震幅 ×2.2（原本 4.5 單位在 1440 桌機只有約 3 px；現在第一下約 7.5 px，定格放開時已歸零；`__HM_DUELLOG__` 記錄每格的時鐘與位移）。方格旗等定格放開才揮（比原本晚約 0.19 s 出現），收的時間跟著結果牌（結果牌後 0.4 s）。贏方倍數牌砸下時盤框依倍數等級震（同賽車倍數牌 `CAR_STAGE.plate.shake`；×5–9 不震、×10 起 0.3）。
- 總長：一般 +0.14 s（5.28 → 5.43 s 舞台時間），turbo +0.10 s（3.13 → 3.23 s）。SPEC 第 2 節的總長還沒改（等 Stone 決定）。
- `CastSpine.svelte`：手繪大反應播到 `peakS`（帽子／旗子舉到最高那張）時，以腳底為基準往上拉長 2.5%（寬度不動），0.16 s 回到 1.0；上方有天花板時只用剩下的空間（直式等於 0）；低揮旗版不拉。第一張和最後一張永遠 1.0。**原尺寸幾乎看不出來**（逐格相減才找得到），卡片人物（`CardCast`）沒加。
- `BoardFrame.svelte`：盤框震動在錄影工具用逐格時鐘時也跟著逐格（只在 `__HM_STAGE_CLOCK__` 有設時）。

**驗**（`new-games/hairpin-heat/qa/1201-hitfeel/`）：`tools/stage_cdp.mjs --burst --step=1`（60 fps 逐格；`--hitfeel=0` 改前、`--after=` 試定格位置）桌機一般／turbo、直式 390×844 各改前改後，WIN 對、0 問題；分勝負三種位置對照 `duel_decision_3way.jpg`；車手 `tools/cast_check.mjs --frame=` 同一裁切改前改後、`cast_peak_sheet2.jpg`。影片 `對決定格_改前改後_1201.mp4`（實速＋放慢 4 倍，桌機／turbo／直式）、`車手拉伸_改前改後_1201.mp4`。改動前的檔案備份在 `qa/1201-hitfeel/pre/src/`。型別檢查 0 錯誤。
實速（開 `?hitfeel=1`）：baseDuelTwo、buyDuel（×25＋×10）、megaWin 一般＋turbo 都跑完、WIN 對、0 問題；每個對決 5.43 s／turbo 3.25 s。
沒驗：打包版、真手機、聲音（定格時沒加音效；切換聲 sword_cut 在分勝負前 0.1 s，沒動）。

**Stone 12-01 問答**：對決定格「採用，打包上傳發布」；車手拉伸「不採用」（`CastSpine.svelte` 已還原成備份＝v7，`hitFeel.ts` 拿掉 cast 欄位）；還沒重送審。原始碼現在預設＝採用（`?hitfeel=0` 才是改前）。SPEC 第 2 節已補 12-01 總長。
**打包上傳（12-01 16:05–16:25）**：起先 `ship.sh` 開頭的 Claude 動畫複查關卡擋下（審查工具 12-01 被另一個對話改成第二版，11-28 的舊格式紀錄失效；人物來源檔都沒變），Stone 選等那邊改完。Stone 說「應該好了」後：`pipeline.py after-render hairpin-heat`（第二版，報告 `qc-hub/claude-review/reports/hairpin-heat/20261201-160532-d2a2cb/`，17 段、約 US$1.41）**0 個待確認**、13 條風格建議（不擋）、gate ok。`SKIP_STUB=1 SKIP_MATH_CHECKS=1 ./design/ship.sh` exit 0、all clean（RTP 五種 0.9603–0.9608）；preflight 0 FAIL／2 WARN（A5、A9，同 v3–v7）、A15／A16 PASS。打包檔裡 `duelStop:.14,duelStopTurbo:.1,duelStopAfter:.05,duelFlash:.8,duelShake:2.2`，`?hitfeel` 開關編成 `()=>null`。打包版 playtest 實拍（`qa/1201-hitfeel/film_v8/`，`review-1127/tools/film.mjs --beats=duel,duelBig --gap=40`）：1440×900 一般／turbo、390×844，duelReel→winInfo 一般 5.43 s、turbo 3.25 s，problems []；分勝負白閃後兩車停住約 0.14 s（輪子照晃）再走。（turbo 那輪的 duelBig 跑成一般速度：拍攝工具等 6 s 後按「最上面的按鈕」可能按到 turbo，和這次改動無關，沒追。）`qa/upload/upload_publish.py --only front` → **PUBLISHED front v8**（math v2 不變），紀錄 `qa/upload/upload_1201_v8.log`。v7 備份 `_upload_backups/HairpinHeat-frontend-v7-20261201`。未重送審。

## 1202 對照 Bounty 稽核（只看沒改）

- 報告 `new-games/hairpin-heat/qa/1202-vs-bounty/REPORT.md`：打包 v8 對線上 Bounty v16，從點進去拍到結算（20 Mbps 同限速、1920／390 全流程、30 手自然遊玩、另兩種比例版面）。工具在同資料夾 `tools/`。
- 比 Bounty 差 7 項（主特色一格車、對決小車、小獎淺色、盤面跟背景分不開、FG 卡、額外一圈小藍車、WILD 沒逐格），領先：大獎畫面人物會揮、對決定格。
- Stone 12-02 問答：四組都要修（特色整輪化、小獎＋盤面配色、日常人物＋開場＋FG 卡、WILD 逐格）。賽車只鋪落點以下，Stone 選 **A 數學不動**（整輪只當舞台，WILD 照 v2 落點以下）。
- 這棵樹和線上 Bounty 共用：改動只能在 `apps/HairpinHeat`，不動 packages。
- **盤面配色 B（12-02 Stone 問答）**：`src/game/boardLook.ts`（DEFAULT_LOOK=b；開發版 `?board=v8|a|b`）、`SymbolSprite.svelte`（壓暗參數讀 DIM_LOOK）、`SymbolCard.svelte`（b 用 cards_dark）、`BoardFrame.svelte`（b 盤底 tint＋backing；a/b 中獎時盤底遮罩 Tween 0.14 s）、`assetsBounty.ts`（bbCard*Dark 六張）。深色卡由 `new-games/hairpin-heat/art/2026-12-02-board-look/recolor_cards.py` 從原卡換填色（金框墨線不動；H2 酒紅，原本的深棕把棕色方向盤吃掉，見 h2_bg_options.jpg）。驗證：`qa/1202-vs-bounty/tools/board_look.mjs`、`look_states.mjs`，圖 `out/look_*.jpg`；svelte-check 0 錯。未打包上傳。v8 的淺色卡還在 preload（開發版對照用），定版打包前決定要不要拿掉。
- **整輪化方向（12-02 Stone 問答：混合）**：主特色大車／對決人物上下對峙／額外一圈女車手揮旗。示意圖 `new-games/hairpin-heat/qa/1202-vs-bounty/out/decide_fullreel_*.jpg`。接下來：
  1. 大車：從 `new-games/hairpin-heat/art/2026-11-23-car-frames-r2/` 原圖重匯出約 1.8 倍輪寬的逐格（遊戲裡現在的圖集一格只有 313 px，放大會糊）；`CarRun.svelte` 落地時整輪先變路面舞台、大車＋速度線、落地停頓與震動、倍數砸下停頓；WILD 仍只鋪落點以下。
  2. 對決：`DuelReel.svelte` 上半男車手、下半女車手（現有 win_big 第 00 張站姿當對峙），白閃後贏方整輪＋舉帽／揮旗（現有手繪），輸方要新畫反應逐格（生圖單，先定動作再定姿勢），保留 v8 定格與「白閃前看不出誰贏」。
  3. 額外一圈：女車手整輪揮旗（現有 rival_win_big 08 一段）＋終點布條。
  4. 之後才做 WILD 逐格、FG 卡題材化、日常人物、開場卡（依賴整輪化定案）。
  - 盤面配色 B 已在開發版；這批全部做完才一起打包上傳（不發半套）。
- **整輪化做完（12-02，開發版，未打包上傳）**：
  - 主特色大車：`carTimeline.ts` CAR_BIG（1.75 倍、成長 0.2 s 超衝、落地定格 0.09 s＋框震 0.7、倍數牌定格 0.1 s、turbo 定格 ×0.65、速度線）、`CarRun.svelte`（整輪舞台＝路面磚 1..5 列、tint 0x8a8f99，倍數牌後淡出；上排落點的車往下挪讓車尾貼盤頂；WILD 仍只鋪落點以下）。開發版 `?bigcar=0` 對照。
  - 對決人物：`duelTimeline.ts` DUEL_PEOPLE、`DuelReel.svelte`（上半男車手紅底、下半女車手藍底，站姿偏左讓倍數牌在右上；分勝負後輸方播手繪輸了反應 castbig/<who>_lose（一驚→洩氣），0.75 s 後變灰退出，贏方 castbig 大動作、放大到整輪 0.84 高並再演一次，結尾淡回 WILD 路面）；時鐘、定格、白閃、旗、結果倍數牌不變。`?duel=cars` 對照。
  - 額外一圈人物：`slashTimeline.ts` SLASH_PEOPLE、`SlashReel.svelte`（FG＝女車手整輪 0.84 高，揮旗最高點對準衝線，倍數牌前淡出）。`?lap=car` 對照。
  - 人物縮放一律用站姿那張的高度（舉手那幾張比較高，逐張算會縮小）。
  - 輸方圖：`new-games/hairpin-heat/art/2026-12-02-duel-lose/`（build_order.py → codex_imagegen 兩輪、各挑 a，picks.txt；build_frames.py 切圖對位對色、男車手用身高定比例；匯出 castbig/{driver,rival}_lose，匯出時自動跑了 Claude 複查）。
  - 驗證：svelte-check 0 錯；開發版桌機／直式實拍（`qa/1202-vs-bounty/out/`：bigcar_*.jpg、duelp_*.jpg、duel_lose_strip.jpg、duel_driverwins_strip.jpg、slashp.jpg、fullreel_390.jpg），turbo 三種跑完 0 問題；改前改後影片 out/{car,duel,duel2,lap}_before_after_1202.mp4。
  - 還沒做：WILD 逐格、FG 卡題材化、日常人物＋開場卡；打包上傳等這批做完。
  - 補（12-02 顧問檢查後）：整輪人物比一輪寬（0.84×735 高時約 246＞224），對決／額外一圈的裁切左右各放寬 0.3 輪（人物可超出到鄰輪，其餘畫面仍是輪寬）；規則第 3 段（{duel}）16 語從「紅車藍車並排賽跑、每台車亮倍數」改成「兩位車手上下對峙、每位車手亮倍數」（改前備份在 scratchpad，不在 repo），`design/check_social_words.mjs` OK；補拍 baseCar1（最底一格）、baseCarTwo、buyCar、baseDuelTwo（男車手贏）都正常；輸方圖集白／紅／藍底 0 洋紅殘邊。
  - **還沒驗**：音效（對決與額外一圈仍播賽車錄音 sword_draw／sword_cut／duel_fall／door_slide／slash_startle 等檔，現在畫面是人物，要用耳朵聽）；FG 盤面在深色 B 下的完整一場；真手機；打包前要重跑 Claude 動畫複查（atlas 匯出時 rival 那次重用舊報告，A16 可能判過期）；改前改後影片左邊「改前 v8」其實也是深色盤面 B（只切換特色時刻）。
- **其餘三組（12-02，開發版）**：
  - WILD 逐格：`game/wildPennant.ts`（方格小旗從 WILD 字後面彈出、右甩、左甩、捲圈、縮回，6 張 0.5 s），CarRun 鋪成 WILD 那刻＋那格中獎時演、DuelReel／SlashReel 在 WILD 字出現時由上往下依序演；圖 `static/assets/sprites/hairpinHeat/symbolFrames/wild_pennant_2..7.webp`（`new-games/hairpin-heat/art/2026-12-02-wild-flag/`：build_order.py → codex 兩輪各挑 a → process.py 以字為準對位、只取字上緣以上的旗桿旗面）。
  - FG 卡題材化：`FreeSpinAnimation.svelte` 新增 `art`（pitboard／wreath／panel），開場與加局＝維修區告示板（粉筆色字、金色次數、不吊繩），結算＝桂冠獎盃頒獎牌；圖 `hud/fs_pit_board.png`、`hud/fs_winner_wreath.png`（`art/2026-12-02-fg-cards/`）；書寫區比例量自圖檔，子元件版面沿用舊比例。
  - 日常人物：`bookEventHandlerMap.ts` reveal 每手開轉 cue('watch')（人物轉頭探身看盤面），沒中且沒有特色就 watchEnd；中獎照舊由 winSmall／winBig 接手。幅度小（原尺寸看得出轉頭），量測 out/cast_watch_native.jpg。
  - 開場卡：`ui/IntroFeatures.svelte` 大螢幕橫式可放大到 1.5 倍（不超過畫面寬 62%），說明卡圖示錯開節奏上下浮動（prefers-reduced-motion 關）。
  - 驗證：svelte-check 0 錯；開發版 1920／390 實拍 out/cards_check.jpg、cards_390.jpg、pennant_game.jpg、cast_watch_native.jpg。
- **12-02 PUBLISHED front v9**（math v2 不變，未送審）：Claude 複查 after-render（側邊人物全部沿用同版證據；對決輸方圖不在它的範圍，另在白／紅／藍底查過 0 洋紅）、gate ok、ship.sh exit 0、preflight 0 FAIL／2 WARN（A5、A9 同 v3–v8）、上傳對 v7 備份 +21／~2／−3、scratch 391、`qa/upload/upload_1202_v9.log`。打包版實跑 `qa/1202-vs-bounty/film_v9/`、`out/v9_packaged_check.jpg`（大車、對決、FG 卡，0 問題）。沒驗：音效（對決／額外一圈仍是賽車錄音）、真手機、官方 self-check（送審前要跑）。

## 1202 夜：開場人物慢出來（front v10）

Stone：「有時候開場進去後人物會很慢才出來」。量測 `new-games/hairpin-heat/qa/1202-cast-late/`（`tools/quick_entry.mjs`，打包版、限速、開場卡一能點就點）。
- **原因 1**：開場卡（`ui/IntroFeatures.svelte`）只等 `stateApp.loaded`，不等車手。11-26 的 `preloadCast` 掛在 pixi 載入畫面，實際 1.84 s 才開始抓（卡片 0.9 s 就出來）；快點過去時車手圖集和點擊後才開始的音效等約 10 MB 搶網路 → 20 Mbps 盤面 2.04 s、車手 5.6 s 才出來。11-26「人物檔在載入畫面時就下載完」只在測試者停在卡片上時成立。
  - 修：卡片 onMount 就 `loadCast('driver')`（0.87 s 開始抓），TAP TO CONTINUE 等車手到（失敗不擋，12 s 逾時照舊放行）。快點時盤面晚約 0.6–1.4 s，但第一格就有車手（out/a20.jpg、a390.jpg）。
- **原因 2**：車手還沒載完玩家就轉，`enter` 被 `watch` 蓋掉，載完後要等 NO_ENTER_FALLBACK 2.5 s 才現身。
  - 修：`CastSpine.svelte` 載完時若期間有非 enter 的提示，先進場再播最新的。延遲車手 16 s＋馬上轉：改前檔案到後 2.6 s 才出現（out/bd.jpg），改後 0.35 s 滑進（out/ad.jpg）。
- 買免費遊戲：女車手、男車手回場正常（out/fg_in.jpg、fg_out.jpg），problems []。
- after-render 複查全部「逐格相同沿用」（reports/hairpin-heat/20261202-195419-85ee7b）；ship all clean；preflight 0 FAIL／2 WARN（A5、A9 同 v3–v9）。**PUBLISHED front v10**（math v2），紀錄 `qa/upload/upload_1202_v10.log`；未送審。

## 1203 退件「Low quality assets ×2、Poor animations ×2、Poor bet UI bar」→ 中獎動畫重做、程式畫框換手繪、下注列儀表板、卡片方格暗紋（主線）

**退件**：審的是 front v10／math v2（平台 get_conversation：frontVersion 10、locked，12-06 13:44 台灣後才能重送）。評語只有一則：「The line and symbol win animations lack polish.」。診斷 `new-games/hairpin-heat/qa/review-1203/診斷_1203.jpg`（打包 v10 慢動作實拍，`tools/film_prod.mjs`：頁面時鐘放慢 4 倍再 screencast）。Stone 12-03 問答四題全選推薦：中獎整套重做＋賽車主題、小圖手繪逐格、下注列重畫成手繪儀表板、程式畫框全換＋卡片加質感（之後看示意選 A 方格暗紋）。

**v10 看到的**：中獎格是深色卡上一層暖光＋金色洗色（土灰）、程式畫的細金框＋兩顆光點；`Board.svelte` 每經過一輪就把 `winningCells` 換成那一輪的格子，所以前面的中獎格演完 970 ms 就被當成沒中而變暗，最後一輪演完整盤才一次亮回來，線和金額牌留在亮盤上約 1.5 秒；四條線都是金／米白分不出來；金額牌壓在最後一個中獎圖騰上；A K Q J 沒有自己的中獎動作（最常見的中獎）；下注列平塗藍條＋素灰圓點、BET 框程式畫、下方一條白短線像錯誤。

**改了什麼**（節奏不動：`winLinesShow` 的 await 長度與 v10 相同）：
- `game/winShow.svelte.ts`（新）＋`WinLines.svelte`＋`Board.svelte`＋`SymbolWinAnim.svelte`：一次中獎的所有格子先登記，跑車經過才點亮，**全部格子同一刻放開**（第一格的 970 ms 與最後一格的 760 ms 取晚者），220 ms 緩回；線與金額牌跟著淡出；hide 與 show 結束都清掉登記（之後的 Scatter 慶祝不會誤用）。`Board` 的 show 模式改成「加入」winningCells 而不是取代。`utils.ts` 閒置重演不再在每一輪結尾 hide（會把放開切斷）。
- 中獎格：深色卡保留（亮色卡版試過像平的醒目框，`LIT_CARD=false`）＋**卡片自己的金框重新上色**（`hud/win_frame.png`，`new-games/hairpin-heat/art/2026-12-03-review-fix/tools/build_win_frame.py`）＋**漫畫放射光**（`fx/win_burst.png`，畫在卡片上、圖騰下，640 ms 開完淡掉）＋角落漫畫星星輪流閃（`fx/star_0.png`）＋蹲 0.9→彈 1.3→停 1.12、白閃；6–8 格 ×0.8、9 格以上 ×0.65。圖層用固定 zIndex（條件區塊晚掛載會排到最上層，第一版放射光蓋到圖騰）。
- 線：`WinRope.svelte`（新）pixi MeshRope＋手繪米白緞帶紋理（`hud/line_ribbon.png`）依線上色；顏色改賽車色組（紅、藍、金、綠松、橘、天藍、綠、玫瑰、米白），相鄰線號不同色相。跑點改成**側面小賽車**（`fx/runner_car.png`，沿線轉向、輕彈），線在車後長出來。胎痕版紋理試過太花，拿掉。
- 金額牌：放在「線上中獎段之後第一個沒有任何線付錢的格子」，沒有就放最後一格那一輪最近的空格，再沒有才放最後一格下緣（夾在盤內）。全部測試牌本離線掃（`qa/review-1203/tools/plate_scan.py`）：壓到中獎格中心的牌 v10 89.5 %／94.8 % → 0 %（少於 9 格中獎的盤面）／14 %（9 格以上）。
- A K Q J：**手繪中獎逐格**（生圖單 `art/2026-12-03-review-fix/`，`tools/process_letters.py` 以每張寬圖自己的靜止張定比例與腳底錨點、照圖塊分欄、對色），`symbolFrames/L1..L4_f2..f7.webp`，`symbolFrameAct.ts` `WIN_ONLY_ACTS`（只在中獎播，待機與落地仍是程式動作），`symbolWinMotion.ts` 小圖的程式動作改成等手繪動作演完（640 ms）才開始。
- 賽車路面 WILD 格（CarRun）：中獎時也加金框＋放射光，且在跑車經過時才亮（v10 的 winningCells 一開始就讓整條路面閃）。
- 程式畫框換手繪零件（house-rules D8）：對決車手倍數牌＝畫好的金額吊牌把金邊改成紅／藍（`hud/lane_plate_red|blue.png`，`tools/build_d8_parts.py`）九宮格；對決與額外一圈的輪框、`SpecialReveal` 預中框＝`win_frame.png` 九宮格／脈動＋放射光；封頂總額牌＝`hud/amount_plate.png`；`GoldText` 陣列填色改單色（畫面不變）。`check_review_tags.py` 0 FAIL／0 WARN（v3 起的 A5、A9 兩個 WARN 一併清掉）。
- 下注列（`MummyBar.svelte`、`mummyBarGeometry.ts`）：面板換成烤漆藍儀表板＋鍍鉻飾條與螺絲（`hud/bar_plate.png`，v10 版在 `art/2026-12-03-review-fix/replaced/`，九宮格左右 175）；BET 框＝鍍鉻視窗九宮格（`hud/bet_window.png`），拿掉下方白色等級條；上下鍵＝米白鍵帽（`hud/step_up|down.png`，52 單位，hover 變暖、按下縮小）；選單與餘額右移 16 單位避開螺絲。
- 卡片：`cards_dark/` 換成同色方格暗紋（`tools/card_texture.py` 的 a；v10 平塗卡在 `replaced/cards_dark_v10/`）。

**驗收（12-03）**：
- 開發版慢動作（`new-games/hairpin-heat/qa/review-1203/tools/film_dev.mjs`、`qa_batch*.sh`，總覽圖 `qa1/`、`qa2/`）：最滿盤面 63927、五連 80846、對決 baseDuelShown（預中框、車手倍數牌、輪框近照 `qa2/duel_zoom.jpg`）、賽車 baseCar4、≥10× midWin、封頂 wincap、turbo、收場中途按轉、自然觸發 FG（Scatter 慶祝不再套方框，C6）、超級免費整場（`qa2/slash/`）、直式 390×844，0 個主控台錯誤。
- 下注列：`qa_tools/selfcheck.mjs` center（九個面板 0 偏移）、amounts MX$／CA$（1440×900、1024×576、425×812、400×225 0 溢出；BET 內距 18→36 讓長金額留在玻璃內）、replay、sizes、`hover.mjs`（hover／按下）。
- 節奏（打包版 `tools/rhythm_prod.mjs`，同五本、各兩次）：每局結束時間 v10 3218–3543 ms、v11 3210–3560 ms（差 −10～+31 ms），winInfo 902–1211 ms 兩版相同（±5）。
- 官方 self-check：`new-games/hairpin-heat/SELF_CHECK_1203_v11.md`（重跑的 NEEDS RUN 項全 PASS）。
- after-render 複查 `qc-hub/claude-review/reports/hairpin-heat/20261203-151148-959e6b/`（人物證據逐格相同沿用）；ship.sh exit 0；preflight 0 FAIL／1 WARN（A9）。
- **PUBLISHED front v11**（math v2），紀錄 `new-games/hairpin-heat/qa/upload/upload_1203_v11.log`；打包版實拍 `qa/review-1203/film_v11/sheet_*.jpg`（0 錯誤、0 失敗請求）。未重送審（12-06 13:44 台灣後可送）。
- 改前改後：`qa/review-1203/中獎動畫_改前改後_1203.mp4`、`下注列_改前改後_1203.jpg`、`卡片質感_示意_1203.jpg`。
- `src/dev/devBooks.json` 多了 5 本線獎（line1130／33015／912／63927／80846，取自 playtest stub）給之後的 QA 用。
- 同類問題（`winningCells = symbolPositions.map` 每輪取代）也在 wp-alchemy／wp-banandit 的 Deadwood、Capo、Hot Miami、Hard Time、Wild Alchemy、Turf War：沒改（已上線或沒被要求）。
- 沒做：對決／額外一圈音效（仍是賽車錄音）、真手機、程式沒 commit。
- **v11 之後補驗＋修（同日）→ PUBLISHED front v12**（math v2，`upload_1203_v12.log`）：
  - 修：對決車手倍數牌的紅／藍邊 v11 只有 10 px（遊戲裡約 2 單位，看起來是素米白牌）→ `build_d8_parts.py` 加寬到 26 px＋內側深線、吊牌被裁掉的上緣也算邊（`qa3/duel_plates.jpg`、`film_v12/sheet_1296.jpg`）；`winLinesClear`（重播開始清盤）也放開中獎格、清登記；空中獎不登記 show。
  - 補看：Scatter 慶祝不套方框（C6，`qa3/scatter_celebration.jpg`）；額外一圈輪框＝手繪金框（superSlash2，`qa3/slash_frame.jpg`；superSlash1 的 KILL 本來就不在中獎線上、不展開，不是壞掉）；turbo、直式總覽；A K Q J 打包版逐 32 ms 放大（`qa3/A_act_zoom.jpg`：A 拉高→傾斜放大帶反光→落地擠壓，第 7 張回靜止圖沒跳），開發版舞台上 L1_f2–f7 都出現（`qa_tools/actprobe.mjs`）；CPU×4 掉幀（`tools/hitch.mjs`）：最滿盤面、四線、K 三連、賽車，最大一格 50–67 ms 都在開轉那一刻，中獎演出中 0 格超過 40 ms。
  - 沒畫到：封頂總額牌（開發版 wincap 局沒有走到封頂顯示；程式只是把圓角矩形換成 `amount_plate` 九宮格）。

## 1206 下注列重排（相撲猴版型；前端子代理，開發版，未打包未上傳未 commit）

**先看這兩條**：
1. **用一般設定（`hairpinheat-dev`）開發版目前整頁打不開。** 主線的 `src/game/htmlKit.ts:23` 用 `import` 讀 `static/.../hud_1206/slices.json`，Vite 開發伺服器回 403（`static/` 是 public 資料夾，不能從 JS import）。
   - 這個檔不是我的，我沒動。
   - 我所有的驗證都用 QA 專用設定跑：`new-games/hairpin-heat/qa/review-1206/bar/tools/vite.qa.config.mjs`，也就是 app 設定加上 `server.fs.allow: [static]`；repo 的 `vite.config.js` 沒改。
   - 要修得由主線選一種：htmlKit 改成 fetch，或在 `vite.config.js` 加 `server.fs.allow`。
   - 下注列自己也因為同一個原因，改成在執行時 fetch `slices.json`（見下）。`vite build` 沒試。
2. **買入鈕的 BUY BONUS 字太小，要美術決定。** 字只能寫在美術 ribbon 帶裡，ribbon 窄，字是被寬度卡住的。
   - 墨高：1920 為 12.4 px、1000×452 為 5.1、390×844 為 3.8、400×225 為 2.9；德文 BONUS KAUFEN 在 390×844 只有 2.8。
   - 「沒寫 BUY BONUS」是退件點名的原因之一，所以要換寬 ribbon 的圖，或放大買入鈕。橫式左邊已貼螢幕邊 12 px，沒有空間。

**依據**：`design/FRONTEND_BRIEF_1206_BAR.md`（第三次退件 Poor bet UI bar；Stone 12-06 選照相撲猴重排）。

**改了哪些檔**（只在 `apps/HairpinHeat`；改前備份在 `new-games/hairpin-heat/qa/review-1206/bar/pre/`）：
- `src/components/ui/mummyBarGeometry.ts`（重寫）：
  - 橫式由左到右：BUY BONUS｜底板內：選單、BALANCE、WIN、−、BET、＋、SPIN、自動轉、加速。
  - 直式由上到下：WIN（置中）→ 控制列（選單、自動轉、−、SPIN、＋、加速、小 BUY BONUS）→ BALANCE｜BET 並排。
  - FG：沒有買入和 −／＋。橫式的 BET 吃下 −／＋ 的位置；直式其餘按鈕往 SPIN 靠攏。
  - 重播：六列放在讀數牌上，turbo 站到 SPIN 旁；直式的選單和 turbo 靠攏 SPIN。
  - 跟圖有關的尺寸都由 `slices.json` 算出（`consoleK`、`plateK`、底板端蓋寬）。
- `src/components/ui/MummyBar.svelte`（重寫）：
  - 讀數牌：小標籤在上、金額在下，用墨高置中在 `field` 內。金額以數字的墨為準，逗號尾巴與 $ 落在留白。
  - WIN 一直顯示：中獎時牌子調亮、金額改紅；橫式另加暖光，直式不加，因為人物就站在 WIN 牌上。
  - −／＋ 是圓鈕，沿用 stepper 規則（到頂或到底變淡、FG 中沒有、長按連跳）。點 BET 牌仍打開 InlineBetMenu。
  - 買入鈕：ribbon 帶寫玩家語言的 BUY BONUS；`drawsIcon` 為 true 才畫方格旗。
  - hover／按下換 `_lit` 圖，不反灰；圖示是全彩，不上色，停用時只調透明度。
  - 自動轉面板與選單面板換成 `popup_frame`／`option_tile(_sel)` 九宮格，選中的格子用米白字；滑桿保留。
  - 長金額（Engine [219]）：三塊牌依各自需要重新分配寬度，還不夠就用同一比例一起縮（`plateFit`）。− 鈕跟著 BET 滑動，＋ 與 SPIN 不動；普通金額完全不改版面。
  - pop-out S（含 1000×452）重播側面板的字收在框的 field 內。
- `src/components/ui/HudSlice.svelte`（新）：NineSliceSprite，四邊邊距可以不同。
- `src/components/ui/MummyBarGate.svelte`（新）＋`src/game/hudSlices.svelte.ts`（新）：`slices.json` 在執行時 fetch（做法同 `castRig43.ts` 的 index.json），數字到了才掛上下注列；容器先掛，所以疊放順序不變。主線換 PNG 和 JSON 時，程式不用改。
- `src/game/assetsBounty.ts`：加 11 個鍵 `hhBarConsole`…`hhOptionTileSel`，都指向 `hud_1206/`。
- `src/game/uiTheme.ts`：`customLayout` 改成 `MummyBarGate`。
- `barFootprint`、`stateGame`、`Cast.svelte` 都沒改。直式頂端在 −428，比舊的 −431 還低，所以人物位置和大小不變。

**和簡報不同的地方**：
- 簡報說 `slices.json` 用 import 讀，我改用 fetch，理由見上面第 1 條。
- 起點數字依驗收表調過：
  - 底板高 142，讀數牌高 110（直式 120）。
  - 牌寬：BALANCE 284、WIN 208、BET 196。
  - 小圓鈕直徑 84（直式 120）。
  - SPIN 半徑 82（直式 84）。簡報寫 96，但那會讓 1000×452 在盤框下方被迫整組縮小（現在 s＝0.99）。

**量測**（canvas px，墨高＝字母或數字實際筆畫高度。改前＝12-03 儀表板版，同一開發版同一工具；改後＝最後一版程式）：

| 尺寸 | 標籤 改前→改後 | 金額 改前→改後 | 圓鈕直徑 改前→改後 | 門檻 |
|---|---|---|---|---|
| 1920×1080 | 14.4–16.1 → **21.3–21.8** | 24.1–28.1 → **35.2** | 49.4–67.2 → **84** | 16／30／64 |
| 1000×452 | 5.2–5.8 → **8.8–9.0** | 8.7–10.1 → **14.6** | 17.8–24.3 → **34.8** | 8／13／30 |
| 390×844 | 5.5–6.1 → **9.2–9.4** | 9.2–10.7 → **15.3** | 18.8–37.6 → **43.3** | 9／15／40 |

其他尺寸，格式為「標籤／金額／圓鈕」：

| 尺寸 | 改後 |
|---|---|
| 1440×900 | 16.0–16.4／26.4／63 |
| 1280×720 | 14.2–14.5／23.5／56 |
| 400×225 | 5.6–5.7／9.1／19.3 |
| 425×812 | 10.0–10.3／16.6／47.2 |
| 320×568 | 7.5–7.7／12.5／35.5 |

- 阿拉伯文：標籤墨高較高；金額 1920 為 35.2、1000×452 為 14.6、390×844 為 15.3，都過門檻。
- 置中：用讀數牌像素掃描（`tools/plate_scan.py`，作法同 ui_center_audit 的 plate()），最後一版八個尺寸、三塊牌。
  - 最大偏移是 1440×900 BALANCE 左右 1.0 px。
  - 其餘上下、左右都在 ±0.5 px 內。
  - ui_center_audit 的容許值是 1 px。
- ui_center_audit 的 glyphs() 會標出所有 $ 金額「比大寫低 7%」：`$` 字形比大寫高。我是以數字的墨置中，像素掃描確認沒有偏。
- 人物 bounds 改前改後一樣（±1 px 是待機呼吸）：
  - 1920 是 (1609,229,263,645)。
  - 1000×452 是 (841,107,110,270)。
  - 390×844 是 (165,529,61,151)。
  - 425×812 是 (190,523,45,111)。
  - 320×568 和 400×225 改前改後都不畫人物。
- 腳底在下注列頂之上：1920 是 874／907，1000×452 是 377／380，390×844 是 681／684，425×812 是 635／637。
- 盤框避讓照舊（keep-out fit 加 8 單位間距，沒改邏輯）。

**看過的**（開發版埠 3065，用上面的 QA 設定，一次一個 headless Chrome；工具在 `new-games/hairpin-heat/qa/review-1206/bar/tools/`，圖在同一層與 `out/`）：
- 改前改後並排圖：`下注列_改前改後_1206_{1920x1080,1000x452,390x844}.jpg`。
- 八個尺寸都用最後一版程式跑過：待機、hover（SPIN、BET、選單、自動轉、加速、＋、買入）、按住 −、選單開、自動轉面板開、押注清單開、中獎計數中、中獎結束、自動轉進行中（開始 10 手，按 SPIN 停到 0）。
- FG（買入局）：1920、1000×452、390×844、400×225。沒有孤零零的控制項。
- 重播：
  - BASE midWin：1920、1000×452（左側面板）、400×225（兩側面板）、390×844。
  - BONUS bonus：1920。
  - 每一場都跑完，WIN＝finalWin，沒有卡住的 handler。
- MX$ 長金額（selfcheck amounts，4 尺寸）：下注列與中獎後 0 溢出。
- 語言：阿拉伯文、德文、芬蘭文，各在 1920、1000×452、390×844 看過。
- selfcheck：
  - center：1920、390×844。
  - zero：餘額 0 時按 SPIN 或空白鍵，0 次下注，出現提示。
  - spacehold：餘額 2.5，長按 20 秒共 2 次下注，與 1126o 相同。
  - social：USD 社交模式在 1920、390×844，4 個畫面都 PASS。
- `drawsIcon=true`：只在頁面記憶體裡改，JSON 沒動。方格旗會出現，改回 false 就消失（`買入鈕_drawsIcon_true與false.jpg`）。
- 所有實跑的 console 都 0 錯誤、0 失敗請求。
- 檢查：`svelte-check` 0 錯誤（1 個警告在 tsconfig，原本就有）；`check_sprite_keys`、`check_assets_exist`、`check_undefined_refs` 都 OK。
- 美術：最後一輪截圖時 `slices.json` 的 sha 與現在相同（9f377a0ca5），`hud_1206/*.png` 從 00:01 後沒變。

**沒做／沒驗**：
- 沒打包、沒 build、沒 preflight、沒上傳；真手機沒看。
- 沒重測：Shift+A、觸控 hover、餘額不足時按自動轉的提示。
- 400×225 的 MX$ 九位數金額，三塊一起縮後約 5 px（和 1126o 記錄的舊版一樣小），沒有溢出。
- 不是我的範圍、沒動，請相關的人接手：
  - InlineBetMenu：USD 有 9 個金額超出格子 5.2 px（center，1920 與 390×844）；MX$ 有 8–14 個超出 1.6 px。
  - 購買視窗：「SCROLL FOR MORE」dy −6.1；MX$ 在 390、400 有 4 個溢出。
  - 規則頁的操作說明（`rulesCommon.ts`、`BarIcon.svelte`）還在描述舊下注列（上下箭頭、WIN 只在中獎時出現）。
- `slices.json` 裡的 `amount_plate` 下注列沒用到。

## 1207 買入招牌兩行字＋面板四尺寸驗收（主線，開發版）

- **開發版 htmlKit 403 已修**（12-06 晚）：`slices.json` 改成執行時 fetch（`game/hudSlices.svelte.ts` 的 loader），一般 `hairpinheat-dev` 設定可開。開發版測試網址用 mock RGS：`?mock=1&sessionID=qa&rgs_url=mock.local&currency=USD&lang=en&skipLoading=1&hmdebug=1`（`stub.local` 只在 playtest 打包版有效，開發版會跳 Connection problem）。
- **買入鈕**：舊方牌的單行緞帶字太小（1000×452 5.1 px、390×844 3.8、德文 2.8）→ Codex 補畫直立招牌（`new-games/hairpin-heat/art/2026-12-06-ui-kit/delivery/buy-sign-a.png`，選 a；b 棋盤格糊）。`tools/cut_kit.py --pick buy-sign=a --only buy-sign --export` 寫 `hud_1206/buy_btn(_lit).png`（642×839）＋`slices.json buy_btn {label, lines: 2}`。
  - `mummyBarGeometry.ts`：橫式 `W_BUY_W/H` 178×232 立在原地板（−8）往上長；直式 150×196，往上伸進 WIN 右邊的空欄（離 BET 列 8 單位）。
  - `MummyBar.svelte` buyLabel：`game/twoLines.ts` 分兩行（空白處最平均；沒空白的中日文用 Intl.Segmenter 斷詞；先拆邏輯字串再 canvasLine，阿拉伯第一個字在上）；寬度填 0.92、高度 0.78。
  - 字高（cap）：1920 24 px、1024×768 13、1000×452 10、400×225 5.5、390×844 英 7.9／德 6.8／西葡 5.5／日 約 6（原本最小 2.8）。
  - `IntroFeatures.svelte` 開場卡的小招牌：比例跟 `--hh-buy-aspect`、字兩行。
- **面板**（`qa/review-1206/tools/dom_shots.mjs`，四尺寸 × 買入、確認、下注清單、賠付表、規則、設定、通知；圖在 `qa/review-1206/dom_1207b/`）。修了：
  - 買入卡：倍數後的桂冠拿掉（葉子壓到 30×／100×／200×）；圖示 46→62%（短橫式 30%，否則 1000×452 的 BUY 被捲動提示蓋住）。
  - 小螢幕（寬或高 ≤500）：框、選項牌、紅膠囊用 htmlKit 新的 `--hh-*-w-s`（0.18 倍）；原本 400×225 確認購買的字被擠掉、設定開關只剩 14 px。
  - 賠付表／規則加 `box-sizing: border-box`（原本 390 寬手機上 439 px，框左右被切）。
  - 設定列（`ModalSettingsSound.svelte`）開關不再固定 15% 寬（手機 ON 被切成 DN）。
  - 通知 OK 改紅膠囊（原本墨色 CSS 框鈕）。
  - 400×225 下注清單標題縮小、DONE 變小。
  - 量測注意：`.hm-buy` 等面板有一份 popupGhost 的複本在畫面外（top＝視窗高），量位置要取 `.top-layer` 那份。
- 改前改後（已傳 Stone）：`new-games/hairpin-heat/qa/review-1206/改前改後_1207_{1920縮半,下注列_1920原尺寸,手機原尺寸}.jpg`。
- **規則頁操作說明換成新下注列**（子代理改 `game/rulesCommon.ts` 16 語、`components/ui/BarIcon.svelte`；主線收尾 `ModalGameRules.svelte`）：
  - 圖示都用下注列自己的手繪零件：圓鈕＋手繪圖示、紅色 Spin＋兩支箭頭、BALANCE／BET 讀數牌九宮格、直立 BUY BONUS 招牌。
  - −／＋ 拆成兩顆，各自原大小。原本一格塞兩顆，每顆約 16 px。
  - 文字改成新位置：招牌在左端，直式在按鈕列右端；WIN 牌一直顯示，下一回合歸零；turbo 開時是金圈深色面紅閃電；turbo 關時再按 Spin 可提早停。
  - 購買招牌原本塞在 2.1 rem 方格裡，只有 25 px 高、牌子空白。改成照招牌比例 3.4 rem 寬，加上兩行字（`BarIcon` buyText，同 twoLines）。800×1000 是 54×71、字 17.5 px；390×844 阿拉伯文是 41×53、字 10.5 px。
  - 看過：800×1000 英文、390×844 阿拉伯文，從頭捲到 RTP 表，右到左正確、0 溢出。
- **打包版截圖抓到的（`package_ui_shots.mjs`，深層路徑，新的點擊步驟 `design/ui_shots.json`：base／buy／confirm／betmenu／auto／menu）**：
  - **1440×900 購買視窗四顆 BUY 都被壓在捲動提示下面**：GREEN FLAG 說明 14 行，加上這輪圖示放大到 62%。改成每個尺寸都讓 BUY 緊接在招牌下面、說明放在 BUY 下面。卡片改 grid＋`grid-template-rows: subgrid`（每張卡跨四列：招牌／BUY／餘額不足／說明），同一排的 BUY 在同一條線上。1920、1440、1280×720、1000×452、390×844、400×225 都看過（`qa/review-1206/dom_1207c/`）。
  - subgrid 帶出來的：卡片欄寬變 auto，被不換行的長金額撐寬（MX$30,000,000.00 在 390×844 把卡名、價格、說明推出卡片右框）。改 `grid-template-columns: minmax(0, 1fr)`。另外價格太寬時，四張卡一起縮同一個比例（`fitMoney`，`--money-k`，最小 0.55）。
  - selfcheck amounts MXN：390／400／1000 買入視窗 0 溢出（原本 4 個）。
- **置中稽核（selfcheck center 1920、390×844）**：
  - 下注清單每個金額都標「超出格子 4–5 px」。原因有兩個：九宮格邊距比奶油色底寬（option_tile slice t56／b61，field t40／b57）；Saira 的字框是 1.58 em，比字本身高很多。放大看，字都在奶油色底中間，沒碰到框。
  - 改：選項格的 border-width 用奶油色底的邊距（`htmlKit --hh-opt-fw(-s)`），圖照原寬畫（border-image-width -w）。內容框現在就是奶油色底，能放金額的寬度也大了 10 px。改完還是 4.2 px，那是字框高度造成的，量測方法的假陽性，不是溢出。
  - 「SCROLL FOR MORE」dy −6：文字和下面的箭頭疊成一組，所以字本來就在組的中心上方，不改。
- **舊手機記憶體（house-rules G10／preflight B16）**：第一次量就 FAIL。回收後：閒置 1256／開規則 1426／賠率表 1393／玩三手 1367／玩後開規則 1521 MB，預算 1150／1250／1250／1350／1350；相撲猴 v50 當機那版是 1357／1452／1549。
  - 基準：本機沒有 v13 的副本。ship.sh 01:50 把 upload 覆蓋掉，打包前我沒先備份。改用 `_upload_backups/HairpinHeat-frontend-before-currency-20261204-092258.tgz`（v12，和 v13 只差幣別表）量：1202／1400／1396／1308／1504，一樣 FAIL。**超標是原本就有的**，這輪約多 50 MB。
  - 改法照相撲猴 v51，全部只在 apps/HairpinHeat。wp-bounty/packages 和已上線的 Bounty Blade 共用，沒動。
    1. `game/textureMemory.ts`（wp-banandit pixi-svelte 版的副本）＋`components/EnableTextureMemory.svelte`，掛在 Game.svelte 的 `<App>` 裡：圖上 GPU 後放掉 CPU 那份 ImageBitmap；GPU 掉線還原時從網址重新解碼。另外 `renderer.resolution` 上限 2（3 倍手機改用 2 倍畫）。app 和 packages 都沒有讀圖 CPU 像素的程式（drawImage／getImageData／source.resource，12-07 查過）。
    2. `popupGhost.ts`：共用 Popup 畫在畫面外的那份面板改成 `display: none`，原本只設 inert。
    3. 捲動面板（規則、賠率表、購買、Modals 標準框）的 `filter: drop-shadow` 改 box-shadow。規則卡拿掉 backdrop blur 和逐張進場動畫；accent 條不再脈動；賠率表每列的 blur 和進場動畫拿掉。購買卡的 filter 改 box-shadow（border-radius 1.1rem）；卡片圖示的 filter 和上下浮動拿掉。
  - 同一輪順手修：購買卡四列用 `grid-row` 明確指定，這樣有「餘額不足」那行時，同一排的說明仍然對齊（selfcheck lowbal 40 看過）。捲動提示往下蓋住面板底部留白（`--pad-b`），下面不再露出一條字。
  - `design/ui_shots.json` 加上選單走一圈：INFO（規則）／PAYTABLE／SETTINGS，每個都量「面板在畫面內」（expect）。
- **記憶體重量（探針加 `--intro-click`）**：原本探針在第 25 秒按空白鍵過開場卡，賽車的開場卡要點一下才關，所以之前五張截圖都停在開場頁（v12 基準那次也一樣）。`phone_memory_probe.py` 加了選用的 `--intro-click`（25.5 s、28 s 在畫面中央點一下，畫布除外；預設不開），JSON 記 `intro_click`。第四版打包重量：回收後 閒置 819／規則 874／賠率表 876／玩三手 877／玩後開規則 929 MB → **PASS**；GPU 掉線還原 OK；五張截圖是盤面、規則、玩三手後、還原後，都正常。
- **打包版驗收（第四版，ship_1207d）**：
  - package_ui_shots（深層路徑、三尺寸、選單走一圈）：30 張、0 缺檔、0 頁面錯誤、0 個 expect 失敗。`new-games/hairpin-heat/qa/review-1206/pkg_v14d/`（sheet_*.jpg）。
  - preflight：0 FAIL／2 WARN（A9 原始碼註解裡的舊名稱；B13 X 宣傳包沒做）。B16 PASS。
  - 實玩（`qa/review-1206/tools/pkg_play.mjs`，打包版＋playtest stub，深層路徑）：1440×900 五手＋買 GREEN FLAG 玩完（`pkg_play_1440`）、390×844 三手＋買 TITLE CHASE 玩完（`pkg_play_390`，SUPER WIN、EXTRA LAP 都有）、BONUS 重播 194× 玩完（`pkg_replay_1440_bonus39`）。圖放掉之後每個畫面都正常，0 錯誤、0 缺檔；餘額對得上（997.20 − 100 + 0.30 = 897.50；997 − 200 + 142 = 939）。
  - 開場卡的「10」：直式那次截圖沒有數字，是截圖太早（數字在蓋板拿掉後約 0.5 s 才落下）。`--hold` 在 +0.6／+1.5／+3 s 各截一張，三種組合 +1.5 s 都有「10」（`pkg_hold_*`）。數字是 pixi Text（畫在 canvas），不會被放掉。
  - 「全部換」範圍核對：盤框（hud/board_frame_1120x735.png）、WILD 路面（fx/road_tile.png）、金額牌（hud/amount_plate.png）、FG 計數牌（hud/fs_counter.png）都在 12-07 00:01 由 cut_kit.py 從新零件重建，打包版 sha256 和原始碼一致。
- **PUBLISHED 2026-12-07 03:04 front v14（math v3 不動，未送審）**：`upload_publish.py --only front`；先 dry-run 看計畫（dry-run 現在會列出要傳／要刪的檔：刪 3 個舊 bundle／style、傳 62 個，全是這輪的程式與零件），再正式傳；scratch 442 檔；再 plan 0。紀錄 `new-games/hairpin-heat/qa/upload/upload_1207_v14.log`。upload/HairpinHeat/README.md 已更新。重送審由 Stone 決定，12-09 17:54 後才能送。
- **社交模式（發布後補跑，打包版 v14）**：`qa/review-1206/tools/pkg_social.mjs`（?social=true&currency=GC，social_text_audit.js 每個畫面掃：開場、盤面、購買視窗捲到底、確認、押注清單、自動轉、選單、規則捲到底、賠付表捲到底、設定、買 TITLE CHASE 的開場／結算卡與 FG、重播卡）。1440×900 51 個畫面、390×844 50 個，全部 PASS、0 命中；反向測試（塞「a pay-anywhere slot」）有抓到。截圖確認社交字樣：招牌 PLAY BONUS、AMOUNT 牌、GET A FEATURE、WIN TABLE、Play Replay、GC。`pkg_social_1440`、`pkg_social_390`。
- 記憶體比較要同一量法：舊量法（開場卡沒點掉）v12 閒置 1202 → v14 869；新量法（--intro-click）v14 819，v12 沒用新量法重量。

## 1209 優化輪（主線，開工；未打包未上傳）

Stone 12-09：「賽車還有什麼能優化的嗎」→ 選「送審前檢查＋小修」「角色手繪補齊＋期待感」；重送審等這輪全部改完再送（17:54 解鎖但不送）。不做：數學 A 版、音效試聽、X 宣傳包。
- 起點：平台 front v14／math v3；上傳包備份 `_upload_backups/HairpinHeat-v14-before-1209-20261209-172624`。
- 小修：押注清單上限 460→560、錯誤畫面不印 RGS 代碼、lingui compiler 警告、build-version.txt。
- 角色：兩位車手補中獎舉拳、觸發的手繪逐格（生圖單 `new-games/hairpin-heat/art/2026-12-09-cast-moves/`）。
- 期待感：從 math v3 publish_files 量數字 → 示意圖 → 一題一題問 Stone。
- 收尾：官方 self-check 全跑在最後的包、B16／B17／D9、preflight、Claude 動畫複查。

### 1209 靜態 self-check（v14 上傳包，stake-compliance 子代理 17:49）
- Engine 41 項：29 PASS／0 FAIL／0 AT RISK／8 NEEDS RUN／3 NEEDS A HUMAN／1 N/A。數學 v3、stakecli 2★3★、16 語系全齊。
- 唯一沒過：Stone 指定「錯誤框不印 RGS 代碼」— v14 包會印；原始碼 ModalError 17:29 已改、未打包未驗。
- 打包後要跑（深層路徑、打包版）：幣別×尺寸（1024×576、400×225、800×450、425×812；押注清單 560）、規則頁 320/400×225 de/fi/ru/ar、重播 BASE/BUY_CAR/BUY_VS/SUPER × 1440/400×225（EUR amount=5000000、XSC）、rgs_url=example.com＋play 回 ERR_VAL/ERR_GEN、面板開著不捲動、主控台無 lingui 警告／無外部請求。
- 要順手修：A10 未知重播模式要保留「這一局不能重播」的說明（新 ModalError 只說伺服器錯誤）；上傳包過時檔（frontend/build-version.txt、MATH-CHECK.txt、FEATURE-FLOW-CHECK.txt 還是 math v2 數字、README 11-26 檢查段、SUBMISSION_TEXT 開頭「math v2」＋字數 191>190 要刪 1 字）。
- 顧問（不擋）：?hmdebug=1 掛 13 個 window.__HM_*；Shift 快捷鍵沒寫進規則；resume snapshot 清單沒有 duelSpin（utils.ts:147-153）；買入招牌字 400×225 約 5.5 px；hud/ 19 張 bundle 沒用到（963 KB）。
- 要人看：[213] 名稱每字搜 Stake；[217] 原尺寸看 v14 UI／車手成年；[253] 和 Duel at Dawn 並排。

### 1209 手繪關鍵格＋期待感示意（等 Stone 決定）
- 關鍵格四組全收（new-games/hairpin-heat/art/2026-12-09-cast-moves/：driver-win、driver-trigger、rival-win、rival-trigger，各 8 格、頭尾＝骨架站姿），build_frames.py 切好對齊（站寬一致、洋紅 0、淡雜點清掉），近看 review/closeup_*.jpg 亮暗底都乾淨；總表 review/keys_for_stone.jpg。
- 量到（measure_cues.py，math v3 加權）：主遊戲小獎 cue 每 4.47 手，其中 94% 贏不到押注（<1×，每 4.7 手）；1–10× 每約 85 手；大獎 cue 每 13.7 手；觸發每 120 手；FG 每場小獎 1.85（買）／2.28（超級）、加局 0.61／1.14。
- 高度：男車手觸發 k4 拳比站姿頭頂高 11.5%（11-27 揮帽最多 1.2%）→ 接進遊戲時 16:10、4:3、直式要看拳頭會不會被人物帶的遮罩切掉；女車手新動作都 ≤2.1%。
- 補間（之後）：k2→k3、k6→k7 風鏡換位置，補間提示詞要寫明「風鏡在額頭、手還握著」。
- 期待感示意 new-games/hairpin-heat/qa/opt-1209/anticipation/mock/B1–B5（mock.py）；時間核對：聽牌每輪 1.5 s（加速 0.9），探身收回 0.4 s＋握風鏡約 0.3 s 能在第一輪內到位；觸發到遮罩前至少 1.6 s（閃 1.0＋飛 0.6），觸發動作放得下；落空只發生在聽第 3 個。
- **Stone 12-09 決定**：關鍵格可以→補間；男車手手繪中獎只在 1–10× 的小獎（<1× 保留骨架點頭；≥10× 和賽車／對決盤照舊 11-27 揮帽）；女車手手繪中獎＝FG 小獎（FG 沒有輸錢局，全部演）；男車手觸發＝freeSpinTrigger；女車手加局＝freeSpinRetrigger；B1 做（停住時程式呼吸，不畫新圖；落空倒放回站姿＋熄火聲；只在聽第 3 個時有落空）；B2 做（已 3 個時最後一輪金色方格框＋高轉速聽牌聲，停完一定接觸發）；B3 做（倍數牌在車上方跳數字、車衝過後落定、×10 以上最後幾跳變慢）；B4 做（沒接到線的賽車路，牌 0.3 s 褪灰＋輕熄火聲）；B5 做（里程表差 1–2 格外圈脈動＋缺格閃＋下一手加引擎聲層）。

## 1209 手繪動作接進遊戲（中獎／觸發／聽牌握風鏡）＋小修

- 訊號（game/bookEventHandlerMap.ts）：
  - 聽牌開始 → `tease`（Anticipations.svelte）：手扶風鏡，停在 k2 呼吸，每 1.7 s 一次、約 ±1 %。最多停 12 s，訊號丟了也不會卡住。
  - 聽牌沒中 → `teaseMiss`＋熄火聲。熄火聲暫代為 `reel_stop_block` rate 0.62（`SPUTTER_SOUND`），之後換錄音。
  - 觸發／加局（含 EXTRA LAP）→ `trigger`：從握風鏡那張接著演；沒有聽牌就整段演。
  - 主遊戲贏 ≥1 倍且盤面沒有賽車／對決，或免費遊戲每一手中獎 → `winDrawn`。<1 倍照舊點頭（rig win_small）。
- 播放（components/CastSpine.svelte）：一般化成「片段播放」，可以正放、停在某張、倒放回第 0 張。
  - 第 0 張＝rig 的休息畫，交回 idle t=0，沒有跳動。
  - 停住時忽略 watch / watchEnd / 中獎訊號；`enter` 一律停。
  - 中獎播放中來了觸發 → 排在後面演。
- 圖表（game/castBigTimeline.ts `CAST_DRAWN`）：
  - 目前先接 8 張關鍵畫（7 張：rest＋k2..k7），補間到了換 14 張的表（表已寫好）。
  - atlas 用 art/2026-12-09-cast-moves/export_atlas.py 產生（`--keys-only`／完整），assets.ts 的 key 是 hhCastWin*／hhCastTrigger*。
  - 第 0 張和 11-27 大獎表的休息畫對齊在 2 個 rig 單位內，fit 沿用。
- 大小：每張表各自選高／低版。
  - 車手觸發的舉拳（k4，高出頭 11.5 %）在有天花板時（直式主遊戲）改演低版，略過舉拳，所以維持 v3 大小。
  - 高出頭 ≤2 % 的畫（女車手上勾拳 +1.6 %）不算天花板，不縮人。
  - 四種版面（1440×900／390×844 × 主遊戲／免費遊戲）實測人物大小＝rig 本身允許的大小，沒有縮。
- 驗證：
  - 證據在 qa/opt-1209/cast/：cue_test_1209.mjs（A–L 十二種訊號組合）、grab_moves.mjs＋sheet_*.jpg（各版面每張畫的遊戲內截圖）。
  - 型別檢查 0 error。
- **開場揭幕修正（v9 起就有的錯）**：components/EntryReveal.svelte 的五條暗色蓋板用了已縮放的 layout 尺寸，畫在沒縮放的 main container 裡。直式時大了約 1.6 倍、偏左一輪，開場第一秒蓋在天空和車手身上。
  - 改成 MainContainer > BoardContainer > reelRect()，和聽牌框同一套。修好的證據：qa/opt-1209/cast/reveal_*/strip.jpg。
- 錯誤視窗：未知重播模式改顯示「這一局無法重播。請檢查重播連結。」＋OK（16 語 `errorReplay`）。原本會顯示「伺服器錯誤，請重新載入」，但重新載入同一個連結沒用。
- 上傳包：SUBMISSION_TEXT 191→190 字（刪 video、"a 0.05% spread"→"within 0.05%"、"3 more"→"3 more spins"）。開頭的 math v3 說明等打包時 MATH-CHECK／FEATURE-FLOW-CHECK 用 v3 重跑後再寫（ship.sh 不加 SKIP_MATH_CHECKS）。
- 12-09 晚 複查修正：聽牌落空倒放中（約 10 格）來的中獎訊號改排隊，播完再演；qa/opt-1209/cast/cue_test_1209.mjs M/N/O 通過。
- **12-09 晚續做（已做）**：
  - 補間 28 張收圖、切圖、洋蔥皮看過（art/2026-12-09-cast-moves/review/inb_close_*.jpg），export_atlas.py 完整版 → 四張 14 張表（GPU 9.8／10.5／10.3／10.2 MB）；28 張 m_ 的淡霧碎點清掉（最高 alpha 10）。
  - 直式低版另生 1 張 dtl_k3_k5（build_inb_low.py；舉高的拳頭省掉，拳在肩高）→ 車手觸發表第 15 張，只在低版播：低版 15 張順序 0,1,2,3,4,14,8…13（castBigTimeline.ts `15:`）。高 752（k5 750）、不出帽頂。
  - 遊戲內四種版面逐張截（qa/opt-1209/cast/sheet_*.jpg，腳本 grab_moves.mjs → shots/），大小四種都 = sRig，直式車手觸發播低版、直式 FG 女車手大獎播低版。
  - 真實 book 跑 normal＋turbo（qa/opt-1209/cast/flowlog.mjs → flow/*.txt）：聽牌落空＋小獎、自然觸發、FG 加局、<1×（winSmall）、1.6×（winDrawn）、≥10×（winBig）、有車盤（winBig）都對；turbo 聽牌到 k2 約 0.68 s、normal 約 0.59 s。
  - **找到並修好**：turbo FG 中獎動作排隊等開始時又來加局，下一手的 watch 蓋掉排隊的 trigger，加局動作沒演。CastSpine.svelte 加 `THEN_RANK`／`queueThen`（trigger＞winBig＞winDrawn/winSmall＞watch，後來的低等不蓋高等）；winBig 碰到小獎／觸發動作改成排隊接著演（原本丟掉）。cue_test 加 P／Q／R 三案，全過；重跑 naturalFg turbo 加局有演。
  - B2–B5 代理回報收了，截圖看過（anticipation/impl/）。B5 差 1–2 格每手都加引擎聲：照 PROPOSALS 定的「下一手開始時加一層」不改（每場 0.49 次）。
- **Claude 複查**：第一次 after-render 只看到舊動作（複查器只讀 CAST_BIG）→ qc-hub/claude-review/runtime_actions.mjs 加讀 CAST_DRAWN（win／trigger 每個變體，用遊戲的 drawnSequence／drawnHolds；備份 install-backups/runtime_actions.mjs.before-cast-drawn-20261209；單元測試 24 過；沒動 prompt／evidence，所以不必跑 eval_replay）→ 重跑：新 5 個動作（車手 win-high、trigger-high、trigger-low；女車手 win-high、trigger-high）0 項待確認，報告 reports/hairpin-heat/20261209-213645-256ec9，gate ok。
- **打包**：SKIP_STUB=1 ./design/ship.sh（不跳數學檢查）exit 0；MATH-CHECK／FEATURE-FLOW-CHECK 用 v3 重跑全過；RTP 由 lookup 算 96.03／96.04／96.05／96.06／96.08（不變），SUBMISSION_TEXT 開頭已改 v3。preflight 0 FAIL／2 WARN（A9 同前、B13 X 宣傳包＝核准前才要）。B16 回收後 854／906／921／921／960 MB PASS（v14 819–929），五張截圖看過；B17 PASS；D9 30 張、0 缺檔 0 錯誤，看過。上傳前備份 `_upload_backups/HairpinHeat-before-opt1209-*.tgz`。
- **PUBLISHED front v15（math v3 不動，未送審）**：upload_publish.py --only front，dry-run 刪 3 傳 14（全是這輪的程式＋四張動作表），scratch 450，再 plan 0；紀錄 new-games/hairpin-heat/qa/upload/upload_1209_v15.log。
- **發布後補驗（advisor 提醒）**：1024×768／1920×1080／1000×452 MG＋FG 大小都 = sRig、舉拳和手肘離盤框都有空隙（cast/sheet_1024x768*.jpg、sheet_1000x452*.jpg）；1:1 看換手：FG 女車手站姿↔第 0 張垂手差約 16 px＝11-27 大獎同一張站姿（v7 起已上線），聽牌呼吸兩端不跳、直式 FG 頭不碰盤框墨線；直式第 15 張（k3→14）複查器量重疊 68%／重心 26 px，和完整版最大一步（70%／23 px）同級、判換姿勢不擋，收下。**打包版實玩**：package_ui_shots 加 steps（qa/opt-1209/pkg_play/steps.json，`__stub.force(912)` 1.6× 中獎、`force(22380)` 聽牌觸發；stub 是 11-26 的資料＝v2 book，只拿來驗前端）橫直各一輪：中獎握拳、聽牌風鏡停住、觸發接著演（直式低版含第 15 張）、進 FG 卡，0 缺檔 0 錯誤。cue_test A–J 修後重看一致。對照圖 qa/opt-1209/cast/直式觸發省舉拳_對照.png。
- **送審前還沒做**：runtime 稽核（social_text_audit 含新的重播錯誤卡、ui_center_audit）、官方 self-check 重跑；暫代音效三個（熄火、聽牌升音、里程表引擎層）要換錄音；B5 差 1–2 格每手都響（照 PROPOSALS 原定）。

## 1209 B2–B5 實作（期待感：超級機會框、倍數牌跳數字、沒接到線褪灰、里程表差 1–2 格）

只改開發版，沒打包、沒上傳、沒 commit；packages/ 沒動；CastSpine／castBigTimeline／cast 素材／stateGame.svelte.ts 沒動；沒有新文字。

- **B2 超級機會**（盤面已 3 個 SCATTER、被聽的輪追第 4 個＝中了是超級免費）
  - game/superChance.svelte.ts（新）：`superChanceReels()` 用 reveal 的盤面數「這輪左邊可見列的 S」＝3 才算；只在主遊戲、非 SLASH SPIN。book 的 anticipation 是聽牌順序（0,0,1,2,3），不是 scatter 數，不能拿來判斷。已 4 個還在聽第 5 輪（math v3 每 10 萬手約 364 次）維持普通框。
  - bookEventHandlerMap.ts:246 reveal 寫入 `stateSuperChance.reels`。
  - 框：featureStage.ts:185 `CHEQUER_KERB`／`drawCheckerKerbFrame`（金色雙軌＋黑白方格兩道錯開＋金色角塊＋外圈金光脈動）；flameFrame.ts:15 變體 `chequer`（火花 1.5 倍、放大、金色）；FlameFrame.svelte `variant`；Anticipations.svelte:90。
  - 聲音：聽牌循環（reel_tension）在這一輪開始時滑到 rate 1.26（約高 4 個半音，0.12 s 滑音），不重開、不改音量：Sound.svelte 新事件 `soundLoopRetune`（:11、:505、:775），`soundLoop` 加 `rate`（:8、:758）；Anticipations.svelte:32–51、:72。
  - 時間不變。實測聽第 5 輪：一般 2.1 s、加速約 0.9 s 是金框。
- **B3 倍數牌開車途中跳數字**
  - carTimeline.ts:196 `CAR_PLATE_ROLL`、:217 `plateRollTicks()`（純函數，重播一樣）。從車開始動（move step）起，一塊小牌（×1–×9 牌圖 0.86 倍、原本的紅字樣式）跟在車尾上方 6 單位、不出盤面上緣。數字一路往上、永遠小於結果；追到落牌位置就停在那裡等，車照開出去。砸牌那格改由原本的牌接手，照舊依 ≥10／≥50／200 放大＋震動。×10 以上最後三跳間隔 1.6／2.4／3.4 倍。
  - CarRun.svelte:300（小牌）、:633（每格位置／數字），QA 記錄 `__HM_CARLOG__` 多了 ride／rideY／dim。
  - 不加時間：跳數字填滿 move→砸牌；加速用加速自己的視窗。
- **B4 ×10 以上的車沒接到線 → 牌褪灰**
  - bookEventHandlerMap.ts:198 `dimDryCarPlates()`：判斷用 winInfo 每條線的 meta.reelMultipliers 有沒有這台車的 reel（和 measure.py 的 line_uses_car 同一個依據，改成逐台）。
  - 觸發時機有兩個：
    - 畫線開始時（:400）；
    - 整盤 0 元、不畫線時，在最後一個盤面表演之後（:325）。
  - 只廣播、不等待。每盤一聲熄火（`SPUTTER_SOUND`）。
  - FeatureReels.svelte:31／:92／:116 → CarRun `dimmed`（:85、:647）：ColorMatrixFilter 去飽和＋亮度 0.62，0.3 s 混入（加速 0.21 s），留到下一手清掉。
  - carTimeline.ts:246 `CAR_PLATE_DIM`。
- **B5 TITLE CHASE 差 1–2 格**
  - SlashMeter.svelte:83 `NEAR_FULL`。只在停下來時判斷（一手火花飛完、解鎖倒數完、續玩），中途經過 8／9 不算。
    - 外框金光脈動：畫在標籤和表座後面，只露出表外，不蓋格子。
    - 缺的格子：外緣紅／金框閃。
  - 下一手開始時（bookEventHandlerMap.ts:253 `slashMeterSpin`，FG 非 SLASH SPIN）加一層引擎聲。滿格、倒數、隱藏時關掉。
  - 停在 8／9 的那幾手每手都會有這聲（superSlash2 停在 8 連 5 手都響）。
- **暫代音效**（之後換錄音）：
  - B2：`reel_tension` 循環 rate 1.26；
  - B4：`SPUTTER_SOUND`＝`reel_stop_block` vol 0.45 rate 0.62；
  - B5：`reel_tension` 單發 vol 0.35 rate 1.32（1.6 s 檔，約 1.2 s）。
- **dev books**（src/dev/devBooks.json，取自發布版 books_base）：
  - `baseSuperChance` [0]＝id 19：第 4 輪普通框、第 5 輪金框，沒中 → FG；[1]＝id 154：第 5 輪中 → SFG。
  - `baseCarBigNoLine`＝id 337、442：×15／×20 車、整盤 0.1×、線沒經過。
  - `baseCarBigLine`＝id 183：×25 車有線經過，牌要維持亮。
  - 產生腳本：qa/opt-1209/anticipation/impl/tools/add_super_chance_books.py、add_car_noline_book.py。math-sdk 的 make_dev_books.py 重產會蓋掉這三個 key（line* 也是），重產後要重跑這兩支。
- **驗證**（dev :3065、mock RGS、一次一個 headless Chrome、HMR 擋掉、虛擬時鐘逐格截）：
  - 證據在 new-games/hairpin-heat/qa/opt-1209/anticipation/impl/。
  - 截圖對照：
    - sheet_B3B4_car_normal_1440.jpg／_turbo_1440.jpg：×8→×15→×28→×38→×42→×46→×48→砸 ×50→褪灰。
    - sheet_B4_lines_normal_1440.jpg：畫線時褪灰。
    - zoom_B2_reel4_vs_reel5.jpg、sheet_B2_tease_normal／turbo_1440.jpg。
    - zoom_B5_meter_normal／turbo_1440.jpg、zoom_B5_meter8_normal_1440.jpg（差 2 格）。
    - 直式 sheet_portrait_390x844.jpg／_tease_／_meter_、zoom_B5_meter_portrait.jpg：都在盤面／表上，不碰人物和 HUD。
  - 反向：baseCarBigLine 不褪灰、沒有 carPlateDim。
  - 截圖跑的每回合都跑完，problems 是空的。
  - 實時量時間有三輪出現 castbig/*.webp「無法解碼」：baseCarBigMult 加速兩輪（21:11）、naturalFg 一般兩輪（21:12、21:14）。
    - 原因沒查清：主線的角色匯出正在改寫這些檔（現在的修改時間 21:16／21:17，就在那幾輪之後），也可能是記憶體不足（當時另一個 session 的 headless Chrome 在跑）。
    - 之後重跑的 baseCarBigMult 加速兩輪和 naturalFg 加速一輪都沒有錯誤。
  - 截圖模式：
    - 一般＋加速：baseCarBigMult、baseSuperChance [0]、superSlash1；
    - 只有一般：baseCarBigNoLine、baseCarBigLine、baseSuperChance [1]、superSlash2。
  - 橫式第 5 輪金框和外圈光沒出盤框（zoom_B2_reel4_vs_reel5.jpg）。
  - sheet_B4_lines f03933：線停在賽車那輪旁邊、×15 已褪灰，這是對的。那是 3 連線，WILD 沒用到。
  - 回合長度：roundtime.jsonl（before／after），工具 tools/roundtime.mjs。
  - 型別檢查 0 error。13 支 design/check_*.mjs＋check_hairpin_audio.py 全 OK。tools/check_roll.mjs OK。
- **沒驗到**：
  - 沒人耳聽（headless 靜音）：rate 1.26 的滑音、B5 單發結尾會不會喀一聲（循環檔切斷）都要實聽。
  - B4 畫線那條路（:400）沒截加速，加速只看過不畫線的 baseCarBigMult。
  - B2 只看了 1440×900（16:10）和 390×844，沒看 16:9、4:3。
  - B3 兩台車同盤（baseCarTwo）沒截圖；B3 ×100／×200 只用函數測過。
  - B5 解鎖後剩 8／9 的情況沒截到。

## 1210 暫代音效換錄音＋打包版 runtime self-check → PUBLISHED front v16（math v3，未送審）

- **音效**（`new-games/hairpin-heat/audio/tools/build_hairpin_audio.py`，備份 `.before-1210`）：
  - `tease_miss`（聽牌落空、沒接到線的車牌褪灰）：kyles 性能車收油（4.30–5.20 s，降 0.92 倍），加兩聲 Pól 回火咳。
    - 第一版太悶：過手機喇叭（350 Hz 高通）掉 15.3 dB，`check_hairpin_audio.py` 擋下（上限 10）。
    - 改成高通 160／低通 5200＋presence 後掉 4.8 dB。
  - `meter_rev`（TITLE CHASE 差 1–2 格的那手開始）：overmedium V8 兩下油門（0.59 s 的短催＋2.17 s 長催的開頭，第二下高 5%）。
  - 接線：`SPUTTER_SOUND = tease_miss 0.8`、`SlashMeter NEAR_FULL.rev = meter_rev 0.3`，rate 都是 1。Sound.svelte 加兩個名字。
  - **實際播放音量**（檔案×程式音量，check_hairpin_audio 的 lufs()，瞬間響度）：
    - tease_miss 0.8 是 −20.9（手機 −25.8），比最小的中獎 line_win 0.72 的 −21.4（手機 −22.6）**大 0.5 dB**，比 12-09 暫代（reel_stop_block 0.45 rate 0.62）的 −23.4 大 2.5 dB；
    - meter_rev 0.3 是 −28.0（手機 −36.6），比 spin 0.9 的 −16.5 小約 11.5 dB，和暫代（reel_tension 0.35 rate 1.32）的 −28.4 差不多。
    - **原始碼註解寫的「比 line_win 小 2 dB」「比 spin 小 7 dB」不對**（拿 0.84 的 line_win 比、用 RMS）。下次改程式時一起改（現在改註解會讓複查指紋失效、要重打包）。
    - 要不要把 tease_miss 降到 0.7（約 −22.1，比最小中獎小）等 Stone 試聽決定。
  - **聽牌升音（reel_tension rate 1.26）沒換檔，是刻意的**：Web Audio playbackRate＝重新取樣錄音，和 授權.md 寫的處理一樣，沒有合成層。換成第二個循環檔要在 B2 加交叉淡入，聽起來不會更好。
  - 工具的 Kenney 路徑 `new-games/obsidian-sun/...` → `new-games/delft-tulips/...`（12-04 改名後就跑不動了）。
  - 全量重建：只多兩個檔，其他 53 檔 md5 全同；55 檔對其他遊戲 5578 檔 0 相同。`check_hairpin_audio.py` 加了兩個長度規則。
  - 開發版實跑（`qa/opt-1210/sound/sound_check.mjs`）：
    - baseScatter2 → tease_miss；
    - baseCarBigNoLine 一般／加速 → carPlateDim＋tease_miss；
    - superSlash1 → 只有差 8／9 那一手 meter_rev；
    - 三種都有 fetch 200、解碼、真的開始播。
  - **沒人耳聽**（headless 靜音）。
- **開場卡 400×225 橫式**（`ui/IntroFeatures.svelte`）：TAP TO CONTINUE 條蓋住 SILVERSTARS STUDIO 最後一個字 → 量到會碰就只隱藏字（visibility），星星留著。640×360 以上、ar 400×225、直式照常。
- **打包版 runtime self-check**：`new-games/hairpin-heat/SELF_CHECK_1210_v16.md`（工具 `qa/opt-1210/runtime/pkg_audit.mjs`＋`make_plan.py`）。
  - 社交反向測試＋每個畫面＋回合＋重播 0 違規。
  - 重播四模式 × 兩尺寸演完、數字對 book。
  - 不能重播的連結 4 語、[274]、ERR_VAL／ERR_GEN 都沒有代碼。
  - 長金額 9 種尺寸、規則 de／fi／ru／ar 兩尺寸、面板不捲動：PASS。
  - 坑：重播一進來也是「按任意處繼續」的載入頁，要先點一下才有 Start Replay。stub 會接任何 rgs_url，所以 [274] 要 `qa_nostub=1`。
- 閘門（同一包）：
  - Claude 複查 20261210-110157-5a3a56（22 個動作全部沿用，待確認 0）。
  - ship OK、preflight 0 FAIL／2 WARN（A9、B13）。
  - B16 PASS（847／904／908／905／943）、B17 PASS、D9 30 張 0 問題。
- 發布：front v16（`qa/upload/upload_1210_v16.log`），重新規劃 0 個動作。
- **送審前還剩**：
  - Stone 真手機開一次；
  - Stone 聽 tease_miss／meter_rev；
  - X 宣傳包（B13，送審包定了就做）；
  - NEEDS A HUMAN 三項（[213]／[217]／[253]）；
  - 送不送由 Stone 決定。
- **12-10 13:2x Stone 決定現在送審 v16**（沒先試聽、沒真手機）。送審由 Stone 在 Studio 按；審核串 12-09 17:54 已解鎖，重送不用新描述。送出後用 stakecli `get_conversation` 確認 frontVersion＝16。

## 1211 第四次退件 → 核心美術重畫（主線，開工）

- 退件：審 front v16／math v3，Poor animations ×2、Low quality assets ×2，API 與 Studio 都沒有評語；12-14 02:01 台灣解鎖。下注列標籤消失。
- 診斷 `new-games/hairpin-heat/qa/review-1211/`（README、診斷_1211.jpg）：四輪沒重畫的是圖騰、格子、背景、人物本人、賽車、logo；人物動作量不是原因（頭部追蹤：本款 9.8 px、Bounty 4.5、相撲猴 10.6）；每手開轉 +0.32 s 卡約 100 ms（v11 50–67）。
- **Stone 12-11 選核心美術重畫**：圖騰（新構圖 3:2，現況 384 正方形畫布只佔格寬 20–54 %）、格子底、MG／FG／超級免費背景（加層次＋會動物件）；人物、數學、玩法不動。
- 步驟：① 定調樣張 `new-games/hairpin-heat/art/2026-12-11-core-sf/`（H1、H5、字母 A 兩種牌、格子兩種、MG 背景）→ 真畫面合成給 Stone 挑；② 整批（其餘圖騰、SCATTER、VS／KILL、WILD 字、背景與物件層、直式）；③ 圖騰逐格動作重做（C1b；舊 symbolFrames 是舊圖畫的）；④ SymbolSprite 改按寬高 fit；⑤ QA、打包、上傳、發布，Stone 12-14 後送。
- 卡頓另由子代理查（textureMemory 嫌疑；輸出 qa/review-1211/jank/）。
- **12-11 11:4x Stone 挑定調**（看真畫面合成：盤面四種原尺寸、手機大小、只換背景、大圖騰 a/b 放大）：
  - 盤面 ④：飽和色格子（大圖騰放彩色板：H1 藍、H2 水藍、H3 綠、H4 棕、H5 金；字母放灰板）＋字母放深色告示板。
  - 主遊戲背景 a（黃白遮陽棚維修站）。
  - 大圖騰程度照頭盔 a／火星塞 a。
  - 合成工具 `art/2026-12-11-core-sf/tools/mock.py` 已加遊戲的背景模糊＋暗角（對 v16 截圖校正，平坦區色差 0.4）；比較表 `tools/sheets.py`。
- 整批第一階段 `new-games/hairpin-heat/art/2026-12-11-core-batch/`（build_order.py → 27 張，11:5x 開跑）：H2–H4、K Q J 告示板（同一塊板只換字；K 綠、Q 天藍、J 米白，A 金）、SCATTER（緞帶留白）、VS、KILL、WILD 字、特殊格、MG 底圖定稿（照 a 拿掉旗、雲、鳥；塔不動）、FG、超級免費底圖。
- 第二階段（挑完底圖）：物件層只訂能獨立動的（雲、鳥、船、旗串等），遮陽棚／棕櫚從底圖自己切；先讀 game/sceneLayout.json 與 SceneLife 的 actor 鍵和張數再寫單；直式底圖；圖騰逐格動作（C1b）。
- 第二～三階段（物件層、直式、圖騰逐格、字母牌）細節都在 art 批次 README；裝進遊戲用 `tools/install_to_app.py`。
- **12-11 晚 front v17 → 同晚 PUBLISHED front v18／math v3（現況，未送審；12-14 02:01 解鎖後 Stone 決定重送）**：v18 只差設定面板音量條的觸控（見下）。
  - 開發版慢動作錄影驗過：盤面、字母牌、賽車 WILD、對決、SCATTER、FG／超級免費觸發與場景、直式、賠率表；0 錯誤。修 edgeAnchor（三場景 false；從底圖切的塔遮擋層原本會錯開）；主遊戲遮陽棚垂簾切出來會掀（SceneLife `billow`，只做橫式）。
  - preflight A21（Tunnel 12-11 新閘門）擋 6 處程式畫 UI → 全換這款的手繪零件：載入條、選單音量條＝EXTRA LAP 十格槽（`src/game/meterArt.ts`）；加速開啟＝圓鈕圓盤兩層（金邊）；快滿外框光、火花＝fxGlow；缺格閃爍＝暗燈本身閃紅（亮燈閃會看成已滿）；中獎暗幕標 paint-ok。設定面板（HTML）三條音量也換成同一個十格槽（原本瀏覽器原生細線；ModalSettings 手機加最小寬，否則條只剩 35 px；v18：拖動改讀槽本身的 pointer 事件——隱形 range 把手 1 px、iOS 只能拖把手——手機觸控拖／點、桌機滑鼠、鍵盤都量過）。剩 3 WARN（FG 卡吊繩、重播表兩組分隔細線）。前後對照 `new-games/hairpin-heat/qa/review-1211/art-1211/a21/A21_前後對照.jpg`。
  - check_code_drawn.py 加 WARN「range」：本地原生滑桿、或用共用 ModalSettings（其他 7 款未上線都用共用的 → 都是原生細線）。
  - 每手開轉卡頓（卡頓子代理：BoardBase 清單用 id 當鍵＋換條帶一步完成）加建置閘門 `design/check_board_keyed.mjs`（反向測試過）。同條件對照（上傳包＋同一份 stub、v16 與新版交替各兩輪、CPU×4、1440×900、line912 共 20 次）：v16 每次開轉都有 50–67 ms 的長格、100 ms 2/20；新版 11/20 次完全沒有長格、中位 0，但 100 ms 仍 2/20（偶發那格沒消失）。觸發 FG 那格 83 ms（v16 117–133，單次）。紀錄 `qa/review-1211/jank/hitch_P{1,2}_{v16,art}.log`、shell `jank/shells/v16_pkg`、`art1211_pkg`。
  - 打包：ship 全過（439 雜湊一致、Claude 複查閘門過）；preflight 0 FAIL／4 WARN（A21 小圖示 3、A9 來源名、B11 62 MB、B13 X 宣傳包）；B16 鎖屏量（probe_occ）回收後 v18：860／902／905／932／967 MB PASS（v17：854／904／896／916／957）、五張截圖看過；B17 三尺寸 PASS；D9 30 張 0 缺檔 0 錯誤。build-version.txt 改 12-11。上傳紀錄 `new-games/hairpin-heat/qa/upload/upload_1211_v17.log`、`upload_1211_v18.log`（434 檔）。v18 前在打包版又驗：turbo 四手、轉到一半停（turbo 開／關各三手）盤面都對 book（只有 CAR 格變 WILD）；超級免費一整輪（觸發卡、EXTRA LAP 槽填滿／快滿閃紅／+3 後清空、對決、大獎、結束卡 $231.20、回主遊戲餘額對）。截圖 `qa/review-1211/art-1211/pkgqa/`。B16 是鎖屏量（probe_occ），解鎖後要用原版探針再量一次。
  - 上傳前備份 `_upload_backups/HairpinHeat-before-art1211-20261211-140734.tgz`。
- **12-13 偶發 100 ms 那一格（Stone「做 先修這款」）**：原因是轉動中 178 格條帶 × 兩層 ≈ 356 個 ReelSymbol，書到那格一次生約 216 個，偶發再碰垃圾回收。試做「BoardBase 只掛視窗附近的格子」：沒缺格，但同條件各 60 手（負載 ≤ 7）≥100 ms 5/60 對 2/60、最長格中位同為 66.7 ms——這個負載下分不出來；主執行緒總工作量沒減少、掛格子時間兩輪都變多（掛／拆攤成持續工作）→ 不採用（今晚 v18 基準比 12-11 差，兩晚絕對數字不能互比），原始碼已還原 v18、平台仍 front v18／math v3。數字與工具見 `new-games/hairpin-heat/qa/review-1211/README.md`「12-13」。要再往下修只剩改條帶長度（墊格少＝轉動距離變）或只畫一層（遮罩做法要改），兩個都會動到畫面，要 Stone 決定。還原後重建過 `build/`：bundle 內容與上傳包 v18 相同、只差建置編號與檔名雜湊，所以 preflight 多一個 B3 WARN（staged index.html ≠ build/）——上傳包就是平台上的 v18，不要為了消 WARN 重打包；下次真的要出新版時 ship 會重建。preflight 12-13：0 FAIL／5 WARN（A21、A9、B11、B13＋這個 B3）。
