# 前端簡報 1123A：賽車機制的過渡版（Hairpin Heat）

**app**：`/Users/stone/stake-engine/wp-bounty/apps/HairpinHeat`（從 Bounty Blade 複製，現在畫面與程式都還是 Bounty Blade）。launch 設定 `hairpinheat-dev`（埠 3065）。
**先讀**：`HANDOFF.md`、`design/INHERITED.md`、`/Users/stone/stake-engine/new-games/hairpin-heat/SPEC.md`（第 1、2、6 節）。來源那款怎麼做的：`design/HANDOFF_BountyBlade_source.md`。

## 絕對不要動

- `wp-bounty/apps/BountyBlade/`、`math-sdk/games/bounty_blade/`、`upload/`（Bounty Blade 在審核中）。
- `wp-bounty/packages/`（兩款共用）。真的需要改共用套件就停下來，在回報裡寫要改什麼、為什麼。
- `design/ship.sh`（開頭有 exit 1，不要拿掉、不要跑）。不要打包、不要上傳。
- 不要跑數學模擬。開發用牌本已經產好：`src/dev/devBooks.json`（`math-sdk/games/hairpin_heat/design/make_dev_books.py` 產的）。

## 這一輪要做的（只做賽車這條線；其餘 Bounty 的美術、文字先留著）

數學把「連擲」`FIRE`／事件 `fireReel` 換成「賽車」`CAR`／事件 `carReel`：

```
carReel { reel, row, multiplier, cells: [{reel,row}, ...] }   // row、cells 的列含 padding（1＝最上面可見列），cells 從落地格到最底格＝開的順序
```

- 賽車落地一律往下開到最底；`cells` 每一格變 WILD、帶同一個 `multiplier`；落地格上面的格子不變。一盤最多兩台（左→右依序演，第二台起步縮到 0.5 s），不和 `VS`／`KILL`／`S` 同盤。
- `winInfo.wins[].meta.reelMultipliers` 現在只列這條線真的踩到的倍數格（賽車只算有蓋到的格子；對決整輪照舊）。
- 超級免費：`duelProgress.added`＝這盤賽車開過的格數；門檻從 6 改成 **10**（進度條 10 格，一格一格亮）。
- 模式 `buy_fire` → **`buy_car`，價格 30×**（保證兩台、各至少開 3 格）。其餘模式不變。
- `config.ts`：`design/sync_math_config.py` 已指向 `hairpin_heat`，但數學還沒跑全量、沒有 `library/configs`，同步不了 → 這一輪手改 `config.ts`（符號 `FIRE`→`CAR`、模式 `buy_fire`→`buy_car` cost 30），在回報裡註明「全量跑完要重新同步」。

### 演出（SPEC 第 2 節；Stone 定的：車＝一格大、高角度車頭朝下；開到底衝出盤框下緣）

新元件 `CarRun.svelte`＋常數 `src/game/carTimeline.ts`（取代 `VolleyReel.svelte`／`volleyTimeline.ts` 在這條線上的位置；舊檔先不刪，沒引用就好，列進回報）：

| 相對該輪停輪 | 事件 |
|---|---|
| 落地 | 賽車圖示隨那一輪落地（靜態圖）。車高＝1.2 倍格高（上下各超出格子一點），畫在其他符號上面 |
| 全部停輪後 +0.2 s | 落地格亮起紅框（預兆 0.6 s） |
| +0.8 s | 原地起步 0.9 s：**這一輪先用程式做**（車尾下沉＝整張圖微幅縮放＋上下抖動，逐格圖之後才來）。常數與播放介面要預留「一張圖集、N 格、每格停幾格」的逐格播放（照 `volleyTimeline.ts`／`VolleyReel.svelte` 現在播逐格圖集的方式），圖集不存在時退回靜態圖 |
| +1.7 s | 往下開：每格 0.14 s，位移用程式（先慢後快的起步、之後等速）；車尾通過一格，那格翻成 WILD 路面磚（在車後面用 2–3 團程式畫的煙蓋住翻面）；每格一聲（先用現有音效佔位，列進回報） |
| 開過最後一格 | 車繼續往下，被盤面遮罩切掉（衝出盤框下緣） |
| +0.2 s | 倍數牌砸在整條路面的中間（一條一張；≥10、≥50、200 三級：先用字級與震動區分），停 0.6 s |
| 之後 | 照現有流程畫線、跳分。路面與倍數牌留到下一手開轉 |

- turbo：起步 0.5 s、每格 0.08 s、倍數牌那一拍保留 0.7 倍（house-rules A7：期待點不整段加速）。
- 兩台車都演完才畫線。
- 只開 1 格（落在最下面）：起步後直接衝出盤框，留 1 格路面＋倍數牌。
- 線獎上顯示的倍數照 `reelMultipliers` 相加。

### 過渡素材（定稿圖，不是最後的遊戲素材）

從 `/Users/stone/stake-engine/new-games/hairpin-heat/art/2026-11-23-styleframe/picked/` 取：
- `sf1-car.png`（已去背，1254²）→ 縮成高約 352 px（2× 遊戲大小）放 `static/assets/sprites/hairpinHeat/interim/car.png`；1×1 的 `CAR` 圖示也用它。
- `sf3-road-tile.png`（1536×1024，上下可拼接）→ 448×294 放 `interim/road_tile.png`；每格一張，上面的 WILD 字用現有的字型畫（之後換手繪字）。
- 煙、倍數牌、紅框：程式畫。
把用到的過渡素材列進 `design/INTERIM.md`（先把那份清空重寫成這款的）。

## 驗收（自己在瀏覽器裡看，附截圖）

`http://localhost:3065/?mock=1&sessionID=dev&rgs_url=mock.local&currency=USD&device=desktop&book=<key>`，key：`baseCar1`、`baseCar3`、`baseCar4`、`baseCar5`、`baseCarDry`、`baseCarBigMult`、`baseCarTwo`、`buyCar`、`superSlash1`（看 10 格進度條）、`baseDuelShown`（確認對決沒被改壞）、`baseWin`。
- 每個 key 至少跑一手到結束：console 0 錯誤、WIN 欄＝book 的 payoutMultiplier÷100×押注。
- `baseCar4`、`baseCar1`、`baseCar5`、`baseCarTwo` 各截：落地、起步、開到一半、倍數牌砸下後、畫線時；一般速度與 turbo 各一次。量 `carReel` 到 `winInfo` 的秒數寫進回報（預期：開 4 格約 3 s）。
- 隱藏的瀏覽器窗格會把動畫降到約 1 fps：量時間以實際經過的遊戲時鐘為準，或依 `wp/.claude/skills/game-reskin/references/tooling-pitfalls.md` 用獨立的 headless Chrome。
- `node design/run_svelte_check.mjs` 0 錯誤。
- 截圖放 `/Users/stone/stake-engine/new-games/hairpin-heat/qa/1123a/`。
- 做完把自己開的 dev server 關掉。

## 回報

- 做了什麼、沒做什麼、哪裡是佔位；改了哪些檔。
- 沒驗到的直接說沒驗、為什麼。build 綠不算驗收。
- 更新 `HANDOFF.md`（加一節 1123A）與 `design/INHERITED.md` 對應列的狀態。
