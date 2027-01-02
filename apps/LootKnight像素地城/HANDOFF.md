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

### 停輪獎圖動作改成英雄小隊做法（12-18）
- 使用者：「目前盤面轉停之後獎圖都要演動態，像英雄小隊那樣子」。
- 之前（12-17）一般獎圖要等轉輪回彈結束才播停輪畫格，而且只在遮罩內播。
- 現在：
  - 所有獎圖一落地就照落地時鐘播（`SymbolSprite.svelte` 的 `landKindOf`）。
    - S、VS、KILL 播完整動作；
    - 其他獎圖播 `STOP_ACTS`，Turbo 時播 `stopFast`。
  - 停輪動作會延續到停輪後，畫格超出格子時搬到遮罩外（`landActStarted` 記錄 kind）。
  - 只有盤面可見的列會演。
- `bookEventHandlerMap` 停輪後改成等 `landActsDone()`（原本是 `waitForStopActs`），贏分線和特色演出會等最後一個停輪動作播完。
- 舊的 compactStop 和 `runStop` 已拿掉。備份在 `D:/stake-tmp/lk-SymbolSprite.bak.svelte`。

### 停輪小動作／中獎大動作（12-18）
- 使用者：「高獎圖很少連線，很難看到演出；停輪沒得分也要演，但要跟得分做出區別（小動作跟大動作）」。
- `symbolFrameAct.ts` 的 `STOP_ACTS`：
  - H1–H5、L1–L4 落地時改播各自的**待機小動作**（10 張 idle 畫格，hold 減半，約 0.6 秒；Turbo 隔張播）；
  - **中獎**仍播 13 張的完整大動作（`SymbolWinAnim`）。
- S、VS、KILL 落地維持完整動作。W、礦車維持各自的 l 畫格。

### 人物動作特效＋音效加強（12-18）
- 使用者：「人物動作的音效跟動畫要再加強（動畫庫的效果可以拿來使用）」。
- **特效**：`design/build_cast_fx.py` 從 `wp/library/pixelfx` 渲染（MIT），改成遊戲色票，輸出到 `fx/cast/`。
  - `cast_slash`：用 `melee/sword-slash`，關掉刀尖星芒（在庫裡新增 `glint:false` 選項，預設行為不變）。
  - `cast_landing`：用 `impacts/heavy-landing`。
  - `PixelFigure.svelte` 的 `playFx`：
    - 刀痕取代原本程式畫的刀光（cut beat）；
    - 有 `land` 的 cue（大跳落地、小獎落下、跪下、備戰踏步）加揚塵，大小隨 land 強度；
    - 15 fps 播放，縮放係數是 `FX_SCALE`。
- **音效**：
  - 人物音效全部提高 25%（`CUE_GAIN`）；
  - 揮劍再疊 `sword_cut`，大跳落地、跪下再疊 `duel_fall`（`LAYERS`）。
  - 魔王換成法杖音時不疊。
- 未上機、沒人耳聽過。刀痕的位置和大小是照 beat 座標估的，上機後可能要調 `FX_SCALE`。
- **第二輪（12-18「繼續加強音效動畫效果」）**：
  - `cast_slam`：大獎落地（land=1）改播 pixelfx `impacts/ground-slam`，reach 72，每 3 格取 1 張，切掉開頭的星芒。
  - `cast_clang`：pixelfx `impacts/parry`，切掉開頭星芒，播在盾牌那一拍（`SHIELD_FX`：大獎 10、小獎 10、站起 8）。
  - 重落地（land ≥ 0.7）時人物左右震 1–2 個美術像素，持續約 130 ms（`shakeX`）。
  - 音效疊層改成陣列：
    - 起跳加 `sword_draw`、跳到頂加 `coin_shimmer`；
    - 盾擊、舉拳加高音 `sword_cut`；
    - 大獎落地再加 `duel_flash`。

### 獎圖停輪動作看不到的根因（12-18）
- 使用者：「獎圖的動態我還是沒看到，寶劍不是會拔起、書會翻頁嗎」。
- **根因**：`ReelSymbol` 在回彈期間的 blur 是 0.3，而停輪動作在觸地那一刻就開始。`SymbolSprite` 原本「blur > 0.01 就停掉 land act」，所以每個停輪動作在第一格就被取消。改成只有轉輪再次轉動（blur ≥ 1）才停。
- **小動作改版**：待機畫格只動 1–3 px，看不出來。`STOP_ACTS` 改播大動作的前 60%（到第 5 張）再倒回原位，停在頂點 8 格；Turbo 隔張播。
  - 效果：寶劍拔起一半、書翻開一半、藥瓶軟木塞浮起，再回到原位。
  - 中獎時仍播完整大動作。

### Buy Bonus 一頁式（12-18）
- 使用者：「buybonus 介面要一頁式，不要有滾輪上下拖拉」，之後補充：「應該是電腦螢幕的要一頁式，如果是小視窗才需要拖拉」。
- `ModalBuyBonus.svelte`：
  - 視窗寬 ≥ 1000 且高 ≥ 560（`DESKTOP`）時加上 `.one-page`：不捲動、不顯示捲動提示，整片由 `updateFit()` 等比縮小塞進畫面。
  - 小於這個尺寸（彈出視窗、手機）維持原本的捲動和「往下捲」提示。

### 得分連線：火把引信（12-19）
- 使用者：「得分連線的效果做精緻一點，像英雄小隊那樣，從動畫庫找找」。
- 英雄小隊是英雄的投射物飛過去，各款特效不能重複，所以本款改成地城火把：
  - **引信火焰**：線頭是一簇火把火焰（pixelfx `fire/spirit-flame` 改火把色，`fx/line/line_flame`，30 張，15 fps），沿線跑；火焰底下留一顆熱炭點。原本的十字線頭拿掉。
  - **格子火花**：火焰到達每個得分格時爆一團火花（pixelfx `impacts/hit-spark`，aim −1.4，`fx/line/line_spark`，12 張，30 fps），左右交替翻面。
  - **音效**：每組的第一條線，每到一格播一聲短促、逐格升高的金屬聲（`sword_cut`，rate 1.5 起，每格 +0.1，音量 0.12）。
- 產生方式寫在 `design/build_cast_fx.py`（`line_*` 輸出到 `fx/line/`）。
- 大小 `FLAME_K` / `SPARK_K` 是估的。
- 備份在 `D:/stake-tmp/lk-WinLines.bak.svelte`。

### 得分連線改劍氣＋騎士揮劍（12-19，取代火把引信）
- 使用者：火把效果不好，要「改成類似英雄小隊那樣的劍氣，得分時連線搭配角色揮劍」。
- （12-25 起得分線改用自己的 `line_cut`，以下的圖與元件已換掉，見最後一節。）
- **素材**：`fx/line/` 改放英雄小隊的 `proj_knight`（劍氣弧）和 `hit_knight`（命中）原檔，key 是 `lkLineSlash` / `lkLineHit`；音效 `line_hit_sword.wav` 是英雄小隊的 `line_hit_knight`。火把素材已刪。
- **WinLines**：劍氣沿線飛，朝向跟著線段；後面拖 3 個用線色上色的殘影（間隔 34 ms，透明度 0.55／0.35／0.2）；每個得分格在劍氣到達時播命中（24 fps、半尺寸），每組第一條線出一聲斬擊。原本的十字線頭拿掉。
- **揮劍同步**：
  - 連線出現時，騎士一律播小反應（第 4 張是揮劍），10× 以上的盤面也是；大獎慶祝仍由 setWin 之後接上。
  - `PixelFigure` 在 `cast_swing` 那一拍寫 `stateGame.knightSwingAt`。`WinLines` 在 `lineSwingPending` 時等這一拍（最多 0.7 s）才放出第一組劍氣；重播不等。
- svelte-check 多了 1 個 warning（0 error），還沒追是哪一行。
- **12-19 劍氣從騎士手上飛出**（「劍氣改成從騎士手上飛出去」）：
  - `PixelFigure` 揮劍（`cast_swing`）時，把小反應砍擊點（`KNIGHT_BEATS.small[8]`，依面向翻轉）轉成全域座標，寫進 `stateGame.knightSwingFrom`。容器實例用新的 `ParentRef.svelte` 取得。
  - `WinLines` 等到揮劍後，第一組每條線各有一道劍氣（含殘影）從手上飛到該線第一格：240 ms，Turbo 150 ms，ease-out，配一聲 `sword_draw`。劍氣落地才開始沿線跑，第一格的命中剛好接在落地那一刻。
  - 之後的組仍從格子出發。重播或沒等到揮劍時不飛。

### 連線空格／劍氣不順／角色放慢（12-19）
- 使用者截圖：連線時有一格整格變黑（卡片和獎圖都不見）；另外反映劍氣不順，角色動作要慢一點。
- **空格**：本機 mock（`?mock=1&book=baseWin&skipLoading=1`，launch.json 的 `lootknight-dev`）沒重現出來。瀏覽器窗格在背景時 rAF 只有約 1 fps，量不到時序。
  - 推測：12-18 修好停輪小動作以後，一般獎圖每次停輪都會在遮罩層和不遮罩層之間搬移。
  - 處理：H/L 的停輪動作改成不抬層，只有 `LIFT_ON_LAND`（S/VS/KILL/W/CAR）會抬（`frameActLive.svelte.ts`、`SymbolSprite`、`ReelSymbol`）。
  - **待上機確認。**
- **劍氣**：
  - `WinLineRunner` 進度從 smoothstep 改成等速。
  - `WinLines.flightAt()` 把「從手飛到第一格」和「沿線」合成一段連續軌跡，從手飛出的時間依線速換算（140–320 ms），entry 歸零；殘影和朝向都從同一條軌跡往回取點。
  - 劍氣不再 `roundPixels`（次像素移動比較順）。
  - 等揮劍的上限改成 1.2 s。
- **角色**：`Cast.svelte` 的 `CAST_RATE = 0.8`，側邊人物每張畫格停留時間加長 25%（含待機）。

### 劍氣沿線不動、小獎黃色劍氣（12-19）
- **得分線上看不到劍氣**：根因是 `WinLines` 的 `{@const now = performance.now()}` 沒有讀 `tick`，只會算一次，劍氣、殘影、命中都停在第一格。改成 `tick >= 0 ? performance.now() : 0`。火把版、劍氣版從一開始就有這個問題。
- **小獎揮劍**（`small` 第 8 張）不再播 `lkCastSlash`，那道黃色劍氣原本留在騎士左下方。劍氣改由連線負責；大獎慶祝的兩刀仍保留。
- **線的材質改照英雄小隊**（「線的材質可以參照英雄小隊」）：
  - 墨色外框 4 點（0.92）、線色 2 點（滿色）、淺色中線 1 點（0.7）。
  - 線跑完後不再淡到 54%，也不拿掉中線。
  - 6 條以上同時出現時線寬 ×0.72。

### 停輪動作放大放慢（12-19）
- 使用者：「停輪的獎圖動態再大一點慢一點，書本翻頁、藥水塞子打開都要能看清楚」。
- `STOP_ACTS` 改成一路演到大動作頂點的前一張（書全開、塞子彈起、劍拔出），上行每張 5 格、頂點停 30 格（0.5 s）、回程每張 4 格，全長約 1.3–1.4 s。Turbo 隔張播，頂點停 14 格。
- `SymbolArt.actGrow`：停輪動作期間，圖會往頂點姿勢放大到 1.14 倍再收回。
- `noteLandAct` 只有 S/VS/KILL/W/CAR 會擋後續（自動轉、按住空白鍵、中獎）；H/L 的停輪動作不擋，所以不會拖慢每一轉。
- 備份在 `D:/stake-tmp/lk-symbolFrameAct.1219.bak.ts`、`lk-SymbolArt.1219.bak.svelte`。

## 2026-12-25 節奏、人物與獎圖動態、得分線、看得清楚的數字

使用者：「繼續加強獎圖動態、人物動態(更流暢自然)、音效節奏(更對上節拍有力吸引人)。轉輪的節奏也加強」

**全部做完，build 通過；沒上 Stake、沒有人聽過聲音、手機尺寸沒看**

### 節奏
- 配樂三首重做（`design/loot_knight_rhythm.py`）：同一個調、同一個速度（D 小調 132 bpm；FG 高 2 個半音、SLASH 高 3 個），一組音效用 `musicClock.rate()` 播就對拍又對調。重出：`PYTHONPATH="E:/stake/tools/pyshim" python design/build_loot_knight_audio.py --only <名稱>`。音效包 5.78 MB，上限 6 MB（快滿了，加新的要先瘦身）。
- `src/game/musicClock.ts` 節拍時鐘；`Sound.svelte` 重寫：BGM 用 AudioBuffer 循環、總線壓縮、重擊時配樂讓位。有旋律的舊音效（`PITCHED`）也跟著目前配樂的調。
- 轉輪（`reelBeat.ts`）：一般速度第 1、3、5 軸停在拍上，2、4 停在半拍；快轉用十六分音符。聽牌軸剛好一小節。第 5 軸最重，盤面跟著震（`boardThud`）。
- `wp/packages/utils-slots` 加了選用參數 `reelStopSchedule.anticipated / landAt`、`reelLaunch`，預設關閉，其他遊戲不受影響。
- 得分：劍氣到第一格、連線走完、金額蓋章都落在格線上；每格往上走一個音；金額音效改在金額出現時響（以前連線還沒出發就響）。10–25 倍的數字在拍上落定才響；大獎每級 6 拍（快轉 5 拍）。
- 修掉：免費遊戲每次連線前空等約 1.2 秒（12-19 留下的錯，連線在等不在場的騎士揮劍）。
- 新守門：`design/check_reel_beat.mjs`；`check_reel_stop_sound.mjs` 改成新規則。都通過。

### 人物
- `castActs.ts`：每個動作是一張停格表，全部停整數個 60 fps 畫格。每個動作有一張 KEY 畫格，預約在音樂的格線上；要換動作時走短收勢（EXITS）或直接接上（LINKS），不再硬切。
- `castStage.ts` 記誰站在盤邊、手在哪裡（劍氣從這裡出去）；`rowDown.ts` 是最後一軸落地的時刻，人物和得分樂句都在這時排好；`cardCast.ts` 給大獎和免費遊戲卡片上的人物用。
- 依金額反應（我自己訂的，使用者沒確認過）：3 倍以下揮劍＋笑；3–10 倍（或衝刺／對決之後）揮劍後在最後一個金額上跳起；10 倍以上在盤面大數字上跳起；25 倍以上站著看，到大獎畫面才演。

### 獎圖
- `symbolFrameAct.ts`：12 個獎圖（H1–H5、L1–L4、S、KILL、VS）各有 13 張動作＋10 張待機，寶石另有 p01–p04；W 和衝刺騎士（CAR）只有 5 張落地。紅寶石自轉、藍寶石翻滾、祖母綠切層滑開、紫水晶長晶柱（`design/gem_art.py`）。
- `design/cels/symbol_frames.webp/json`（共 314 張）裡的 H1–H5、S、KILL、VS 畫格是**唯一一份**，不能刪；`pack_symbol_frames.py` 由它出 `symbolFrames/sym_frames`。
- `symbolPose / symbolLandMotion / symbolWinMotion / symbolIdleMotion` 重寫；`idlePhase.ts` 取代 `idleBreathe.ts`；`SymbolIdleFx.svelte` 刪掉。

### 得分線「一刀開出寶藏」（使用者：「得分的線演繹要再精緻一點，可參考吸血鬼、英雄小隊、koarcade，來做出符合這款的演繹」）
- 騎士揮劍 → 劍氣沿線往右，切開獎圖之間的石板，先白熱再冷成細線 → 每格被打出金幣（寶石線另掉同色碎寶石）→ 金幣跟著拍子往右跳，第一枚在金額蓋章那一刻落到牌上 → 線從左往右流掉，總額飛去 WIN。
- 第一種得分獎圖用金色，第二種銀，第三種起銅。線只畫在獎圖之間，不壓圖；共用的線段只切一次；每條得獎線都看得到。
- 金額牌放在獎圖之間的橫縫上：1–2 條線各一張，3 條以上每種獎圖一張。封頂的盤面只在正中放一張兩倍大的總額。
- 程式：`lineLoot.ts`（切痕、金額牌、掉落物，純函式）、`lineFlight.ts`（劍氣路徑）、`winPhrase.ts`（拍子）、`celLayer.ts`＋`CelSheet.svelte`（一層一次畫完的畫格）、`WinLines.svelte`。
- 圖：`python design/build_line_cut.py` 出 `fx/line/line_cut.webp/json`（462 張；`--sheet <png>` 看總表）。新音效 `coin_hop`。

### 看得清楚的數字
- 深色牌上的字原本是瀏覽器畫的，邊緣發灰、間距不齊。改成照字型表逐點畫：`pixelText.ts`（`PixelLine`、`dotsWide`、`dotsFor`、`stacked`、`pixelPlate`）、`PixelText.svelte`、字表 `pixelGlyphs.ts`。大小一律是美術點的整數倍。沒有字模的語言退回一般文字。
- 用在：金額牌、盤面大數字、大獎、倍率牌、進場卡、結算卡、免費次數、鑰匙條。牌子用九宮格切，框線不再被拉寬。
- 字型補了 14 個幣別符號（¥ ₩ ₹ ₽ ₱ ₺ ₫ ₦ ₪ ₡ ₵ ₨ Ł ł）。改字型：`E:/stake/math-sdk/env/Scripts/python.exe design/build_loot_knight_font.py`，會同時寫 TTF 和 `pixelGlyphs.ts`。

### 順手換掉的賽車殘留
- 寶箱旋轉的軸（`SlashReel.svelte`）：原本的底圖掛在終點線的位置，蓋住五格裡的四格，寶箱從頭到尾沒打開。現在寶箱真的彈開、噴金幣，金色從寶箱往上下鋪滿。`finish/line.png` 由 `alcove()` 重畫，`finish/banner.png` 刪掉。
- 大獎的金幣雨原本小到看不見（`WinCoins*.svelte`）；彩帶和紙花改成火把火星（`Embers.svelte`）。
- 鑰匙條：每張 WILD 飛出一把鑰匙掛到架上，十把平均排開（`SlashMeter.svelte`）。
- 期待框、大獎預告框、騎士衝刺前的紅框：金白／紅白路緣石條紋改成金屬細框加沿邊跑的光（`runningLight.ts`，取代 `flameFrame.ts` 和 `drawKerbFrame`）。

### 修掉的錯
- 免費遊戲後出現整格空白：pixi-svelte 晚掛載的節點會排到父層最後面，卡片蓋住獎圖。`SymbolCard / SymbolArt / SymbolWinAnim / CornerLogo / FreeSpinAnimation / FreeSpinIntro / LoadingScreen` 都改了，`design/check_late_mount.mjs` 進了 build。
- 使用者 12-19 截圖那格全黑**沒有重現過**：42 個開發盤面都逐畫格檢查過（一般盤面三種速度都跑，特色盤面至少一種），約 400 萬次，0 缺格。
- 多條線在同一格交叉時，整層得分線會停住（重複的 key）；靜止重播有四、五種得獎圖時，有的牌分不到金幣。

### 守門
- 進 build：`check_undefined_refs`、`check_late_mount`、`check_assets_exist`、`check_loot_knight_assets.py`、`check_social_words`、`run_svelte_check`。
- 另外跑（`node design/<名稱>.mjs`）：`check_symbol_motion`、`check_symbol_idle`、`check_anticipation`、`check_sounds`、`check_reel_beat`、`check_reel_motion`、`check_reel_stop_sound`、`check_car_timeline`、`check_cast_acts`；得分線三支是 `pnpm check:line`（`check_win_phrase`、`check_line_flight`、`check_line_loot`）。12-25 全過。
- `check_transition_cover` 一定失敗：它要開 Hairpin 的圖，這款沒有。

### 重跑產生器的順序
- `round2_cast.py` 之後跑 `design/cels/fix_shield/small_hide_fist.py --pack`、`raise_shield.py --pack`。
- `build_loot_knight_art.py` 之後跑 `build_symbol_contrast.py`；`build_scene_life.py` 之後跑 `round2_bg.py`；`gem_art.py` 之後跑 `cels/pack_symbol_frames.py`。
- `E:/stake/proposals/LootKnight像素地城/` 已經不在（不是我刪的）。第二輪原圖和盤框需求單在裡面，所以 `round2_symbols.py`、`round2_cast.py` 目前跑不起來。

### 沒在用、檔案還留著
- `Petals / WinLineRunner / SymbolSpineMain / GoldText / FlagWave .svelte`、`posePlan.ts`、`symbolParts.ts`；`fx/` 的 `coin_* / spark_* / star_* / confetti_* / streamer_*`、`hud/scroll_panel.png`、`hud/amount_plate.png` 已從註冊表拿掉。

### 本機逐格檢查的坑
- `lootknight-dev`（3066）＋`?mock=1&book=<類別>&bookIndex=<n>&skipLoading=1&hmdebug=1`，再用虛擬時鐘一格一格推。腳本在 `D:/stake-tmp/lk1225/`（`boot.js` 會載入其他幾支）。
- 瀏覽器面板隱藏時 rAF 不跑，頁面會卡在讀取。
- 熱更新過的模組帶 `?t=`，從主控台 `import()` 會拿到另一份死的 `stateGame`；要用 `window.__ef.stateGame`。
- `__HM_TURBO__(true)` 只管一局；要一直快轉用 `__ef.stateBetDerived.updateIsTurbo(true, { persistent: true })` 加 `__ef.stateBet.turboLevel`。

## 2027-01-01 送審評語「generic or AI art, standard fonts, emoji icons, gradient fills」的修改（12-26 ～ 01-01）

使用者三句話：①又被評 low quality asset，找哪邊能加強；②演繹和人物動作更流暢有趣；③一般轉的獎圖動態要流暢、自然、生動、動作大（評審進來先看到這裡）。

### 對著評語改的
- **standard fonts**：字全部是自己的。標題字體 `lk_display_face.py`／`build_loot_knight_display.py`（`DisplayText`），內文 `LootKnightText.ttf`；字標重畫 `build_loot_knight_logo.py`。只有沒有字模的語言才退回一般字。
- **emoji icons**：按鈕圖示全部重畫在同一個點格上，和介面板件一起由 `build_ui_kit.py` 出（`ui/kit`、`ui/pl_*`）。程式對照 `kitPlates.ts`、`Plate.svelte`、`pixelFrames.ts`（選單用 border-image，開頁就先抓好，不會字先出來框後到）。
- **gradient fills**：平滑漸層、柔光圓、細線圓圈拿掉，改成抖色和點陣。寶石重畫（`gem3d.py`、`gem_art.py`）、盤框與格子（`build_board.py`）、轉動模糊（`build_reel_smear.py`）。
- **generic art**：素材庫的對決光環、放射光、日蝕拿掉，改成贏家自己的放射紋（`build_duel_rays.py`：騎士直、魔王旋）；魔王消失的煙去掉白閃和小星星（`clean_duel_poof.py`，只跑一次）。大獎金庫 `build_hoard.py`＋`Hoard.svelte`、進免費遊戲的閘門與鐵鍊 `build_stage.py`＋`TransitionAnimation.svelte`、熔岩 `build_lava.py`。

### 一般轉的獎圖
- `design/build_symbol_stops.py` 出 `symbolFrames/stop_frames`（900 張、196 KB、一秒 30 張）：九個付費獎圖各有停輪 `s01–36`、中獎 `w01–34`、待機 `d01–30`。位移、旋轉、壓扁都畫在點格裡，不是程式拉圖。
- 停輪：劍拔出翻一圈插回、頭盔翻跟斗後裡面有人左右看、書跳起翻四頁、藥水噴塞子再接住、錢袋拋金幣接回、紅寶石轉桌面、藍寶石翻滾、祖母綠切三片、紫水晶晶柱衝出。待機是同一件東西的小動作。
- 排程在 `symbolFrameAct.ts`：`stopActMs` 不能超過三拍（1363 ms）；上下排差 2 張起動；快轉只放 16 張。`symbolLandMotion.ts` 只剩特色獎圖（S、KILL、VS、W、CAR）。
- 預覽：`python -X utf8 design/build_symbol_stops.py out.png H1,H2 [s|w|d]`。

### 人物
- 待機加布料和羽飾的延遲（`build_cast_idle.py`），動作表與大獎表重排（`castActs.ts`、`castBigTimeline.ts`），落地塵土、金屬火花（`build_cast_dust.py`）。

### 重跑順序（補充）
- `gem_art.py` → `cels/pack_symbol_frames.py` → `build_symbol_stops.py`；`build_board.py` 或獎圖改過 → `build_reel_smear.py`。
- `round2_cast.py` 那串最後再跑 `clean_cast_sheets.py`；`build_scene_life.py` → `round2_bg.py` → `build_lava.py`。

### 其他
- `bindGroupGuard.ts`：擋掉 pixi WebGPU 材質釋放後 `_resourceId` 為 null 的例外。
- 沒在用的元件、程式、圖搬到 `design/_inherited_unused/`（沒有刪）。對手車的圖也在那裡，只有 dev 的 `?lap=car`、`?duel=cars` 會用到。
- `check_symbol_motion.mjs` 改成九個付費獎圖直接量畫格；`check_car_timeline.mjs` 拿掉對手車。除了本來就會失敗的 `check_transition_cover`，其餘守門全過。

### 還沒做、要使用者決定或生圖
- `封面圖/` 是 12-05 的生圖原檔：點格大小不一、沒有字標，和現在的遊戲對不上。
- 供應商片頭（SILVERSTARS STUDIO）的字形像 Arial Black，是使用者自己的標誌，沒動。
- 未上 Stake、沒人聽過聲音、沒在真手機上跑過。

### 01-01 第二輪：Buy Bonus 字樣、三個面板統一、買入頁一頁式
使用者三句話：①Buy Bonus 按鈕要有字，不然看不出來；②自動轉的面板要像注額那樣，選單字太大、要統一；③買入頁盡量一頁、不要上下拖拉，說明縮短。
- **Buy Bonus 按鈕**：寶箱下緣加紅布條「BUY BONUS」（`build_ui_kit.py buy_sign()` → `ui_bt_sign(_lit)`，字由 `MummyBar.svelte` 寫；社交模式是「GET BONUS」）。
- **三個面板同一個外殼** `ui/BarSheet.svelte`（標題 20px、×、按鈕 52px 高、底部金色按鈕）：`InlineBetMenu`（注額）、`AutoSheet`（自動轉）、`MenuSheet`（選單＋兩條音量，軌道是 `VolumeRange.svelte`，設定頁共用）。位置和開關在 `src/game/barSheets.svelte.ts`。原本畫在 pixi 裡的自動轉／選單面板已從 `MummyBar.svelte` 拿掉；`inlineBetAnchor`、`inlineBetLayout` 搬到 `design/_inherited_unused/src/`。
- **買入頁** `ModalBuyBonus.svelte`：所有尺寸一頁放完、沒有捲軸。說明縮成一句（`i18nText.ts` 的 `buyLineCar / Duel / Fg / Sfg`，16 語言）；完整說明仍在確認視窗和規則頁。空間不夠時先縮上方的小場景，很矮的直式手機再收掉倍率那行（按鈕上本來就有）。
- 檢查過 16 語言＋社交模式 × 1280×720、1366×650、390×844、360×640、320×568、400×225、844×390：買入頁沒有捲軸、沒有字出框；注額清單本身仍可捲（金額太多）。

### 01-01 第三輪：背景動態、人物動作
使用者：「繼續加強背景動態效果 人物動作流暢自然度」。
- **人物停格會動**：`design/build_cast_flow.py` 從 `castActs.ts` 讀出每個停 8 格以上的畫面，各做一段新畫格（每 3 個顯示格一張；騎士 34 段 228 張、魔王 33 段 225 張）。身體先衝過頭再回到姿勢、落地下沉、大笑抖動；披風和盔羽慢半拍跟上。轉輪轉動時的備戰姿勢是 40 張循環。輸出 `castbig/<who>_flow` 和 `src/game/castFlow.json`，`PixelFigure.svelte` 依 `CastView.held` 選張。動作的時間點沒有改。
  - `castActs.ts` 的停格長度或 `castbig` 圖改過，要重跑這支。預覽：`python -X utf8 design/build_cast_flow.py out.png driver small_10`。
- **背景**：`design/build_scene_stir.py` 出 `scene/stir_{mg,fg,sfg}`、`scene/critters` 和 `src/game/sceneStir.json`，`BackgroundLife.svelte` 播放。
  - 火把、火盆、十支蠟燭各自有 12 張火焰；火光照到的石頭逐張換亮階（取代原本改透明度的光暈）。大獎、衝刺、對決時火焰竄高並噴火星（`castReaction`）。
  - 一般場：遠處有人提燈走過、水窪漣漪、三隻蝙蝠、老鼠走架子、蜘蛛。免費遊戲：岩漿水花、晶石亮度流動、火魚跳出岩漿、蝙蝠。魔王廳：大鍋煙絲、幽靈。直式三張底圖也有動態。
  - 桌機 16:9 看得見的只有底圖 x 0–93、380–512（左上再被 logo 擋到 y 58），新東西只放這裡。
- **重跑順序**：`build_scene_life.py` → `round2_bg.py` → `build_lava.py` → `build_scene_stir.py`（最後這支會把被取代的舊火焰從舊圖集拿掉，可重複跑）。
- 守門：`build` 流程的檢查全過。跑不過的四支都不是這次造成：`check_transition_cover`（要 Hairpin 的檔）、`check_hairpin_audio`／`check_bounty_blade_audio`（檢查別款的舊音檔）、`check_math_bundle`（系統 Python 沒有 `zstandard`）。

### 01-01 第四輪：人物語音（81 句已裝）
使用者：「將人物接入語音 搭配不同事件有不同的台詞」。81 句都在遊戲裡（1.1 MB），聲音是本機的 Kokoro 82M（Apache-2.0，和午夜花開同一套）產生，試聽頁在 `proposals/LootKnight像素地城/人物語音試聽.html`。
- **台詞**：`design/voice_lines.json`（騎士 47 句、魔王 34 句，25 種時機）是唯一來源。改完要重跑 `design/build_voice_sheet.py`（產生 `design/LOOTKNIGHT_語音錄製單.md`）。
- **產生聲音**：`python -X utf8 design/build_cast_voices.py [--only 編號,編號]`（每句約 10 秒；模型在 `D:/AI-work/temp/midnight-bloom/english-voice`，那個資料夾不要清）。只調語氣用 `--reshape`，幾秒就好。騎士＝george＋fable；魔王＝lewis＋michael，降 1.2 半音加胸腔低頻。模型只會念不會演，喊叫的上揚和尾音是這支加的。
  - 坑：魔王降太低、疊聲或硬加子音都會糊（用 Windows 語音辨識比對出來的）；模型固定帶 4.8／9.6 kHz 細哨音，已濾；單字喊聲要連念三次再切，只適合純喊聲，有字的會切歪。
- **安裝**：檔案在 `design/source/loot_knight_audio/voice/out/<編號>.wav` → `python -X utf8 design/install_cast_voices.py` → `node design/check_cast_voice.mjs` → 重新建置。安裝工具會修邊、拉平音量、補 3 kHz、轉 m4a、從音量算嘴型，寫 `src/game/castVoices.ts`。全部約 1 MB，進遊戲後才在背景下載，不擋讀取。
- **誰講、何時講**：`src/game/castVoice.ts`。五級優先：高的可以打斷低的，小聲閒話要等安靜 4.5 秒；同一句不會連兩次；快轉只留重要時刻。事件用 `soundVoice` 廣播，`Sound.svelte` 播放，講話時音樂退到 55%。音效關掉就不講、嘴也不動。
- **嘴型**：`design/build_cast_talk.py` → `castbig/<who>_talk`、`src/game/castTalk.json`。271 張閉嘴的畫面各有半開、全開兩種嘴；原本就張嘴的不動。人物圖或 `build_cast_flow.py` 重跑後要再跑這支。
- 台詞不提金錢字眼，也不催玩家繼續玩（守門會擋 `check_social_words` 的字表和 spin / again / almost / lucky 之類）。
- 用 Windows 測試音在本機走過一般轉、衝刺、對決、落空、免費遊戲、魔王廳、大獎三級、結算、閒置：時機、打斷、嘴型都對。測試音沒有放進遊戲。換成現在的聲音後只跑守門和建置，沒有重走一遍。想改用真人感更強的錄音，可把 `LOOTKNIGHT_語音錄製單.md` 交給 Codex 的 Sound，檔名相同直接覆蓋。除錯：`?hmdebug=1` 後看 `__HM_VOICE__()`。MAX WIN、購買鍵那兩處沒有實際走過。
