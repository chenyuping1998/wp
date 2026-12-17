# 1125G：側邊角色接進遊戲（男車手；女車手的位置先留好）（2026-11-25）

1123C 換皮時把 Bounty 的側邊角色藏起來了：`Game.svelte` 不掛 `<Cast />`，`castRig43.ts` 還指著 Bounty 的 `cast43/ronin`、`cast43/kunoichi`。現在男車手的骨架做好了，這一輪把他接進主遊戲。女車手（免費遊戲用）的骨架還沒做，FG 的位置和程式路徑先準備好，等她的骨架來了只要重跑匯出。

## 已經有的

- **男車手骨架**（Spine 4.3，spine-motion-kit stand34 模板輸出）：
  - `new-games/hairpin-heat/art/2026-11-23-side-cast/driver/driver_spine/driver.json` 和 `images/`（每個部件都是 1024×1536 的全畫布 PNG）。
  - 說明在同資料夾的 `狀態.md`，「給接手的人」那節一定要讀。
  - 7 段動作：`idle`（4 s 循環）、`win_small` 0.9 s、`win_big` 1.4 s、`watch` 0.8 s → `watch_loop` 1.0 s 循環 → `watch_end` 0.4 s、`enter` 1.0 s（從畫面右邊滑進來）。
  - 事件：`nod`、`pump`、`land`。
  - 待機 2.6 s 會眨眼，`win_big` 0.22–1.24 s 握拳，都已經在骨架裡（換圖）。
  - **這輪接的版本**：11-25 修缺陷後的版本。`driver_spine/images/*.png`（照檔名排序）接著 `driver.json` 一起算 sha1，結果是 `4b16d9fa12337bd6ee5f3030765aa6cb2b088c7a`。開工和收工都算一次，回報兩個值。
  - 這版還沒驗收通過：還有幾處 1–3 px 的小毛病，等你做完會再修一輪。修完只重跑匯出，所以 **匯出要能一個指令重跑**，而且重跑後不用改程式。看到角色圖本身的問題，記下來就好，不要修。
- **他不用鏡像**：他站在盤面右邊，畫的時候已經面向畫面左邊（`boardDir: -1`）。
  - Bounty 的兩隻是畫成面向右、遊戲再鏡像（`CastSpine.svelte` 的 `scale.x` 負值、`castRig43.ts` 的 `toward`／`away` 都是照「rig +x＝朝盤面」寫的）。
  - 女車手的母圖也是面向左、不用鏡像（`../rival/BRIEF.md`）。
  - 所以這款兩隻都不用鏡像，朝盤面的方向是 rig 的 −x。
- **匯出腳本** `design/build_game_cast.py`：Bounty 的版本，從 kit 輸出裁切打包成 `static/assets/cast43/<who>/{cast.json, cast_atlas.json, cast_atlas.png}`。
- **大反應逐格**（`static/assets/cast43/bigwin/`、`castBigTimeline.ts`）是 Bounty 的浪人／女忍者，這款沒有。`CastSpine.svelte` 讀不到時會退回骨架自己的 `win_big`（看 31 行註解），這款就用骨架的 `win_big`。

## 要做的

1. **匯出**：
   - 改 `design/build_game_cast.py` 讀這款的兩隻：`driver` 讀 `driver/driver_spine/driver.json`；`rival` 讀 `rival/rival_spine/rival.json`，檔案不存在就跳過（腳本已經會跳過）。
   - 輸出到 `static/assets/cast43/driver/`、`static/assets/cast43/rival/`。
   - 首碼用 `hh43mg_`、`hh43fg_`。
   - 匯出後逐像素確認：atlas 裡的部件和 kit 的 `images/` 一樣（腳本原本就有 crop offset 的對位，沿用）。
2. **`castRig43.ts`**：
   - `CastWho` 改成 `'driver' | 'rival'`，`RIG_URL`、`CAST_PREFIX` 跟著改。
   - 加一個「這隻要不要鏡像」的設定，這款兩隻都是 false。
   - `toward`／`away` 的量法改成看方向：不鏡像時朝盤面是 −x。
3. **`CastSpine.svelte`／`Cast.svelte`**：
   - 不鏡像的時候 `scale.x` 為正。凡是寫死「mirrored」的地方都要跟著方向走：toward 的那一側、`innerEdge` 夾住盤面、遮罩、特效位置、`enter` 滑入的方向（他從畫面右邊進來）。
   - 一隻 rig 一個方向，不要用全域變數。
   - 大反應：這款不載 `bigwin`。`castBigTimeline.ts` 的登記拿掉，讓 `win_big` 直接播骨架的；也確認讀不到圖時不會報錯、不會等。
4. **掛上 `<Cast />`**：
   - 主遊戲顯示男車手。
   - 免費遊戲和超級免費要顯示女車手，可是她的骨架還沒有：FG 先不顯示角色，換場時男車手跟著轉場退場，記進 `design/INTERIM.md`。
   - 程式要寫成女車手的 `cast.json` 一出現就自動顯示，不用再改程式。
5. **反應**：沿用 Bounty 的對應，`watch` 接 `watch_loop`、離開播 `watch_end`。
   - 聽牌和預兆：`watch`。
   - 小獎：`win_small`。
   - 大獎、賽車和對決贏：`win_big`。
   - 換場進來：`enter`。
   - 事件 `nod`／`pump`／`land` 有音效就接，沒有就先不接，記在 INTERIM。
6. **版面**（house-rules D7、B 節、`cast-never-overlaps-board`、`cast-faces-board`、`cast-reads-off-background`）：
   - 橫式：照 Wild Alchemy 的相對位置和大小，人物約半個畫面高，離盤框約 3%。改之前先和 Wild Alchemy 並排截圖比。
   - 人物和他做的每個動作（`win_big` 手往前、`enter`）都不可以壓到盤面，用 `innerEdge` 夾住。16:10、4:3、16:9 都要量。
   - 人物背後的背景要往紙色退：用漸層，靠人物那側退得多一點，不放貼圖，也不可以墊一塊淺色板子。
   - 直式（390×844）：照 Bounty 直式人物站的位置，就是現在盤面下方那一片空柏油。
7. **刪除**：`static/assets/cast43/ronin`、`kunoichi`、`bigwin` 換掉後不再被引用，但**不要刪**，列在 HANDOFF 給 Stone 決定。

## 必驗（自己開 headless 量，不要只看數字）

- 匯出：atlas 對 kit 逐像素一致，或寫出差多少、差在哪。
- 桌機 1440×900、1280×960、1920×1080，直式 390×844：
  - 待機、`watch`→`watch_loop`→`watch_end`、`win_small`、`win_big`、`enter` 都在遊戲裡逐格截圖（實際大小，每 0.12 s 一格）。
  - 確認面向盤面、不壓盤面、不被下注列或 Logo 蓋到、沒有缺塊或殘影。
  - 輸出一張總覽圖。
- 量人物包絡（含 `win_big` 最遠格）到盤框的距離，每個尺寸都量。
- 主遊戲 → FG → 回主遊戲走一輪（`bonus` 牌本）：換場時人物不亂閃、不停在半路；回到主遊戲有 `enter`。
- console／網路 0 錯誤；`node design/run_svelte_check.mjs` 0 錯誤。
- 現有的閘門照跑：`check_symbol_idle` 等六個。另外跑 `design/check_cast_motion.mjs`、`check_fg_cast.mjs`，要是它們寫死 Bounty 的角色名，改成這款的。

## 不能碰

- `packages/`（共用）、`apps/BountyBlade`、`math-sdk/games/bounty_blade`、`upload/`。
- 角色圖和骨架：`new-games/.../side-cast/` 只讀。缺陷修圖由主線處理，看到問題記下來就好。
- 不 commit、不 `pnpm build`、不 stage、不上傳；`design/ship.sh` 維持鎖住。
- 這台 Mac 只有 8 GB：dev server 一個（`hairpinheat-dev`，埠 3065），headless Chrome 一次一個，做完都關掉。

## 回報

- 改了哪些檔、為什麼。
- 每個尺寸的截圖和總覽圖路徑。
- 包絡距離表。
- 沒驗到的地方，直接寫沒驗。
- HANDOFF 加一節「1125G」。
