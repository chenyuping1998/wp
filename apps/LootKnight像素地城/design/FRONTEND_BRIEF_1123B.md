# 前端簡報 1123B：賽車逐格接圖＋路面跟著車尾鋪（Hairpin Heat）

**app**：`/Users/stone/stake-engine/wp-bounty/apps/HairpinHeat`。先讀 `HANDOFF.md`（1123A 一節與其後「Claude 看過 1123A 之後要接著做的」）、`src/components/CarRun.svelte`、`src/game/carTimeline.ts`。

Stone 11-23 看過離線試作影片說「過關，接進遊戲」。**影片就是規格**：
`/Users/stone/stake-engine/new-games/hairpin-heat/art/2026-11-23-car-frames-r2/review/car_trial_r2_b.mp4`，
產生它的程式 `.../review/build_trial_video.py`（節奏、位移、鋪路、煙的數字都在裡面；遊戲裡要做成同一個樣子）。逐格總覽 `.../review/strip_b.jpg`。

## 絕對不要動

`wp-bounty/apps/BountyBlade/`、`wp-bounty/packages/`、`math-sdk/`、`upload/`、`design/ship.sh`。不打包、不上傳、不跑數學。

## 要做的

### 1. 接逐格圖集（取代程式的縮放抖動）

素材已匯出在 `static/assets/sprites/hairpinHeat/car/`：

| 檔 | 內容 |
|---|---|
| `car_launch.webp/.json` | 起步 8 張 `car_launch_00..07`（00＝靜止＝盤面上的賽車圖示；07＝平穩全速） |
| `car_drive.webp/.json` | 行駛循環 4 張 `car_drive_00..03` |
| `car_rest.png` | 第 1 張單獨一張（賠率表、規則頁、轉輪上的符號） |
| `car_timeline.json` | 播放順序與節奏（下表） |

- 每格的 `anchor`＝**地面線上的中點**（x＝兩前輪中點、y＝整台車最低點）。所有格放在同一個舞台點就對齊。有幾張會壓扁變寬、翹頭變高，這是畫出來的動作，不要再用程式縮放或抖動。
- 大小：`car_launch_00` 的高（308 px）＝ 1.2 倍格高。靜止時整台車在格子裡垂直置中（地面線＝格子中心往下半個車高）。
- **轉輪上的符號、接手後的車、賠率表都用第 1 張**（`car_rest.png`／`car_launch_00`），1123A 的 `interim/car.png` 不再用。接手那一下不能跳（1123A 回報的 2–3 px 跳動與陰影消失一起修）。
- 起步（一般速度，60 fps 的格數）：播放順序 `[0,1,2,3,2,3,4,5,6]`，各停 `[8,10,5,5,4,4,6,7,5]` 格（共 54 格＝0.9 s）：靜止、下蹲、左甩、右甩、左甩、右甩、起步、翹頭、砸地。**位移從第 7 步（index 6，`car_launch_04`）開始**，在最後三步（18 格＝0.3 s）內從 0 等加速到等速；之後播行駛循環（每張 4 格），等速每格 0.14 s。
- turbo 與第二台車：每步的格數乘 0.55（最少 2 格），每格 0.08 s。現有的 `carLaunchDrawingAt`／`CAR_LAUNCH_SHEET.hold15` 是照 15 張寫的，改成讀這份順序表（8 張圖、9 步）。
- 圖集載入失敗時退回靜態的第 1 張（不要整台車消失）。

### 2. 路面改成「跟著車尾鋪出來」

現在是整格翻＋小煙。改成試作影片的做法（`build_trial_video.py` 的 `reveal_y`）：
- 整條路面（落地格頂端到盤面底）事先疊好；用一個遮罩只露出「落地格頂端 → 車頂端往下 26 px（以車高 176 px 為基準等比）」這一段，車開到哪、路面露到哪。車開始位移之前不露。
- 鋪的邊緣藏在**跟著車尾走的三團煙**後面（左右各偏 74 px＋中間，每 3 格抖一次位置）；每鋪過一格的中線，在那格留一團 0.45 s 內散掉的煙。
- 起步那一步（index 6）開始，車尾冒三團煙往上散（約 0.9 s）。
- WILD 字跟著路面一起露出；倍數牌照舊在車出框後砸下。
- 不可以出現半透明的整格方塊。

### 3. 重產開發牌本後重驗

數學的倍數表改過了。先跑（輕量，約 1 分鐘）：
`cd /Users/stone/stake-engine/math-sdk && /Applications/anaconda3/envs/math-sdk/bin/python games/hairpin_heat/design/make_dev_books.py`
（如果 `src/dev/devBooks.json` 的修改時間已經晚於 2026-11-23 13:00 就不用再跑。）

## 驗收（附截圖；隱藏窗格的時間不能用，照 1123A 的 headless 工具 `new-games/hairpin-heat/qa/1123a/tools/`）

- `baseCar1`、`baseCar4`、`baseCar5`、`baseCarTwo`、`buyCar`：一般＋turbo，每 2 格連拍「落地 → 起步九步 → 開下去 → 出框 → 倍數牌」，排成一張連續格總覽（像 `review/trial_contact_r2.jpg`）；和離線影片同一時刻並排比一張。
- 逐格看：接手不跳、九步的圖都出現過（記錄每一步實際畫了哪一張）、翹頭那張沒有被盤面遮罩切到頭（落在最上面一列時允許被上緣切）、鋪路邊緣一直被煙蓋住、沒有半透明方塊、出框乾淨。
- `baseDuelShown`、`baseWin`、`superSlash1` 各跑一手確認沒被改壞；console 0 錯誤、WIN＝finalWin。
- **直式 390×844 也跑 `baseCar4` 一手**並截圖（1123A 沒看直式）。
- `node design/run_svelte_check.mjs` 0 錯誤。
- 截圖放 `/Users/stone/stake-engine/new-games/hairpin-heat/qa/1123b/`。做完關掉 dev server 與 headless Chrome。

## 回報（繁體中文，500 字內）

實際看到什麼（哪些牌本、哪些速度、桌機／直式）、量到的秒數（carReel→winInfo）、還是佔位的東西、沒驗到的與原因、改了哪些檔。更新 `HANDOFF.md`（加 1123B 一節）、`design/INHERITED.md`、`design/INTERIM.md`（`interim/car.png` 移出、煙與倍數牌仍是程式畫的）。
