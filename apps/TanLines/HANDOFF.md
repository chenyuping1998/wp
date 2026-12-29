# Tan Lines — handoff

Aurum Tower 機台（6×6、50 線、大格、扣殺把人物卡變 WILD、FG 集點升階）的性感換皮，海灘排球、B2a 尺度。SPEC `new-games/tan-lines/SPEC.md`，美術總表 `new-games/tan-lines/ART_BRIEF.md`，數學 `math-sdk/games/tan_lines`（v1：七模式、全量 2★／3★ 過）。做到發布、不送審。
Aurum 的舊交接在 `wp-aurum/apps/AurumTower/HANDOFF.md`（Aurum 已上線，唯讀）。

## 現況（2026-12-29）——從這裡接

### 12-29 角色動畫檢查（本機，尚未打包或上傳）

- 本機已調整兩位角色的[胸部慣性](design/qa/secondary/README.md)及[落地回彈、站起與待機銜接](design/qa/landing/README.md)。平台與 upload 仍為前端 v17。
- 其餘 14 段動作已檢查。[完整報告](design/qa/animation-audit/index.html)與[並排影片](design/qa/animation-audit/cast.mp4)存於本機。待修優先順序為拋球轉蹲（影片 7.2–8.0 秒）、起跳扣球（9.5–9.7 秒）、舉球歡呼（5.4–6.8 秒）。停用胸部局部變形仍有跳格。握拳與揮手較輕微，待機與蓄力未見明顯停格。
- [隊長甩馬尾](design/qa/animation-audit/outfit.jpg)的 win_025 第 3–7 張原圖泳衣不一致，仍待統一（要重畫）。
- **直式版人物位置：12-29 下午已修**（見下一節）。上面三段動作（拋球轉蹲、起跳扣球、舉球歡呼）和泳衣五張圖**仍未修**，Claude 不做這兩位角色的動作與重畫，要交給動畫師或美術。

### 12-29 下午：直式版人物位置（本機，尚未打包或上傳；數學、人物圖、動作都沒動）

- 原因：`CastAlchemy.svelte` 用「預期大小」算腳底，人物為了塞進右半邊縮小後腳底沒跟著上移，390×844 只剩頭肩、蹲下看不到；425×812 舉球超出畫面上緣。
- 修法：`cornerLogo.portraitCast` 多給 `behind`（盤框上緣、待機要露出的比例 0.5），`CastAlchemy` 直式改用人物實際大小算腳底，並保證最高的動作留在畫面內。橫式公式沒動。
- 順手修：隊長蹲下時往後擺的手會從盤框右邊單獨冒出來（修前的 425×812 就有）→ 直式時人物用遮罩切在盤框上緣（`edgeMask`）。
- 接近方形的直式視窗（640×800、768×1024 等）盤框比較窄，人物身體會有一部分站到盤框外、被遮罩切成直線（複查代理抓到）→ 直式時人物往左收進盤框（`BODY_RIGHT`），落地沙塵在直式不畫（腳在盤框後面），聲音照放。
- 量測 23 種視窗：直式 12 種頭頂高出盤框 84–109 px、蹲下 69–93 px、舉球最高點都在畫面內；橫式 7 種修前修後數字完全相同；320×568、360×640、375×667、800×800 本來就不放人物（上方空間不到 100 px），沒變。
- 實拍都是定稿（瀏覽器模擬，沒用真手機；瀏覽器錯誤 0）：390×844、425×812 和四種接近方形視窗的待機、歡呼、蓄力；390×844 整局扣球（牌本 9）；425×812 觸發免費遊戲（牌本 62588）。
- 黑畫面重現工具 `crash.mjs`（`SWAP=1 HICCUP=1`）在 390×844、768×1024 共 8 次載入，0 次變黑。
- 隊長左手伸最遠時離免費遊戲計分區至少 14 px（12 種直式尺寸用公式算，沒拍免費遊戲進行中的畫面）。
- 動畫複查 `after-render` 重跑過（20261229-140041-df8c16，原畫逐格相同、沿用結果），A16 指紋是現在這份程式。`build/` 目前是沒壓縮的測試版，打包時 ship.sh 會重建。
- **打包前要決定**：這棵樹同時有 Codex 12-29 的胸部慣性和落地緩衝，直接打包會一起上平台。
- 小瑕疵沒處理：接近方形視窗裡，隊長拋球的其中一張中間格約有 8 px 超出盤框（複查代理離線算的）。
- 對照圖、量具、改前的檔：`new-games/tan-lines/qa/1229-portrait/`（整局實拍也在裡面；`place.mjs <建置夾> <輸出夾> numbers|shots`，先跑 `hook.py`）。型別檢查和建置不要同時跑，會寫壞 `.svelte-kit`、遊戲開不起來。

**平台＝數學 v1／前端 v17（12-29 發布，沒送審）＝`upload/TanLines`。**

### 12-29：前端 v17（已發布；數學不動，人物圖與人物動作都沒動）

- 官方自查 154 頁 12-29 在這一包上整份跑完：對 v15 沒有新問題，黑畫面 0、例外 0（`new-games/tan-lines/qa/1228-selfcheck/REPORT.md`）。驗包 1 FAIL（B22，v12 起就有）／9 WARN／65 PASS。

- **轉輪邊緣露黑格**（一般電腦也看得到）：`SymbolWrap` 用圖示中心點裁切，起轉上縮時底排、轉動時上下緣、停輪回彈時頂格都是空的。改成邊緣裁切（姊妹款 11-19 的修法，這棵樹另開時沒帶到），條帶兩端各補一張字母牌（`reelState.above／below`，只挑 L1–L4，不會是 Scatter 或人物）。
- **整個畫面變黑、不恢復（v16 也有，12-24 起）**：`src/game/drawnMesh.ts` 換網格大小時碰上繪圖清單重建，pixi 丟例外、停掉繪圖迴圈，按鍵和下注照常送出。12-29 官方自查 154 頁只有 1 頁碰到（`refuse_block_ERR_IPB_1440900`）。修法：每張網格 `batchMode = 'batch'`，換網格時設 `structureDidChange`。重現工具 `crash.mjs`（`SWAP=1 HICCUP=1`）：v16 20 次黑 6 次、修正前的 v17 10 次黑 3 次、修正後 20 次 0 次。防呆同樣在 `design/check_board_keyed.mjs`；`qa/1228-selfcheck/compare.py` 現在會直接標出黑畫面。
- **每次開轉整盤重建兩次**：新 `ReelStrip.svelte` 只掛看得到的格子、用 id 當鍵；`createAlchemyReel` 換條帶和換位置同一步；換牌（扣殺轉 WILD）沿用原本的格子。一般速度最長一次工作 29–33 → 18–20 ms，CPU ×4 最久停頓 167 → 67–83 ms。防呆 `design/check_board_keyed.mjs`（已進 build）。
- **加速鈕／自動轉開著變黃**（D12；換色 86 %、亮度 61 → 70），16 語規則頁兩處說明一起改。圖 `new-games/tan-lines/art/2026-12-28-bar-states/bar_states.py`。
- **背景沒加東西**：A38 的 52 % 只量單張底圖，實際畫面同一把尺 4–6 %；理由寫在 `design/bg_blank_overrides.json`。
- 量具在 `new-games/tan-lines/qa/1229-smooth/`：`smooth.mjs`（真實速度逐格計時，`TRACE=`／`CLICKS=`／`WORST=`）、`runs.mjs`（長工作拆開看）、`devbuild.sh`（看得懂函式名的版本）、`film.py`；`backup/` 是改前的檔。**量之前先確認沒有別的無頭瀏覽器在跑**，自查在旁邊跑時量的數字不能用。
- 還在：大獎開場第一次載大圖，CPU ×4 停約 150 ms（一般速度 15 ms，不掉格），預先載入會多吃手機記憶體所以沒動；B22 人物跳格（v12 起）；沒用真手機試過。

### 12-28：Scatter 重組、大格旁的小白點（前端 v16，數學不動；人物卡、WILD、角色都沒動）

- **Scatter 緞帶上的 SCATTER 從第一版（12-17）就漏了**：ART_BRIEF 寫「字由程式烘上去」，從沒做。現在 `s.png` 和 `s_f2–f7.webp` 都有字（Titan One，沿緞帶弧度）。
- 逐格圖重組：原本合成時留下刮痕、緞帶旁碎片、第 2–4 張褪色、第 7 張兩個救生圈；生圖原稿是乾淨的。工具與原檔備份 `new-games/tan-lines/art/2026-12-28-scatter-act/`（`tools/build_scatter.py --game` 重建，`backup/` 還原）。
- 播放順序 `symbolFrameAct.ts` 的 `PLAYED`：2-3-4-3-2-5-6-7，收回時一格一格擺回；總長不變（34 格＋收勢）。`flow_mesh.py` 讀 `PLAYED`，緞帶固定不彎。
- **大格底下的 1×1 格子不再畫**（`stateGame.coverTags`、`markUnder`、`SymbolWrap hidden`）：Scatter 畫得比格子大 18%，2×2 Scatter 落地和停好時兩側有一排小白點。12-21 只修了中獎那段。格子照樣掛著，落地／中獎的回呼照跑；大格清掉（進 FG）時會自動畫回來。同一套大格程式的 Aurum Tower（已上線，不動）沒查。
- `design/ship.sh`：驗牌本改成直接讀 .zst（原本先解開 16 GB 到 /tmp，12-28 塞滿硬碟，打包中斷）；`SKIP_MATH_CHECKS=1` 可跳過（數學沒變、已另外跑過時）。
- 驗包：preflight 1 FAIL（B22 人物跳格，v12 起就有）／10 WARN／64 PASS；牌本 47.5 萬本 0 問題；A16 0 項；B16 過（鎖屏量法，回收後最高 1004 MB）。
- **自查 3 題 Stone 12-28 全部答完**：[213] 公開資料三輪搜尋沒有同名；[217] 尺度全部照現在的送；[253] 和 Aurum Tower 的區別夠了。
- 新量尺量到、還沒處理：**加速鈕開著變暗**（B23，違反 D12）、底圖兩側 52% 空白（A38）、贏線是程式畫的（A36）、三個選單面板沒拍（B24）。
- 實拍：`new-games/tan-lines/qa/1228-scatter/`（`film.py <場景>`：desktop phone turbo leave transfer fg idle）。

## 12-25 的現況（v15，已被 v16 取代）

**平台＝數學 v1／前端 v15（12-25 23:20 發布，沒送審）＝`upload/TanLines`。** v8 12-22 退件（symbol animations could be improved），12-25 12:27:57 起可重送，Stone 按。preflight 只剩 B22 一條 FAIL：背景那半 v15 已過（22.0 %），剩人物中獎一張換一張（10 次跳格、133 ms，v12 起就這樣）。官方自查 12-26 在 v15 重跑：38 PASS／0 FAIL／3 要人看，154 頁沒有新問題（`new-games/tan-lines/qa/1225-selfcheck/REPORT.md`）。樹仍未提交（3dfcf9f7 之上）。v12 前端備份 `_upload_backups/TanLines-frontend-v12-20261224.tgz`。各版細節在 `upload/TanLines/README.md`。

### 12-25：背景會動、拿掉殘留的灰煙（前端 v15，數學不動、沒加新圖）

- `components/SceneLife.svelte`＋`game/sceneLayout.json`：同一陣風帶動椰子葉（逐片）、樹幹、旗子、兩條三角旗；沙灘上的葉影、較大較快的雲；夜間雲、兩側煙火、移動的光、觀眾晃動。原檔在 `new-games/tan-lines/qa/1225-background/before_src/`。
- **黑髮選手（H4）臉上的灰煙拿掉**：`SymbolIdleFx.svelte` 是 Rap Sheet 鐵杯的熱氣，隨樣板從 Aurum Tower 搬來，v1–v14 都有。元件移除，`symbolIdleMotion.ts` 的 `overlay` 旗標一起拿掉（house-rules C1b 加了檢查提醒）。
- 改 `symbolIdleMotion.ts` 會讓 A16 失效，已重跑 `after-render`（0 項，逐格證據相同）。

### 12-25：開場卡等圖載完才放人（前端 v14）

- 發布 v13 後在平台上用 320×568 試玩，點完開場卡整個遊戲是黑的，v12 也一樣：開場卡 12 秒一到就讓人點過去，圖沒載完後面什麼都沒有。本機伺服器太快，所以一直沒看到。
- `components/ui/IntroFeatures.svelte`：`ready` 只看 `stateApp.loaded`；顯示「LOADING 幾 %」（`loadProgress`，16 語原本就有）；20 秒完全沒有新檔案就跳錯誤訊息，線路恢復自己收掉。有錯誤訊息時開場卡退到訊息後面（z-index），所以 `+layout.svelte` 不再需要 v13 加的條件。
- 量法 `wp/.claude/skills/game-reskin/scripts/slow_first_visit.mjs`；閘門 preflight A35（WARN）。同一寫法還在 Hairpin Heat（v25 實測黑約 20 秒）、Rap Sheet（進到沒有人物圖的選角畫面），沒改。
- 第一次開新版要載 38 MB，平台上量到將近一分鐘；第二次 8 秒內。沒有做縮短載入。

### 12-25：圖碎成條的修正＋12-24 共用修正進包（前端 v13，數學 v1 不動）

- `components/WarpSprite.svelte`：每種網格大小只建一次、留到元件拿掉才銷毀，換網格時通知 pixi 重排。原本換大小就銷毀舊網格再重建，pixi 只比長度，同大小重建會畫到已銷毀的那張、圖碎成條幾格（12-24 在 Sold to the Swan 實際錄到，**Tan Lines 沒錄到過，這是預防性移植**）。人物的 `drawnMesh.ts` 本來就留著網格，不用改。
- 登入失敗或一直沒回應時，錯誤訊息要在開場卡上面（house-rules A31；v14 起改由開場卡自己讓位）。
- 12-24 移植的共用修正（長按空白鍵誤下注、買特色後回到原本加注、放開空白鍵還原加速、下注列照地區開關…）第一次進包。
- **B22（動態量尺，12-24 才加）沒過**：背景空白區 2 秒內只有 5.7% 在動（v12 量到，門檻 13%），天空、看台、海、沙灘都是靜的，只有椰子樹、旗子、雲邊在動；人物中獎動作是一張換一張。v12 就這樣，不是這次造成的。對照圖 `new-games/tan-lines/qa/1225-warp-fix/背景在動的地方_v12.jpg`，數字與檢查結果見 `upload/TanLines/README.md`。

### 12-24：變形補間＋連線重做（Stone「動作要很順看不出來是逐格的那種 但不能很卡 圖騰跟連線動畫再下一點功夫 但不可以很亂」）

- **做法：變形補間（flow warp）**。逐格兩張圖之間不再加圖、也不交叉淡化（疊影，12-20／21 試過四次都退回），而是離線用光流算出「這張圖的每一塊要怎麼移到下一張的位置」，遊戲裡把**當下那一張圖**畫成網格，換圖前往下一張彎、換圖後從彎的狀態鬆回來。畫面上永遠只有一張圖、不多載貼圖。光流跟不上的地方（手臂揮很遠、表情整個換、球拋出去）不會動，照舊直接換。
  - 離線工具 `new-games/tan-lines/art/2026-12-24-flow-warp/tools/flow_mesh.py symbols|cast --game` → `src/game/flowWarpSymbols.ts`（9 個圖騰）、`src/game/flowWarpCast.ts`（人物 110 組；彎了也沒幫助的 14 組＝`KEPT_MAX 0.9` 以上不輸出，維持直接換）。換圖或改停留時間後要重跑。`act_sim.py` 把每個人物動作照遊戲算法以 60 格算出來（原樣｜變形並排）。
  - 遊戲端：`src/game/flowWarp.ts`（`warpAt`：每張圖在停留的頭尾最多各 4 格用來移動）、`components/WarpSprite.svelte`（圖騰／大格）、`game/drawnMesh.ts`＋`CastAlchemy.svelte`（人物）。`symbolFrameAct.ts` 的時間軸多了前 3 格、後 4 格讓靜止圖彎進彎出。
  - 量到的效果（`qa/1224-flow-warp/cast_acts_report.json`）：人物中獎動作 60 格裡原本 56 格完全不動、只在 14 個換圖點跳；現在只剩 3 格不動。換圖當下的跳動量降約兩到三成（不是歸零）。起跳／扣殺那種整個姿勢換掉的地方幾乎沒變。
  - **踩到的坑**：檔名含 cast／motion／animation 等字的 `src/game`、`src/components` 檔案會被算進 A16 的人物版本指紋（`qc-hub/claude-review/pipeline.py inputs`），一產生就讓 A16 FAIL，要重跑 `after-render`。B18b 複查器是自己把逐格圖排出來看的，**看不到遊戲裡的變形**，所以這次是「證據逐格相同、沿用」；變形的驗收靠實機 60 格錄影＋`review/maxbend_*.jpg`（110 組最大彎曲全看過）。
- **連線**（`WinLines.svelte`）：線只畫到最後一張中獎牌（原本橫跨整個盤面、壓過沒中的暗格）；粗細改成深色底線＋彩色線＋亮芯，顏色換成遊戲自己的暖色／青色／米色；少於 10 條時每條線跑一次亮點；金額牌移到線尾（中獎牌右邊的暗格上，原本壓在最後一張牌的額頭），進場時彈一下。10 條以上（大格 38 線）改成細淡的光絲掃過就收，不再像鐵絲網蓋在臉上。回合長度沒變（452 號盤 3.72 s，v9 是 3.70 s）。
- 版本：v11＝圖騰變形＋連線（02:04 發布）；v12＝再加人物變形（03:25 發布）。B16 最終包是用**鎖屏探針**量的（907／1006／1003／940／1000 MB，加 40 MB 仍在預算內）；人物複查報告 20261224-031003-b44dc0、0 項。
- 沒變卡：每格耗時新舊相同——第一階段（圖騰＋連線）對 v10：平均 16.7–17.2 ms、超過 25 ms 的格數 7 對 6；第二階段（人物）對人物原寫法：中獎局 6 對 10 格、扣殺局兩邊都 0 格；回合長度 3.73 對 3.71 s。B16 手機記憶體回收後 PASS。
  - **B16 閒置「原始峰值」WARN（約 1470 MB > 1450）不是變形造成的**：同一時段把人物改回原寫法建一版、同一條路徑量也是 1423–1468；同一份原始碼兩次建置量到 1620 與 1474；回收後各版都在 886–899。它是載入時還沒被回收的暫存量，隨建置與當下環境飄（01:53 量第一階段時是 989）。瀏覽器內統計陣列配置：有無人物網格資料都是每秒 0.16–0.19 MB。
  - 人物網格 `DrawnMesh` 依格數快取幾何（不在每次換圖時重建）；淡入淡出期間不變形（底下骨架還看得到，彎的圖壓在上面會變兩張）。
  - 輪廓檢查 `tools/bend_check.py`：110 組 × 兩側＝220 張最大彎曲（0.5），47 張洞數有變，原尺寸逐張看都是髮絲／指縫／大腿縫 8–30 px 的小縫開合，沒有碎片或斷肢；`silhouette_diff.py`（原圖對最大彎曲，≥400 px）列出 453 區，都是邊緣位移本身，最大五張整張看過。
  - 沒驗到：直式的隊長逐格動作（34 秒影片裡她只有待機；程式路徑和王牌同一條）；加速模式只量到「按住空白鍵那一局長度不變」。
- 發現但沒動：隊長 win_025 中間 5 張圖的上衣是黑色平口、其他格是三角繩——原圖就這樣，要重畫才能修。
- 證據 `new-games/tan-lines/qa/1224-flow-warp/`（改前改後對照、每格連拍、直式）。

## 12-21 紀錄

**12-21 晚（最新）：前端 v5 已發布（math v1 不動、沒送審）＝胸型 B 更大＋繩綁小三角比基尼（Stone 12-21 問答四題都選推薦）。**
王牌 v14／隊長 v12 待機骨架、118 張手繪逐格、H1–H4／W1–W4 卡與逐格、縮圖封面、Studio 3:4＋Wide（兩張 In review）全部換完。
驗收紀錄 `new-games/tan-lines/art/2026-12-21-bust-bikini/qa/驗收紀錄.md`（逐格合成工具 `tools/apply_frames.py` 第 7 步舊上衣殘片、
win02 m_f1_f2 手部合成、H4 卡提暗部過亮度閘門）。大獎畫面 4 位選手 v5 漏改 → 21:30 **前端 v6** 換好發布（`art/2026-12-21-bust-bikini/win`，去背改洋紅反混色，舊圖頭髮粉紅邊也一起沒了）。
**前端 v7**（22:1x）：stateApp.ts 開 setTextureMemory（相撲猴修法），**B16 原版探針 PASS**（閒置 845／規則 1035／賠率表 996／玩三手 902 MB），preflight 0 FAIL。樹仍未提交。
Codex 額度 12-21 20:14 回來了；ace-win02 m_f1_f2 的拳頭仍是合成（舊手臂接新身體），要正式重畫再送。

**平台：已發布數學 v1／前端 v4（12-21），沒有送審；`upload/TanLines`＝平台。v4 是在預檢 B16（手機記憶體）仍 FAIL 的情況下，Stone 12-21 說「先上傳發佈」才發的——送審前要先用原版探針把 B16 量過。** v3（同日較早發布、已被取代）發布後逐格錄影發現三個看得到的問題（1×1 人物卡換圖那幾格兩顆球／兩張臉、WILD 大格金額牌蓋住 WILD 緞帶、Scatter 大格兩側露出一排小尖角），v4 都修了。v2、v3、v4 都是從**未提交**的工作樹（3dfcf9f7 之上）打包的——要提交時把 12-20、12-21 的檔案一起 commit。

### 12-21：連線一拍、大格會動（Stone「連線太慢不要一條一條連，參考血月伯爵」「逐格有點不順用程式優化」）

變更清單與檢查在 `upload/TanLines/README.md`「Front v3 … and v4」兩節，證據 `new-games/tan-lines/qa/1221-lines-smooth/`。

- `WinLines.svelte`：`mode: 'all'`（回合內，全部線 0.7 s 一拍）／`'cycle'`（只有閒置重播，逐線）。≤4 條各自金額牌、更多用中央總額牌；≥10 條掃過淡出；落在大格的牌放大格下緣、同一大格併一張；WILD 大格的牌放在緞帶上方。
- **踩過的坑**：`boardWithAnimateSymbols` 一次呼叫裡同一格出現兩次會蓋掉 `oncomplete`，變暗卡到 3.9 s 看門狗（`animatePositions` 現在逐格去重）；閒置重播每條線要重設去重集合，否則共用格只亮第一條。
- `Blocks.svelte`：中獎大格脹一下＋呼吸＋播逐格動作、不中獎的大格跟小格一樣漸暗。**Svelte 坑**：`winMs`／`winScale` 要先讀 `winNow`（Map 不是 reactive，先查 Map 就沒有相依，模板永遠不重算——第一版大格整場沒動）。每個大格自己的漸暗值（共用一個值會在放開瞬間閃暗）。大格離開盤面時要把它的計時從 `winStart` 清掉，不然每格迴圈永遠不停（v3 有這個問題）。
- `SymbolWinAnim.svelte`：大格底下的小格不畫自己的中獎動畫（`underBlock`），它的放大會從大格邊緣露出來。
- **程式淡入全部撤掉，不要再試**：人物兩次（殘影手臂）、大格（兩張嘴）、1×1 圖騰（兩顆球，v3 發布後才在 60 格實拍看到）。`frameActAt` 現在一律直接切換；`castDrawn.ts`／`CastAlchemy.svelte` 和 12-20 複查過的版本逐位元組相同（改它們就要重跑 B18b）。要更順只能加中間張，還沒問 Stone。
- 沒動：連線前的 `showBoard` 0.383 s＋`scoreDelay` 0.7 s（參考值）；大格聚光後到連線約 1.1 s 沒東西動，Stone 沒說要縮。
- **B16 沒過**：整天螢幕鎖著，只能用鎖屏探針（讀數比原版低 15–40 MB）。同一份程式五次量測閒置 1118～1185（預算 1150），差距在第一個閒置取樣就有、貼圖數量每次相同，不是中獎程式造成的；但 v2 當時原版探針是 1078，到底變重還是當天雜訊**沒辦法分辨**。下一步：解鎖螢幕跑 `verify_package.py`（原版探針），還超標或貼著預算就瘦記憶體；v4 已照 Stone 指示先發布，B16 過了才能送審。

### 12-20：上線打磨

Stone 12-20「全面弄到可以上線專業程度、動畫不順修一波、商城圖也上去」**做完**。診斷、做法、驗證都在 `new-games/tan-lines/qa/1220-launch-polish/PLAN.md`；變更清單與檢查結果在 `upload/TanLines/README.md`「Front v2」兩節。

- 扣殺：整張圖沿起跳軌飛出上緣、乾淨球 0.2 s 弧線飛進中心格、落地才揭曉（`castDrawnMotion.ts`、`CastAlchemy.svelte`、`bookEventHandlerMap.ts` castSpike）；手繪動作每格都在動。
- 期待點：成功 ≥3 格勝利動作、小獎反應、4×4 以上聚光燈＋WILD 金閃（`BlockSpotlight.svelte`、`spotlight.wav`）、FG ×5 起震動閃光、×12 彩帶＋隊長 win_03（`StepCelebration.svelte`）、大獎飛幣換手繪排球。
- 商城圖：Studio 3:4（縮圖兩層＋「TAN／LINES」＋漸層 #f26b5b）與 Wide 16:9（`design/store_wide/`，王牌一人在前景重點區內、只有她的影子）都存好，「In review」。
- 還沒做：X 宣傳包（G9，preflight B13 WARN）；縮圖 B（扣殺空中姿勢）樣張 `qa/1220-launch-polish/thumb_A_vs_B.jpg` 還沒給 Stone 選，預設用 A（站姿，平台上的就是 A）。

## 12-18 紀錄（第一次發布）

12-18 第一次上傳發布數學 v1／前端 v1（b8a9ebf8），已被上面 12-20 的前端 v2 取代。

dev：`pnpm --dir apps/TanLines dev`（埠 3069），`?mock=1&sessionID=dev&rgs_url=mock.local&currency=USD&device=desktop`，加 `&book=<devBooks 鍵>`、`&hmdebug=1`（`window.__HM_EMIT__`）。

| 部分 | 狀態 | 在哪 |
|---|---|---|
| 數學接線 | 七模式（WARM UP 3×、POWER SERVE 6×、QUALIFIER 100×、ROUND OF 16 250×、DRAW 500× 抽籤、SEMIFINAL 1,000×）、最高 25,000×、`rallyPoints` | `config.ts`、`betModeMeta.ts` |
| 角色待機 | 王牌 v13／隊長 v11（拆層定版）；FG 梯子移桌機左欄（Stone 12-17 選 B） | `new-games/tan-lines/art/cast/`、`design/build_game_cast.py`、0f3e5555 |
| 角色逐格 | 兩隻全部進遊戲（c1e00a72）：王牌 win01／02／03＋跳躍組、隊長 win025／03＋跳躍組，120 張 5.8 MB；量測框只排除淡出下的扣殺 f8；起手淡入在第一張圖內完成。隊長 win025 遠側耳環在 f2–f4 中間格被畫成皮膚色 → `fix_far_earring.py` 寫 `<name>.final.png`（export 優先讀它），edb5fdc0。量測框補進起跳後擺，所以王牌在橫式畫面是原本的 0.90 倍（直式不變；Stone 12-18 看對照圖 `qa_1217/ask_ace_size.png` 選維持）。驗收證據 `art/2026-12-17-cast-frames/qa_1217/`，Claude 複查 20261217-201954-1dbf92 無缺陷 | `new-games/tan-lines/art/2026-12-17-cast-frames/`（`cut_inb.py`→`export_game.py`） |
| 符號 | 四位選手半身卡、A K Q J 光字母、Scatter 救生員瞭望台、四張 WILD；C7 平塗格 | e97223fd、63c4d30f |
| 圖騰逐格 | H1–H4、W1–W4、Scatter 各 6 格（待機、中獎、Scatter 落地）；待機規格 `frames: true` | 51f2e204、c0ed60b9，`new-games/tan-lines/art/2026-12-17-batch1/tools/build_acts_F.py` |
| HUD | 盤框、合併框、記分板、賽程表、FREE SPINS 牌、面板、大獎字牌、logo C、Titan One；下注列 Fishnet 手繪零件版 | 63c4d30f、284b16f5 |
| 背景／轉場／大獎／購買卡 | 白天預賽／夜間決賽、沙浪轉場、海灘大獎、購買卡場景 | 9cd4e608 |
| 音效 | 自己合成的海灘排球音效 | 9bd394e7，`static/assets/audio/tan_lines` |
| 文案 | 16 語 70 鍵齊、佔位符一致；規則 16 語 | `src/game/i18nText.ts`、`rulesText.ts` |
| 商店圖 | 封面兩隻、縮圖王牌 | 6f93078c，`design/build_store_art.py` |
| 官方自查修正 | 13 件：ERR_IPB／ERR_GLE 出玩家提示、被拒那一轉盤面＋大格放回（`blocksRestore`）、jurisdiction 社交用語（開場卡即時讀、規則／賠率表在社交狀態變時重建）、繼續提示放不下才縮字、`build-version.txt`、下注選單金額一行、ERR_IPB 查餘額最多等 3 秒、錯誤卡印「名稱: 訊息」、開場卡標題量面板內寬縮字、直式開場卡右內距、`setMessagesCompiler`（lingui 警告 0）、恢復一局沒有 `event` 時從頭演 | 084d1cc3、6c4dfc8a、fcdd4f8b、ff0925cd、6db384ef、e35801a5、31497785、b8a9ebf8；報告 `new-games/tan-lines/qa/1217-selfcheck/REPORT.md`（41 項 38 PASS／0 FAIL／3 要人看） |
| 舊機台路徑 | `sprites/wildAlchemy*` 已刪；直式 logo 比例修正 | 06130f74 |

生圖紀錄：`new-games/tan-lines/art/2026-12-17-batch1/生圖單.md`。

## 還沒做

1. X 宣傳包（G9，從發布版錄）。
2. 送審前要人看（自查報告 §4）：[217] 性感尺度、[253] 和同機台／同題材的區別、[213] 同名、[107] 聽音效、在 Studio 開一次平台版。
3. preflight WARN 的理由（12-18 再查一次，報告 §6）：A21 中獎角括號、A5 盤框環境光描邊＋重播空白卡（Aurum 繼承）；A22 光字母 K 誤報；A9 只剩內部識別字（打包版 PASS）；B10 `sounds.wav` 靜音佔位；B11 44 MB（logo.png 1.5 MB＋bar_kit 11 個沒用到的檔 1 MB，下次動美術一起清）。
4. B16 量測注意：試玩 stub 69 MB（buy 模式每局書大）會把手機記憶體灌高約 190 MB。用 `new-games/tan-lines/qa/1217-selfcheck/make_slim_stub.py` 做的瘦 stub 量（主遊戲書全留），探測器 `new-games/yacht-party/qa/tools/locked-screen-probe/probe_occ.py --stub-from <瘦 stub>`。
5. 實機自查工具：`new-games/tan-lines/qa/1217-selfcheck/runtime/pkg_audit.mjs`（假 RGS 補丁：`qa_bal`、`qa_ladder=long`、`qa_def`、`qa_juris=social`、`qa_nostub`、`qa_resume=<模式>:<牌本>:<注>[:<事件>]`）。
6. 主遊戲命中率每 2.46 手：Stone 12-17 選維持（Aurum 2.47 過審）。
7. 已知小事：Titan One 缺波蘭／土耳其幾個字母（標題掉系統細字）；恢復到 FG 中途時先出「6 FREE SPINS」進場卡（模板的 snapshot 重建，Aurum 同樣）。
