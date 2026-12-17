# 前端簡報 1123D：對決＝兩台車並排對飆、額外一轉＝衝過終點線，加上 1123C 留下的版面問題

1123C 把畫面換成 Hairpin Heat 了（`HANDOFF.md`「1123C」一節），對決整輪與額外一轉整輪目前是佔位。這一輪把這兩段做成真正的演出，並修 1123C 回報的版面問題。**文案與 16 語規則仍然不在這輪**（機制英文名還沒定）。

## 先讀

- `HANDOFF.md`（1123A／B／C 三節與最後一節「Claude 看過 1123C 之後」）、`design/INTERIM.md`。
- 規格：`/Users/stone/stake-engine/new-games/hairpin-heat/SPEC.md` 第 1、2、3 節（對決與額外一轉的規則、時間）；對決版面示意 `/Users/stone/stake-engine/new-games/hairpin-heat/design/duel_layout_options.png`（Stone 選 A：並排對飆）。
- 來源怎麼演：`apps/BountyBlade/src/components/DuelReel.svelte`、`SlashReel.svelte`（只讀；事件與時間軸要保留，換掉的是畫面內容）。
- 素材：`static/assets/sprites/hairpinHeat/` 的 `car/`（紅車 `car_*`、藍車 `rival_*`，各有 `*_launch`、`*_drive` 圖集與 `*_timeline.json`、`*_rest.png`）、`flag/`（`flag_wave` 圖集＋`flag_timeline.json`）、`finish/`（`banner.png`、`line.png`、`grid_slot.png`）、`fx/`（煙、胎煙、火花、`skid_*` 胎痕、`streak_*` 速度線、彩帶紙花）、`hud/multiplier_plate_0..2.png`。素材長相：`/Users/stone/stake-engine/new-games/hairpin-heat/art/export-1123/compare_*.jpg`、`flag_anchor.jpg`。

## 禁區（和 1123C 一樣）

不動 `apps/BountyBlade/`、`packages/`、`math-sdk/`、`upload/`、`static/assets/sprites/hairpinHeat/` 裡的圖（要改圖寫進回報）。不 commit、不 push、不跑 `pnpm build`、不動 `design/ship.sh`。事件格式、結算、`carReel` 的節奏都不改。一次只開一個 dev server、一個 headless Chrome，用完關掉（1123C 回報說 Browser 窗格和 headless 同時開著，這次不要）。另一個代理在做角色骨架，不要動 `new-games/hairpin-heat/art/2026-11-23-side-cast/`。

## 要做的

### 1. 對決整輪（`DuelReel.svelte`）：紅車藍車並排對飆

該輪鋪成整條路面（`road_tile` 上下相接），紅車在左半、藍車在右半，各約半輪寬，車頭朝玩家（和賽車同一個視角）。用現有對決事件的時間軸（`duelReel`／`duelProgress`／`duelSpin`，不改時刻），把「兩人對峙 → 出招 → 一方倒下 → 贏家倍數留在輪上」換成：

1. **進場**：兩台車從輪頂開進來停在起跑格（`finish/grid_slot.png` 畫在路面上），起步圖集前幾張原地蓄力（車身下壓、胎煙 `burnout`，一般混合）。
2. **對飆**：兩台用 `*_drive` 循環，路面往上捲（車是定點、路在動），兩台一前一後交替領先（上下位移差約 0.3–0.5 格），加 `streak_*` 速度線。每台車頭上方掛自己的倍數牌（`multiplier_plate_*`，數字程式排）。
3. **分勝負**：照事件裡的贏家，贏的那台加速衝出輪底（或衝到最前），輸的那台打滑（左右擺、`skid_*` 胎痕、一大團煙）往後退出輪頂。方格旗在這一刻揮（見 3）。
4. **結果**：贏家的倍數牌砸在輪中央、路面留著當整輪 WILD（和賽車鋪的路同一種），然後畫線。輸贏兩種結局、紅贏藍贏都要對（顏色＝事件的哪一方，寫在 `HANDOFF`）。

每台車同一時間只有四個輪胎的那幾張圖可用——兩套圖集都驗過，直接照 `*_timeline.json` 的順序播，不要自己重排。車的錨點與比例照 `CarRun.svelte` 的做法（地面線錨點、同一比例），並排時縮到約半輪寬。

### 2. 額外一轉整輪（`SlashReel.svelte`）：賽車衝過終點線

里程條集滿（十格）後的額外一轉：該輪鋪路面，`finish/banner.png` 橫在輪頂、`finish/line.png` 方格線畫在路面上（約在輪高 1/3 處），紅車（MG）或藍車（FG／SFG，照目前場景的車手）由上往下用起步→行駛圖集衝過終點線出輪底；過線那一刻：方格旗揮、彩帶紙花（`streamer_*`、`confetti_*`）噴、倍數牌砸下。時間照現有 `SlashReel` 的事件時刻。

### 3. 方格旗

`flag/flag_timeline.json` 的順序**還沒實際播過**：先用步進時鐘把 11 步逐張截下來看（布從旗桿上方翻到下方那兩步會不會跳）；跳就改順序或拿掉該步，改完把定案順序寫回回報（不要改 json，我來改）。每張圖的前臂和旗桿下端是被畫布邊切直的：**手臂要從盤框後面伸出來**（旗子在盤框左上或右上外側，裁切邊藏在盤框後面或畫面邊緣），不能浮在半空。旗子不可壓到盤面格子、Logo、下注列。

### 4. 1123C 留下的版面問題

- **一格路面上的倍數牌蓋住 WILD 字的下半**（`qa/1123c/desktop/baseCarTwo0_08.jpg`）：一格時把 WILD 字往上移、牌放下三分之一，兩者都要讀得到；50× 以上的牌比一格寬：牌寬上限＝格寬的 0.96，數字跟著縮（最暗那階仍要讀得出來）。
- **里程條在 1440 寬只有約 190 px**：放大到十格每格看得清（建議寬 ≥ 盤寬的 40%），位置不可壓盤面與計數牌。
- **直式（390×844）盤面下方一大片空柏油**：角色之後會站在那裡（橫式站右側、直式站盤面下方），這輪先把盤面與 Logo 的垂直位置照 Bounty Blade 直式的比例放好，留出角色的位置並在 `HANDOFF` 寫明預留範圍。FG 結算卡的車手貼著計數牌：分開。
- **FG／SFG 左下的旗子有一角在下注列後面**：移開或縮小。
- **聽牌與得分預告的紅白路緣**：改成舊金＋米白（紅色只留給賽車本身的預兆）。
- `amount_plate.png` 是 WIN／金額讀數後面的牌（Bounty 沒有對應），用不上就不用，寫進 `INTERIM`。`scene/mg/wave_*`（只有手臂）不要放。
- **清掉沒用到的舊素材登記與檔案引用**：`static/assets/sprites/bountyBlade/` 我已經刪了（和 BountyBlade app 裡的原檔逐檔相同）。`static/assets/` 底下還有 `cast43/`、`castSpine43/`、`sprites/wildAlchemy*`、`sprites/coin`、`audio/`：列出每個資料夾還被 `src` 哪裡引用（`castRig43.ts` 還指著 `cast43`），沒被引用的寫進回報（我來刪），不要自己刪。

## 驗

- 桌機 1440×900 與直式 390×844：`baseDuelShown`（輸贏各一、紅贏藍贏各一——`src/dev/devBooks.json` 沒有的情況用 `math-sdk/games/hairpin_heat/design/make_dev_books.py` 的做法找牌本，找不到就寫沒驗）、`superSlash1/2`（里程條集滿 → 額外一轉）、`baseCar4`、`baseCarTwo`、`baseCarBigMult`；一般與 turbo。
- 用 `qa/1123b/tools/` 的步進時鐘把對決與衝線各拍一張連續格總覽（每 2/60 s 一格），自己逐格看：車有沒有跳、兩台有沒有重疊穿過、路面捲動有沒有接縫、倍數牌有沒有蓋到車、方格旗的手臂有沒有浮空。`carReel` 的時間重量一次，確認沒變。
- console／網路 0 錯誤、`run_svelte_check`、`check_sprite_keys`。
- 截圖與總覽放 `/Users/stone/stake-engine/new-games/hairpin-heat/qa/1123d/`。

## 回報（繁體中文，700 字內）＋更新 `HANDOFF.md`「1123D」一節、`design/INTERIM.md`

做了哪些、沒做與原因、對決與衝線各段實測秒數（一般／turbo，和 Bounty 原本的比）、自己逐格看到的問題（畫面與位置）、方格旗定案順序、需要改圖的項目、沒被引用的舊素材清單。沒驗的照實寫。
