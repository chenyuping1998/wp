# Loot Knight 像素地城 — handoff

## UI 與選單像素化（2026-12-05）

- `game/palette.ts` 全部改成本案 32 色（INK #151321、SLATE #2c3148、火炬金 #e6a64b、紅寶石 #d34242…），pixi 與 DOM 的 `--capo-*` 一起換；新增 `SLATE/STONE/EDGE` 與 `--lk-*` 變數。
- 像素字 `LootKnightPixels.ttf` 補大寫、小寫對應大寫、$ € £ % 等（`design/build_loot_knight_font.py`）；`TITLE_FONT` 改用它，下注列、選單標題、按鈕都是像素字，內文仍是 Saira。
- `design/build_loot_knight_art.py --ui` 只重畫 HUD 板件：切角石板（墨線＋銅邊＋斜面＋鉚釘）、紅寶石旋轉圓鈕、砂岩圓鈕、金色買入方塊，以及 DOM 用的 `ui/frame_*.png`、`ui/btn_*.png`（border-image，24px×4，切 32）。字標 `logo.png` 原本 KNIGHT 塞不下被切成「<NIGH1」，已修。舊 HUD 備份在 `D:\AI-work	emp\lk-ui-backup`。
- 買入圖示改寶箱（`game/buyIcon.ts`，4 單位格、只有直角）；`MummyBar` 所有圓角改 `pxRect` 階梯切角，BET 框改墨色井＋金軌，選單／自動面板加銅邊。
- 買入選單、注額面板、`BetStepper`、讀取頁四張卡改石框；押注數字 1.75rem 金色。讀取頁提示文字原本深褐色看不見，改羊皮紙色；英文以外 16 語的「賽車」提示改成騎士衝刺。
- `pnpm build` 全綠。本機 1440×900／390×844 截圖看過；未上 Stake 實機。
- 第二輪（同日）：規則頁、獎表、設定、錯誤、訊息、重播說明、共用彈窗（關閉鈕、自動轉選項、輸入框、捲軸）都改石框／凹槽卡片／金色像素按鈕。框圖網址由 `game/pixelFrames.ts` 寫成 `--lk-frame-*`、`--lk-btn-*`（Modals.svelte 載入）。訊息框原本墨色字在深色板上看不到，已改淺色。
- 規則頁購買鈕說明 16 語改成「金色方塊＋寶箱」；獎表低獎圖從 A/K/Q/J 改成紅寶石／藍寶石／綠寶石／紫水晶（16 語，`rulesText.ts` GEM_NAMES）。
- 第三輪（12-05）：英文、中文以外 14 語的規則內文 COPY 0–19、獎圖名（SYMBOL_NAMES）改寫成地城內容（衝刺騎士、魔王、鑰匙、寶箱）；`tipExtraLap` 16 語改成「集滿 n 把鑰匙解鎖」。占位符逐句對過英文。譯文是我寫的，母語者沒看過。

## 第一批手繪逐格接入（2026-12-05）

- 生圖單第一批 17 張（`proposals/LootKnight像素地城/cels/batch1/`）已由 `python design/cels/build_cast_cels.py`（系統 python，要 scipy）轉成遊戲圖集：去背（騎士洋紅、魔王綠）→ 依欄切人 → 每張圖用第一欄（已知姿勢）定比例（各張原始大小差到 25%）→ 鎖 32 色 → 區塊眾數縮到美術格（站姿 145 點）→ 腳底（衝刺用後腳、跑步用軀幹）對同一點。
- 輸出：`people/<who>_idle`（待機＝新站姿＋程式 1 點呼吸＋生圖眨眼的眼睛，避免分開畫的身體沸騰）、`castbig/<who>_win_big`（騎士 7 張、魔王 10 張含低動作版）、`castbig/<who>_lose`（5 張）、新的 `castbig/<who>_small`（小反應，`lkKnightSmall`／`lkBossSmall`）、`car/car_launch`（7 張，蓄力抖動那張是程式上移 1 點）、`car/car_drive`（6 張跑步循環）、`car/car_rest.png`（盤面圖示改用同一張站姿）。
- 停格表：`castBigTimeline.ts` 依張數（7／10）＋`CAST_IDLE`、`CAST_REACT`；衝刺沿用 `carTimeline` 的 7 張順序。每段頭尾都是待機第 0 張（同一批點）。
- `build_loot_knight_art.py` 偵測到 `design/cels/build_cast_cels.py` 就不再覆寫 people／castbig／騎士 car 圖。
- 目前**只有關鍵格**（一拍約 6–16 格），中間格要另外發「左右關鍵格、中間留空」的生圖單，收回後重跑腳本、表依張數自動換。
- `pnpm build` 全綠；沒開瀏覽器、沒上 Stake。

## 動態順暢度＋對決特效（2026-12-05）

- 現況：角色、衝刺騎士、魔王戰都走逐格圖集，但 A 版的「逐格」全是從一張靜止圖用程式生出來的替代格，**還沒有手繪逐格**。正式逐格照 `E:\stake\proposals\LootKnight像素地城\LOOTKNIGHT_動畫需求單.md` §3、§4 生圖。
- 修掉的不順：①大反應每張的人物大小不同、又被拉成同一高度，播放時忽大忽小，像素點也大小不一；②待機是逐行左右錯開，看起來像果凍；③`PixelFigure` 用 15 Hz `setInterval` 取樣，短停格被跳過、待機一張 67 ms 一張 133 ms；④動作結束時跳到隨機一張待機格；⑤小反應只是大反應前 0.4 秒，被硬切。
- `design/build_loot_knight_art.py --moves` 重出替代格：只用像素手法（整行刪去＝蹲、整行重複＝伸展、上半身整點上移＝呼吸、整點離地＝跳、整點錯行＝前傾），每個圖集同一個整數倍率、同一張畫布、腳底同一行（castbig ×3、car ×2）。待機 4 張＋`CAST_IDLE` 停格表；大反應騎士蹲→跳→落地→小跳 16 張、魔王踮腳→重踏兩次 18 張（12–17 不離地＝低動作版）；`CAST_REACT` 小反應另外一段。
- `PixelFigure.svelte` 改 rAF 逐格時鐘、兩種圖集同一個美術像素大小、動作結束從待機第 0 張接回。魔王戰 `DUEL_PEOPLE.breathe` 歸 0（非整數 y 縮放會讓像素行不均），緊張抖動取整數。
- 對決特效（使用者 12-05：拿動畫庫的資源）：`wp/library/pixelfx`（MIT）用它的 `tools/render.mjs --sheet --no-actor` 渲染，`design/build_duel_fx.py` 轉成 15 fps 遊戲圖集（`fx/duel/`，共約 1.3 MB）。`DUEL_FX`（duelTimeline.ts）：對峙時騎士背後 holy/divine-shield、魔王背後 shadow/curse；heavy-cleave 的命中格對在分勝負那一刻、從贏家那側劈過中縫；魔王輸 spawn/poof、騎士輸 impacts/blunt-hit；贏家長大時背後 holy/sunburst 或 shadow/dark-explosion。特效大小是人物美術像素的整數倍（`size`）。
- `pnpm build` 全綠。**沒開瀏覽器看、沒上 Stake**：特效的大小與位置是用美術像素推算的，要跑固定魔王戰盤面看一次。
- 正式逐格生圖單：`E:\stake\proposals\LootKnight像素地城\LOOTKNIGHT_角色逐格生圖單.md`（第一批 17 張圖：騎士待機／小獎／大獎／失望／衝刺起步／跑步、魔王待機／小獎／大獎＋低動作版／失望；騎士洋紅底、魔王綠底；交件放 `cels/batch1/`）。第二批魔王戰出招／倒下／對峙特寫、第三批看盤／進退場，等第一批定案再寫提示詞。
- 備份：舊的人物圖集與產生器在 `D:\AI-work	emp\lk-ui-backup`。

## 讀取／Buy／對決收尾（2026-12-05 第三輪）

- 黑畫面根因：所有素材都是 `preload: true`，pixi 要等全部載完才開始畫（AssetsLoader 的 preLoaded 閘門）；加上開場卡片 12 秒逾時就放行點擊。改成只有讀取階段要用的素材（場景底圖、BackgroundLife、bbLogo、bbPanel、sound）維持預載，其餘 217 項改為 `preload: false`（仍在 `stateApp.loaded` 前載完）；卡片要等載完才能點，逾時放寬到 45 秒，CTA 顯示「載入中… n%」。本機 mock 實測：點下後約 0.4 秒看到盤面，讀取時背景先畫出來。Stake 上的網速沒有量過。
- Buy Bonus 牌子 v2：`design/build_buy_plate.py`（44×44 美術格 ×18：鐵框＋鉚釘＋金斜面＋上亮下暗網點；亮版另一張）。舊圖備份在 `D:/AI-work/temp/lk-ui-backup/buy_v1/`。讀取頁說明格改用 `hud/buy_tile_intro.png`（同一塊牌子＋寶箱，`lkBuyTileIntro`）。
- 對決：結果倍數牌在人物模式移到頭頂上方（`H * 1.3`）；魔王勝利特效改成 pixelfx `shadow/eclipse` 循環日蝕光環（`DUEL_FX.winnerBoss`，在頭後），檔案從 543 KB 降到 290 KB。
- 倍率五級分色：`featureStage.MULTIPLIER_TIERS`（×2–4 鋼藍、×5–9 苔綠、×10–49 朱紅、×50–199 紫＋金暈、×200+ 金＋紅暈），所有用 `plateNumberStyle`／`multiplierStyle` 的地方都套用。
- dev 預覽：`E:/stake/.claude/launch.json` 新增 `lootknight-dev`（port 3066，網址加 `?mock=1&sessionID=dev&rgs_url=mock.local&book=baseDuelShown`）。
- build 已通過；本機 mock 看過讀取頁、按鈕、對決（騎士勝）；魔王勝的畫面沒看到；未上 Stake。

## 中間格接入＋演出調整（2026-12-05 第二輪）

- 中間格 28 張已全部接入（`build_cast_cels.py`）。兩旁比例全部一致（沒有超過 4% 的）。新張數：騎士大獎 12、魔王 17（含 low）、失望 9、小獎 6、衝刺 7；`celsManifest.ts` 的 launch 為 true。
- 轉輪啟動（`watch`）：新增 `castbig/<who>_watch`（騎士用衝刺蓄勢姿、魔王用低位蓄力姿），進場約 9 格、轉輪期間在備戰姿呼吸、停輪或中獎時先收回再演下一段（`CAST_WATCH`、PixelFigure 改成步驟清單）。原本是 0.5 秒小反應、停輪直接切回待機，所以像在抽動。
- 主遊戲動作加大：小獎改播大獎表的舉劍／舉杖到最高點再放下（`castCheer`）；待機每兩輪做一次慢速小反應（`IDLE_FLOURISH`）。
- 背景動態：`design/build_scene_life.py` → `scene/<scene>/life_*.json`＋`src/game/sceneLife.json`，由 `BackgroundLife.svelte` 播放。火焰（用原圖火焰像素重畫 6 格）、暖光呼吸、FG 岩漿色彩循環、火把飄火星、主遊戲水滴／蝙蝠／老鼠，都在整數像素上、放在兩側。原本 Background 的 6 顆抽象火星已拿掉。`assetsScene.ts`＋`SceneLife.svelte` 是 Hairpin 遺留，沒有被引用。
- 對決結束停在勝者＋倍數牌（`peopleAlpha` 恆為 1、不再出 WILD 字）；騎士往下擴展的格子不再寫 WILD、不揮旗，倍數牌砸下時騎士落在最後一格歡呼後待機（CarRun `WILD_LETTERING=false`、`showHero`）。
- 讀取頁：卡片淡出 320→160 ms；EntryReveal 0.68 s 揭幕縮到約 0.33 s、遮罩 0.9→0.6。預載實際約 3.4 MB（沒有量測點擊後的卡頓，要上機看）。
- FG 結算牌：wreath 1.15→0.92 倍，各行字約加大 35%。
- build 已通過，沒開瀏覽器，未上機。

## 中間格第一輪發單（2026-12-05）

- 生圖單：`proposals/LootKnight像素地城/LOOTKNIGHT_角色逐格生圖單.md` §3.5，共 28 張，檔案在 `cels/inbetween1/`（`<名稱>-input.png`＋`<名稱>.txt`＋`pairs.json`）。交回來的圖存成 `<名稱>-a.png`。
- 輸入圖：`design/cels/build_inbetween_inputs.py`。左右兩格就是遊戲裡用的美術格，依該動作的錨點疊上，再以整數倍率用 NEAREST 放大，放在 1792×1024 的第 0、2 欄；騎士用洋紅底、魔王用綠底。
- 收圖：`build_cast_cels.py` 改為 `keys()`＋`PAIRS`＋`with_inbetweens()`。中間格的比例取兩旁重畫格的平均，相差超過 4% 會標出來。每個動作要全部到齊才插入，否則維持只有關鍵格。已用假交件跑過，插入順序和比例（0.2000）都正確，跑完已刪除。
- 停格表已依新張數先寫好：`castBigTimeline` 騎士 12 張、魔王 17 張（含 low）；`castReact(6)`；`DUEL_PEOPLE.loseHolds[9]`；衝刺都是 7 張，改由產生的 `src/game/celsManifest.ts` 切換 `launchHolds60fps`。高點維持第 23 格（low 是第 18 格），FreeSpinIntro 的對拍不用改。
- build 已通過，沒開瀏覽器，未上機。

## A 版可玩建置（2026-12-05）

- 開發用 `npm run dev`，本機免費測試入口為 `http://127.0.0.1:3066/?mock=1&rgs_url=stub.local&sessionID=playtest`。可用 `book` 指定固定盤面。正式建置用 `npm run build`，輸出在 `build/`。
- A 版全身騎士、魔王、5×5 盤面獎圖與三個地城已接進遊戲。背景的場景重點與環境動態安排在盤面左右，中央保留低細節的石材結構。
- 圖集與色票由 `design/build_loot_knight_art.py` 匯出，原創配樂與事件音效由 `design/build_loot_knight_audio.py` 匯出。數學沿用本案五模式發布檔，RTP 96.00%，上限 10,000×。
- 本機固定回放已跑過普通得獎、衝刺斬、魔王戰、大獎、地城深處，以及魔王房觸發寶箱連開後的完整結算。涵蓋 1920×1080、1440×900、390×844、一般及快轉。
- 本階段的角色與獎圖演出使用已接入事件的像素圖集。送審前仍需按需求單完成關鍵姿勢與逐拍驗收、音樂分軌及其他語系的地城文案。

## 開案紀錄（2026-12-04）

- **這個資料夾還是 Hairpin Heat front v9**，只改了套件名（`loot-knight`）、port（3066／storybook 6066）、網頁標題、`config.ts` 的 gameID（`LootKnight`），`design/ship.sh` 開頭加了 `exit 1`。
- 位置：主 `wp/apps/LootKnight像素地城`（使用者 12-04：跟其他款一樣放 wp/apps）。來源是 `origin/bounty-blade` 63978ecd 的 apps/HairpinHeat。**還沒 commit**。
- **共用套件版本差**：Hairpin 是照 bounty-blade 分支的 `packages/` 寫的，主 wp 的 `packages/` 跟它差 38 個檔。型別上只差一處：`stateUi.barPanelOpen`（Engine [228]：v3 bar 的自動轉面板開著時，空白鍵不能開轉）。12-04 已照 bounty-blade 原樣補進主 wp（`state-shared/stateUi.svelte.ts` 加欄位、`components-shared/EnableSpaceHold.svelte` 讀它；預設 false，其他款不受影響）。其餘 37 檔的行為差異（例如 `utils-xstate/createPrimaryMachines.ts`、`rgs-requests`）**沒逐一比對，要上機看**。
- 驗過：`pnpm install --filter "loot-knight..."`、svelte-check 0 錯誤、`npx vite build` 成功。完整 `pnpm build`（守門鏈）沒跑，裡面的檢查還在讀 Hairpin 的資料。沒開瀏覽器看。
- 定案（12-04）：題材像素地城、**UI bar 第三版**（MummyBar；Hairpin 本來就是第三版，沿用）、**角色四分之三側面**（全逐格，不用 Spine）。
- 開發伺服器：launch.json `lootknight-dev`，網址帶 `?rgs_url=stub.local&sessionID=playtest`。
- **數學沒有**：`math-sdk/games/LootKnight像素地城/` 只有佔位 README。Hairpin 的 `hairpin_heat` 只在 Stone 的 Mac。

## 文件

- 規格與需求單：`E:\stake\proposals\LootKnight像素地城\`（SPEC、美術／動畫／音效需求單、素材庫盤點）。
- 繼承清單：`design/INHERITED.md`（全部未處理）。
- 來源的交接：`design/HANDOFF_HairpinHeat_source.md`（Hairpin 每一輪做了什麼、踩了什麼坑；查做法用，不是這款的現況）。更早的 `HANDOFF_BountyBlade_source.md`、`HANDOFF_WildAlchemy_source.md` 也在。

## 下一步

1. 使用者定 SPEC 第 8 節剩下的待決定項（像素密度、美術來源）。名稱 Loot Knight、bar 第三版、3/4 側面已定。
2. 請 Stone 給 `hairpin_heat` 數學原始碼、建平台 slug。
3. 開美術需求單第 1 節的風格樣張（只開這張），核可後鎖 32 色主色票。
4. 前端先做像素基礎建設（整數倍縮放、nearest、拿掉模糊、抖色溶解、點陣字、`check_pixel_grid.py`），再換圖。
5. 拆競品 Pixel Brawl 的免費實玩逐拍。

## 深色獎圖對比（12-06）
回饋："The dark symbols blend into the reels"。
- 原因：藍、綠、紫三顆寶石 (L2–L4) 的本體用的是色階最暗的那一階，跟卡面 NIGHT 1e2234 一樣暗。卡片右側還有原圖殘留的一團深色雜點。
- `design/build_symbol_contrast.py`（新）要在 `build_loot_knight_art.py` 之後跑：
  - 寶石本體改用亮階，下切面用次一階，上切面用米色或鋼藍，加象牙白反光點。
  - cards/ 和 cards_dark/ 的 H1–H5、L、SP 卡面中央加抖色背光（中心 STONE、外圈 SLATE），並清掉雜點。W 的路磚沒動。
- 原檔備份在 `D:/AI-work/temp/lk-contrast/backup/`。本機 mock 有截圖確認，還沒上 Stake 實機。

## 第二輪動態（12-11）
回饋：「背景動態要加強，看有沒有需要重生圖；獎圖＆人物的動態也是，中間格可以補，動作可以大一點多一點」。
- **生圖單**：`proposals/LootKnight像素地城/LOOTKNIGHT_第二輪動態生圖單.md`，由 `design/cels/round2.py write` 產生（要改就改腳本再重跑）。
  - 背景要重生：三張場景原本都是平面圖、沒有分層，兩側能動的東西太少。這輪交 far＋props 兩層，另有 10 張 12 格道具循環。
  - 人物 18 個動作，關鍵格動作加大，張數照最多張數規則；新增待機小戲、站起來、衝刺、跑步循環、魔王戰出招。
  - 獎圖 12 個，每個 8 張關鍵格小戲（→15 張），另在靜止圖上畫 12 格待機。
- **現在就能做的編輯輸入圖**已放在 `cels/round2/inbetween/`：人物待機擺動／眨眼 4 張、獎圖 idle-motion 12 張。
- 關鍵格交回後，跑 `round2.py inputs <代號>` 產生中間格輸入。切回遊戲的程式還沒寫，等圖到了再做。
- **程式先加的背景動態**（`BackgroundLife.svelte`）：
  - 左側地面霧氣（三個場景，各自色調）
  - 主遊戲蜘蛛垂絲
  - FG 岩漿冒泡
  - 魔王房燭煙
  - 位置放在 4:3 也看得到的底圖 x 58–136。
- 本機截圖看過霧氣和蜘蛛絲；岩漿泡、燭煙沒看。build 通過，未上機。

## 12-12 第二輪美術接入（「圖生好了，幫我接進遊戲」）

- 人物 `design/cels/round2_cast.py`：每張關鍵格圖各自以站姿定比例、中間格用兩鄰格比例；同一人物一張畫布、腳底錨點；圖集改存 artFactor 1（`CAST_ART_FACTOR`）。
  - 待機 14（飄動 6＋吸氣 6＋眨眼 2，`CAST_IDLE`）、備戰 12、小獎 15、大獎 16＋低版 14（`win_big` 30 張，`low` 變體）、失望 15＋站起 12（新 cue `teaseLost`＝期待落空，`CAST_SIGH`）、待機小戲 15（每 2 輪待機一次，`CAST_FLOURISH`）、魔王戰出招 16（`lkKnightDuel`／`lkBossDuel`，命中在第 8 張、勝者停在勝利姿）。
  - 衝刺 16＋跑步 12 進 `car/car_launch`、`car_drive`；`carTimeline` 拆成騎士 `sequence`／魔王 `rivalSequence`（魔王衝刺仍是第一輪 8 張），`check_car_timeline` 已改。
- 獎圖 `design/cels/round2_symbols.py`：12 款各 15 張小戲（`hh<code>a01..a13`）＋12 張待機（`hh<code>i01..i10`，不動處沿用靜止圖像素），70×70 畫布。`symbolFrameAct.ts` 分 `FRAME_ACTS`（中獎／特色落地）與 `IDLE_ACTS`（待機視窗）；L1–L4 也改成手繪待機。舊 `_f2..f7` 已刪。
- 背景 `design/cels/round2_bg.py`：far＋props 合成、去掉會動的道具、像素化成 512×288 `base.png`（直式沿用舊圖）；吊籠、鏈、旗、紫旗、火把、火盆、燭火、大鍋用 12 張循環（sceneLife `loop` 項，火有火星）；FG 岩漿顏色循環照 build_scene_life。程式畫的側邊旗已拿掉；蜘蛛移到左側蜘蛛網、水滴落到右側水窪、岩漿泡泡移到新池子。
- 驗證：asset guard 455、build 過、car timeline／symbol idle／sprite keys OK；`check_symbol_motion` 的 H2 中獎幅度不足是既有項（不在 build 鏈）。本機桌機 1280×720 看過新背景與大獎／失望／備戰；獎圖小戲、對決、衝刺沒逐格看。未上 Stake。

## 12-12 讀取瘦身＋三頁 polish
- 獎圖逐格 276 張散圖 → 一張圖集 `symbolFrames/sym_frames.webp/json`（design/cels/pack_symbol_frames.py，跑完 round2_symbols.py 後要再跑；畫格名就是舊 key，註冊成 `type: 'sprites'`，遊戲程式不用改；另加 hh<code>a00＝靜止圖給 HTML 用）。
- static 裡沒人用的舊 Hairpin 檔（hairpinHeat 圖 253 張、hairpin_heat 音效、cast43 骨架）搬到 `design/static_unused/`（沒刪）。static 934→348 檔、48→9.4MB；讀取條 484→210 檔。
- 讀取頁／開場卡全英文（gameTextEn）；開場卡：騎士/魔王站標誌兩側呼吸、卡片主題色條＋逐格動畫井、金色 CONTINUE。pixi 讀取頁改海報式（被開場卡蓋住，主要只在慢網路看得到）。
- 買入頁：主題色條、牆面＋色光井、DASH 跑步/VS 逐格、200× 皇冠＋金光、說明最多 4 行。
- 遊戲說明：加寬 46rem、橫幅（地城＋標誌＋兩角色）、數據牌、功能井、金色賠率表按鈕。
- 共用元件 ui/PixelAnim.svelte（canvas 播圖集/散圖，holds 停格表）、game/htmlActs.ts。
- build 過；未在 Stake 上機。

## 12-12 介面 polish 第二輪
- 賠率表（ModalPayTable）：加寬 46rem；特殊獎圖做成兩欄功能卡（主題色條＋發光井，DASH 跑步、VS/寶箱/Scatter 播逐格）；高獎 5 張、低獎 4 張卡片格，賠率由高到低、最高一列金底；獎圖每 1.9 秒輪流演一次小戲、滑過就演；分隔用金線＋菱形。賠率線區沒動。
- 設定（ModalSettings／ModalSettingsSound）：改用遊戲自己的石板框，每個音量一塊牌子（像素圖示、數值、金色階梯軌道＋方形拉桿、ON 金／OFF 石）。仍是 range 0–100，能拖到 0（已在瀏覽器試過）。
- build 過；本機 800×450 看過；未上 Stake。

## 12-12 人物動作＋音效
- 人物（PixelFigure，Cast 傳 `fx`）：逐格每個關鍵格接音效（CUES 表：備戰、小獎、大獎、失望、站起、待機小戲；魔王把鋼鐵聲換成法杖／法術），掉幀跳過的格會補響（一次最多補 3 格，隱藏分頁回來不疊音）；腳下像素陰影（大獎跳起時縮小變淡）；落地／小獎重擊／跪地有三段式壓扁＋像素塵土。CardCast 的複本沒開。
- 舊的 cast_nod/pump/land 原本只接在沒在用的 CastSpine，等於從沒響過。
- 音效（design/build_loot_knight_audio.py 新增 FOLEY）：Kenney CC0 rpg-audio／impact-sounds 錄音變調＋補高頻，疊一個遊戲調性的晶片音。新增 cast_swing/jump/cheer/clang/ready/kneel/toss/catch/staff/magic，重做 cast_land/pump/nod、sword_draw、sword_cut、duel_fall、door_slide（原本是雜訊掃頻）。低頻類已疊金屬／板材高頻層，>1 kHz 佔 14–26%。出處寫進 design/source/loot_knight_audio/LICENSES.json。音效包 4.70 MB。
- 本機看過大獎時有落地聲觸發；沒有人耳聽過、未上 Stake。

## 12-12 大獎跳躍盾牌穿手修正
- 回饋：贏分跳躍時持盾的手穿出盾牌、應該舉高盾牌就好。問題在 castbig/driver_win_big 第 10 張（盾舉過頭、手臂露在頭盔旁）。
- design/cels/fix_shield/raise_shield.py：用第 9 張把盾（手在盾後）抬高 18px 到頭旁，空出來的腰側用第 11 張（對齊腰帶扣）補、披風缺口從下方補並描邊；`--pack` 寫回圖集，其他 29 格逐像素確認未變。原圖集備份 D:/stake-tmp/lk-shield/driver_win_big.orig.webp。
- **重跑 round2_cast.py 之後要再跑 `python design/cels/fix_shield/raise_shield.py --pack`**，不然會變回舊圖。
- 第 10 張音效 cast_clang → cast_pump。低版（16–29）、跳起的 3–8 張、衝刺歡呼（跳過 9、10）都檢查過沒有這問題。

### 小獎慶祝拳頭穿盾修正（12-12，影片 19:47 的連線得分）
- 位置：`castbig/driver_small` 第 9–13 張（舉拳那段），拿盾的手握拳舉起，從盾牌右上緣穿出去。
- 做法：`design/cels/fix_shield/small_hide_fist.py`。
  - 先用金框擬合盾的橢圓；被手腕蓋掉的右上那段金框，照右下同一半徑的顏色重畫。
  - 盾外的拳頭清掉（只限小框內，不碰披風、頭盔、羽飾），披風補回外框線。
  - 結果是角色把盾舉在胸前，不再揮拳。
- `--pack` 無損寫回圖集，並檢查其他 10 張沒有變。原圖集備份在 `D:/stake-tmp/lk-vid/driver_small.orig.webp`。
- 重跑 `round2_cast.py` 之後，要再跑這支和 `raise_shield.py`。
