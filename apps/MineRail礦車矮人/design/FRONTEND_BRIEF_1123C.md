# 前端簡報 1123C：把畫面從 Bounty Blade 換成 Hairpin Heat（素材、色票、下注列、盤面、場景）

這一輪只做「換皮」：讓遊戲任何一個畫面都看不到 Bounty Blade 的圖和顏色。**對決整輪、衝線整輪的新演出、文案與 16 語規則是下一輪（1123D），這輪不要做**；這輪只要它們不再出現浪人／忍者的圖（用下面的佔位做法）。

## 先讀

- `HANDOFF.md`（現況、1123A／1123B 做了什麼、QA 開關）、`design/INHERITED.md`、`design/INTERIM.md`。
- 素材驗收紀錄：`/Users/stone/stake-engine/new-games/hairpin-heat/art/export-1123/REPORT.md`（第一節「留給前端的」八條都屬於這輪）。清單 `static/assets/sprites/hairpinHeat/manifest_1123.json`。
- 素材實際長相：`export-1123/board_at_size.jpg`（符號放進 224×147 格子）、`compare_hud.jpg`、`compare_fx.jpg`、`compare_scene_*.jpg`、`cast_on_scenes.jpg`、`flag_anchor.jpg`。
- 通則：`/Users/stone/stake-engine/wp/.claude/skills/game-reskin/references/house-rules.md`（D 下注列、B 角色、C 符號），`/Users/stone/stake-engine/wp/.claude/skills/stake-engine-slot/SKILL.md`（這台機器能用的指令與守門腳本）。

## 禁區

- 不動 `apps/BountyBlade/`、`math-sdk/`、`upload/`、`static/assets/sprites/bountyBlade/`（只讀）、`static/assets/sprites/hairpinHeat/`（素材由 Claude 管，要改圖回報，不要自己改）。
- `packages/` 是和 Bounty Blade 共用的：**這輪不改 `packages/`**；需要改才做得到的事，停下來寫進回報。
- 不 commit、不 push、不跑 `pnpm build`、不動 `design/ship.sh`。同一時間只開一個 dev server、一個 headless Chrome；用完都關掉。另一個代理正在做角色骨架（只跑 Python），不要動 `new-games/hairpin-heat/art/2026-11-23-side-cast/`。
- 色票（定稿）：墨 `#1c1c22`、米白 `#f4ead2`、天藍 `#7fc4e6`、海青 `#2e8f9a`、草綠 `#6fae5b`、柏油灰 `#6d7078`、沙褐 `#e0c08a`、皮革棕 `#8a5a3c`、鉻灰 `#c9cfd4`、舊金 `#dba63c`、深賽車藍 `#24457d`、賽車紅 `#d8352a`。**紅色只留給賽車、WILD 路緣、倍數牌的數字、SCATTER 緞帶、轉動鈕**；一般介面不用紅。

## 要做的

1. **素材路徑**：`src/game/assets.ts`、`assetsBounty.ts`、`assetsScene.ts` 裡每一個指向 `bountyBlade/` 的檔改指 `hairpinHeat/` 的對應檔（同子資料夾同檔名的 62 對直接換；對照與不同名的看 `export-1123/checks.json` 的 `coverage`）。鍵名（`bb*`）可以留著不改，在 `INHERITED.md` 記一筆。沒有對應檔的鍵（`people/fox…`、`poster_*`、`duel/*`、`slash/*`、`volley/*`、`fx/leaf_*`、`petal_*`、`splinter_*`、`kunai_*`、`impact_star`、`symbolFrames/*`）：**從預載清單拿掉**，用到它的元件改掉或關掉（見 5、6）。做完 `grep -rn "bountyBlade/" src` 要是 0，`dist` 不該再帶 Bounty 的圖。
2. **色票**：`src/game/palette.ts` 的值換成上面那組（常數名可沿用，註解改寫成這款的）；DOM 彈窗用的 CSS 變數一起換。`uiTheme.ts` 的註解與顏色跟著改。全專案搜尋寫死的 Bounty 顏色（`0x2b3a67`、`0xd7362b`、`0xd9a441`、`0x5e8c61`、`0x121733`…）改成從 palette 取。
3. **下注列（`components/ui/MummyBar.svelte`，這個檔是本 app 自己的）**：
   - 底板 `hud/bar_plate.png` 深賽車藍、圓頭 146 px：`slice={100}` 改 150（看實際畫面確認圓頭不變形、不被按鈕壓到）。
   - 圓鈕 `hud/button_disc.png` 現在是**米白面＋鉻邊**（Bounty 是深藍面）：鈕上的向量圖示、文字改墨色；hover 用 `button_disc_lit.png`（金內圈），不可出現白色反灰方塊（house-rules D3／D4）；停用狀態用暖灰、不是冷灰。
   - 轉動鈕 `spin_plate.png`／`spin_plate_lit.png`（紅面鉻邊）。金額框用 `amount_plate.png`，BET 框底色改成深藍系（不是 Bounty 的靛）。
   - 選單面板裡的圖示：深色面板用 `hud/icon_*_light.png`，米白面板用 `hud/icon_*.png`。
   - 買入鈕 `buy_plate.png`／`buy_plate_lit.png`（掛牌，上面兩個環）；鈕上的向量圖示（`game/buyIcon.ts` 的苦無）換成這款的：用 `hud/icon_car.png` 的造型或方格旗，40 px 要認得出來。
   - 數字不可壓在插圖上、字級最暗那階要讀得出來（看實際大小）。
4. **盤面與符號**：
   - 盤框 `board_frame_1120x735.png`、盤底 `board_panel.jpg`（米白紙面）。盤底變淺了：格線、遮罩、win line、暗場（scrim）顏色要重看一次。
   - 卡片：`card_H1..H5`（各自淺底色）、`card_L`（灰）、`card_SP`（米白＋紅內線）、**`card_W`＝整格路面**；`symbols/W.png` 只有 WILD 字，放在路面上（字寬想超過格寬 66% 就給 W 自己的比例）。
   - `symbols/S.png` 已經把 SCATTER 畫在緞帶上：**程式不要再排 SCATTER 字**（找出現在哪裡排、拿掉）。
   - 小圖 A K Q J 已縮一級、四色：`LOW_RATIOS` 先不動，看盤面實際大小再決定。
   - `symbolFrameAct.ts`／`SymbolWinAnim` 等用到 `symbolFrames/*` 逐格圖的招牌動作：這款的逐格圖還沒畫，**先全部退回程式動作**（待機細動、落地彈、中獎放大），不要留著播 Bounty 的圖；`INTERIM.md` 記一筆「圖騰招牌動作待生圖」。
5. **賽車演出換上真素材（`CarRun.svelte`）**：路面用 `fx/road_tile.png`（448×294，上下可接）；車尾與起步的煙用 `fx/smoke_00..11.png`（一般混合）；起步胎煙可用 `fx/burnout_0..7.png`（200×300、底邊對齊、**一般混合不要 add**）；倍數牌用 `hud/multiplier_plate_0/1/2.png`（三級，數字用程式排、賽車紅＋墨邊，放在牌的素面上）；WILD 字用 `hud/wild_wordmark.png`；預兆紅框改成這款的做法（建議：格子外圈一圈紅白路緣閃兩下＋`fx/spark_*`，不要用 Bounty 的火焰框 `FlameFrame`）。1123B 的節奏、圖集播放、接手不跳**都不能變**：改完用 `qa/1123b/tools/car_cdp.mjs` 重跑 `baseCar4`、`baseCar1`、`baseCarTwo`（一般＋turbo），`check_logs.mjs` 要全 OK，並和 `qa/1123b/contact/sidebyside_baseCar4_vs_trial.jpg` 同時刻比對。
6. **對決整輪、額外一轉整輪、里程條（佔位到 1123D）**：
   - `DuelReel.svelte`：浪人／對手的圖拿掉。佔位＝該輪鋪路面（`road_tile` 疊滿整輪）＋紅車 `hhCarRest`、藍車（登記 `car/rival_rest.png` 與 `rival_launch`／`rival_drive` 圖集，檔已在 `car/`）並排各佔半輪寬，照現有時間軸做最簡單的「一台往前衝、一台退後」位移；倍數牌用 `multiplier_plate_*`。事件、時間常數、結算都不改。
   - `SlashReel.svelte`（額外一轉）：道場與 Boss 的圖拿掉。佔位＝該輪鋪路面＋`finish/line.png` 終點線＋`finish/banner.png`，賽車由上往下衝過終點線。
   - `SlashMeter.svelte`：改用 `hud/meter_holder.png`（1561×198，十格＋右端獎格，格位在 manifest 的 `sockets`）與 `meter_pip_lit/unlit.png`（117×117）。
   - `VolleyReel.svelte` 與 `volley/*`：1123A 起已經不走，確認沒有任何路徑會載入後刪掉元件與登記（`interim/car.png` 也刪）。
7. **場景（`Background.svelte`、`SceneLife.svelte`、`assetsScene.ts`）**：三個場景 `scene/mg|fg|sfg/base.jpg`（1920×1080）＋直式 `base_portrait.jpg`（1080×1920）；物件照 `scene/layout_proposal.json` 擺（座標、縮放、動法：飄／擺／橫移），標 `no_valid_spot` 的不放。每個場景至少三種東西在動（house-rules：背景要自己會動），物件不可壓到盤面、下注列、角色。**角色後方把背景往紙色退一階**（由右往左淡出的米白漸層，角色站的那一側最強；不可以是一塊淺色面板、不可有紋理）：SFG 女車手站在天藍前，色相接近，這一步是必須的（`export-1123/cast_on_scenes.jpg`）。
8. **其他畫面**：Logo `hud/logo.png`（`CornerLogo`、載入畫面、開場）；大獎 `title_big/super/mega/max.png`＋`win_big/super/mega_bg.jpg`、金幣 `fx/coin_0..7.png`、彩帶紙花 `fx/streamer_*`／`confetti_*`、星 `fx/star_*`；面板 `panel.png`、`fs_counter.png`、`scroll_panel.png`、`win_title_plate.png`、`unlock_panel.png`、`tag_plate.png`；買入卡圖示 `buy_icon_fg.png`／`buy_icon_sfg.png`；轉場用 `fx/transition_flag.jpg`（方格旗掃過）取代 Bounty 的拉門；`Petals`（花瓣落葉）拿掉或換成 `confetti`。開場卡／FG 開場的人物（`FreeSpinIntro`／`Outro` 的 fox／butcher／boss 海報）：暫用 `people/driver.png`（MG、買入卡）與 `people/rival.png`（FG／SFG）。網頁標題與 favicon 還是 Bounty 的話一起換（favicon 用 `hud/icon_car.png` 做）。
9. **側邊角色**：新角色骨架還在做。這輪把 Bounty 的角色**隱藏**（不要顯示浪人），版面位置留著。

## 驗（自己開遊戲看，不要只跑腳本）

- `?mock=1&sessionID=dev&rgs_url=mock.local&currency=USD&device=desktop&book=<key>`；鍵在 `src/dev/devBooks.json`。
- 桌機 1440×900 與直式 390×844，各看：待機、一手一般獎（`baseWin`）、`baseCar4`、`baseCarTwo`、`baseDuelShown`、`superSlash1`（含 FG 開場卡、里程條、額外一轉）、大獎（`baseCarBigMult` 或 wincap 那本）、買入選單、選單面板、規則／賠率表彈窗。每個畫面逐張看：**有沒有任何 Bounty 的圖或顏色、字有沒有壓在圖上、深底上有沒有墨色圖示、按鈕有沒有壓到底板圓頭、物件有沒有壓盤面**。
- `run_svelte_check`、`check_sprite_keys`（每個用到的鍵都有登記、每個登記的檔都存在）、console／網路 0 錯誤；`grep -rn "bountyBlade/" src` 為 0。
- 截圖放 `/Users/stone/stake-engine/new-games/hairpin-heat/qa/1123c/{desktop,portrait}/`，另做一張總覽 `qa/1123c/overview.jpg`（每個畫面一格）。

## 回報（繁體中文，700 字內）＋更新 `HANDOFF.md` 新增「1123C」一節、`design/INTERIM.md`、`design/INHERITED.md`

做了哪些、哪些沒做與原因、實測數字（賽車時間有沒有變）、你自己看圖發現的問題（列畫面與位置）、需要 Claude 改圖的項目（哪個檔、要什麼）、需要動 `packages/` 才能做的事。不確定的寫出來，不要猜著做完。
