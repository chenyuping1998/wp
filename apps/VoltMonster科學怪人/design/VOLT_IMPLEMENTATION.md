# Volt Monster 美術、遊戲接入與動態交付

2026-11-08。使用者確認範圍為「製作美術並接進遊戲」，追加獎圖及背景動態；UI bar 指定第四版。

## 完成項目

- [x] 第四版 SplitBar / customLayout / Nunito / barHeight 190；桌機角色依最新偏好放大並下移，允許前景 UI 稍微遮住腿部。
- [x] 13 張獎圖：H1 腦罐、H2 閘刀、H3 燒瓶、H4 電池、W 怪人、S 電漿球、A/K/Q/J/10、電能幣、空插槽。
- [x] 三套背景及 19 張原位透明物件層：主遊戲 7、免費遊戲 6、電池庫 6；乾淨遠景、完整合成、天空、物件表及軸心均齊備。
- [x] 背景動態：齒輪／飛輪／閥門慢轉、吊燈擺動、電纜兩端固定形變、氣泡、指示燈、雅各天梯／線圈電弧、示波器、錶針、警示燈、窗外閃電；鏡頭固定。
- [x] 獎圖專屬 48×48 網格：腦浮動與電線彈性、開關把手、瓶塞／液面／泡泡、端子與逐格充電、怪人頭髮／嘴與螺栓電弧、球心與電漿觸手、低分字母單獨跳離固定底板。
- [x] 正面吉祥物 Spine 4.2：8 動作、4 表情、2 頭髮附件；與 W 和封面同一隻角色。
- [x] Volt Meter、四級 Tesla Wheel、盤框、牌匾、購買場景與英雄物件、五級獎金牌、電能幣雨及閃電白光轉場。
- [x] 直式開場說明放大；Hold & Spin 回放模式名正規化、電池庫場景及 RESPINS 顯示修正。
- [x] 本案三個自製視窗改用 VoltPopup，避免目前共享 Popup 在視窗外額外複製一份內容；共享檔案未改。
- [x] 獨立背景／去背人物封面，版本另存遊戲內 `封面圖/`。

## 交件

`source/volt_delivery/` 保存 51 張生成原檔、85 張規格要求 PNG、19 張原位背景物件層及執行／驗證成果；清單見 `delivery_manifest.json`。

- `backgrounds/objects.json`、`objects.txt`：座標、懸掛點／軸心、動態類型、週期。
- `mascot/`：完整角色、拆層、關節、表情和頭髮。
- `mascot_built/`：Spine 遊戲檔、逐格圖及骨架報告。
- `symbol_motion_preview.gif`：以正式 rig / pose / skin 函式輸出之部件動態預覽；遊戲另加充電、電漿／接點電弧。
- `symbols_120px.png`：13 符號小尺寸檢視。
- `thumbnail/`：正方形和 16:9 獨立 BG/FG，及合成預覽。
- `qa_desktop.png`、`qa_hold_portrait.png`、`qa_mobile_320.png`、`qa_tesla.png`、`qa_buy_menu.png`：實際畫面驗證。

生成來源與提示記錄在 `volt_generated_sources.json`。原始圖保留；PNG 交件與 WebP 執行素材分開保存。

## 驗證

- 最新完整 `pnpm build`：`volt_build_final.log`。148 個素材路徑、音訊檔案、未定義參照、社交模式文案、網格與 idle/land 檢查均通過。型別檢查保留專案既存 22 項基線，沒有新增錯誤；本次視窗修正另見 `volt_types_final.log`；最後購買卡前景物件與電池充電對位的純繪圖更新另經 Vite production build 通過，見 `volt_build_ui_final.log`。
- 11 組符號動作：權重、首尾對位、逐毫秒連續性、墨色區面積、部件所有權及位移檢查通過；網格翻面 0。
- 角色 8 動作流暢度全部 100、網格翻面 0、手追不上 0%；最大腳底滑動 3.3px，門檻 5.7px。相同 Spine runtime 最大頂點重播誤差 0.0038px；4 表情／2 頭髮附件共 833 幀皆為有效資料。
- `art_metrics.json`：高分中央 60% 平均亮度 76.7–94.1；低分均值及亮區覆蓋率低於高分最小值。封面亮度、最暗 10% 與低於 32 的比例皆通過需求單。
- 三套背景重新疊合的最大像素誤差 0；最短背景物件週期 16 秒。
- 瀏覽器：1280×720 桌機、390×844 直式、320×640 窄螢幕；基礎／Volt／免費遊戲／Hold & Spin 回放、第四版操作列和購買卡。Tesla 四級使用明確標記的離線視覺 fixture，已觀察 LV 1→2→3→4 完整升級，無瀏覽器 error。

離線 QA 由 `make_volt_qa.mjs` 建立 `build-replaytest/`，真實 books 來自現有 publish files。只有四級輪盤測試為合成路徑；所有請求限 `mock.local`，不使用真實錢包，不加入正式 build。

## 範圍與注意

- 依據 `VOLT_ART_REQUIREMENTS.md`、`VOLT_MONSTER_RIG_SPEC.md`、`VOLT_SPEC.md`。
- 未改數學、books、賠率、模式與共用 Spine runtime；未修改其他遊戲或共用套件。
- 音樂與音效已依後續需求全數重製為科學怪人原創音訊，正式執行素材只使用 `assets/audio/volt/`；製作與驗證記錄見 `source/volt_audio/`。
- `finish_volt_delivery.py` 補上天空、輪盤光層、英雄充電差異；`audit_volt_delivery.py` 可重跑逐像素與亮度檢查。
- 封面位置遵從根目錄 AGENTS.md：本遊戲的 `封面圖/`，不另建 `wp/VoltMonster/`。

## 角色站位調整（使用者後續偏好）

人物高度上限由主畫面 47% 提高到 62%，側邊寬度上限由 82% 提高到 96%；落腳位置由高度 55% 下移至 78%（仍以盤面下緣限制）。保留第四版 UI 在人物前方，允許遮住小腿／腳部。

本次調整已經 Vite production build 通過（`volt_build_mascot_placement.log`），1280×720 實際畫面確認，瀏覽器 error 為 0；新截圖為 `source/volt_delivery/qa_desktop_mascot_large.png`。

## BET 選單貼近按鈕

使用者要求 BET 選單不要跳到遠處。第四版 SplitBar 原先沒有註冊實際按鈕座標，InlineBetMenu 因此使用預設位置。新增 BetMenuAnchor，將實際 Pixi 按鈕的 world bounds 依 canvas 的 CSS 縮放和偏移換成選單使用的 viewport 座標；沿用原有右緣對齊、上方 8px 間距和邊界限制。

Vite production build 通過（`volt_build_bet_anchor.log`）；型別維持既有 22 項基線，沒有新增錯誤（`volt_types_bet_anchor.log`）。1280×720 桌機、390×844 直式，以及選單開著時的雙向 resize 均已檢查，瀏覽器 error 0。畫面見 `source/volt_delivery/qa_bet_near_button.png` 與 `qa_bet_near_button_mobile.png`。

## 背景清晰度調整

依使用者要求，移除 Game.svelte 對三個場景共同套用的 BlurFilter、模式強度切換與 blur tween；背景及獨立動態物件直接渲染。Production build 通過（`volt_build_sharp_background.log`）。1280×720 實際畫面確認，主遊戲背景所有祖先的 filter 為空、齒輪與吊燈仍在動、瀏覽器 error 0。截圖與 runtime 記錄：`source/volt_delivery/qa_background_sharp.png`、`qa_background_sharp.json`。

## 閃電與得分線演繹（2026-11-09）

依最新指示保留原本閃電過場，強化中央電光、分岔電弧與放電閃光，不使用機械門。換景維持 1.3 秒，650ms 完全不透明的放電時切換場景，並保留背景分頁的結束計時保護。載入頁交接多等兩個繪圖影格，讓遮罩先顯示再卸載。

得分線使用銅線、青綠電流、逐格接點與實驗室金額牌；只連接實際得分位置，金額牌放在獎圖下緣。每格維持原有專屬動作，最後一格的 1.5 秒演出完整播完，支援途中切換加速。待機重播僅重播畫面，接點音只在正式得分演出播放。免費遊戲牌匾同步改成通電升起和側邊指示燈。

正式共用繪圖：`src/game/voltPresentation.ts`。預覽為 `source/volt_delivery/lightning_transition_v2.gif`、`winning_circuit_v1.gif`；前一版機械門預覽留作歷史，不再接入遊戲。`check_volt_presentation.mjs` 檢查 4 種尺寸、264 幀、透明度／幾何、換景遮罩、得分終點及 44 組正常／加速時序；結果為 `presentation_checks.json`。型別檢查維持原有 22 項基線，無新增錯誤。

最新 production build 通過（`lightning_build_v2.log`），型別結果見 `lightning_types_v2.log`。最新實際離線回放：基本場得分 $0.30、接點音共 3 次且待機不重複，電池庫得分 $11.00、進出場各有蓄電及放電音，兩個回放的執行錯誤均為 0。電池庫回放結束後仍選取 Hold and Spin 模式，因此維持對應背景及電池庫音樂；不將模式選擇狀態當成背景／音樂未清除。記錄為 `lightning_base_v2_qa.json`、`lightning_hold_v2_qa.json`，實機得分截圖為 `circuit_desktop_final.png`。免費遊戲完整結算驗證另見 `presentation_feature_exit_qa.json`，直式得分截圖為 `circuit_mobile_verified.png`。

## 精修獎圖物件作動 v4（2026-11-09）

依使用者要求，六種高分圖取消整體放大、擠壓伸展。H1／H2／H3／H4／S 改用原畫的獨立剛性零件，罐體、玻璃、機座與金屬底板保持固定：

- H1：腦在液體中升起、左右轉動，玻璃內補回青綠液體。
- H2：刀片與紅握把沿真實鉸鏈扳下 36°，接觸、回彈、再收回；不拉長刀片。
- H3：瓶塞沿弧線彈起、旋轉落回，兩顆液滴錯時跟隨，液體獨立晃動並裁在瓶身內。
- H4：端子分段伸出、短暫過載後回收，露出的銅色內軸與充電格獨立處理。
- W：保留連續網格，增加看向、嘴型、兩側螺栓扭動，頭髮延後回彈；衣服輪廓保持穩定。
- S：玻璃與支座固定，核心獨立偏移／轉動，電漿電絲跟著核心放電。

`voltObjectActing.ts` 提供零件輪廓、支點與可重播時序；`voltObjectActor.ts` 在載入的原畫上以 Canvas 分層，快取材質並用 Pixi 旋轉／平移，沒有整圖縮放軌。低分字母也取消整體伸縮，保留各字形的落印、踢動或擺動。

閃電過場保留原本主形，補上細電絲、較柔的光暈與各自消退的細分岔，不再使用放射狀光刺。時長與 650ms 遮罩交接點保持原協定。最新過場預覽為 `lightning_transition_v3.gif`，獎圖預覽為 `symbol_motion_v4.gif`，均由正式繪圖／動作函式輸出；前版另存保留。

驗證：`check_volt_object_acting.mjs` 確認 8 個零件實際包含原畫像素、旋轉保面積、獨立作動、首尾回位及高分圖沒有整體縮放。`acting_v4_mesh.log` 的 11 種獎圖與 3 種 Scatter landing 通過權重、連續性、面積與首尾對位；W 的面積為 70.2%–134.5%，翻面 0。過場四種尺寸／264 幀及 44 組時序通過。Production build 為 `acting_v4_build.log`；型別為既有 22 項基線、無新增錯誤，見 `acting_v4_types.log`。

`make_volt_qa.mjs` 新增明確標記的 `case=objects` 合成視覺 fixture，只供同盤檢查六種動作，不代表正式賠率或 book。`object_acting_v4_desktop.png` 與對應 `_qa.json` 為實際 Pixi 畫面：8 個獨立零件皆觀察到移動，執行錯誤 0。正式 build 不含 QA 攔截或暫停功能。

390×844 直式同盤驗證也通過，見 `object_acting_v4_mobile.png` 與 `_qa.json`。原始發布資料的 H3 book（id 82）未經合成、未暫停回放，正常結算 $6.00，4 個藥水零件皆觀察到移動，僅主場 BGM 持續循環，執行錯誤 0；記錄為 `object_acting_v4_real_book_qa.json`。驗收後已清除視窗尺寸覆寫，保留未暫停的原始資料回放頁。

## 背景動態與閃電絲 v2（2026-11-10）

背景暗角透明度由 0.9 降為 0.62，保留石牆、玻璃和金屬紋理。場景、素材與獨立物件均直接渲染，不使用模糊濾鏡。鏡頭與原來構圖保持固定。

吊燈改為頂端固定的網格，鏈條與燈罩在下方輕擺；電纜採兩端固定的網格，中央有不同頻率的細微跟隨。齒輪連續轉動，閥門改為有停頓感的小角度開合；各部件的相位和次級頻率分開，避免整片同步搖晃。背景改用 Pixi ticker 更新，場景切換時停止非作用場景的效果，背景分頁回來不累積巨幅跳動。

`src/game/voltAtmosphereDrawing.ts` 統一繪製三套環境效果：電極間爬升、分岔的電絲；線圈頂部與回路放電；電池端子短電弧；沿電纜弧垂前進的電流；左側外露試管架和飛輪接點的短電絲。電絲端點落在器材上，以細亮芯、青綠邊光與短暫局部反光呈現，有蓄電、放電和消退，沒有額外浮游星點或全背景泛光。

試管氣泡與液面限制在液體內；示波器的細網格、波形和掃描亮點對齊實際玻璃範圍；電池的三格充電、警示燈旋轉反光、壓力錶的細微回彈分別有自己的節奏。只有正式得分會短暫提高接點指示燈亮度，待機獎圖重播不反覆觸發背景反應。

`design/check_volt_atmosphere.mjs` 以正式函式檢查三場景各 60 秒，共 4,503 幀；每幀最多 70 個繪圖指令，所有電絲座標與透明度有效，電纜支架不移動、吊燈頂端固定、燈網格面積約 94.3%–105.0%，沒有翻面。結果為 `background_motion_v2_checks.json`。型別結果為原有 22 項基線、無新增錯誤（`background_v2_types.log`）。

三套預覽為 `background_base_v2.gif`、`background_feature_v2.gif`、`background_hold_v2.gif`；均由正式繪圖與網格函式輸出，靜態總覽為 `background_motion_v2_contact.png`。原本的獎圖物件作動、閃電過場、原創音訊及第四版操作列沿用。

Production build 通過，記錄為 `background_v2_build.log`。三場景實機各已觀察到電絲活動（同時最高主場 3、免費遊戲 3、電池庫 2），背景祖先的濾鏡為空、執行錯誤皆為 0；記錄與截圖為 `background_<base|feature|hold>_v2_runtime_qa.json`、`background_<base|feature|hold>_v2_runtime.png`。主場原始 book 正常結算 $0.30；免費遊戲與電池庫此次檢查範圍為場景進入後的背景動態，不重複執行整輪數學驗證。預覽均為 80 幀、8 秒片段，檔案解碼檢查見 `background_motion_v2_previews.json`。

## 審查回饋修正（2026-11-13）

評語：「AI generated sound effects. Character animations could be improved. The line win animations are too simple and could be improved.」

### 角色動作（重點）

- 原因：只有模板 8 個通用動作；待機幾乎不動（頭 ±1°）；期待時把 `point` 用 timeScale 0 凍在一格最長 15 秒；中獎一律 `laugh`，而且待機重播的 `winLinesShow` 也會觸發，等於同一筆中獎每兩秒笑一次。
- 動作庫 8 → 24 支：`design/volt_mascot_motions.ts`（`build_volt_mascot.mjs` 建置時掛進模板）。
  - 待機改 6.4 秒循環（兩次呼吸＋一次重心轉移，各部位相位錯開）。
  - 待機變化：`look` `scratch` `bellyScratch` `footTap` `jolt`（靜電一抖）`stretch`（伸懶腰打哈欠）。
  - 中獎分級：`nod`／`peek`（小）、`clap`／`fistPump`（中）、`laugh`／`flex`（大）、大獎 `cheer` 接 `dance`／`dance2`。
  - 等待狀態改成循環：`anticipate`（蹲低、搓手發抖）、`pointLoop`（指著電壓錶）。
  - 落空兩種：`disappoint`／`sigh`；觸發免費遊戲先 `shock`（觸電）再 `cheer`。
- 頭髮多一根骨，`register_volt_hair.mjs` 依每支動作的頭部運動烘焙彈簧跟隨（6.5 Hz，避開笑聲 4 Hz 共振），遊戲不跑物理。
- 表情改由動畫事件 `face_*` 切換；眨眼改成不規則間隔、偶爾連眨。
- `Mascot.svelte` 重寫成狀態機：每 11–19 秒從袋中抽一支待機變化（不連續重複），久沒轉動改抽 `stretch`／`footTap`／`wave`；只對真正結算（`audible`）反應。
- 檢查：24 支流暢度 ≥ 90、網格翻面只剩 `flex` 1 個三角形、腳滑 ≤ 3.3 px；4.2.74 重播 2,885 格；逐格圖 `source/volt_delivery/mascot_built/逐格_動作庫v2.png`（`render_mascot_sheet.py` 可重出）。

### 連線中獎

- 導線加粗並有帶電芯；電弧沿線跳動，在每個接點回到線上，跟著中獎三拍（0／520／1040 ms）漲落；前六條線才畫電弧。
- 接點通電瞬間有柔光與三道短分岔（0.3 秒消失）。
- 中獎格背後打光（`WinScrim`，畫在兩層盤面之間，12 層薄板疊出無邊緣的光暈，隨節拍呼吸）；電流到達時一道斜光掃過該格。不用星星、硬邊光環、方框。
- 金額牌放大、彈出回彈、節拍微跳。
- 待機重播改成「全部一次 → 每條線各自一次」輪播（最多 8 條）。
- 預覽 `source/volt_delivery/winning_circuit_v2_contact.png`（`dump_win_circuit_v2.mjs`＋`render_win_circuit_v2.py`，用遊戲自己的繪圖函式畫真實 book）。

### 音效

- 原因：v1 全部是振盪器合成（FM、正弦風琴、濾波雜訊），怪人聲音是聲門脈衝過共振峰濾波器。
- v2 `design/build_volt_audio_v2.py`：有音高或敲擊的聲音全部從 CC0 真實錄音出發（`source/mummy_audio/raw`，VCSL 的撥弦揚琴、直笛、定音鼓、框鼓、中東鼓、鈴鼓、沙鈴、指鈸；BigSoundBank 的落石、刀刮石、貓叫），授權頁與雜湊都在 `source/mummy_audio/`。怪人聲音＝貓叫放慢 2–3 倍。仍用計算的只有：變壓器嗡聲、馬達音、電弧的稀疏脈衝、貝斯下方的低八度、殘響（改成卷積殘響，v1 是四個離散回音）。
- 三首配樂同旋律重新配器，加入演奏誤差（時間 ±8 ms、力度）。
- 新增 `monster_clap`；共 70 支、8.5 MB。
- `verify_volt_audio.py` 新增：來源授權、短音效不可頻譜雷同、每支至少 12% 能量在 400 Hz 以上（手機喇叭聽得到）。
- v1 執行檔保留在 `source/retired_volt_audio_v1/`（不出貨）。**沒有人耳聽過**，混音比例需要實機確認。

### 驗證

`pnpm build` 全過（`design/review_fix_build.log`；型別 16 項，低於基線）。本機離線 QA 殼（launch.json `voltqa`，port 4195）跑過基本中獎與特斯拉輪回合，執行期錯誤 0。尚未上 Stake Engine。
