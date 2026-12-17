# 1123D 續做補充（2026-11-24）

1123D 的簡報 `design/FRONTEND_BRIEF_1123D.md` 全部照舊有效，這份只補「上一輪停在哪」。

## 上一輪怎麼停的

11-23 16:40 開工的前端代理在 16:53 撞到用量上限被切斷：沒有回報、沒有寫 `HANDOFF.md` 的 1123D 節、沒有跑過任何一次。改到一半的 12 個檔，原樣備份在 `/Users/stone/stake-engine/new-games/hairpin-heat/qa/1123d/pre_resume/`（同樣的相對路徑）。1123C 版的 `DuelReel`／`SlashReel` 沒有備份可回（被整份覆寫），只能往前修。

**寫了但從沒跑過的**（照代理的紀錄；每一個都要當成未驗）：
- `src/components/DuelReel.svelte`、`SlashReel.svelte`：整份重寫（對決兩車對飆、衝線）。
- `src/components/FlagRun.svelte`、`FlagWave.svelte`、`src/game/flagTimeline.ts`（新檔）＋ `src/game/assets.ts` 新登記的方格旗、胎痕、速度線等鍵。
- 一格路面上倍數牌與 WILD 字的位置：`src/components/CarRun.svelte`、`src/game/carTimeline.ts`。
- 聽牌／得分預告改舊金＋米白路緣：`src/game/featureStage.ts`、`src/game/flameFrame.ts`（**`flameFrame.ts` 被整檔把 `\\n` 換成換行過，先確認沒有字串被切斷**）。
- `src/components/Game.svelte`、`FeatureReels.svelte` 在 16:49 改過、紀錄裡沒寫目的：先讀懂它改了什麼。
- 方格旗 11 步的逐張截圖 `qa/1123d/flag_sequence_strip.jpg` 已經拍了，但沒有寫出結論（跳不跳、定案順序）。

**完全沒動到的**：里程條放大；直式盤面與 Logo 的垂直位置、角色預留區、FG 結算卡車手與計數牌分開；FG／SFG 左下伸進下注列的旗子（場景物件要改就改 `new-games/hairpin-heat/qa/1123c/tools/build_scene_layout.py` 再產 `sceneLayout.json`，不要手改 json）；沒用到的舊素材引用清單；所有 QA（`qa/1123d/tools/` 是空的，對決／衝線的量時與連續格工具要從 `qa/1123b/tools/`、`qa/1123c/tools/` 改出來）；`HANDOFF.md` 1123D 節、`design/INTERIM.md`、`/Users/stone/stake-engine/docs/handoff/hairpin_heat.md`。

## 做法上的要求（這次加的）

1. **第一步**：`run_svelte_check`、`check_sprite_keys`、`check_assets_exist`，把現在的樹修到能編譯、能開，再往下。
2. **邊做邊留紀錄**：一開工就在 `HANDOFF.md` 開「1123D」一節，每做完一段（編譯過、對決、衝線、方格旗、版面、QA）就更新一次，截圖與總覽隨做隨存 `qa/1123d/`。上一輪就是因為什麼都沒寫下來，斷掉後全部要重查。
3. **賽車回歸**：`CarRun`、`carTimeline` 動過 → 用 `qa/1123b/tools/car_cdp.mjs`、`check_logs.mjs` 與 `design/check_car_timeline.mjs` 重跑，和 1123C 的數字比（開 4 格 2.75 s／turbo 1.71；兩台 carReel→winInfo 3.78／2.66；開 1 格 2.35／1.46）。要含 `baseCar1`（一格路面：牌和 WILD 字都讀得到）、`baseCarBigMult`（≥50× 牌寬 ≤ 格寬 0.96），以及天然 W 在鋪好的路旁邊那一對（同一條路、沒有兩層路緣）。
4. **額外一轉只在超級免費遊戲裡**：`superSlash2` 是唯一真的跑到 `SlashReel` 的本，一定要跑、一般與 turbo、桌機與直式。超級免費的車手是女車手 → 衝線的是**藍車**（照簡報「FG／SFG 用藍車」）；寫明你畫的是哪一台。1123B 發現 FG 裡 turbo 好像沒作用：量出來一般＝turbo 就照實寫，不要追。
5. **對決**：紅贏、藍贏各至少一本、輸贏結局都要有；哪一方是紅車、哪一方是藍車（對應事件的哪個欄位）寫進 `HANDOFF`。`devBooks.json` 裡沒有的情況照 `math-sdk/games/hairpin_heat/design/make_dev_books.py` 的做法從已發布牌本找；找不到寫沒驗。
6. **不變的限制**：簡報的禁區全部照舊；不改 `flag/flag_timeline.json`（定案順序寫進回報）；不改文案（那是 1123E）。
7. **伺服器與記憶體**（這台 Mac 8 GB）：dev server 用 launch 設定 `hairpinheat-dev`（`preview_start`），不要用 Bash 開；一次只開一個 headless Chrome；Browser 窗格開著時不要停在遊戲頁（不要兩個瀏覽器同時跑遊戲）；不要同時跑別的吃記憶體的工作。做完把 dev server 和 headless Chrome 都關掉。

回報照原簡報（繁體中文、700 字內），另外附：每個「寫了沒跑過」的項目最後是保留、修正還是重寫。
