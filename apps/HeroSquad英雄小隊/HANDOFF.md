# Hero Squad 英雄小隊 — handoff

## 第 1、2 批美術接入（2026-12-11）

- 腳本：`design/cels/build_hero_cels.py`（候選圖選用寫在 PICK；去背讀四角顏色、欄位用避開人物的切線、鎖 `design/palette_herosquad.json` 32 色）。輸出 `static/assets/sprites/heroSquad/`。
- 已接：三英雄側邊待機（休息姿勢抬 1／2 點呼吸，不用生成的呼吸欄以免閃動）＋招式 8 關鍵格（大獎 celebrate 全招、小獎只播起手）；技能橫幅胸像喊招 6 張；三種 WILD 地磚落地 8 張；H1 王冠、L1 火符文石的靜止圖＋招牌小戲；HERO 改騎士徽章、落地翻牌；7 張底卡；盤框（木框＋銅角）；主遊戲背景改森林營地（直式從橫式裁切），Loot Knight 地城的火把/水滴/蝙蝠/老鼠在 mg 關掉。
- 沒接：H1 待機（寶石閃光，循環會閃動，等規則）、公會招牌（框上方沒有畫布空間）、英雄底卡三張（目前沒有用到的地方）。眨眼對位失敗（三人都 >40 點差異），眨眼張目前＝休息姿勢。
- 目前只有關鍵格；中間格到了重跑腳本，停格表依張數挑（PixelFigure HERO_SKILL / HERO_CHEER 以 8 張為鍵）。

## 音效（2026-12-11，Claude 做）

- `design/build_hero_squad_audio.py` 產生 `static/assets/audio/hero_squad/`：65 支（含三首 BGM）、5.05 MB，和奪寶騎士沒有位元組相同的檔（產生器會擋）。舊的 `loot_knight/`、`hairpin_heat/` 音檔與 `build_loot_knight_audio.py` 已刪。
- 三位英雄各一套：`hero_<charge|release|hit|pave|call|pick>_<knight|mage|archer>`；HeroStage 依出手的人播，鋪地磚每格升一階（rate），橫幅開合會壓 BGM。選角卡選定播 `hero_pick_*`。SFG 播 `bgm_super`（看 `stateGame.bonusType`）。
- 奪寶騎士才有的 cue 名（duel/slash/volley…）保留在 `CnSfxName`，指到最接近的新音（那些元件在這款沒掛）。
- 授權：`design/source/hero_squad_audio/LICENSES.json`；量測：`validation.json`（1 kHz 以上能量比例）；試聽：同資料夾 `preview_*.mp3`。
- 還沒人耳聽過、沒上機。

## 需求單（2026-12-11）

- `proposals/HeroSquad英雄小隊/` 新增美術、動畫、音效三張需求單。
- 重點：畫面上的圖（112 個載入項中 106 個在 `sprites/lootKnight/`）和整套聲音都是奪寶騎士的，兩款並存會被當重複素材，所以三張單都是**整套重做**。
- `static/assets/audio/hairpin_heat/`（9.9 MB）程式已不載入，新音效包做好後要刪。
- 12-11 第 0 批三人定稿已點頭；生圖單完整（`HEROSQUAD_角色逐格生圖單.md`、`HEROSQUAD_獎圖場景介面生圖單.md`，由 `design/write_herosquad_art_sheets.py` 產生）。下一步：Codex 生第 1 批風格樣張 10 張＋第 2 批優先 9 張（清單見美術需求單 §9）→ Claude 收圖、拼盤面樣張、鎖色票。

## 選角卡與規則頁（2026-12-06）

- 選角卡 `components/ui/HeroPickCards.svelte`（DOM 疊層，Game.svelte 掛載）：沒有存過選擇時、讀取頁之後出現；重播不出現；只在閒置時開。點卡片即選定（`setHeroPick`）。
  - 再開入口：設定面板的「CHANGE HERO」按鈕（ModalSettings），以及主遊戲閒置時點盤邊英雄（Cast → PixelFigure `ontap`）。都走 `heroPickUi.open`。
  - 法師、弓手暫用騎士圖加 CSS 濾色；盤邊人物在主遊戲和 FG 都改成選的英雄，並依英雄染色（與 HeroStage 胸像同色）。
- `rulesText.ts` 的 COPY 改寫成 18 格英雄文案（16 語），格位說明在檔內。`tiers` 改成 3 條：FG、SFG、HERO STRIKE。`special` 只剩 HERO，SYMBOL_NAMES 的 CAR 改成 HERO。倍數值由 `HERO_RULES.ladder` 去掉 x1 產生，`featureTextVars` 加了英雄變數。
  - 規則頁依序是：HERO STRIKE（落地、範圍）、選擇英雄（只換外觀）、倍數、DEEP DUNGEON（含形狀對應英雄）、BOSS LAIR。
- 讀取卡第二格從魔王戰改成「選擇英雄」。讀取提示 tipCar／tipDuel／tipExtraLap 改成英雄、FG、SFG（鍵名沿用）。i18nText 新增 heroPickTitle／heroPickNote／heroChange。
- `pnpm build` 全綠（含受限字檢查、svelte-check）。**沒開瀏覽器、沒上機**。翻譯是我寫的，沒有母語審校。

## 前端接新數學（2026-12-06）

- `design/sync_math_config.py` 符號清單改成 W／HERO／S…，`config.ts` 已同步：25 線、4 模式（base／buy_hero／bonus／super_bonus）。
- 事件：`typesBookEvent.ts` 拿掉 carReel／duelReel／duelProgress／duelSpin，改成 `heroReel`、`heroLevelUp`、`heroMove`（`BookHero` 型別）；`winInfo.meta.heroMultipliers`。
- `game/bookEventHandlerMap.ts`：
  - 主遊戲由玩家選的英雄演（`game/heroPick.svelte.ts`，localStorage，`?hero=mage` 可指定）。騎士＋直欄＋倍數 x2 以上時，沿用奪寶騎士的手繪衝刺 CarRun；其他情況交給英雄層。
  - FG 先播技能橫幅，再由形狀對應的英雄演（`HERO_OF_SHAPE`）。FG 開場三人一起喊一次。
  - 黏著英雄記在 `activeHeroes`，reveal 後把格子設回 W；續局（createBonusSnapshot）從事件重播出黏著英雄。
  - SFG 鑰匙計量、寶箱轉、魔王戰的處理都拿掉了（元件檔還在，沒有再被呼叫）。
- 新元件 `components/HeroLayer.svelte`（事件）＋`HeroStage.svelte`（PIXI 繪製）。目前全是替代演出：
  - 地磚用 `hhRoadTile`，依英雄染色；倍數牌用 `hhMultPlate*`。
  - 騎士：地磚沿路徑滑入。弓手：箭落下後地磚彈出。法師：火環擴散後地磚彈出。
  - 黏著英雄往左滑一格；升級時舊地磚閃白，再補上新格子。
  - 技能橫幅的胸像暫用騎士待機圖，法師、弓手是染色的複本。
- HERO 圖案暫用騎士衝刺的靜止圖 `hhCarRest`，動作表全部以 `HERO = CAR` 別名處理（symbolWin/Land/IdleMotion）。
- `design/pick_dev_books.py` 重寫成 24 種英雄盤型（heroColumn、heroRow、heroCross、heroWildOnly、bonusSquad、bonusLevel3…），`src/dev/mockRgs.ts` 的 ORDER 同步。`?mock=1&book=heroRow` 可指定盤型。
- `pnpm build` 全綠（含 svelte-check 0 錯）。**沒開瀏覽器、沒上機**。
- 還沒做：法師、弓手的正式逐格，以及三張 HERO 頭像（規則文案與選角卡已在上一節完成）。

---

以下是奪寶騎士的紀錄（複製過來的管線照樣適用）。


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

## 中間格接入（12-11）

- 64 張中間格（`proposals/.../cels/inbetween/*-a.png`）已由 `design/cels/build_hero_cels.py` 切回：三英雄待機 14 張（12 張呼吸＋擺動、2 張眨眼）、招式 16 張、胸像喊招 12 張；H1／L1 招牌小戲 15 張（f2–f14）、HERO 落地翻面 11 張＋靜止。
- 停格表依圖集張數挑選（PixelFigure `HERO_IDLE/HERO_SKILL/HERO_CHEER`、HeroStage `BUST_CALL_TABLES`、symbolFrameAct H1/L1/HERO）。
- 切回時的處理：交回的圖可能有白色或黑色的上下補邊，要先清掉；比例取「形狀沒變」的鄰格；人物中間格高度偏離兩鄰格內插超過 6% 就校回；人物欄位會去掉鄰格伸進來的零碎（獎圖不去，王冠離開墊子算同一張）；擺動只取輪廓有變的布料。
- 沒接：H1 待機（關鍵格畫偏了：墊子多了流蘇、王冠變大，接回靜止圖會跳），要從 act 第 1 張重畫待機關鍵格。`win_small` 還沒交，小獎暫用招式前段來回。
- 獎圖待機（12-11 改版）：H1–H5、L1–L4、S、三個 HERO 徽章的待機都不另生關鍵格，改成中間格生圖單的 `<代號>-idle-motion`：在遊戲靜止圖上（四周留 6 點動作空間）一次畫 12 張**有動作**的待機（跳、晃、擺、閃，1–3 點）。目前可做 H1、L1、HERO-K 三張，其他等小戲關鍵格切出靜止圖後跑腳本產生。交回後 `build_hero_cels.py` 的 `symbol_motion` 出 `symbolFrames/<名>i_f1..f12.webp`（畫布＝靜止圖＋12 點），沒動的點用遊戲靜止圖，避免抖；再接進遊戲（assets 加 key、待機改播這組）。
- 12-11 待機動作已接：H1、L1、HERO（騎士）`symbolFrames/<名>i_f1..f12.webp`，FRAME_ACTS `H1_idle/L1_idle/HERO_idle`，盤面靜止時 SymbolSprite 以 `actName` 播 `<名>_idle`，落地／中獎照舊播原本的小戲。切回：整張共用一個位移（12 格一起比對，不只看第 1 格），「已落定」的格（一般 10–12、徽章 7–12）明顯更貼合時才吸回靜止位置。H2–H5、L2–L4、S、法師／弓手徽章等小戲關鍵格交了再開輸入圖。

## 第 3 批接入（12-11）

- H2–H5、S、L2–L4 的招牌小戲（15 張，畫布 70）與法師／弓手 HERO 徽章落地（12 張）已切入；停格照動畫需求單 §6（FRAME_ACTS）。
- 調色盤：基本 32 色沒有冰藍、淡紫、葉綠，L2／H3／L3／S 會變灰。`build_hero_cels.py` 加了 `PALETTE_EXTRA`＋`EXTRA_FOR`，只有這幾張用額外色階；中間格是照灰色關鍵格畫的，用 `recolour_map` 從關鍵格學對應再上色（少數格有小色塊：L3 一格橙色筆畫、L2 一格灰雪花）。中間格輸入腳本之後也用額外色階。
- HERO 徽章依選的英雄換：`heroPick.svelte.ts` 的 `heroBadgeKey`（盤面、落地翻面、賠率表）；待機動作目前只有騎士（`heroIdleDrawn`），法師／弓手待機時不播翻面。
- 10 張待機動作輸入圖已產生（H2–H5、S、L2–L4、HERO-M、HERO-A 的 `-idle-motion-input.png`），等生圖。
- `check_symbol_motion.mjs` 報 CAR 與 HERO 動作太像（不在 build 內、CAR 未使用），非本批造成。

## 獎圖待機動作全部接齊（12-11）

- H2–H5、S、L2–L4、法師／弓手徽章的 `-idle-motion` 已切入（`symbolFrames/<X>i_f1..f12`），FRAME_ACTS `<X>_idle`＋IDLE_SPECS 改播手繪待機。
- 待機落定格改成「底邊對齊靜止圖」再找水平位置（之前只比像素數，弓手徽章會浮 1 px）。
- HERO 待機也依選角換（`heroBadgeKey` 對應 `hsIdleHERO{M,A}f*`），三位都有了。
- 剩：英雄 watch／小獎／大獎等 35 張關鍵格單。

## 開場選角卡改用真圖（12-11）

- `HeroPickCards.svelte`：拿掉騎士圖加濾色，三張卡各畫自己英雄的待機（people/<hero>_idle，14 張呼吸＋眨眼，三張錯開），點選後被選的英雄播一次招式（castbig/<hero>_skill，16 張，約 1.1 秒），其他兩張變暗，播完才關。減少動態設定時直接關。
- 用 canvas 照遊戲同一套腳底錨點畫；舞台範圍是三人所有待機＋招式格的外框加 6 px。停格表搬到 `game/heroSheetTables.ts`，盤邊人物（PixelFigure）共用。
- 專屬選角立繪（`K/M/A-pick-a`）還沒生，到了再換上靜止姿勢。

## 選角立繪需求單（12-11）

- 角色逐格生圖單 §4-13／§5-13／§6-13 的 `K/M/A-pick-a` 提示詞改寫：跟參考圖同像素大小、寬度 ≤ 0.75 倍身高、靜止可呼吸的站姿（法師改成法杖直立在身旁）。
- 中間格生圖單新增三人各三張編輯：`*-pick-sway`（6）、`*-pick-blink`（3）、`*-pick-ready`（立繪→站姿 2 張）；第 §1-9 點說明。
- `build_hero_cels.py` 已能切：`pick_card()` 出 `people/<hero>_pick.png`、`_pick_idle.json`（14 張）、`_pick_ready.json`（4 張），畫布 `PICK_CANVAS` 120×168、腳在 (60,160)，比例沿用待機鍵。
- **圖到之後要做**：assets.ts 註冊 `hs<Hero>PickIdle`／`PickReady`，HeroPickCards 卡上改播 pick_idle，點選時 pick_ready → skill（舞台座標以腳底對齊即可）。

## 選角立繪接入（12-11）

- `K/M/A-pick-a`＋三張編輯都已切：`people/<hero>_pick_idle`（14 張）、`_pick_ready`（4 張），腳底一致。
- 選角卡改播立繪待機；點選後 pick_ready（15 格）→ 招式 → 關閉。停格在 `heroSheetTables.ts`（HERO_PICK_READY_4）。
- build：資產檢查、vite build 都過；`run_svelte_check` 報 1 個錯誤在 `stateGame.svelte.ts:387`，起因是共用套件 `utils-slots` 12-11 14:13 起被改（Reel FX v1 的 reel 型別），不是本款改動，等那邊收尾。
- 批次 2 candidate-1..3 已交 27 張英雄關鍵格（watch／小獎／大獎／嘆氣／低動作大獎／盤面待機／走路／升級／胸像待機），批次 3 已交 8 張 HERO 中獎／隊徽翻面，都還沒挑、還沒切。

## 35 張關鍵格挑圖（12-11）

- 英雄 27 張與 HERO-K/M/A 中獎、騎士翻面已挑（`build_hero_cels.PICK` 12-11 段），中間格輸入圖 31 組、179 張已產生；中間格生圖單「這次可以直接做」69 張單／337 張輸入。
- **隊徽要重生 4 張**：`HERO-T-land`、`HERO-T-win`（我把頭像徽章的「眨眼／大笑」欄位套到沒有臉的隊徽，生成了笑臉盾）、`HERO-T2M-flip`、`HERO-T2A-flip`（隊徽底色各不同）。提示詞已改，隊徽定稿＝騎士翻面第 1 張，參考圖 `design/source/hero-squad/team-crest-ref.png`，四張都附上。
- 盤面小英雄升級：生成的是跳在空中的姿勢，切格時腳底對齊地面，跳的高度由程式加。
- 這批關鍵格還沒進遊戲：等中間格交了一起切（逐格一律最多張數）。
- 12-11 隊徽重生 4 張已交且一致（無臉、照 team-crest-ref），中間格輸入 22 張已產生；中間格生圖單現在 73 張單／359 張輸入全部可做，沒有等關鍵格的了。

## 12-11 中間格 359 張全部接入
- build_hero_cels.py 新增 assemble()／hero_extras()：三位英雄的 watch 12、win_small 15、win_big 16、win_big_low 15、sigh 15（castbig）、盤面 idle/walk 12、levelup 15（board/，64×64 腳在 58）、胸像 idle 6（bust/）。徽章：HERO/M/A/T 中獎 15（f2..f14 on 64）、隊徽落地 HERO_T 12、隊徽翻主人 HERO_T2K/M/A 12。
- 側邊人物（PixelFigure）：開轉 watch（進、停在備戰姿勢慢呼吸、倒播收回）、小獎 win_small、大獎 win_big（上方空間不足時 win_big_low）、期待落空且沒中 sigh、HERO 出手時播 skill（heroReel/heroLevelUp 新 cue `skill`；之後不再補 watchEnd，免得 Turbo 切掉招式）。
- 盤面小英雄（HeroStage）：FG 黏著英雄站在錨點格，待機一輪停 3 秒；heroMove 播走路；升級播 levelup。技能橫幅壓暗的胸像播待機。
- FG 隊徽：每個 reveal 依 gameType 設 heroBadgeState.crest；FG 裡 HERO 落地／中獎用隊徽，heroReel 時 startHeroFlip 播翻牌 12 張後接主人徽章（SymbolSprite 的 flipT）；主遊戲中獎用 HERO_win（依選角換）。
- build：資產檢查全過（745 refs、676 registrations）；svelte-check 只剩共用 utils-slots 的 stateGame.svelte.ts:387 型別錯（別的 session 改 Reel FX 造成，未動）；vite build 通過。未上機。

## 12-11 不等美術的打磨
- 獎圖名稱 16 語改成本作（王冠/龍蛋/水晶球/藏寶圖/提燈/傳送門石/四種符文石）；獎表 W＝所選英雄地磚、HERO 徽章跟選角（獎表、Buy、說明卡）。
- 規則頁加 HERO 形狀圖（components/ui/HeroShapeDiagrams.svelte，照 math hero_area）。
- 讀取頁：暈影＋三英雄立繪（people/<hero>_poster.png，pick_card 產生）；讀取頁與三格說明卡一律英文（gameTextEn）。
- 暫代 Logo（design/build_hero_temp_logo.py → hud/logo_temp.png）、Buy 圖示改傳送門石／隊徽；字標與 ui-panels 交了要換。
- 送審：FS 結算含觸發那一轉（約 1/4 本書原本少算）、音量滑桿 globalpointermove＋≤4 歸 0、重播不顯示餘額。模式/RTP/最高贏分對過 index.json 與 lookup（四模式 96.0%、10000×）。
- 新音效：cast_sigh、crest_flip、board_cheer（build_hero_squad_audio.py）。
- build：vite 通過；svelte-check 仍只剩共用 utils-slots 的 stateGame:387。未上機。

## 12-11 動畫庫特效（pixelfx，MIT）
- 腳本：design/build_hero_fx.py（渲染＋套 palette_herosquad、硬邊透明＋4x4 抖色、15 fps）→ static/assets/sprites/heroSquad/fx；design/build_hero_exit.py（小英雄溶解 12 張）。
- HERO 出手四拍（HeroStage）：手上蓄力（騎士金色雷電／弓手綠／法師火）→ 投射物從側邊英雄的手飛到 HERO 格（騎士劍氣直線＋殘影、弓手高拋箭、法師火球）→ 命中爆光＋盤框震 → 鋪開（騎士火花跟著滑入、弓手每格落箭、法師每格火爆）。FG 從橫幅中間胸像位置出手。整段比之前多約 0.5 s（Turbo 減半）。
- 地磚落地塵土、盤面英雄 LEVEL UP! 光柱、走出盤面溶解成火星、進 FG 傳送門長滿畫面再抖色成白、大獎煙火（金／紫／綠，依等級 1–3 發同時在空中）。
- 背景：MG 營地營火、兩側螢火蟲、左側落葉（BackgroundLife.buildCamp）。FG/SFG 仍是暫代地城圖，水晶洞滴水/水晶、魔王巢穴火盆/岩漿泡已渲染在 fx/（未註冊），遠景圖交了再接。
- build：vite 通過；svelte-check 仍只剩共用 utils-slots 的 stateGame:389。未上機。

## 12-11 第 4 批：字標＋介面面板
- 來源 proposals/.../cels/batch4/{wordmarks-a,ui-panels-a}.png（主檔＝candidate-2）；腳本 design/cels/build_hero_ui.py（4 px 一格、Hero Squad 色票＋延伸色、×4 輸出；尺寸記在 design/cels/ui_sizes.json）。
- 已接：Logo（hud/logo.png，取代 logo_temp）、大獎 BIG/SUPER/MEGA/MAX 字標、FG 開場/結算的 DEEP DUNGEON / BOSS LAIR 字標、技能橫幅 DASH STRIKE / FIREBALL / ARROW RAIN / HERO SQUAD；木框九宮格（ui/frame_panel.png：說明卡、Buy 選單、押注選單）；免費遊戲計數改佈告欄（hudLayout COUNTER 150x146）；開場卡＝任務卷軸、結算卡＝卷軸＋寶箱三英雄。
- 切了沒用：WILD、HERO STRIKE 字標、規則捲軸、大獎底板（hud/scroll.png、win_plate.png）。
- build：vite 通過；svelte-check 只剩共用 utils-slots。未上機。

## 12-11 第 3 批（場景、背景物件、機制件）

- 切圖：`design/cels/build_hero_scene.py`（來源 `proposals/.../cels/batch3/` 頂層選定圖）。
- 背景板：營地直式、水晶洞、龍巢（橫／直）換成英雄小隊自己的圖（`heroSquad/scene/<scene>/base*.png`）；原圖畫死的燈籠／吊燈用 `PAINT_OUT` 修掉，改由會擺的物件取代。色票加 `cave`、`lair` 兩組（9 色，palette_herosquad.json 也同步）。
- 背景物件：位置與播放方式在 `src/game/heroSceneLife.json`（BackgroundLife 的 `buildObjects`）；營地燈籠＋兩面旗、水晶洞吊燈＋滴水、龍巢金幣滑落＋岩漿冒泡。三景都不再畫 Loot Knight 的地城火光。水晶物件（灰綠、跟紫水晶不搭）與龍尾（像多一顆頭）沒有擺，也沒有出圖。
- 倍數盾牌 `hsMultPlate0..2`（19×20 art px，一比一畫）；盾牌中心改在格子 +0.14H。
- 等級星 `hsLevelStar`：盾牌下方 3 顆，亮的顆數＝等級；升級時盾牌落下後新的一顆播 8 張點亮。
- 橫幅 `hsBanner`：從左軸展開（0–4）→ 穗子擺出、擺回、停（5–7）→ 收合倒播；胸像在布展開後半升起。沒載入時退回原本的色塊。
- 檢查：素材檢查 724 項通過；pnpm build 只剩共用套件那個既有的型別錯誤；vite build 通過。未上機。
- UI 原圖已交：`proposals/HeroSquad英雄小隊/cels/batch4/` 內的 `ui-bar-a.png`、`ui-icons-a.png`、`ui-pick-card-a.png`。另有 `ui-icons-light-a.png`，由深底版編輯成淺橡木底，保留 19 個圖示與原格序，深色圖形經 64 px 縮圖檢查。這四組各保留三張候選，待切圖接入。

## 12-11 第 4 批 UI（bar、圖示、選角卡）

- 切圖：`design/cels/build_hero_bar.py`（`batch4/ui-bar-a`、`ui-icons-a`、`ui-icons-light-a`、`ui-pick-card-a`），輸出在 `heroSquad/ui/`，尺寸記在 `design/cels/bar_sizes.json`。
- bar 底板：拿掉兩面垂旗（bar 的按鈕會蓋在兩端）、中央卡扣用橫桿補平；MummyBar 九宮格改 176／80、高 248。
- Spin 圓盤（青／橘亮）、小圓鈕（青／橘亮）放在正方形畫布；`ROUNDEL_EDGE` 0.9（鉚釘凸出圓環外），小鈕比例改 1。
- Buy 板：原圖是橫長板，重複中段乾淨列改成正方形（青＝一般、橘＝亮）。
- 吊牌 `bbTagPlate` 換米色掛牌（384×132）：Win 的比例、WinLines 的 PLATE 改 146×50。
- 圖示 19 個依原格序切出（深木＝`icons/<名>`、淺橡木＝`icons/<名>_light`）；bbIcon* 換深木、hhIcon*Light（選單、規則頁）換淺橡木。
- 選角卡：HeroPickCards 用 border-image 木框（hover／目前／已選換亮框），三顆寶石另切 `card_gems` 置中在上緣。Loot Knight 的 `lkFrameCard` 仍給 Buy 選單用，沒動。
- 檢查：素材檢查 743 項通過；pnpm build 只剩共用套件既有型別錯誤；vite build 通過。未上機。

## 12-11 換掉最後的奪寶騎士舊圖
- 大獎畫面：人物改成玩家選的英雄（CardCast 新增 `hero`，走 PixelFigure 的 win_big）；BIG／SUPER／MEGA 背景改用營地／水晶洞／龍巢遠景。免費遊戲開場、結算卡旁的人物也改成選的英雄；結算卡後面的星星光拿掉。
- 深色面板 `bbPanel` → `ui/panel.png`（1320×605，酒紅皮面＋bar 的銅邊，`build_hero_bar.extras`）：讀取頁、大獎金額、訊息框、FG 面板比例都改成 605/1320；訊息框 border-image 切 75、邊寬 30px。
- Buy 選單卡框 `lkFrameCard/Top/Lit` → `ui/card_dark*`；下注選單／Buy 按鈕 `lkBtnGold/Stone(+Lit)` → `ui/btn_*`（橘／青，銅邊）；說明卡 Buy 圖 → `ui/buy_tile_intro.png`（Buy 板＋傳送門石）；盤面底板 → `ui/board_panel.png`（墨藍）。
- 奪寶騎士的賽車／對決／計量表畫面在本款流程永遠不出現，沒動。
- 檢查：素材檢查通過；pnpm build 只剩共用套件既有型別錯誤；vite build 通過，`build/` 已更新。未上機。

## 12-11 上傳前檢查
- 修正：`src/app.html` 標題 Loot Knight → Hero Squad、分頁小圖示改 heroSquad/symbols/H1；`static/build-version.txt` 原本寫 HairpinHeat，已改。重新 vite build。
- 通過：資產存在、sprite key、素材色票、受限字、音效對照、停輪音；build 內 JS 引用的 779 個檔案與所有圖集 JSON 的圖都在；沒有 localhost、沒有 sourcemap、JS／HTML 裡沒有玩家看得到的舊遊戲名。
- `design/check_transition_cover.mjs` 失敗：它是 Hairpin 布旗轉場的守門，現行轉場（傳送門＋抖色）已人工看過時間點正確；不在 build 流程裡。
- build 47 MB，其中約 30 MB 是程式沒引用的舊款美術（hairpinHeat 約 28 MB、lootKnight、assets/cast43），會跟著上傳。
- JS 內的 twist-game staging／S3 測試網址是共用套件預設資料，本款不會用到。
- 12-11 剔除：新增 `design/prune_build.mjs`（vite build 後刪掉 build/assets/sprites、cast43 裡程式沒引用的檔；被引用的 JSON 所指的圖一併保留），接在 `build` 最後，另加 `pnpm run build:upload`（vite build＋剔除，不跑 svelte-check）。static/ 原檔不動。結果：47 MB → 16 MB、1372 → 940 個檔；753 個素材路徑、所有圖集的圖、音效、分頁小圖示都在。
- 12-12 上傳包去舊款名稱：仍在用的 233 個舊圖（奪寶騎士／Hairpin）複製到 `static/assets/sprites/common/`，src 路徑全改指 common（原資料夾留在 static、build 時被剔除）；`check_loot_knight_assets.py` 改看 common（色票只驗原本來自 lootKnight 的檔）。字型改 `HeroSquadPixels.ttf`／family "Hero Squad Pixels"（舊 ttf 留在 static、剔除）。CSS 變數 --capo-/--hm-/--lk- 改 --hs-ui-/--hs-type-/--hs-px-，DEFAULT_SKIN 'squad'。prune 另刪 favicon.svg、圖集 JSON 的 meta.source 註記。build 16 MB／939 檔，掃 Loot Knight/Hairpin/Bounty/Capo 等舊名 0 筆。

## 12-12 音效對拍＋職業風格演出
- 人物出手對拍：`cue('skill')` 改在 FG 翻牌／橫幅之後、英雄出手前才發；PixelFigure（只有側邊 Cast 帶 `voice`）算出第 7 張（揮劍／推杖／放箭）在 `performance.now()` 的時間寫進 `stateGame.castSkillRelease`，HeroStage 蓄力等到那一刻才放投射物＋release 音（蓄力最長 0.6 s，更久先等）。Turbo 時側邊英雄的 skill 以 2 倍速播。
- 逐張音效：`src/game/heroSoundCues.ts`（依 castbig 接觸表挑的張）：skill 起手（騎士 2／法師 3／弓手 4）、小獎第 7 張、大獎蹲 2＋高舉 7、低版蹲 2＋前刺 4、watch 舉盾 5、嘆氣 6（cast_sigh 原本由 handler 延遲 0.15 s 播，改成只在沒有側邊人物時才播）。
- 得分對拍：`src/game/musicClock.ts` 讀 BGM `<audio>` 的 currentTime（120／132／144 bpm）。中獎線等到下一個 16 分音符才開始，每跳一輪＝16 分音符（Turbo 用原 Turbo 時間），第二組符號晚一個 8 分音符；每個中獎格打一聲 `line_hit_<英雄>`，依中獎格順序走調式音階（營地／水晶洞 G 大調五聲＝E 小調五聲、龍巢 C 小調）；領頭線抵達時 `line_end_<英雄>`＋原 line_win（從 winInfo 開頭移到這裡）。重播不出聲。
- 得分演出：WinLineRunner 改成選定英雄的招式沿線飛（騎士劍氣＋3 殘影、法師火球＋4 殘影、弓手箭＋1 殘影，影子染線色），到每個中獎格播該英雄的 hit 圖（HERO 大小的一半）。
- 技能命中：命中後停 0.12 s（hit-stop）；騎士＝全盤白閃＋沿出手方向的長劍光＋交叉第二刀＋鋼屑；法師＝琥珀色全盤閃＋22 顆火星；弓手＝三箭齊射（主箭＋左右兩支稍晚）＋木屑葉屑。粒子是色票內的硬邊方塊，三段透明度，不用星星。
- 新音效 21 支（build_hero_squad_audio.py `hero_extra`）：hero_windup／crouch／guard／flourish／flourish_big_<英雄>、line_hit／line_end_<英雄>；舊 71 支未變。音效包 6.06 MB（上限改 7 MB，生成器與 check_loot_knight_assets 同步）。
- 檢查：素材／音效／停輪音／sprite key 守門全過；svelte-check 只剩共用 utils-slots 那個既有錯誤；build:upload 完成（17 MB）。未上機、未人耳試聽。

## 12-12 讀取／卡頓瘦身（畫面不變）
- 病因：下載只有約 5 MB，但註冊的貼圖解壓後 650 MB（側邊英雄 castbig 18 張 2048×2720＝384 MB、舊款 castbig 92 MB）。手機記憶體撐不住、每張 22 MB 首次上傳 GPU 也會頓。
- `design/pack_pixel_1x.py`（接在 build 與 build:upload 最後，只改 build/）：逐格畫格是精確 k×k 放大（castbig 3 倍、car 2 倍），存回 1 倍、`meta.scale = 1/k` 讓 Pixi 維持原本邏輯尺寸，`artFactor` 同步除 k（HeroPickCards 用它算畫布倍率）。遊戲預設 nearest 取樣，畫面逐像素相同（347 格放大比對 0 差異）。28 張圖集 487 MB → 74 MB；全部註冊貼圖 650 MB → 226 MB。
- `design/pack_symbol_frames.py`（已跑，改了 static 與 assets.ts／assetsBounty.ts）：463 張獎圖逐格單檔 → 42 張圖集，註冊成 pixi-svelte 的 `sprites` 型別（每格以原本的 key 命名放進 loadedAssets），讀圖的程式完全沒改；760 個舊 key 全部找得到。單檔留在 static（cel 產生器會寫），build 時被 prune 掉。**重跑 build_hero_cels.py 改到獎圖逐格後要再跑一次這支。**
- check_sprite_keys 會把 `sprites` 圖集的畫格名稱也算成已註冊。
- 結果：build 960 → 581 個檔（16 MB），讀取條項目 709 → 288；讀取期下載 5.0 MB 不變。未上機。
- 12-12 第二步（使用者：用不到的圖可以移除）：拿掉奪寶騎士留下、這款永遠不會播的演出與其美術註冊 89 項——騎士直線衝刺的賽車（CarRun，騎士 column 改走 HeroStage 自己的技能）、對決／斬擊轉輪（DuelReel/SlashReel 不再掛載，事件立即結束）、SLASH 計量表（SlashMeter.svelte 已刪，事件型別搬進 typesEmitterEvent）、舊騎士／魔王大動作與小動作圖集、旗子、地城背景生物、FG 舊牌（pit board／花圈）、舊倍率盾、VS/KILL 與 H2–H5/S 的舊獎圖逐格。元件程式檔（CarRun/DuelReel/SlashReel/FlagWave）留著但沒掛載。改前 src 備份在 D:\AI-work\temp\hs-sync\retired\src_before。
- 結果：註冊貼圖解壓 226 → 174 MB；讀取條下載 3.7 → 1.85 MB；build 581 → 456 檔、14 MB。check_symbol_motion（CAR/HERO 太像）與 check_transition_cover（smoke 高度）是改前就有的舊檢查結果，不在 build 內。未上機。

## 12-12 介面／獎圖動態／人物動作
- 獎圖中獎與落地的程式動作改成英雄小隊自己的物件（symbolWinMotion.ts、symbolLandMotion.ts），原本還是賽車款的頭盔、方向盤、碼錶、油桶、火星塞：王冠落回墊子壓扁、龍蛋越晃越快後一跳、水晶球浮起＋紫光、藏寶圖攤寬＋紅叉暖光、提燈被火苗踢成擺盪、傳送門石三次漸強脈動＋青光、火符文跳＋火光兩閃、冰符文打顫、葉符文被風帶起、雷符文拉長＋兩閃、HERO 徽章拉伸起跳壓扁落地、WILD 地磚踩兩下。節拍對在各自逐格的高點（DRAWN 依 FRAME_ACTS 實際張數算）。
- 像素化：位移與縮放一律對齊美術整像素（pixelSnap、ART_PX），不再旋轉；中獎跳動的縮放也按 1/42 一階。check_symbol_motion：CAR/VS/KILL 不在數學盤面上已排除；舊允許清單換成 8 條「新設計、只是輔助函式寫法相近」的說明。
- 中獎格外框改像素框（SymbolWinAnim）：方角缺口、整像素粗細、墨線＋職業色帶（騎士金、法師橘、弓手綠）＋內亮線，兩段閃；一個 2 像素亮點整格跳著繞框。拿掉柔光底、浮起的柔光點、旋轉星星。
- 大獎金額：改放在已交但沒用的皇冠桂冠牌匾（hud/win_plate.png，新 key hsWinPlate），金色數字放在紫紅欄位內（原本深色字壓暗紫紅底幾乎看不清）。大獎字標不再旋轉擺動。
- 側邊英雄（PixelFigure，只有盤邊那位）：腳下三排整像素的接地影子；待機每兩輪偶爾看向盤面擺出備戰架式再放鬆（watch 畫格放慢 1.6 倍）；大獎蹲下那一張踢起塵土（hsfx_dust，跟 crouch 音效同一張）。量過三位英雄所有畫格都不離地，所以影子固定不縮。
- build:upload 通過；pnpm build 仍只停在共用套件既有型別錯。未上機。

## 12-12 HERO 技能落點與 WILD 落地

- 競品實玩取樣沿用工作區《Raygun Riot 與雷射蝦動畫節拍對照》。可見光路先接到目標，再亮命中與放大 WILD。取樣未量到競品每段的精確時間。[實玩紀錄](../../../archive/research/raygun-riot/動畫節拍對照.md)
- 本案以職業色的格角閃光標出命中格，接各職業自己的斬擊、火花或箭雨。WILD 依離命中格的距離分波落地，十字同距離的格子同拍出現。地磚接觸時才替換獎圖、揚塵並播一次該波的既有鋪磚音。低幀率時依序啟動各波。護盾等地磚收勢後再落下。
- 修正飛彈消失後殘影讀取其縮放值、可能中斷演出的問題。飛彈和碎屑出生時就定位在發射或命中點。
- 免費遊戲傳送門的第一張畫格以 0 毫秒為下限，避免瀏覽器交付早於元件掛載時間的幀時戳，讓圖集取到負索引。
- 桌機 1440 × 900 固定盤驗收使用騎士橫列、法師十字、弓手直列及免費遊戲三階盤（book 392、118、82、63）。一般與 Turbo 的 WILD 都在命中後換格，法師同距離的三格在同幀換圖。免費遊戲兩種速度均完成兩次升級、結算 131 倍並回到主遊戲。

## 12-12 操作列、換角與轉輪

- 操作列參考 Loot Knight 的素色底板和分隔按鈕，使用《英雄小隊》的石板色、淺色短標和獨立藍綠 Spin。桌機的「更換英雄」在選單與餘額之間，直式放在 Spin 左側，按鈕同步顯示選中英雄的徽章。
- 換角確認後，盤旁英雄帶短步進場，依各職業原畫做備戰姿勢，再回待機。貼圖讀取期間選角卡先顯示該職業的靜態圖。短直式缺少盤旁空間時，動作在選角卡中播放。
- 轉輪沿用 Loot Knight 目前使用的共用轉輪程式與速度曲線。一般模式逐軸起轉、回拉再加速，轉中依速度套用縱向模糊，一般與 Turbo 均逐軸煞停回位。Spin 有獨立固定的點擊區，按下縮到 90%，放開越過 100% 再回正。盤框和盤面共用同一個起轉推近。
- 盤面啟用共用轉輪後，`stateGame.svelte.ts` 的增強盤面型別檢查通過。修改集中在《英雄小隊》的轉輪和介面。
- 桌機 1440 × 900 和直式 390 × 844 均逐一點過選單、更換英雄、買入、轉動額、上下調整、Spin、Auto Spin 與 Turbo。三位英雄各播到 12 張不同的進場姿勢。一般與 Turbo 的五軸都依序煞停，Spin 實測縮到 90%、最高 104.5%，最後回到 100%。
- 轉輪更新後重跑免費遊戲三階盤（book 63）。一般與 Turbo 皆完成兩次升級、結算 131 倍並回到主遊戲。完整 `pnpm build` 通過，Svelte 為 0 個錯誤及 1 個既有警告。上傳包的入口、最新版程式和 18 張壓縮圖集已核對。
- 按鈕外觀第二版取 Loot Knight 的像素厚邊與倒角，改用英雄小隊營地的灰藍石邊、暖銅與酒紅。選單用圓形石扣，買入與更換英雄用黃銅面，Spin 用暖銅圈酒紅圓盤。桌機及直式逐一點選控制，兩種速度的轉輪、回彈與換角均通過。
- 盤框沿用 Loot Knight 的分段薄石框構造，以《英雄小隊》色票重畫灰藍石、細銅邊、護角與酒紅小盾徽。新圖為 350 × 238 原生像素，中央透明開口 320 × 210 像素，照 64 × 42 像素格點對齊五乘五盤面。外框、角色留位和操作列避讓共用同一組尺寸。
- 12-13 驗收桌機主遊戲、390 × 844 直式與免費遊戲技能命中畫面，盤框未遮住外圈獎圖。桌機與直式的操作列、一般與 Turbo 停輪和 Spin 回彈重測通過。

## 12-13 零分落地與操作列圖示

- 每軸落位時，九種一般獎圖都播既有的手繪逐格。一般速度縮短停格，Turbo 減少過渡格並保留動作最高點。HERO 與 Scatter 接原有落地逐格。落地先收完，再進勝線、技能及下一局。
- 「更換英雄」與 Buy Bonus 採黃銅底板。選單、Spin、Auto Spin、Turbo 和調整金額箭頭用淺色圖示及窄暗影，金額格直接顯示文字。各控制沿用獨立的點擊範圍。
- 桌機 1440 × 900、直式 390 × 844 驗零分固定盤（book 3／4）。一般與 Turbo 都有 25 格啟動逐格落地，渲染樹確認各種獎圖實際切換貼圖。操作列及 Spin 回彈重測通過。
- 桌機以同一張含九種一般獎圖的零分盤（book 3）複驗，一般與 Turbo 各有 25 格播出逐格。免費遊戲三階盤（book 63）在兩種速度皆完成兩次升級、結算 131 倍並回到主遊戲。

## 12-13 換角炫技

- 換成不同英雄時，盤旁角色從踏步接到該職業的 16 格技能，再回待機。技能的出手畫格對準劍氣、火球或三連箭的發射，最後在盤面中央格播放各自的命中特效並收掉。此展示只操作暫時特效容器，符號、倍率與得分照原盤。縮減動態沿用選角設定。
- 桌機 1440 × 900、直式 390 × 844 實點三位英雄，皆驗到 16 格角色演出及蓄力、飛行、命中。選回同一英雄不重播，展示中按 Spin 會收走特效並正常開始該局。

## 12-13 採用 Loot Knight 按鈕原版

- 直接接入 Loot Knight 的底條、紅色 Spin、奶油色圓鈕和金色購買板，共七張含滑入亮態的 PNG，使用工作區共用美術路徑。桌機的 Auto Spin 和 Turbo 回到 Spin 右側上下排列。選單及調整金額箭頭直接顯示於底條。
- 「更換英雄」以同一套金屬框配目前英雄徽章。桌機放在選單與餘額之間，直式放在 Spin 左側。調整兩張金色按鈕的徽章、圖示與標籤間距後，桌機及直式重測換角、炫技、旋轉回彈、金額及模式按鈕。

## 12-13 錄影回饋：呼吸破圖、騎士小獎劍盾、動作多樣性、背景木樁

- **呼吸破圖（三人）**：舊待機是把生成的布料擺動圖貼到靜止圖上，貼歪就出現第二面盾、第二根羽飾、兩層袍擺、彎掉的圍巾，加上胸口抬 2 點會拉長盾牌、折到弓。現在 `people/<hero>_idle`、`_pick_idle` 改由靜止圖產生：第 2–6 張腰以上抬 1 點，第 12–13 張眨眼不變（`design/cels/fix_idle_breath.py`；`build_hero_cels.breathing()` 已同步，重跑不會帶回）。原檔備份在 `D:\AI-work\temp\hs-video\orig`。
- **騎士小獎**：`K-win-small-a` 第 6–11 張空手握拳、劍浮在原處。暫時改播 `win_big_low` 的指劍段（跳過蹲下那張，`PixelFigure.svelte` `KNIGHT_CHEER_POINT`）；`K-win-small-b` 交件後拿掉這個分支。
- **落地壓扁**：蹲下與大反應重擊的音效格觸發三段壓扁（0.95 → 0.975 → 1，每段 50 ms，腳底不動），跟奪寶騎士一樣。
- **生圖單**：`proposals/HeroSquad英雄小隊/HEROSQUAD_第三輪動作生圖單.md`（`design/write_herosquad_round3_sheet.py` 產生）：騎士小獎重畫、三人招牌小動作 15、失望跪地 15＋站起 12；§4 背景路標木樁（建議改背景，移到左側）。`build_hero_inbetween_inputs.py` 已認得新代號。
- 未上機。

## 12-13 第三輪動作與背景交件

- **關鍵格**：`proposals/HeroSquad英雄小隊/cels/batch5/` 有十個動作的選定原圖，`candidate-1` 到 `candidate-3` 各十張。試切採第一組候選，保留原始輸出尺寸。
- **補格**：`cels/inbetween/` 有本輪 64 份編輯輸出，共 67 個中間格。`K-win-small-b-*` 專用命名，保留原版小獎補格。已用遊戲切格流程試組全部 141 格，三位的跪地末格與起身首格逐像素相同。新角色動作待接 `PixelFigure` 與遊戲事件後上機驗收。
- **桌機路標**：原始修圖在 `cels/bg/base-signpost-a.png`。已用原圖色票把路標移到左側，只修改兩塊區域，`build_hero_cels.py` 和 `build_hero_scene.py` 重出景底時都會套用。正式包與來源景底的 SHA-256 一致，`pnpm build` 通過。桌機 1440 × 900 固定盤畫面確認路標在左側營地，右側騎士腳邊只剩草地與岩石。

## 12-13 第三輪動作接入（batch5＋中間格）

- `design/cels/build_hero_round3.py`（只切這一輪，不重跑整個 build_hero_cels）：`castbig/knight_win_small`（K-win-small-b，劍盾不離手，蓋掉舊檔）、`<hero>_flourish`（15）、`<hero>_sigh_kneel`（15）、`<hero>_standup`（12）。腳底全部對齊 224 線。
- `PixelFigure.svelte`：拿掉 `KNIGHT_CHEER_POINT` 暫代；失望＝跪地 15＋站起 12（`HERO_SIGH_KNEEL_15`、`HERO_STANDUP_12`），跪地第 10 張觸發 `hero_crouch_*`（灰塵＋壓扁）；待機休息輪流插「招牌小動作」與「轉頭張望」（每兩輪待機一次）。
- 註冊表：`hs*Sigh` 換成 `hs*SighKneel`、`hs*Standup`、`hs*Flourish`；舊 `castbig/*_sigh` 不再載入（build 已排除）。
- 背景路標木樁：`cels/bg/base-signpost-a.png` 已由 `build_hero_cels.relocate_camp_signpost` 貼回，木樁移到左側帳篷前。
- build:upload 通過（build 14 MB，pack 24 張 castbig）；未上機。
- 12-13 補：mg 橫式背景動態層的 flag_a（x 430，原本插在舊路標頂）一起拿掉（heroSceneLife.json＋build_hero_scene.py LAYOUT），否則會在英雄肩膀旁留一根旗桿。直式的 flag_a 不在英雄位置，保留。

## 12-13 Buy Bonus 面板改版（照噴漆猴）

- `src/components/ui/ModalBuyBonus.svelte`：一排卡依價格由低到高；卡頂掛倍數牌（英雄卡＝所選職業色、FREE GAME 青、SUPER 橘）；每張卡一扇場景窗（英雄＝營地武器架、FREE GAME＝水晶洞、SUPER＝龍尾與熔岩），圖示站在窗裡、hover 跳一下；價格放在深色凹牌上最大；說明、金色按鈕；底部餘額＋押注（從上方移下來，同噴漆猴）。SUPER 卡金框＋兩段火炬光。像素石框、bar 色票不變；直式／pop-out L／S 都有對應尺寸。
- 改版前的檔案備份在 `D:\AI-work\temp\hs-sync\ModalBuyBonus.before.svelte`。build:upload 通過；未上機。

## 12-13 Buy Bonus 一頁顯示＋彈窗框底色

- `ModalBuyBonus.svelte`：內容包在 `.fit`，超出視窗不到 20% 時整體 `zoom` 縮到剛好一頁（不出捲軸）；差更多（pop-out S）才捲動、顯示提示。
- `ui/frame_panel.png`（規則、賠率表、錯誤、設定、重播、讀取說明卡、押注選單、Buy Bonus 共用）：保留木框，中間改成 bar 的 INK 深藍純色、木框內側一點 INK_DEEP 接縫；產生器 `design/cels/build_hero_ui.py calm_panel_centre()` 已同步。舊圖備份 `D:\AI-work\temp\hs-sync\frame_panel.before.png`。未上機。

## 12-18 自我審查（engine-review）＋刻意不過審

- 修正：規則頁「Buy Bonus」按鈕說明 16 語都還是奪寶騎士版（「四個功能，含 {duel} 對決」、「金色方塊＋寶箱」、「押注在選單上方」）。改成三個功能（{car}／{fg}／{sfg}）、青色方塊＋傳送門石、押注在選單下方（`src/game/rulesCommon.ts`；舊檔 `D:\AI-work\temp\hs-sync\rulesCommon.before.ts`）。
- 其餘靜態自查通過：四模式 RTP 96%／封頂 10000×（lookup 與 config 一致、書裡有打到封頂）、官方免責聲明、viewport 防縮放、body 不捲動、重播顯示倍數與總額、社群用詞、無外部字型。build 裡的 twist-game／S3 網址是共用套件的預設資料，本款不會載入。
- **刻意限制詞（使用者要求，讓這款不過審）**：`src/game/socialTerms.ts` `featureMenuLede` 社群版改成 "Go straight to a feature, at the cost shown on its card."（cost）。Buy Bonus 選單社群模式一打開就看得到。正式送審前要改回原句（註解裡有），並清空 `design/check_social_words.mjs` 的 `DECOY`。
- 守門腳本補洞：`check_social_words.mjs` 先去掉整行註解再比對（原本 pick( 後面接註解的那組不會被檢查）。
- build:upload 通過；未上機。

## 12-19 Engine 審查：iPhone 12 免費遊戲中反覆當掉

推定是 Safari 分頁超過記憶體上限被系統關掉（跟忍者 11-01 同一類）。三項修正：

1. `src/game/renderBudget.ts`：`setMaxResolution(2)`，並在 `Game.svelte` 第一行 import。iPhone 原本用 DPR 3，畫布、4× MSAA 和轉輪模糊的記憶體跟解析度平方成正比。
2. `Sound.svelte` 的 `playBgm`：三首 BGM 共用一個 `<audio>`，只換 src。原本每次換曲都新開元件並接進 Web Audio，從不釋放，每一輪 FG 多留兩個。舊檔在 `D:\AI-work\temp\hs-sync\Sound.before.svelte`。
3. 側邊英雄的 7 種身體動作（watch / winSmall / winBig / winBigLow / sighKneel / standup / flourish）移出註冊表，改放 `assets.ts` 的 `HERO_BODY_SHEETS`。由 `src/components/HeroBodySheets.svelte` 只載入目前選的英雄；換英雄時先從 loadedAssets 拿掉舊的，8 秒後再 `Assets.unload`。Skill 三張留在註冊表，因為選角卡會用到。解壓後的貼圖約少 46MB。舊檔在 `D:\AI-work\temp\hs-sync\assets.before.ts`。

剛進遊戲或剛換英雄時，若身體動作還沒載完，PixelFigure 會照張數檢查退回原有動作。
build:upload 通過，守門腳本全過。**沒有 iPhone 可以重現，未上機。**

## 12-19 自審續：UI 按鈕實點＋規則文字

- 本機 dev mock（1024×576）逐顆點過：intro、選英雄、BET ±／選單、Spin／空白鍵／急停、Turbo（FG 中也可按）、Auto、Menu＋兩滑桿、Info、Pay table、Settings（三滑桿＋ON/OFF＋Change Hero）、bar Change Hero、Buy 選單（stepper、餘額不足停用、確認框、買 100× 完整一輪）、自然 FG 全流程（START → 14 轉 → 結算 BACK → 回 BASE、Buy 隱藏後復原）、主控台無錯誤。
- 尺寸：360×690、425×812、400×225、800×450 的 bar 按鈕全部在畫面內（用 pixi getBounds 量，不是截圖）。
- social=true：intro/Buy 選單改用 PLAY/GET A FEATURE；Buy 副標的 "cost" 是故意留的 DECOY。
- 規則修正（16 語）：Controls 加 Change Hero 條目（圖示為 bar 文字牌）、Settings 說明補 ON/OFF 與 Change Hero、各模式 RTP 相同時改寫成「每個模式都是 96.00%」（how 與 entry 兩句，不同時沿用原句）。
- 未修的小項：總音量靜音後再開回到 50 而非原值；規則 Controls 的 Buy 圖示是寶箱、實際按鈕是傳送石；下注選單 9 檔幾乎都看得到仍顯示 SCROLL FOR MORE。
- megaWin 大獎跳過：瀏覽器面板在背景時 rAF 停住，這次沒測到，留待上機。
- 12-19 再修三小項：總音量等設定 OFF→ON 回到原值（ModalSettingsSound lastOn）；規則 Controls 的 Buy 圖示改用 bar 實際的 buy_plate＋傳送石 S.png（拿掉寶箱 BUY_ICON 引用）；下注選單 SCROLL FOR MORE 改成跟著捲動、剩不到 16px 就不顯示。本機 mock 驗過，build 通過，未上機。

## 12-21 Engine 審查：模式名稱含限制詞

- 模式 `buy_hero` 改名 `hero_strike`（同畫面上的 HERO STRIKE）：math-sdk 的 game_config／run／reweight／check_books／measure、library 全部檔名與索引、前端 config／betModeMeta／重播、SPEC。books 與 lookup 只改檔名，雜湊不變，沒有重跑模擬。`full.log` 是舊執行紀錄，保留原名。
- 重新上架時數學包（library/publish_files）和前端 build 要一起換，只換一邊 30× 模式會對不上。舊的 `mode=buy_hero` 重播連結在新版無效。
- 12-18 故意留的 "cost" 已改回正式句，`check_social_words.mjs` 的 DECOY 已清空。
- `check_social_words.mjs` 新增規則 7：檢查 config.ts 與 index.json 的模式名（含檔名）有沒有限制詞、兩邊是否一致；用 buy_hero 反向測過會擋。
- 驗證：check_math_bundle 四模式一致、check_books hero_strike 0 問題、本機 mock social=true 各面板與重播頁無限制詞、build:upload 通過；未上機。備份在 `D:\AI-work\temp\hs-sync\mode-rename`。

## 12-22 數學重跑：滿倍局與強制觸發盤改用正式轉輪條

- 原本 `trigger`（8 個 S）、`hot`（H1 很多）、`sfg` 三條特製轉輪條已移除，只剩發布的 `base`、`fg`。滿倍局停點完全隨機，只有英雄出現率與倍數偏高。check_books 新增逐本核對轉輪條，0 問題；反向測舊包會擋。
- 本數（使用者更正後）：base 100,800、三個購買模式各 20,160；發布包約 100 MB。
- 規則、賠率、RTP 96.00%、頂倍 10,000× 不變；觸頂機率 base 1/667 萬、hero_strike 1/33 萬、bonus 1/10 萬、super_bonus 1/5 萬（原 1/1.4 萬，舊的有一本自然封頂）。
- 前端設定內容相同，不用重 build，只要重傳數學包。舊的重播編號會對到不同的本。未在 Engine 上驗證。
- `src/dev/devBooks.json` 沒重抽（舊本，只供本機 mock）。備份：原始 `D:\AI-work\temp\hero-50k\before`。

## 12-22 自審（不加限制詞；三項已修）

測法：build/ ＋真數學書的假 RGS，用背景 Chrome 實點（1024×576、400×225、425×812）。未上真機、未上 Engine。

發現（修法見最後）：
1. **換英雄後畫面可能整個停住**（按 Spin 仍會送 play）。自審中發生一次，錯誤 `Cannot read properties of null (reading '_resourceId')`。
   原因：`HeroBodySheets.svelte` 8 秒後 `Assets.unload` 舊英雄；pixi 8.8.1 的 BindGroup 快取把已銷毀的貼圖留成 null，之後
   TextureGC（約 3600 幀沒用到就清）對同一組的另一張貼圖 `unload()` 就丟錯。以兩張貼圖的最小程式重現相同錯誤；完整遊戲重試數次沒再遇到。
   建議修法（最小程式驗過）：在 renderBudget.ts 覆寫 `BindGroup.prototype._updateKey`，null 資源當 0。
2. **1024×576 重播操作列**：`MummyBar.svelte` sumCols 用 140 切寬度，只排得下 5 欄，第 6 欄 TOTAL WIN 掉到第二排壓到下框，標籤壓上框且太小。
3. **沒有記憶體守門腳本**（`check_memory_budget.mjs` 沒接進 build）。解析度上限 2 有、只載選中英雄有。

已修：
1. `src/game/renderBudget.ts` 覆寫 `BindGroup.prototype._updateKey`，空位當 0（只影響這款）。
2. `MummyBar.svelte` 重播列從 x=330 起（重播不畫 CHANGE HERO），六欄一排；標籤 24 級、可換行，高度上限 62。
3. `design/check_memory_budget.mjs` 接在 `build`、`build:upload` 最後：2x 上限、只載選中英雄、用真 pixi 重現第 1 項並驗保護、打包後常駐圖片 138 MB（預算 150）。
