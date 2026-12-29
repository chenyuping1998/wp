# Ahoy Sweetheart

（12-10 前叫 Starboard Sweetheart；內部 id 仍是 YachtParty）

發行範圍：Only on Stake（house-rules G8；Stone 12-03：每一款都只上 Stake）

> **正式版（12-06）**——灰階過渡版（12-06 01:3x 的 front v1）已全部換成正式美術、音效、字型；`design/INTERIM.md` 清空、`design/INHERITED.md` 沒有未換的列、`design/WORK_IN_PROGRESS` 已拿掉。**12-11 送審 v12 → 12-13 退件（Low quality assets、Poor animations），鎖到 12-14 20:32；診斷 `new-games/yacht-party/qa/review-1213/`。**

正式包：/Users/stone/stake-engine/upload/YachtParty/（內部 id YachtParty，平台 slug ahoy-sweetheart（12-10 前 starboard-sweetheart），團隊 silver-stars）。

平台狀態：見下面「上傳紀錄」（最新 **2026-12-26 19:40：math v2＋front v23**＝背景會動＋長按空白鍵不再誤下注＋自動轉面板與長金額修正＋直式船長不再懸空；v22＝12-24 v21 加客人連線中獎的繩框；**v21＝卡片拿掉繩圈＋暗場改深藍＋重轉／聽牌減三層＋金額牌縮小壓盤框下緣＋兩連線繩子停在中獎輪**；v20＝12-22 人物手繪動作重拼＋BONUS 結束的牆不再靜止＋恢復局修正；v19＝快捷鍵修正；v18＝BONUS 第一局開轉不再卡＋FREE GAME 第一轉等轉場退完才開轉；v17＝轉輪動態照相撲猴＋轉輪時人物蓄力蹲低；v14–v16＝12-14 退件修正與補錄；v13＝12-13 開轉卡頓修正；之前 2026-12-10 21:5x：math v2＋front v12＝改名 Ahoy Sweetheart（logo、標題、slug ahoy-sweetheart）；v11＝12-09 官方自查修正（規則文案 16 語、回應牌、ENCORE 改名、BONUS 結束座位變暗、錯誤提示分句）；v10＝延後載入的圖抓失敗會重試；v9＝收線名片放大到 3/4 格；v8＝正式音效、手繪零件 C 批、型男期待動作、首次載入加快；未送審）。

## 這包有什麼

- 數學（`math/`，math-sdk `games/YachtParty/library/publish_files`；主遊戲／加注 12-04 定稿，三個購買 12-06 改價重做）：5×3、10 線，最高 20,000×。
  | 模式 | 價格 | RTP |
  |---|---|---|
  | base | 1× | 96.02% |
  | ante（加注） | 1.5× | 96.03% |
  | buy_bonus | 80×（12-04 為 39×） | 96.05% |
  | buy_fg | 100×（12-04 為 65×） | 96.05% |
  | buy_fg_deluxe（豪華 FREE GAME，12-06 新增） | 250× | 96.07% |
- 前端（`frontend/`）：S2 蔚藍海岸海報畫風。
  - 角色：MG 型男主持人、FG 女船長（遊戲裡鏡像），待機骨架＋10 個手繪逐格動作（12-05 Stone「可以」的 60 fps 節奏）。
  - logo B、FREE GAME 背景 B、BONUS 背景 C（Stone 12-06 選）；背景分物件會動；下注列第三版。
  - 符號：H1–H4、賓客 F（五階各自一套）、WILD、兩種 SCATTER 都有逐格動作（落地、中獎、待機）；小圖 A／K／Q／J／10 留手繪閃光待機。
  - BONUS 香檳塔：倒酒成功、倒塌失敗都是逐格 8 張（Stone 12-06「只畫香檳塔」）；聚光燈、煙火、收線框是手繪零件＋程式動作。
  - 等級條維持盤面上方橫條（Stone 12-06）；新字型（Stone 12-06）；音效 preview_1206 定案（Stone 12-06）。
- 商店圖（`thumbnail/`、`cover/`）：正式版（12-06 11:38，`design/build_store_art.py`）。背景是遊戲自己的港口底圖，人物是核准的全身母圖；縮圖只有主持人（G1b），封面檔是兩人。stakecli 不傳商店圖。**12-06 晚已在 Studio Media 放上**（見上傳紀錄「商店圖」那條）：平台的寬版 16:9 用男主角一人（Stone 選 B），不是封面檔的兩人構圖。

## 上傳紀錄

- **2026-12-26 19:40 — PUBLISHED front v23＋math v2**（只傳前端，數學沒動；沒送審）。工具、改前備份與量測在 `new-games/yacht-party/qa/v23-1226/`。
  - 背景會動：海面改成手繪筆觸的浪一直滾（底圖上原本死的波紋拆掉）、岸邊與甲板掛旗串、雲放大加快、BONUS 窗景隨船傾斜；開場頁和兩段轉場也有同樣的浪（開場頁的浪要包在常駐容器裡，不然載完才掛上去會蓋到卡片）。三個場景、橫直式都有。B22 背景 2 秒內有動的面積 23.7%（v22 同法 3.6%）。
  - 選單開著長按空白鍵不再誤下注（同一支測試：v22 選單 3 注、回合中 10 局、自動轉面板 4 局，v23 都是 0）。自動轉面板開著按空白鍵不再直接開始（A33）。下注選單長金額一行放完（A34，量到 MX$1,000,000.00）。
  - 直式 BONUS：船長身體原本在盤面上方 7 px 處被切平、香檳瓶甩出盤角時瓶底被切平，現在接到盤面後面；盤面下沉時她跟著動（直式 FREE GAME 同樣）；直式平板她往左移到盤面後面，不再站在盤面外半空切斷。
  - 直式平板開場頁：第三張卡片的字原本被 PRESS ANYWHERE 蓋住，卡片縮到牌子上方。
  - 按住空白鍵當成自動播放：進場卡用短倒數（約 2.7 秒，手動是 4.7 秒）自己走，按鍵本身不會按到 START（12-26 打包版實測 BONUS 進場卡；結算卡沒測）。
  - 手機記憶體（B16）是螢幕鎖著時用 `locked-screen-probe/probe_occ.py` 量的：1069／1106／1095／1227／1237 MB。同法量 v22 是 1123／1129／1168／1249／1290，v22 解鎖正式值 1089／1148／1150／1246／1276。
  - 沒重跑：官方自查、社交字稽核、真手機。送審前要補官方自查。

- **2026-12-24 00:5x — PUBLISHED front v22＋math v2**（只傳程式：bundle、version.json、index.html，刪 1 個舊 bundle，526 檔不變；`new-games/yacht-party/qa/audit-1223/v21/upload_v22.py`；重新 plan 0/0；**不送審**）。v21 發布後複查發現：客人圖騰的名稱是不帶數字的 `F`，`RINGED_CARD` 原本寫 `[HLF]\d` 沒對到，客人連線中獎沒有繩框 → 改 `/^([HL]\d|F)$/`。重打包後 B16 PASS（回收後閒置 1089／規則 1148／賠率表 1150／玩三手 1246／玩後開規則 1276 MB）、B17 PASS、D9 OK、preflight 0 FAIL／5 WARN（同 v21）。補拍 `qa/audit-1223/film_v22/`（book 3043 客人三連、book 1360 八朵玫瑰；0 page errors）：`v21/v22_guest_line_and_roses.jpg`。v21 那輪 13 情境沒有對 v22 包重拍（v22 只差這一行）。
- **2026-12-24 00:3x — PUBLISHED front v21＋math v2**（只傳前端：70 張圖＋bundle、version.json、index.html，刪 1 個舊 bundle，456 檔不變，包 55.9 → 53.4 MB；`new-games/yacht-party/qa/audit-1223/v21/upload_v21.py`、`upload_log.jsonl`；重新 plan 0/0；**不送審**；approval column new、locked、open false）。Stone 12-23「我要很精緻但不混亂」，實拍 v20 後附圖問了六題（`qa/audit-1223/decide/`），全選推薦：
  1. **卡片拿掉繩圈**（house-rules C7）：H1–4、L1–5、F0–4 的 14 張圖＋54 張逐格圖用 `design/strip_rope_rings.py` 去掉繩圈、以中心放大到 140 單位（`CARD_ART_ZOOM`＝477/436，SymbolIdle 的字母閃光路徑同乘）；`ypBoardWells.png` 的 15 個格線用 `design/flatten_wells.py` 補成紙色（來源留在 `design/_wells_src_1206/`）。**中獎的卡片照舊有繩框**：原圖的繩圈單獨存成 `ypCardRing.png`（256 px，`strip_rope_rings.py --ring`，來源 `design/_ring_src_1223/`），Symbol.svelte 只在中獎時疊上（只給 H／L／F，Scatter、WILD、座位、包廂本來就沒有）。**重裝卡片圖（install_symbols_a.py、tier_tiles.py）後要再跑 strip_rope_rings.py**；ship.sh 有 `--check` 閘門。
  2. **重轉／聽牌減三層**：拿掉沿框跑的星、輪內上升的星光（TeaseColumns）、落地煙塵（ReelDust：聽牌／重轉期間與結束那一輪都不出）、等待中 Scatter 背後的旋轉放射條（Symbol `glowRays`；真正觸發時的放射條保留）。留暗場、條紋繩框、箭頭、列燈、放大的 Scatter。
  3. **金額牌**（兩次問答，選 B）：無繩邊的芥末牌（`ypUiOptOn`）、深藍字，站在下注列上方往上長，橫式壓到盤框下緣那條繩、不蓋圖騰（`WinLines.svelte` PLATE、`stageLayout.roomUnderFrame`）；直式空位夠，整塊在繩下。字高：1920×1080 53 px、1440×900 40 px、1024×768 26 px、1000×452 24 px、390×844 20 px、400×225 10.6 px。FREE GAME 收集時金額牌一落下，收集算式牌就收掉（YachtFx）。
  4. **暗場改深藍**：`DIM_TINT 0x3d4c85`（原 0x707070 讓米色紙變土黃）。
  5. **兩連線的繩子**只畫到最後一個中獎輪（原本固定畫到第 3 輪，指到沒中獎的圖騰）。
  - 閘門：B16 PASS（回收後閒置 1103／規則 1144／賠率表 1132／玩三手 1245／玩後開規則 1285 MB；量測時另有別的工作階段的無頭瀏覽器在跑）、B17 PASS、D9 截圖 OK、preflight 0 FAIL／5 WARN（A5 直式轉鈕列層級、A9、B11、B13、B3，都是 v20 就有的）。打包版實拍 13 情境（`qa/audit-1223/film_v21/`，計畫 `plan_v21.json`）0 page errors、0 缺回應；新舊對照 `qa/audit-1223/v21/before_after_lines3.jpg`。
  - 沒驗：大金額（$100 下注的 5,000×）在新金額牌上沒重拍（字寬上限沿用舊邏輯）；turbo 下的重轉；聲音沒動也沒聽；官方 self-check、social_text_audit、ui_center_audit 沒重跑；X 宣傳包沒做；平台送審說明仍寫 Starboard。
- **2026-12-22 13:4x — PUBLISHED front v20＋math v2**（只傳前端：151 張人物圖＋bundle、version.json、index.html，刪 1 個舊 bundle，374 檔不變；`new-games/yacht-party/qa/bonus-end-1222/upload_v20.py`、`upload_log.jsonl`；**不送審**；approval column new、locked、open false）。三件事：①**兩位人物的手繪動作重拼**（Stone「好 修 修完發佈」）：褲子、鞋、外套、沒在動的手整段用同一組像素，只有頭、在動的手、帽子／名片換圖；同時換掉會把臉弄斑駁的調色（tone.py→tone2.py）。A27 主持人 gaze_dud 最大 56.9%→0、win_big_loop→0；三段揮帽（主持人 win_big／win_big_end、船長 win_big）膝蓋真的會彎，宣告在 `design/drawn_boil_overrides.json`，扣掉彎膝後最大只剩 0.3%／3.8%。紀錄 `new-games/yacht-party/review-1222-cast-hold/README.md`。②BONUS 結束的手繪煙火牆一直漂移、離開時放大吹散（原本靜止約 0.27 s，Stone 選 A；`qa/bonus-end-1222/README.md`）。③12-20 恢復局修正（`utils.ts`）。preflight 0 FAIL／5 WARN（A5 直式轉鈕列既有層級、A9 內部識別字、B11 六張 PNG ≥ 1 MB、B13 宣傳包未做、B3 只有開發用 devBooks.json 較新）；A16 0 件待確認；B16 PASS（**螢幕鎖住，用 locked-screen-probe 量**：閒置 1122／規則 1164／賠率表 1165／玩三手 1246／玩後開規則 1275 MB；同日 11:35 解鎖時量前一版 1124／1185／1171／1250／1294）；B17 PASS。
- **2026-12-17 16:4x — PUBLISHED front v19＋math v2**（只傳前端，`new-games/hairpin-heat/qa/shortcut-1217/yacht/upload_v19.log`；**不送審**；get_game approval column new、locked、open false）。v19＝v18 只改快捷鍵（移植 Static Shift 12-17 官方自查 [171]／[222]）：Shift+↑／↓ 改下注、Shift+B／F 開購買、Shift+A 開自動轉，只在空盤面才有作用——開著任何視窗、重播中都不動；送出前用模式全價（買 80× 就看 80× 下注）比餘額。重現（修正前的舊包，同一份深層路徑＋假 RGS）：在購買確認視窗按 Shift+↑ 下注變 $2、按確認什麼都沒送；按 Shift+↓ 變 $0.50 照半價買；重播結束按 Shift+B／F 在重播上開出購買選單（顯示餘額不足）、Shift+A 開出自動轉。修正後：確認視窗裡按鍵不改價、照 $1 買；重播裡三個鍵都不開東西、空白鍵只重播；空盤面 ↑／↓／B／A 照常；買完特色遊戲回主遊戲點空白鍵、按住都送一般轉、沒有餘額不足提示；餘額 0 什麼都不送。重播頁只有 Pixi 文字樣式的舊警告（修正前就有）。證據 `new-games/hairpin-heat/qa/shortcut-1217/runtime/out_yacht_*`（before＝修正前舊包、repro／regress＝修正後，USD 1440、社交 SC 1440、390）、驗包 `new-games/hairpin-heat/qa/shortcut-1217/yacht/`。上傳只換 bundle、index.html、version.json（刪舊 bundle），重新比對 0。preflight 0 FAIL（新閘門 A24／B19 PASS）；手機記憶體螢幕鎖著用 probe_occ 量：回收後 1111／1173／1160／1235／1252 MB（預算內，五張截圖看過）；下注列、打包版截圖 OK。WARN 逐條：A5 直式轉輪列按鈕層級（範本尺寸，舊）；A9 src 有來源名稱 19 檔（內部識別字）；B11 6 張 PNG ≥1 MB（盤面井格、大獎字卡等，這次沒動素材）；B13 X 宣傳包（送審版定了才做）；B3「src 比 build/ 新」＝只有 ship 在建置後寫的 `src/dev/devBooks.json`，同一份報告 `PASS [B3] staged frontend ＝ 目前 build`。ship.sh 這次 exit 1：它最後一步的 preflight 擋在 B16／B17「量的不是這一包」（剛換包、還沒重量），重量後單獨 preflight 0 FAIL；preflight 之後 ship 只剩 --zip 才會跑的壓縮，上傳資料夾沒被再動。
- **2026-12-15 10:01 — PUBLISHED front v18＋math v2**（只傳前端：新 bundle、version.json、index.html 共 3.66 MB，刪舊 bundle，525 檔不變；`new-games/yacht-party/qa/upload_1215b.log`；**不送審**）。v17 錄影時發現的兩件事（v17 以前就有），證據與量測方法：`new-games/yacht-party/qa/2026-12-15-first-spin/`（README）。
  - **BONUS 第一局開轉卡一下 → 修好**：在這台 M2 的真 GPU 上量過，問題確實存在，第二局以後不卡。第一局開轉時第一次用到模糊濾鏡、15 張座位卡的遮罩（點太多、沒辦法合批，自己有一支著色器）和轉條貼圖，那一格要現場編譯、建立。修法是新增 `src/components/BonusSpinWarm.svelte`：進 BONUS 的轉場白牆全不透明的那段（第 3.05–3.25 秒，切場前），用 1% 透明度把同一組模糊、遮罩、轉條畫一次，讓 GPU 在牆後面先準備好。進 FREE GAME 不畫；轉場長度不變。`BonusBoard.svelte` 只把轉條與模糊參數抽到 `constants.ts` 共用，畫法不變。
    - 修前第一局最長一格：WebGPU 181／18／186／138／44 ms，WebGL 226／22 ms（7 次，大小看著色器快取冷熱）。
    - 修後第一局最長一格：8 次都 ≤ 19 ms（WebGPU 冷、熱快取，無頭版 ×2，加速模式，WebGL ×3）。
    - 代價：預熱的那一格 22–55 ms，落在白牆蓋住整個畫面的時候，看不到（`sheets/bonus_warm_under_wall.jpg`）。
  - **FREE GAME 第一轉在轉場淡出時就開轉 → 等轉場膠片退完才轉**：轉場在第 4.3 秒交回遊戲，但膠片到 4.5 秒才退完。`bookEventHandlerMap.ts` 用 `refTiming` 算出這 0.2 秒（`FILM_CLEARS_AFTER_HANDOVER`）：FG 進場後先等這段才開第一轉；BONUS 第一局等待改成取「原本等待」和「膠片剩餘時間」較長的那個（一般速度原本 0.2 秒不變，加速模式原本 0.15 秒、早了 0.05 秒，一起修掉）。轉場本身不加長。
    - 修前：船長蓄力在轉場第 4.30 秒，輪子 4.35 秒，膠片還有三四成蓋在盤面上。
    - 修後：一般 4.51／4.56 秒，加速 4.51／4.54 秒；BONUS 第一局 4.51 秒。都在膠片退完之後（`sheets/fg_first_spin_before_after.jpg`）。
  - Claude 角色複查：這次改到 `bookEventHandlerMap.ts`（在複查指紋裡），所以重跑。22 段的證據逐格相同，全部沿用；報告 `qc-hub/claude-review/reports/starboard-sweetheart/20261215-093549-e6b832`，待確認 0 項，沒有 API 費用。
  - 量測：
    - bar_audit 三尺寸 PASS。
    - 打包版截圖 D9 30 張，0 個缺檔、0 錯誤。
    - 手機記憶體（B16）：回收後 閒置 1134／規則 1174／賠率表 1165／玩三手 1242／玩後開規則 1326 MB → PASS，五張截圖看過。原始峰值（還沒回收的 JS 垃圾）玩三手 1535 MB 跳 WARN，回收後 1224。
    - B16 的 A/B：同一台機器、同一時間把 v17 包重量一次，得到 1095／1140／1155／1221／1261，峰值沒有 WARN。新版在 GPU 上多 16 張圖、14 MB。用 Chrome 照同樣時間表跑兩版，逐張列出 GPU 上的圖名比對（`tools/tex_diff.mjs`）：閒置和玩三手後兩個時間點，新版都沒有任何 v17 沒有的圖；兩版只差主持人待機舉帽動作（host-tip）的 16 格，這次反過來是 v17 多。WebKit 那次多的 16 張沒有列出名字，只從張數和大小（16 張 × 約 0.9 MB ≈ 14 MB）**推定**是同一組舉帽格，也就是看那個待機動作剛好有沒有落在量測時段。
  - **發布包本身跑過 feature**（`tools/pkg_probe.mjs`：上傳包＋試玩 stub、無頭 Chrome 真 GPU、強制主遊戲觸發局；從音效開始的時間讀拍點，因為發布包沒有開發用的掛鉤）：
    - BONUS（局 65817）：第一局開轉在轉場第 4.508 秒（1440×900）、4.509 秒（390×844 三倍）。第一局最長一格 18／22 ms。預熱那格 24／21 ms，落在第 3.26–3.28 秒的白牆下。
    - FREE GAME（局 7876，選氣球倒數約 30 秒後才轉場）：第一輪停在轉場第 5.004／5.006 秒，和開發版修後一致（修後 5.007–5.025 秒，修前 4.816 秒）。
    - 四次都 0 錯誤。
    - 其他進入路徑也查過（程式＋試玩資料）：只有兩個地方跑進場轉場，BONUS 第一局等待和 FREE GAME 進場等待各管一個。所有 FREE GAME 局（一般、加注、買 FG、豪華 FG，共 665 局）都在第一轉前先走選氣球。中途接回 feature 時沒有轉場，也就沒有膠片要等。
    - preflight 0 FAIL · 4 WARN：A5、A9、B13 和 v17 相同，加上 B16 原始峰值（如上）。
  - **沒做的**：
    - 真機（iPhone 等）。
    - 修前修後的逐格時間和截圖表是開發版 1440×900 量的；發布包只量了拍點時間和最長一格（見上），沒有錄影。
    - 人工閘門（social_text_audit、官方 self-check、ui_center_audit）沒重跑，這次只動演出時序和 GPU 預熱，HTML 面板沒動。
    - X 宣傳包仍缺（B13）。
    - 商店縮圖、封面沒換。
  - **量到但沒修**（以前就有，不在這次範圍）：
    - 一開局主遊戲第一轉在冷快取時卡 133–218 ms（轉輪模糊）。
    - BONUS 入場面板第一次出現卡 130–472 ms。
    - FREE GAME 第一轉固定有一格約 50 ms。
    - feature 第一轉時下注列還在淡入一半。
    - Tunnel Teller 用同一套交回時間（4.3 秒交回、膠片 4.5 秒才退），可能也有提早開轉的問題。
- **2026-12-15 01:1x — PUBLISHED front v17＋math v2**（只傳前端，`new-games/yacht-party/qa/upload_1215.log`；**不送審**）。Stone 12-14「轉輪動態像相撲猴那樣，然後轉輪時人物也要有蓄力動態像相撲猴」。證據 `new-games/yacht-party/qa/2026-12-15-spin-charge/`（README 說明每個資料夾；`pre_softness_fix/` 是修正前錄的，不代表這版）。
  - **轉輪＝相撲猴主遊戲那套**（constants.ts，數值照抄 SPIN_OPTIONS_DEFAULT／FAST，換算成我們 160 px 的格子）：五輪 100 ms 依序起轉、先回拉再跑、停前減速＋0.12 格回彈；停輪間隔 0.2 s。實量（無頭 Chrome、按下起算）第 1–5 輪 1.13／1.33／1.53／1.73／1.93 s（原本 0.6 s 起、隔 0.3 s、最後約 1.8 s → 一手多約 0.13 s）。turbo 照相撲猴整排一起落（約 0.33 s）。**沒動的**：聽牌慢停長度（被聽的輪仍隔 2.3 s、turbo 1.6 s，A7）、重轉盤與 BONUS 盤自己的小轉輪。refTiming 的 spinToStop 0.6 s 現在只是下限、不會卡住。
  - **人物轉輪時蓄力蹲低＝相撲猴那招**（相撲猴 DEPTH 42／PULSE 5／LEAN 4／SQUASH 0.025／OVER 5 原值；`new-games/yacht-party/art/cast/tools/add_ready.py` 在兩個骨架加 ready_in／ready／ready_up，腳底不離地、大腿縮短＝膝蓋朝鏡頭）。比例對照（只讀相撲猴，同一支 headdrop.mjs 量兩邊的 Spine 骨架）：兩邊身高都約 1,400、腰都掉 37–42（約 3%）；頭 相撲猴掉 31–36、甜心掉 46–53 → 同一個「整隻往下沉＋前傾」的動作，甜心上半身沉得還稍多。主遊戲按 SPIN 主持人蹲、FREE GAME 每手／BONUS 每輪船長蹲、重轉盤主持人再蹲；最後一輪停約 80 ms 後站起（胸口多抬 5 再回）。turbo 也蹲（同相撲猴）。**取代 12-13 起的每手「開轉脫帽」小反應**（核准動作表 12-05 外的新動作）。
  - 接手規則（Cast.svelte）：中獎點頭／聳肩／丟卡／大獎／升級等任何拍點，先從當下高度站起（聽牌、大獎 2 倍速）再接；聽牌期間不再蹲回去；FREE GAME 兩手之間先站起約 0.4 s 再蹲；蹲的過程按到「站起」會從同一個高度站（不跳格）；6 秒保險；連線錯誤也會站起。
  - **複查抓到並修好**：Claude 複查量測候選「船長 shinF 單格移動 14.1 px」（第二輪判非缺陷）→ 自己量確認是真的：add_ready 寫的腿 IK 鍵沒帶 softness，Spine 讀成 0 → 從待機混進來 2–3 格腿突然打直、0.16 s 交棒時膝蓋一格跳 10.1（主持人）／13.9（船長）骨架單位；站起混回待機也跳 2.3。修法：腿 IK 鍵帶上約束自己的 softness（60.5–62.5）→ 每 1/120 s 最大位移 0.32／0.34（蹲）、0.88／0.81（回待機；待機本身 0.5）。**實機前後對照**（同設定 1440×900、遊戲時鐘 0.1 倍、修正前用 --swap 換回沒 softness 的 cast.json）：修正前主持人 +157 ms 腿部 8 ms 內 2,290 px 變化（前後 400–600）、船長 +179 ms 2,412 px；修正後同時間 200 上下、膝蓋連續（sheets/knee_handover*.jpg）。已寫進 tooling-pitfalls「Spine 4.x IK 時間軸的鍵沒寫 softness＝0」。
  - **修正後的實錄**（qa/…/logs，new_*）：主遊戲空轉 1440×900 與 390×844（直式腿在盤面後面）、FREE GAME 兩手（第一手在轉場溶接時就開轉＝本來就這樣）、BONUS 第一輪。修正前錄的（pre_softness_fix）另外看過：連線獎、聽牌（站起 0.2 s 接舉眼鏡）、重轉盤、turbo、急停 fg3、FREE GAME 全場、BONUS 每輪、丟卡局、升級局、蹲到一半塞點頭／聳肩／丟卡，1440×900／1280×800／1024×768／390×844 越界夾住 0 次——這些接手路徑只差在交棒那 0.16 s 的腿，邏輯沒改。
  - 驗收：關節逐格（修正後骨架，每 0.12 s、亮／暗底、跟著關節走）兩位乾淨；新縫隙最大值都是本來就有的空隙（主持人舉手與頭之間、船長酒瓶與外套之間）。**silhouette 檢查**：發布版沒有這三段動作（其他動作、骨頭、皮膚、圖集與發布版逐位元組相同），所以比的是「蹲 vs 站」：silhouette_diff.py 跑了但 389–489 個區塊幾乎都是整隻下沉 42 的邊緣位移（西裝奶油色又和工具底色太近），沒有逐塊看；實際檢查的是 alpha 輪廓：每格都是一整塊身體、沒有新破洞，唯一新封閉區是站起過衝時酒瓶頸碰到外套下襬（接觸乾淨）。Claude 複查 20261215-003305-a00244：待確認 0、第二輪排除 0、風格建議 29（含「主持人蹲的幅度偏小」：照相撲猴原值、按比例不比相撲猴小；**Stone 12-15 選維持現在深度**（不加深），疊圖 `qa/2026-12-15-spin-charge/sheets/crouch_depth_overlay.jpg`）；qc-hub config 這款加 ready_in／ready／ready_up（以前只審 idle）。castMeasure 版面數字不變。
  - 發布包確認：upload/YachtParty/frontend/assets/castSpine43/{host,captain}/cast.json 的 ready_in／ready／ready_up 腿 IK 鍵都帶 softness（手臂約束本身 softness 0，不受影響），和 app static 逐位元組相同。姊妹作掃描（唯讀，所有 worktree＋new-games 共 247 個有 softness 的骨架）：0 個漏寫；Static Shift／Hairpin Heat 的蹲沒有 IK 鍵、Fishnet 約束沒有 softness → 不受這個坑影響。
  - **另外發現（本來就有，沒修）**：BONUS 第一輪開轉時遊戲卡約 0.2–0.3 s（無頭 Chrome 軟體繪圖；把蹲換成待機內容照樣卡 305 ms → 不是蹲造成的，第二輪起不卡）。真機沒量。
  - 量測：bar_audit PASS（1000×452／390×844／1920×1080）；手機記憶體回收後 閒置 1123／規則 1158／賠率表 1155／玩三手 1239／玩後開規則 1279 MB → PASS；打包版截圖 D9（1000×452／390×844 十張，0 個缺檔請求、0 錯誤）逐張看過；preflight 0 FAIL·3 WARN（A5、A9、B13 同 v16）。
  - **沒做的**：真機；送審前的人工閘門（social_text_audit、官方 self-check、ui_center_audit）本輪沒重跑（只改角色動作與轉輪節奏，HTML 面板沒動）；X 宣傳包仍缺（B13）。
- **2026-12-14 01:5x — PUBLISHED front v16＋math v2**（只傳前端：bundle、version.json、index.html，`new-games/yacht-party/qa/upload_1214c.log`；**不送審**）。急停觸發局（7000，按下後 350 ms 急停）丟卡在 0.6 秒開始，帽子還壓在眼前就一格跳成丟卡起手（`qa/review-1213/film_slam7000_350`）→ Cast.svelte 丟卡遇到脫帽還在做：脫帽剩下的畫格加速在 0.12 秒內做完、丟卡從稍後一點接上，卡片照原時間離手（和聽牌放下手同一招）；修後錄影 `film_slam7000_350_fix` 帽子先戴回再掏卡，沒有跳格。Claude 複查新報告 20261214-012207-8a9865（reviewed）；bar_audit PASS；手機記憶體回收後 閒置 1081／規則 1128／賠率表 1133／玩三手 1254／玩後開規則 1286 MB → PASS；preflight 0 FAIL、3 WARN（同 v14）。
- **2026-12-14 01:3x — PUBLISHED front v15＋math v2**（只傳前端：bundle、version.json、index.html，`new-games/yacht-party/qa/upload_1214b.log`；**不送審**）。v14 發布後補錄（`new-games/yacht-party/qa/review-1213/film_beat*／film_ru_portrait／film_de_43／film_ru_countdown`，0 錯誤）抓到一項：**直式選氣球的倒數牌掉出螢幕右緣**（緞帶在直式幾乎滿寬，牌放在緞帶尾端）→ 直式改掛在緞帶正下方（YachtFx.svelte），390×844 俄文 10→2 都看得到；橫式／4:3 不變。
  - 補錄看過沒問題的：直式俄文＋1024×768 德文的 FG 入場情書面板、聚光燈特殊緞帶（煙火緞帶只在 16:9 英文看過）、收集金額、FG 結算；直式 BONUS 68×（SUPER）結束的煙火雲牆蓋滿全螢幕、結算邀請函「СУПЕРВЫИГРЫШ · В БОНУСЕ」放得下（功能結束不放大獎牌，只走結算面板，所以 fromFlash 路徑實際上用不到）；EPIC 牌 stub 沒有主遊戲的書（EPIC 的書都是 FREE GAME，功能結束不放牌），只用合成書（19935 改成 250×）在直式俄文與 4:3 德文看過，黃字靠墨邊讀得到，直式最小但 1:1 看得清；開轉脫帽（0／9／117／339／10955）平常轉不切到其他動作，聽牌舉眼鏡等脫帽做完才舉；**急停會切到**，見 v16。
  - 量測：bar_audit PASS；手機記憶體回收後 閒置 1127／規則 1169／賠率表 1183／玩三手 1265／玩後開規則 1303 MB → PASS；preflight 0 FAIL、3 WARN（同 v14）。
  - **沒做的**：v14 起沒重跑的人工閘門——社交字稽核（social_text_audit，含反向測試）、官方 self-check、ui_center_audit（這幾輪只改圖與遊戲內演出，HTML 面板沒動）；慢速網路（Fast 4G）實測——功能才載的圖在網路慢時，面板最多等 2.5 秒、緞帶在圖到之前用紙票代替，這兩個切換沒有量過；德文 4:3 的 BONUS 結尾沒錄到（直式俄文有）。
- **2026-12-14 00:4x — PUBLISHED 退件修正（Low quality assets、Poor animations）：front v14＋math v2**（只傳前端 6.2 MB：上傳 18 檔、刪 3 個舊 bundle／樣式、510 檔不變，`new-games/yacht-party/qa/upload_1214a.log`；**不送審**，鎖到 12-14 20:32，送不送由 Stone 決定）。Stone 12-13「轉場、各種字卡等等的都要改」「做到上傳發布不要我確認」。診斷與錄影對照：`new-games/yacht-party/qa/review-1213/`（README、film_v13*／film_new*、sheets／sheets_new、intro_new）。
  - **中獎表演（Tunnel 12-11 同款）**：圖騰放大 1.3 → 1.08、拿掉每格放射光、繩子只拉到最後一個中獎輪、金額牌移到盤面下緣、遮罩改全螢幕柔邊。
  - **角色**：按轉動、FG 每手、BONUS 每輪都有小反應（react_small；turbo 不做；不切斷正在演的手繪動作）。
  - **新手繪圖**（生圖單 `new-games/yacht-party/art/2026-12-13-cards-transitions/`，安裝 `design/install_cards_1213.py`、紀錄 `design/art_cards_1213.json`）：開場三張說明卡各自一張；FREE GAME 面板＝情書信封、BONUS 面板＝VIP 邀請函（字排進各自留白區、按鈕掛下緣）；轉場最高點的純白／紙霧換成煙火雲牆（進 BONUS）與浪花金幣玫瑰牆（回主遊戲；不透明、永遠 ≥1.36 倍蓋滿）；BONUS 結束白閃換成同一面煙火牆接大獎；大獎牌四級新家族（BIG／SUPER／MEGA／EPIC，標題在牌內、金額在下掛票券；MAX WIN 用 MEGA 牌）；FG 特色與選氣球標題改燕尾緞帶。
  - **程式畫的 UI 清零**：彈窗 × 改手繪鈕、音量條改手繪條（ON/OFF 16 語）、規則與購買窗改手繪票券框。check_code_drawn 原始碼 0 FAIL，preflight 的 CODE_DRAWN_LEGACY 拿掉這款。
  - **記憶體**：開場卡在開機集（比舊空白模板多約 0.3 MB）；面板、雲牆、緞帶是功能才載（featureArt），面板開之前最多等 2.5 秒；舊 ypPanel 不再載入。
  - **驗證**：同書號錄影對照 v13（FG 7000、BONUS 32177、大獎 1360／19935、FG 封頂 25647，0 錯誤；sheets_new/）；開場頁 1920／1280×800 de／1024×768 fr／1366×768 hi／390×844 ru、ar；打包版深層路徑截圖 30 張 0 缺檔 0 錯誤（第一次 1000×452 購買窗多 13 px 會捲動 → 加注列票券邊在矮螢幕改細，重打包後 0 失敗）；bar_audit PASS；手機記憶體回收後 閒置 1111／規則 1177／賠率表 1166／玩三手 1259／玩後開規則 1289 MB → PASS（v13：1139／1172／1167／1255／1280）。探針三手沒進功能，功能才載的新圖（面板、雲牆、緞帶，約 +21 MB）沒量到。Claude 動畫複查：16 段全部沿用、抽樣未發現問題。preflight 0 FAIL、3 WARN（A5 uiTheme 直式轉動列大小階層＝舊有、A9 內部識別字有來源名＝舊有、B13 X 宣傳包＝核准時才做）。
- **2026-12-13 — 審核退件（第一次）：front v12＋math v2**（12-11 17:44 Stone 送審；三位評完，標籤 **Low quality assets**、**Poor animations**，沒有評語；鎖到 **2026-12-14 20:32 台北**）。v13（開轉卡頓修正）是退件後才發布、評審沒看到。平台上的送審說明開頭仍是「Starboard Sweetheart」，重送前要改。診斷：`new-games/yacht-party/qa/review-1213/`。

- **2026-12-13 11:5x — PUBLISHED front v13＋math v2：開轉卡頓修正（移植 Hairpin Heat review-1211）**（只傳前端 3.6 MB、515 檔，數學不動；**不送審**；`new-games/yacht-party/qa/upload_1213a.log`）。Stone 12-13「做 先修這款」→ Hairpin 之後移植到其他未上線遊戲，這款是第一款。
  - **改了什麼**：盤面清單用格子 id 當鍵（`src/components/BoardBase.svelte`）＋共用轉輪 `packages/utils-slots/src/createReelForSpinning.svelte.ts` 新增 opt-in `keepCellsMounted`（預設關，其他遊戲不受影響；開了以後換條帶與新位置同一步、停住的盤面重新轉時換新 id），這款在 `stateGame.svelte.ts` 打開。建置閘門 `design/check_board_keyed.mjs`（接在 build 裡，反向測試過）。
  - **量測**（上傳包 v12 對新版、交替各兩輪 × 20 手、lineWin 書 0、CPU×4、1440×900、負載 < 6；工具 `new-games/hairpin-heat/qa/review-1211/jank/tools/gen_hitch.mjs`、`gen_gated.sh`）：書到那格 v12 中位 50 ms（每手幾乎都有 50–67 ms 長格）→ 新版中位 0、最大 50；開轉整段最長格中位 50 → 0；兩版都沒有 ≥100 ms。
  - **畫面驗證**（兩版同一本書並排）：一般轉、SCATTER 重轉一次／兩次、期待轉慢動作逐格（`jank/film/y12`、`ykey`）；FREE GAME 整場（1586）、BONUS 整場（32177）、轉到一半按停、按住空白鍵 turbo 連轉（`jank/rounds/`）：沒有缺格、疊格，結束盤面與餘額兩版相同。
  - 打包：ship（`qa/ship_1213a.log`）；preflight 0 FAIL · 5 WARN（A21／B18 程式畫 UI＝Stone 12-11 這款先只提醒、A5 直式轉動列比例、A9、B13，同 v12）· 1 INFO（`qa/preflight_1213a.log`）；B16 回收後 閒置 1139／規則 1172／賠率表 1167／玩三手 1255／玩後開規則 1280 MB PASS（v12 同區間），五張截圖看過；B17 三尺寸 PASS；D9 30 張 0 缺檔 0 錯誤（`qa/2026-12-13-package-ui/`）。
  - 設定面板的音量條仍是共用的原生細線（A21 提醒）：換手繪要本款的槽圖，是生圖單，另外排。

- **2026-12-10 21:5x — PUBLISHED front v12＋math v2：改名 Ahoy Sweetheart**（只傳前端 4.2 MB、515 檔，數學不動；**不送審**；`new-games/yacht-party/qa/upload_1210c.log`）。Stone 12-10：「名字太長，保留 Sweetheart、前一個字短一點」。四個 4 字母候選在 Stake 當日 sitemap（17,267 款，`research/stake-sitemap/slugs-2026-12-10.txt`）全字查 0 款、網路查無同名老虎機（house-rules G7）；Stone 選 **Ahoy**（外站有海盜題材 Ahoy Royale／Ahoy Matey，不在 Stake）。
  - **改了什麼**：logo＝Codex 照原錦旗重畫 AHOY／SWEETHEART（`new-games/yacht-party/art/2026-12-10-logo-ahoy/`，Stone 選 a；錦旗外框與原本同尺寸 1736×717），`design/install_logo_ahoy.py` 裝 `ypLogo.png` 和開機畫面 `boot/ypLogoBoot.webp`；分頁小圖（救生圈）沿用。網頁標題、規則標題、16 語規則開頭的遊戲名；原始碼註解同步。舊名備份在 art/2026-12-10-logo-ahoy/old/。
  - **殘字閘門**：`check_package.py` RETIRED_TEXT 加 `starboard`（不分大小寫）、ship.sh preflight `--source-names` 加 Starboard。
  - 平台：Studio 遊戲名稱改 Ahoy Sweetheart、slug 改 **ahoy-sweetheart**（Claude 用 Stone 的 Chrome，Stone 12-10 指定；Settings 頁存檔成功）；3:4 縮圖在 tile 編輯器把標題第一行改成 AHOY（原地取代，243 KB，仍標 Current game tile、In review）；16:9 封面沒有標題字，不用動。截圖 `new-games/yacht-party/qa/2026-12-10-rename/studio_*.jpg`。內部 id（YachtParty 資料夾、gameID、qc-hub id starboard-sweetheart、角色 id）不動。`qa/upload_publish.py` 預設 slug 改 ahoy-sweetheart。
  - 驗證：preflight 0 FAIL · 3 WARN（A5、A9 是 Tunnel／Pickle 內部名稱、B13，同 v11）· 1 INFO（`qa/preflight_1210c.log`）；上傳包 `grep -ri starboard` 0 檔。B16 回收後 閒置 1125／規則 1183／賠率表 1173／玩三手 1243／玩後開規則 1277 MB（PASS；第一次量時我同時在操作 Chrome，閒置讀到 1242，貼圖 134 張 149 MB 和 v11 完全相同，安靜重量回到 1125；`qa/phone_memory_1210c.log`／`1210d.log`），五張截圖看過。B17 三尺寸 PASS（`qa/bar-shots-1210c/`）。打包版深層路徑 30 張、0 個讀不到的請求（`qa/2026-12-10-rename/package-ui/`）：開場頁三尺寸、規則標題都是新名字。Claude 動作複查全部沿用（只動註解與 logo，無 API 費用）。
  - 送審描述改名 `new-games/yacht-party/submission/送審描述_AhoySweetheart.txt`（舊檔移到 `submission/_old/`）。

- **2026-12-10 12:4x — PUBLISHED front v11＋math v2**（只傳前端 3.74 MB、515 檔，數學不動；**不送審**；`new-games/yacht-party/qa/upload_1210a.log`）。Stone 12-09 看完官方自查四題全選推薦：「修完出 v11 再送」「[217] 改成回應牌」「[253] 改掉 REEL IN 名稱」「BONUS 結束寫明＋座位客人變暗」。
  - **改了什麼**（只動 app 本地；數學、books、config.ts、美術、共用 packages 都沒動）：
    - 16 語文案（`qa/2026-12-10-v11-fixes/apply_copy.py`）：女生「拿著回應牌」、價值寫在牌上；等級寫明「型男落地就算、下一局起生效」；BONUS 寫明結束時還在座位上的回應牌不算、只有包廂付分；邀請卡改名「型男名片」（Host's card）＋圖示；寫明 FREE GAME／BONUS 都不能再觸發、BONUS 是「3 張以上 VIP 卡」；控制說明加聲音列、大獎可略過列。
    - 收線（REEL IN）改名 **ENCORE／安可**（氣球獎 MORE ENCORES／更多安可）；16 語都沒有舊字。
    - 賠率表加「回應牌數值」：FREE GAME、BONUS 每一級的女生圖＋牌圖＋倍數與目前押注金額（讀 config.fgTiers／config.bonus.tiers）；320 寬不再橫向捲動（v10 就有）。
    - BONUS 結束時沒進包廂的座位（女生＋價格牌）350 ms 內暗到約 42%，包廂維持亮。
    - 錯誤提示分句：餘額不足／超過限額（ERR_GLE）／連不上伺服器（開局失敗、網路錯誤、ERR_VAL）／一般錯誤；網址錯誤時錯誤視窗不再被載入卡擋住。
    - BALANCE／WIN 數字擺正（原本低 1–2.5 px）；社交模式購買視窗「1.00 GC」不換行。
  - **驗過**：子代理在 build 上逐項驗（`new-games/yacht-party/qa/2026-12-10-v11-fixes/`：7 語 × 4 尺寸規則／賠率表、錯誤五種 en＋zh、BONUS 結束 1440／425／turbo／續玩／重播、ENCORE en＋zh 整局、social_text_audit XGC PASS＋反向測試 FAIL）；角色動畫複查 16 段全沿用（證據逐格相同，`qc-hub/claude-review/reports/starboard-sweetheart/20261210-123254-75ef16`）；`design/check_math_bundle.py` 原本寫死 10,000× 上限、改成讀 config（20,000×），5 模式 0 筆賠付不符、RTP 96.02–96.07%。
  - **B16（`qa/phone_memory_1210a.log`）**：Stone 自己的 Chrome 開著（沒動它），沒有其他測試瀏覽器；回收後 閒置 1144／規則 1172／賠率表 1190／玩三手 1252／玩後開規則 1288 MB PASS（預算 1150/1250/1250/1350/1350），貼圖 134 張 149 MB，掉線還原 OK，五張截圖看過（`qa/phone_memory_1210a_shots.jpg`）。閒置仍只有約 6 MB 餘裕（v11 沒動閒置載入的東西）；這次原始峰值比 v10 那次高（閒置 1321、賠率表 1362），閒置沒改也高，看起來是這次量測的回收時機。
  - B17 下注列 PASS（數字和 v10 相同，`qa/bar_audit_1210a.log`）；D9 打包版 30 張 0 缺檔 0 錯誤 0 期望失敗，逐張看過（`qa/2026-12-10-package-ui-v11/`、總覽 `qa/package_ui_v11_sheet.jpg`）；preflight 0 FAIL·3 WARN（A5／A9／B13，同 v10，`qa/preflight_1210a.log`）。
  - 送審描述已改成 v11 用字：`new-games/yacht-party/submission/送審描述_StarboardSweetheart.txt`（12-10 改名後是 `送審描述_AhoySweetheart.txt`）。
  - 原始碼未 commit。
- **2026-12-09 09:0x — PUBLISHED front v10＋math v2**（只傳前端 3.57 MB、515 檔，數學不動；**不送審**；`new-games/yacht-party/qa/upload_1209a.log`）。Stone 12-09「加重試出 v10」。
  - **改了什麼**：延後載入的圖抓失敗會重試，只改兩個檔，圖、字、數學都不變。
    - `src/game/afterArt.svelte.ts`：開場後才載的 49 張（FREE GAME／BONUS 底圖與零件、轉場、大獎板）第一輪照舊每次 4 張、依需要順序抓；抓失敗的不再整場留空白替代圖，改在 2、5、10、20、40 秒後重抓，之後每 60 秒一次，直到全部到齊；瀏覽器回報恢復連線（online）時立刻重抓；每張只警告一次。pixi 8.8.1 抓失敗會清掉那個網址的快取（Loader.load 刪 promiseCache），同一網址可直接再抓。
    - `src/game/featureArt.svelte.ts`：FREE GAME／BONUS 專用零件在觸發時抓失敗，2、5、10 秒後再試，同一場特色內就能補上（晚到和慢網路一樣，直接出現）；三次都失敗才留給下一次特色。
  - **驗過（打包版、伺服器端故意斷線，`new-games/yacht-party/qa/2026-12-09-retry/`，`retry_qa.py`＋加了 /fail 的 driver.mjs，每次開之前清瀏覽器快取）**：
    - 對照組（不斷線；跑的是改腳本前的版本：主遊戲 book 78626 一手進 FREE GAME、再買 BONUS，`retry_control.json` 比現在的 `retry_qa.py` 早）：49 張延後載入的圖每張只抓一次，0 警告、0 錯誤，兩局正常結束。ypBOOTH 會多一個請求，是購買視窗的 HTML 圖（停用快取時會重抓），不是 pixi 重複載入。
    - 短暫斷線：ypWinTier2（BIG 大獎板）第一次抓連線被切斷，2 秒後重抓成功，之後強制 50 倍大獎（book 1360）畫的是真圖（不是 "(pending)" 替代圖）；ypDotSpark（FREE GAME 等級條火花）在觸發時斷線，2 秒後同一場 FREE GAME 內補上並畫出（截圖 `retry_evidence_sheet.jpg`）。ypBgFg 斷兩次被 Chrome 自己的連線重試吸收，沒走到遊戲的重試。
    - 永久失敗（ypWinTier5 每次都斷）：重抓時間 1.1 → 3.1 → 8.1 → 18.1 → 38.1 → 78.1 秒（依 2／5／10／20／40 秒間隔），手動送 online 事件立刻再抓一次（93.5 秒）；警告只一次、0 例外，50 倍大獎局照常玩完（那局只到 SUPER，抓不到的 ypWinTier5 沒有上畫面；替代圖上畫面不出錯是 12-08 延後到達測試看的）。同一次嘗試裡 Chrome 會自己對被切斷的連線重送幾次，那是瀏覽器行為、不是遊戲多抓。
    - online 事件只用手動送出的事件測過，沒有真的斷網再接回。
  - **B16（正式紀錄 08:59，`qa/phone_memory_1209a.log`）**：機器上沒有別的瀏覽器（等另一個工作階段的 bar-checks Chrome 結束才量）、`caffeinate -d`、開跑與結束時壓力等級 1；回收後 閒置 1130／規則 1161／賠率表 1163／玩三手 1222／玩後開規則 1271 MB PASS，貼圖 133 張 148 MB（和 v9 相同），掉線還原 OK，五張截圖看過（`qa/phone_memory_1209a_shots.jpg`）。**更正 12-08 的說法**：這次沒有別的瀏覽器也量到 1130，所以「1125／1126 偏低是因為別的瀏覽器開著」不成立；沒有別的瀏覽器時閒置量過 1130–1147（v8 1147、v9 1140、v10 1130），差異原因未查明。仍以 1147 計，餘裕只有 3 MB。
  - B17 下注列 PASS（數字和 v9 相同，`qa/bar_audit_1209a.log`）；D9 打包版 30 張 0 缺檔 0 錯誤 0 期望失敗，逐張看過（`qa/2026-12-09-package-ui-v10/`、總覽 `qa/package_ui_v10_sheet.jpg`）；preflight 0 FAIL·3 WARN（A5／A9／B13，同 v9，`qa/preflight_1209a.log`）。
  - 原始碼未 commit。
- **2026-12-08 21:4x — PUBLISHED front v9＋math v2**（只傳前端 3.57 MB、515 檔，數學不動；**不送審**；`new-games/yacht-party/qa/upload_1208g.log`）。Stone「做到上傳發布」。
  - **改了什麼**：收線（REEL IN；v11 起改名 ENCORE／安可）鉤子掛的型男名片從半格放大到 3/4 格（Stone 12-08 看 `new-games/yacht-party/qa/2026-12-08-hookcard-choice/hookcard_ABC.png` 選 B），錨點改到卡片畫出來的上緣（0.12 → 0.22），鉤彎壓在卡緣、不再飄在鉤子下面。只改 `src/components/YachtFx.svelte` 一行，貼圖不變（記憶體不增）。
  - **驗過**：打包版實跑（`qa/2026-12-08-hookcard-choice/v9/`）桌機 1440 FREE GAME、直式 390 豪華 FREE GAME 各一局，收線出現、整局結算正常、0 console 問題、0 未編譯字串；直式新舊對照 `hookB390_vs_v8.jpg`（帽子、墨鏡看得出）。擺動時卡片一角會壓到收線框的繩子（掛在框前面，和示意圖 B 一樣）。B17 下注列 PASS（數字和 v8 相同）；D9 打包版 30 張 0 缺檔 0 錯誤，HTML 面板和 v8 逐像素相同、其他差異只在會動的人物／背景（`qa/2026-12-08-package-ui-v9`）。
  - **B16（正式紀錄 21:45，`qa/phone_memory_1208g.log`）**：回收後 閒置 1126／規則 1193／賠率表 1176／玩三手 1238／玩後開規則 1278 MB PASS，貼圖 133 張 148 MB（歷次 131–134 張），開跑時記憶體壓力等級 1（正常），五張截圖看過；preflight 0 FAIL·3 WARN（同 v8，`qa/preflight_1208g.log`）。
    - 量 1208g 時 Tunnel 工作階段的 QA 驅動與無頭 Chrome 仍開著（閒置，壓力等級 1）；v8 那次 20:41 是完全沒有別的瀏覽器，兩次條件不同。
    - 21:1x 第一次（`phone_memory_1208d.log`，閒置 1097）作廢：別的工作階段的無頭 Chrome 正在跑測試、壓力等級 2，而且貼圖只有 118 張（歷次 131–134）。探針數的是「畫過、上傳到 GPU 的貼圖」（renderer.texture.managedTextures），不是「已載入」；那次 0 個 console.error、沒有畫出佔位圖，最可能是 CPU 被搶、隨機待機動作少輪到幾張，**但沒查明是哪 16 張**；那次的五張截圖沒看、已被 1208g 覆蓋。
    - 為了確認不是 v9 本身少載圖，同條件量了 v8 備份包當對照（`phone_memory_1208e_v8control.log`：134 張、閒置 1126）和 v9 重量（`phone_memory_1208f_v9rerun.log`：133 張、閒置 1125），兩包五個階段相差 ≤6 MB。v8 備份（`_upload_backups/YachtParty-stage-20261208-205436.tgz`）和 v9 包逐檔比對只差 index.html、version.json、bundle，圖／字型／音效／數學／商店圖全同。
    - 22:1x 補量（機器上沒有別的瀏覽器、開跑時壓力等級 2、結束時 1；只寫暫存，不是正式紀錄，`qa/phone_memory_1208h_v9clean.log`）：閒置 1140／規則 1179／賠率表 1186／玩三手 1246／玩後開規則 1281 PASS，貼圖 133 張。沒有別的瀏覽器時閒置 1140–1147，1125／1126 都是 Tunnel 的瀏覽器開著時量的、偏低；**實際餘裕 3–10 MB**，以 1147 計。（12-09 更正：v10 乾淨條件量到 1130，偏低不是別的瀏覽器造成，原因未明，見 v10。）
    - **發現的缺口（v10 已修）**：`src/game/afterArt.svelte.ts` 延後載入的圖抓失敗只 console.warn、不重試，那個零件（含大獎板）整場不畫；featureArt 會在下一次特色重試。沒有證據在量測中發生過。
- **2026-12-08 20:5x — PUBLISHED front v8＋math v2**（只傳前端 4.58 MB、515 檔，數學不動；**不送審**；`new-games/yacht-party/qa/upload_1208c.log`）。Stone 12-07 深夜「直接做 做到上傳發布 要很完美」。包是 15:49 打包的那一包（build 與上傳包逐檔相同、之後原始碼沒再改）。
  - **B16 手機記憶體（12-08 20:41，螢幕解鎖、原版工具、`caffeinate -d`、沒有其他瀏覽器同時跑）**：回收後 閒置 1147／規則 1174／賠率表 1192／玩三手 1229／玩後開規則 1268 MB（預算 1150／1250／1250／1350／1350）PASS，五張截圖看過（開場、規則、賠率表、轉三手、掉線還原都完整）；`qa/phone_memory_1208c.log`。**閒置只剩 3 MB 餘裕**：比上午那包（1120）多 26 MB；同一批素材之後又量了三次（21:3x v8 備份對照 1126、v9 1125／1126），四次 1125–1147，原因未查明（不是已知的解碼殘留）。以 1147 計，下次加預載圖前先量閒置。下午 1208b 那次（720 MB、面板沒打開）是鎖屏時 WebKit 視窗被判成隱藏、畫格不跑，作廢。
  - **HTML 開機畫面在 WebKit 驗過**（探針同一個 WKWebView，`new-games/yacht-party/qa/2026-12-08-boot-webkit-b`、`-c`）：直式用 ypBgBasePortrait、橫式用 ypBgBase（max-aspect-ratio 有效），載入條兩端繩結 border-image 有畫、logo 載入，節點淡出後移除；`-c/boot_splash_webkit_sheet.jpg` 是測試站藏掉工作室卡、延後遊戲抓圖時拍的 1280×800／844×390／390×844。橫式兩個尺寸的 WebKit 視窗本身是隱藏（visibilityState hidden、rAF 不跑）→ 只能看靜態畫面，工作室卡淡出只在直式實跑過（3 秒內淡出）。
  - preflight 0 FAIL·3 WARN（`qa/preflight_1208c.log`）：A5 uiTheme 直式轉動列層級（舊的，沒改）；A9 只剩原始碼註解與 vendor README 的來源名稱，上傳包 PASS；B13 X 宣傳包還沒做（送審那包定了再錄）。
  - **正式音效**（`new-games/yacht-party/audio/`，build_yacht_audio.py `--new`）：15 檔 10 組鍵取代暫代聲音——heartbeat_loop、respins_last、respin_close、tease_miss、plaque_miss、dot_light_1–4、seat_suspense、level_charge、level_stamp、booth_card_1–3。只用已登記的 CC0 錄音、無合成層；舊 72 檔逐位元不變（`yacht_sha256_before_1208.txt`）。試聽 `preview_1208_new.m4a`／`preview_1208_context.m4a`，Stone 12-08「目前可以」。
  - **手繪零件 C 批**（`new-games/yacht-party/art/2026-12-08-batch-c/`，`design/install_batch_c.py`）：21 張——ypCellFrame／Lit／Wide、ypChevron、ypLampOff／White／Gold、ypDot／On／Next／Spark、ypHook、ypLine／V、ui/ypRespinsPlateCoral／Navy、ypGlyphStop／Infinity／InfinityRed／Play／Note。RespinTrack、等級條圓點、名片鉤線、RESPINS 板、晚停座位框、下注列符號全部換掉程式畫的線（check_review_tags 的 RespinTrack WARN 消失）。
  - **型男名片**（`art/2026-12-08-batch-c2-hostcard/`，`design/install_hostcard_c2.py`）：ypFlyHostCard 加草帽＋墨鏡標記，無文字；重跑 install_symbols_a.py 會蓋回空白卡，之後要再跑 install_hostcard_c2.py。
  - **型男期待動作**：用已驗收的推墨鏡逐格圖在播放端重排（舉手 0.5 s → f4／f5 來回 1.14 s 一輪 → 放下 0.63 s），慢停預告時演、沒預告不演、船長不演；會出大獎的手不聳肩。不在 Claude 複查報告裡（不是新片段），依據是 `qa/2026-12-08-anticipation-c/anticipate_0.12s.png` 與實跑紀錄。
  - **其他前端**：FREE GAME 等級條標題內距＋字級下限，ru／vi／tr 用同詞根短標題（freeGamesStrip）；規則頁 RTP 表窄螢幕改堆疊（16 語 × 3 尺寸不可左右捲）；首次載入＝HTML 開機畫面＋只預載載入畫面五張圖，延後 9.37 MB（afterArt.svelte.ts；限速 1 MB/s 第一個畫面 46.2 s → 4.3 s、開場頁 46.2 s → 36.2 s）；FG／BONUS 專用圖進特色才載（featureArt.svelte.ts）；選單／−／＋／自動轉 hover 自己底板亮；喇叭與音符靜音圖示；名片飛行不倒著、鉤子那格符號淡出；錯誤通知不顯示代碼（app 內 ModalRgsError）；清掉 lingui「Uncompiled message」警告；珊瑚板脈動對齊心跳 0.92 s；買 BONUS 晚停座位上限實跑過（3070 ms）；註解與文件的來源字樣清掉。
  - **已過**：bar_audit（B17）、package_ui_shots 30 張 0 缺檔 0 錯誤（D9，`qa/2026-12-08-package-ui-b/`）、打包版實玩 QA（`qa/2026-12-08-package-qa/`：延後載入的圖、慢停動作、六語等級條、社交稽核含反向測試、官方 self-check 可驗項目、重播卡六列）、Claude 複查（既有片段證據逐格相同）。第三輪修正後 QA 沒有整輪重跑，只由前端在打包路徑實測修正項。
  - **待 Stone 看**：鉤子收線那格是「空格掛小名片」（`qa/2026-12-08-anticipation-c/round3/load/hook1440_hook.png`），要不要放大名片；心跳與座位懸疑音量（已說目前可以）。
  - **沒驗到**：實機觸控、實際聲音播放、小於 1 分錢派彩、真 iPhone／Safari 上的開機畫面（只在 Mac 的 WKWebView 看過）。
  - 原始碼全部未 commit。交接細節在 `docs/handoff/YachtParty.md` 2026-12-08 各節。
- **2026-12-07 23:3x — PUBLISHED front v7＋math v2**（只傳前端，數學不動；**不送審**）。Stone 12-07「看新推的參考機台抄錄，期待感表演全面優化」→ 選「A＋B 全做」，B 組四項看示意圖全選推薦。
  - **A 規格寫了沒做到的**：重轉盤的預告慢停補上繩框／暗化／配樂低通（turbo 間隔 1.6 s 與主轉一致）；香檳塔失敗音效對齊倒塌＋失敗停留 0.5 s；升級先蓄力 0.4 s 再蓋章、×10 全螢幕震；探照燈／煙火前型男格預光 0.3 s；FG 收線前該輪框亮＋繩子垂下（整段 2.0 s）；觸發時情書翻成氣球、邀請卡放大翻一圈＋金色爆光；氣球畫面倒數 10→0；收桌整桌亮起＋每張牌一聲、整局 9.39 s（原 10.08）；START→第一局 FG 4.85 s／BONUS 5.05 s（原 5.98／6.58；規格 4.4／4.0，卡在 6.5 s 轉場影片）。
  - **B 新強調**：B1 重轉倒數（下一格金框箭頭＋盤框左側三顆列燈，以較下面那顆 SCATTER 為準）；B3 第 3、4 級牌沒被收時暗場打光 0.6 s、牌飄走、船長聳肩；B4 等級條改圓點進度（型男落地即飛一顆、差 1 個閃白，拿掉 HOSTS 數字）；B5 RESPINS ≤1 珊瑚紅脈動＋最後一手心跳、已坐 2 個的那輪空位金框最後停（+0.5 s，多輪上限 +0.75 s）；B6 名片前盤面靜 0.4 s、被換的符號旋轉飛走。
  - 驗證：32 本 devBook 桌機 1440×900＋直式 425×812、一般＋turbo 重播，結算與 book 一致；圓點數逐局對 book。證據 `new-games/yacht-party/qa/2026-12-07-anticipation-a/`、`2026-12-07-anticipation-b/`。**多輪上限 +0.75 s 那一行是打包前才改，沒有另外重播**。
  - **暫代、待補**：新表演的音效全借現有的（心跳＝tease_loop、重轉收尾＝panel_out、牌落空＝balloon_end、圓點＝cell_turn、座位懸疑＝invite_land_2），**沒有人聽過這版聲音**；重轉金框是程式畫線（A5 WARN，待畫格子框）；收線用繩子吊名片代替魚鉤；型男「期待」逐格動作未畫；一般遊戲線獎仍比參考短約 0.9 s（刻意沒動）。
  - preflight：B16 螢幕解鎖、原版工具量，回收後 1111／1172／1163／1224／1266 MB（預算 1150／1250／1250／1350／1350）PASS，五張截圖看過；B17 下注列 PASS（`design/qa/bar-audit.json`）；D9 打包版截圖 30 張、0 個找不到的請求（`new-games/yacht-party/qa/2026-12-07-package-ui-c/`）；Claude 動畫複查重跑、人物證據全部沿用。
- **2026-12-07 14:54 — PUBLISHED front v6＋math v2**（只傳前端，數學不動；**不送審**）。Stone 12-07 問「還有需要優化的嗎」→ 選「現在照相撲猴重排」下注列。
  - **下注列照相撲猴重排**（賽車 v13 同版型 12-06 被退 Poor bet UI bar）：主控台裡改成三格——BALANCE、WIN（常駐，中獎時芥末底跳數）、BET（navy 底，按下開金額清單）——每格標題在上、大數字在下；− ＋夾在 BET 兩側（直式在轉動列夾 Spin）；BUY BONUS 兩行字；FREE GAME／BONUS 裡藏 ± 和購買。買分格、主控台、Spin 與所有零件頂端位置不動 → 盤面、人物位置逐像素相同（1000×452／1440×900／390×844／400×225 量過）。沒畫新圖（用原有 ypUiOpt 等板）。量測：每項字級、按鈕直徑都不小於相撲猴（`new-games/yacht-party/qa/2026-12-07-bar-relayout/`）。
  - **官方 self-check（stake-compliance，12-07）1 FAIL＋5 AT RISK → 全修**：
    1. [235] 規則操作說明漏 4 個能按的東西 → 補「BUY BONUS · ON（加注開著時按下關掉）」「BET 底板（開完整金額清單）」「EXTRA BET 開關（購買視窗 TURN ON／OFF，每手 1.5×）」「戳氣球（點一顆；不點幾秒後自動；獎項事先決定）」，16 語。
    2. [219] 新下注列縮字會在「縮好／溢出」間交替（pixi-svelte Text 回報的寬度已含縮放）→ 換算回原寬；MX$1,000.00 連切 8 次都穩定在底板內。
    3. [174] 重播卡關掉後下注列只剩 BET → 重播時主控台改成重播卡六項（模式、基本押注、花費倍數、總花費、派彩倍數、總贏分），3×2 小板、標題在上；英／德／俄、直式都看過。
    4. [193／194／195] Auto 與 Turbo 點擊圓重疊（Turbo 吃掉 Auto 下緣）→ 各自在中線切平（直式 Auto 也避開＋）；實點 Auto 下緣開自動面板、再往下才是 Turbo。
    5. 次要：選單開著時空白鍵不再下注。
  - **置中**（ui_center_audit，1440×900＋425×812）：彈窗按鈕字依「字本身的文字」往下補（拉丁 2 px、韓文 1 px、印地文 1.5 px（購買卡標籤取一半）；`game/capNudge.ts`）——DONE、CONFIRM、TURN ON、購買卡模式標籤、設定 ON 從 1.4–1.9 px 偏上修到 <1 px，9 種語言量過（越南文「CAO CẤP」的疊加聲調讓量測看起來偏上 2.4 px、印地文「पुष्टि करें」的下掛母音 ु 讓量測看起來偏下 2 px——把按鈕字暫換成沒有下掛的「बोनस」實量：1.5 px 補位下置中、歸零反而偏上 1.6–2 px，所以字身在正中）。BALANCE／WIN 字塊上移 1.5% 格高（原本偏低 1 px）。
  - **下注金額清單**：高度上限 460→560，桌機與直式手機一次露出全部 10 個金額（本機試玩階梯）；「SCROLL FOR MORE」只在真的要捲時出現（1000×452 仍要捲）。
  - **ypSparkle** 加紙紋（A5 單色平塗 WARN 消掉）。
  - 社交用語：每個畫面（主畫面、下注選單長階梯、購買、確認、自動、選單、規則頭尾、賠率表、設定、FG 16 次掃描、大獎、餘額不足、規則操作說明）PASS，反向測試 FAIL 如預期。
  - preflight 0 FAIL · 3 WARN（A5 uiTheme 直式模板尺寸＝範本預設值、本款直式已照相撲猴重排；A9 src 留來源遊戲名稱＝註解出處；B13 X 宣傳包＝送審前才做）· 1 INFO（C1 共用 packages 不動）· 41 PASS（`new-games/yacht-party/qa/preflight_1207d.log`；上傳 `upload_1207b.log`）。D9 打包版截圖 `new-games/yacht-party/qa/2026-12-07-package-ui-b/`。B16 **暫定** PASS：回收後 1119／1153／1155／1218／1242 MB（預算 1150／1250／1250／1350／1350；上一包解鎖量 1114／1161／1173／1220／1261）；Mac 螢幕鎖著，照 tooling-pitfalls「螢幕鎖定」用關掉遮擋偵測的 wkmem 暫存版量（工具本身不改；Tunnel 12-06 同法和解鎖原版差 ≤6 MB），五張 WebKit 截圖看過都正常；量法寫在 `design/qa/phone-memory.json` note。鎖屏法可能偏低 15–40 MB、閒置只剩 31 MB 餘裕 → 螢幕解鎖後用原版工具重量一次當正式紀錄。
- **2026-12-07 01:1x — PUBLISHED math v2＋front v5**（Stone 12-06「好 數學跑完直接上傳發布」；**不送審**）。
  - **購買改價＋新增豪華**（Stone 12-06「buy bonus 收費太小」→ 選 bonus 80／fg 100／豪華 fg 250）：買 BONUS 39×→80×（前 5 輪每輪必有客人入座）、買 FG 65×→100×（4 封情書 15 局、氣球必含 +2）、新增豪華 FREE GAME 250×（5 封情書 20 局、保證至少一個氣球獎）。只重做三個購買，主遊戲與加注的書和權重沒動（平台計畫也只上傳三個購買＋index.json，base／ante 4 檔 unchanged）。RTP 96.05／96.05／96.07%，stakecli compliance PASS。
  - **期待感**（Stone 12-06「你看看參考機台的表演跟圖騰設計」）：聽牌慢停改回參考機台量到的 2.3 秒（turbo 1.6 秒；之前誤用 Tunnel Teller 的 1.0）；FREE GAME 轉動中的賓客帶真倍數（照數學權重抽）；賓客四階各自底色（藍綠→鈷藍→梅紫→金色放射，Stone 選 A），第 3 階 1.06 倍、第 4 階 1.18 倍超出格子；兩種 SCATTER 落定後放大到 1.2 倍超出格子（Stone 選 B）。
  - **購買視窗三張卡**：依價格排（BONUS、FREE GAME、豪華），16 語新文案（`deluxeTag`、`buyFgDeluxeDesc`、`buyPlus2Sure`、`buyPrizeSure`、`buySeatsSure`）。1000×452 三張卡 16 語都不用捲（最緊日文 372／372、俄文 371／372）；俄文 FREE GAME 說明原本折三行把加注列擠出框 → 矮螢幕說明字 11.5 px、左右內距 4 px、按鈕貼卡底對齊；餘額不足的按鈕字 12 px（俄文原本 393／372）。證據 `new-games/yacht-party/qa/2026-12-07-buy3/`。
  - **重播卡少了豪華的名稱**（顯示原始代碼 BUY_FG_DELUXE）→ `ReplayIntro.svelte` 補上，重播卡寫「DELUXE FREE GAME · 250x · $250.00」，三種尺寸開始重播並播完。
  - 實機重播（無頭 Chrome，開發版）：桌機 1422×800、直式 390×844 各播 buyBonus、bonusWincap、buyFg、buyFgDeluxe、guest5000（豪華封頂 20,000×），10 局全部播完、事件全播、扣款對（例：1000−250+54.9=804.9）、0 錯誤。
  - preflight 0 FAIL · 3 WARN · 1 INFO（`new-games/yacht-party/qa/preflight_1207.log`）：A5 兩條、A9、B13 同 v3／v4；C1 資訊。Claude 動畫複查重跑（`qc-hub/claude-review/reports/starboard-sweetheart/20261207-004106-5d3d21`），人物證據逐格相同沿用，待確認 0。B16 回收後 閒置 1114／規則 1161／賠率表 1173／玩三手 1220／玩後開規則 1261 MB（預算內，螢幕沒鎖、原版工具），五張截圖看過。
  - 打包版深層路徑截圖（D9，全部在發布的這一包上重拍）`new-games/yacht-party/qa/2026-12-07-package-ui/`：英文三尺寸全套（`en-final/`）；`final/` 裡阿拉伯／俄／德／日／印地文購買視窗＋豪華確認、餘額不足（英、俄，三張都灰、仍寫倍數和價格）、社交模式（PLAY 80×／100×／250×、EXTRA PLAY）、規則頁捲到豪華那段（英／俄／日 × 1000×452、390×844）；重播三尺寸（`replay2/`）；0 個讀不到的網址、0 個頁面錯誤。（第一輪 `ar/ru/…` 等資料夾是修重播卡之前那包，只當參考。）
  - **真的從介面買一次豪華**（`final/buyflow/`，真滑鼠點卡片和 CONFIRM）：餘額 1000→750、模式 BUY_FG_DELUXE，播完結算 804.9，下一手回到主遊戲 $1（803.9）。

- **2026-12-06 20:xx — 商店圖放上 Studio Media**（Stone「幫我傳商店圖」；遊戲版本不變，仍是 front v4＋math v1，**不送審**）。
  - 做法：Studio → Starboard Sweetheart → Media → Create tile（tile 編輯器），用 Stone 的 Chrome。兩個比例共用同一組背景／前景圖層，所以先組好、存 3:4，再換圖層組 16:9、存檔。
  - **Tile 3:4**（存成 `Game_Title_tile.webp` 239 KB，標籤 `tile-3:4`，平台標「Current game tile」）：背景 `thumbnail/YachtParty-BG.png`；前景 `thumbnail/YachtParty-FG.png`（主持人一人）。編輯器會自動把前景縮小，腿的切口會落在標題字縫，所以放大到帽子貼近上緣，切口放在圖框外。漸層 #169191（logo 三角旗和海水的藍綠色，亮度 47%）；標題兩行「STARBOARD／SWEETHEART」，用放得進標題安全區的最寬字型 League Gothic（再寬一級 Proxima Nova Extra Condensed 會超出圖框）。縮到 200 px 寬時標題讀得清楚。
  - **Wide 16:9**（`Game_Title_tile.webp` 264 KB，標籤 `tile-16:9`，平台標「Current cover art」）：背景 `cover/YachtParty-Cover-BG.png`；前景是主持人一人，置中放大、填滿編輯器的「前景重點區」，沒有標題和漸層（和 Delft Tulips 一樣）。兩人構圖（`cover/YachtParty-Cover-FG.png`）放進去時，主持人的臉被重點區右緣切到，所以拿 A 兩人／B 一人的對照圖問 Stone，**Stone 選 B**。
  - 兩張平台都標「In review」（Engine 審核商店圖後才公開；遊戲頁頭像還沒換）。證據：`new-games/yacht-party/qa/2026-12-06-store-art/`（`tile_3x4_saved.png`、`wide_16x9_saved.png`、`wide_16x9_A_vs_B.png`）。

- **2026-12-06 19:0x — PUBLISHED front v4＋math v1**（只傳前端，數學不動；**不送審**）。
  - 這版修的：
    1. **功能名稱前後一致**：購買卡片的標題原本固定用英文，蓋在翻譯過的標籤下面（日文標籤「フリーゲーム」、標題「FREE GAME」；俄文標籤「БОНУС」、標題「BONUS」）。重播卡、規則的模式表、下注列跑馬燈也是英文。現在全部用和標籤、開場卡同一組在地名稱（`socialTerms.ts` 的 `modeLabel`）；阿拉伯文的 BONUS 標籤改成和開場卡一樣的「المكافأة」。「BUY BONUS」按鈕保留拉丁字 BONUS，和 Tunnel Teller 已過審的寫法相同。
    2. **印地文購買視窗出現捲軸**（373／372）：印地文標題的備用字型行高較高。矮螢幕的標題行高改成 1 em，Josefin Sans 本身就是 1 em，拉丁文高度不變；印地文回到 363。
  - 16 種語言的購買視窗和餘額不足畫面都量過（1000×452）：最高俄文 372／372，其他 345–366，沒有捲軸；阿拉伯文用右到左的「＋」位置量，兩張卡都灰掉、355。英文三尺寸全套、阿拉伯／俄／日文全套、英／俄文重播卡三尺寸、社交模式都截了。23 次、0 個讀不到的網址、0 個頁面錯誤：`new-games/yacht-party/qa/2026-12-06-package-ui-front-v4/`。開場卡在阿拉伯文時排列順序和英文相同（沒有左右對調），和 Tunnel Teller 一樣；卡片裡的字是右到左。
  - preflight 0 FAIL · 4 WARN · 1 INFO（`new-games/yacht-party/qa/preflight_1206e.log`），處置同 v3。B16 回收後 閒置 1098／規則 1132／賠率表 1140–1150／玩三手 1217／玩後開規則 1239 MB，都在預算內；原始峰值 1509。仍是螢幕鎖著時量的：鎖屏量法偏低 15–40 MB，閒置那格加回去約 1140，離預算 1150 很近；螢幕解鎖後要用原版工具重量一次。鎖屏量測工具已放在 `new-games/yacht-party/qa/tools/locked-screen-probe/`。
  - 前端 plan：上傳 5（程式包、兩個樣式表、version.json、index.html）、刪除 3（舊程式包、兩個舊樣式表）、不變 466；平台 scratch 471 檔。
  - 紀錄：`new-games/yacht-party/qa/upload_1206d.log`、`upload_1206d_dry.log`、`ship_1206m.log`。

- **2026-12-06 17:5x — PUBLISHED front v3＋math v1**（只傳前端，數學不動；**不送審**）。
  - 這版修的：
    1. **1000×452 購買視窗不用捲動了**（v2 是 535／372）：卡片頂端改成一條橫條（兩張 SCATTER 圖並排＋名牌），矮螢幕把說明收成一行、收起價格那行。16 種語言都放得下（最長俄文 372／372）；餘額不足時灰掉的按鈕仍寫倍數和價格（「65× · $3,250.00」）。
    2. **iPhone 上標題變細**：Josefin Sans 是可變字型，@font-face 的粗細範圍超過字型本身時，WebKit 把 800 畫成最細的 Thin。改成四個固定粗細的字型檔（`design/make_static_fonts.py`，原檔在 `design/fonts_src/`），× 號照舊借 Nunito，兩組範圍一致。Chrome 量到的尺寸和修前相同（351／677／1022），WebKit 截圖粗細正確。已寫進 tooling-pitfalls。
    3. 移植 Tunnel Teller 第二、三輪審核修正：阿拉伯文右到左、× 號、字距、「按任意處繼續」吊牌照字寬（日文、俄文原本超出）、手機設定開關、重播卡。阿拉伯文的文字補丁只在阿拉伯文時裝上。
  - preflight 0 FAIL · 4 WARN · 1 INFO（`new-games/yacht-party/qa/preflight_1206d.log`）：A5 兩條、A9、B13 同 v2；**B16 原始峰值 1513 MB > 1450**：回收後全在預算內（閒置 1103／規則 1142／賠率表 1141／玩三手 1219／玩後開規則 1242 MB）。原始峰值 12 次量在 1196–1513 之間，多出來的是 WebKit 記憶體配置和 JS 引擎保留區，回收後回到 1185–1220；圖形類（IOSurface 395、IOAccelerator 332–334）每次一樣。先懷疑阿拉伯文補丁，關掉後照樣 1446／1513，排除。螢幕鎖著時量（關掉視窗遮蔽偵測的量測程式，校正過比沒鎖時低 15–40 MB），紀錄 `design/qa/phone-memory.json`。C1 是資訊。
  - 打包版深層路徑截圖（D9）`new-games/yacht-party/qa/2026-12-06-package-ui-v4/`：英文三尺寸全套、餘額不足（英文、俄文）、阿拉伯／俄／德／日文、社交模式、重播卡三尺寸（1000×452 224／224、390×844 369／369、400×225 137／137）；0 個讀不到的網址、0 個頁面錯誤。
  - 前端 plan：上傳 13（新程式包、兩個樣式表、version.json、index.html、8 個字型檔）、刪除 4（舊程式包、兩個舊樣式表、舊的可變字型）、不變 458；平台 scratch 471 檔。
  - 商店圖沒變，仍要 Stone 在 Studio Media 換。
  - 紀錄：`new-games/yacht-party/qa/upload_1206c.log`、`upload_1206c_dry.log`。

- **2026-12-06 15:5x — PUBLISHED front v2＋math v1**（正式美術版；math 和 v1 逐檔相同、plan 0 動作，只傳前端；**不送審**）。前端 plan：上傳 304、刪除 266（全是灰階版留下的 Tunnel Teller 逐格 tt*、tunnel 音效、過渡字型、舊 bundle；本機包裡都沒有）、不變 160；平台 scratch 464 檔＝本機包 464 檔。
  - preflight 0 FAIL · 3 WARN · 1 INFO（`new-games/yacht-party/qa/preflight_1206b.log`）：A5 兩條（ypSparkle 是單色光點、直式轉動列大小比例沿用核准的第三版下注列）、A9 來源名稱只在 src 註解（staged 前端 A9 PASS）、B13 X 宣傳包核准前才做；C1 共用 packages 差異是資訊。check_package OK（host／captain、四模式價格、五張商店圖層、沒有來源或 dev 檔）。
  - 手機記憶體（B16，iPhone 12 尺寸）回收後 閒置 1077／規則 1126／賠率表 1127／玩三手 1187／玩後開規則 1219 MB，全在預算內；GPU 掉線還原 OK；五張截圖都看過。
  - 打包版深層路徑截圖（D9）1000×452／1440×900／390×844 共 30 張、0 個讀不到的網址、0 個頁面錯誤：`new-games/yacht-party/qa/2026-12-06-package-ui/`（步驟 `design/ui_shots.json`）。**抓到並修好**：1000×452 購買視窗的 SCATTER 徽章蓋住「FREE GAME／BONUS」標題第一個字（徽章照卡寬算、超出 80 px 的橫幅）→ 徽章寬度改不超過橫幅高度（`ModalBuyBonus.svelte`）。
  - 逐格動作紀錄（actlog，打包版）：FREE GAME 一場 96/104、桌機按住空白鍵、直式按住空白鍵、三本 SCATTER 重轉牌本；所有沒演完 2→7 的片段都是同一格上的閃光疊圖（另一張完整演完）。**抓到並修好**：SCATTER 重轉在最後一輪落地 0.26 s 後就讓盤面重轉，切掉那輪的落地動作（演到第 5 張）→ `scatterRespin` 開頭先等還在演的落地／中獎動作（最多一個動作長；`bookEventHandlerMap.ts`）。紀錄 `new-games/_symbol-frames-rollout/actlog/yacht_*`。
  - Claude 動作複查（B18b）重跑：兩位角色全部沿用（證據逐格相同），報告 `qc-hub/claude-review/reports/starboard-sweetheart/20261206-153100-044d1a/`。
  - 商店圖（正式版）在 `upload/YachtParty/thumbnail`、`cover`，stakecli 不傳，要 Stone 在 Studio Media 換掉過渡版。
  - 紀錄：`new-games/yacht-party/qa/upload_1206b.log`、`upload_1206b_dryrun.log`。

- **2026-12-06 01:3x — PUBLISHED front v1＋math v1**（第一次上傳；平台原本沒有任何版本；**不送審**）。Stone 12-06 選「Starboard 先傳一版」＋「做完繼續修到沒問題為止」。
  - 上傳時已知的檢查結果（灰階過渡版本來就是這樣，照 Stone 指示照傳）：preflight 1 FAIL（B10：65 個音檔和 Tunnel Teller 位元組相同）、5 WARN（A14 圖騰沒有逐格、A5 review tags 24 條、A9 src 有來源名稱 21 檔、B11 72 檔沒被參照 17.6 MB、B13 沒有 X 宣傳包）；check_package 184 FAIL（全是 `assets/tunnel/**`、`assets/audio/tunnel/**` 來源遺留素材）。stage 用 `ALLOW_WIP_STAGE`（紀錄 `design/WORK_IN_PROGRESS.overrides.log`）＋`NO_PLAYTEST=1`。
  - 數學 stakecli 合規 PASS（0 失敗 0 警告）；plan 數學 9 檔 104.6 MB、前端 447 檔 56.2 MB、0 刪除。
  - 正式打包版開過：本機靜態伺服＋假 RGS（CDP 攔 authenticate／play／end-round），桌機 1422×800 與直式 390×844 各玩 lineWin／cardHook（進 BONUS）／fg3（FREE GAME）／bigWin3，四手都 end-round、沒有例外或 404（一次本機伺服器掉一張圖的讀取，重跑沒再出現）。
  - 紀錄：`new-games/yacht-party/qa/upload_1206.log`、`upload_1206_dryrun.log`、`preflight_1206.log`、`ship_1206.log`、`upload_1206_preview.jpg`；腳本 `new-games/yacht-party/qa/upload_publish.py`。
  - 商店圖（縮圖、封面，過渡版）在 `upload/YachtParty/thumbnail`、`cover`，stakecli 不傳，要 Stone 在 Studio Media 放。
