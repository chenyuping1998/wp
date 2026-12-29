# 1206 下注列重排（相撲猴版型）— 前端簡報

## 為什麼

Hairpin Heat 第三次退件（2026-12-06，審的是 front v13／math v3）：**Poor bet UI bar**＋Low quality assets，沒有評語。
12-03 已經把下注列換成烤漆儀表板（`hud/bar_plate.png` 等），但版型和字級沒動，又被點一次。
標籤的定義是「不清楚、難用、不是預期的操作方式」。診斷圖：`new-games/hairpin-heat/qa/review-1206/診斷_1206.jpg`。

現況量到的（上傳包，1000×452 手機橫式）：BALANCE 標籤字高約 6 px、上下鍵約 16×15 px、auto／turbo 約 23 px；
平常不顯示 WIN；BALANCE 和 BET 中間空一大段；兩端斜槽螺絲像按鈕；買入鈕只有方格旗、沒寫 BUY BONUS。

**Stone 12-06 選：照相撲猴（12-03 過審）重排。** 目標畫面：`new-games/hairpin-heat/qa/review-1206/pkg_sumo/`
（1000x452_base.png、1280x720_base.png、390x844_base.png）。相撲猴的程式在 `wp-banandit/apps/SumoMonkey`（共用
`components-ui-pixi` 的 `barCellPlates`），**只看它的版型，不要搬它的共用包**。

## 範圍（一定要守）

- 只改 `wp-bounty/apps/HairpinHeat`。同一棵樹的 Bounty Blade 已上線，**`wp-bounty/packages/` 一個字都不能動**。
- 你的檔案：`src/components/ui/MummyBar.svelte`、`src/components/ui/mummyBarGeometry.ts`，以及因為版型改變必須跟著改的
  （`game/barFootprint.svelte.ts`、`stateGame` 的 landscapeFit／barHeight、Cast 的 soles keep-out、`game/assetsBounty.ts` 加新鍵）。
- **不要動**：`Modals.svelte` 與各 Modal 的 CSS、購買視窗、開場頁、盤框、`hud/` 裡的舊圖、`static/assets/sprites/hairpinHeat/hud_1206/` 裡的圖檔內容
  （主線 Claude 同時在做那些，會覆寫 `hud_1206/*.png` 和 `hud_1206/slices.json`）。
- 不打包、不跑 ship／preflight、不上傳、不 commit。

## 美術：一律經 `hud_1206/` 與 `slices.json`

新美術（Codex 生圖、主線切圖）還沒到；`hud_1206/` 現在放的是舊圖的**佔位副本**。請在 `assetsBounty.ts` 加這些鍵並只用它們：

| 鍵 | 檔案 | 用途 |
|---|---|---|
| `hhBarConsole` | `hud_1206/bar_console.png` | 整條底板，九宮格（`NineSlice`，邊距讀 `slices.json` 的 `bar_console`） |
| `hhReadoutPlate` | `hud_1206/readout_plate.png` | BALANCE／WIN／BET 三塊讀數牌，九宮格；字只能放在 `field` 內 |
| `hhRoundBtn`／`hhRoundBtnLit` | `hud_1206/round_btn(_lit).png` | 選單、−、＋、自動轉、加速；hover／按下換亮版；圖示放在 `face` 半徑內 |
| `hhSpinBtn`／`hhSpinBtnLit` | `hud_1206/spin_btn(_lit).png` | 轉動鈕；箭頭圖示與自動轉次數放在 `face` 內 |
| `hhBuyBtn`／`hhBuyBtnLit` | `hud_1206/buy_btn(_lit).png` | 買入鈕；**遊戲在 `label` 帶寫 BUY BONUS（玩家語言）**；`drawsIcon` 為 true 時才另畫方格旗（新圖自帶賽車，會是 false） |

`slices.json` 用 `import` 讀（建置時帶進來）。主線換圖時只會改 PNG 和這個 JSON，你的程式不用再改。

## 版型

### 橫式（WIDE；group 單位、1920×1080 設計框；整組佔地和現在一樣，照樣做 keep-out fit）

左到右：**BUY BONUS 鈕** ｜ 底板內：**選單鈕** ｜ **BALANCE 牌** ｜ **WIN 牌** ｜ **− 鈕** ｜ **BET 牌** ｜ **＋ 鈕** ｜ **SPIN** ｜ **自動轉**、**加速**。

- 三塊讀數牌：上面一行小標籤（BALANCE／WIN／BET，玩家語言）、下面一行金額，**整組在牌內置中**。字比現在大很多（目標見驗收）。
- **WIN 牌一直在**：沒中獎時顯示 0（沿用 `winText` 的格式規則：中獎最多四位小數，`WIN_MAX_FRACTION_DIGITS`），中獎計數時牌換亮的樣子或字變色（不要用程式畫框，用 tint／亮版）。
- − ／＋ 是兩顆圓鈕，夾在 BET 牌兩側，取代現在的上下鍵；規則沿用現在的 stepper（到頂／到底變灰、FG 中不能按）。
- 點 BET 牌仍打開押注清單（`InlineBetMenu`）。
- 不要再有兩端螺絲（舊底板圖才有；佔位期間可以接受，新圖沒有）。
- 起點數字（可自行調，以驗收數字為準）：底板高約 142、讀數牌高約 104、BALANCE 約 250 寬、WIN 約 230、BET 約 190、小圓鈕直徑約 68、SPIN 半徑 96。

### 直式（PORTRAIT；照相撲猴 390×844）

由上到下：**WIN 牌**（置中）→ **控制列**：選單、自動轉、−、**SPIN**、＋、加速，旁邊一顆小的 **BUY BONUS** → **BALANCE 牌**、**BET 牌**（並排或上下兩塊，看哪個字大）。
不可壓到人物（直式人物站在盤面下方）；壓到就把人物上移或縮小前先回報我。

### 一定要保留的行為（MummyBar 開頭註解與 house-rules D2 第 1–11 條都在）

點擊攔截層常駐、hover 讓控制項自己亮（不反灰）、餘額不足仍可按 SPIN 並提示、自動轉的局數面板（含 ∞、Shift+A 導向）、加速、選單面板（音量滑桿）、
SPIN 在轉動中按＝加速剩下的、**重播**（`bareReplay`／`stateReplay.summary` 六列；pop-out S 的側邊面板）、**長金額**（Engine [219]：MX$399,400,000.00、
MX$1,000,000.00 押注，字一起縮、不溢出）、**阿拉伯文右到左**、社交模式用字、FG 中隱藏／停用買入與押注、`barFootprint` 給其他元件的數字、
空白鍵長按（space-hold）、極小視窗（`isTinyLandscape`、`TINY_TEXT`）。

## 驗收（在開發版 `hairpinheat-dev`，埠 3065；用獨立 headless Chrome，一次一個）

1. 量字和按鈕（canvas px，用 pixi bounds 量，不要目測）：

| 尺寸 | 標籤字高 | 金額字高 | 每顆圓鈕直徑 |
|---|---|---|---|
| 1920×1080 | ≥ 16 | ≥ 30 | ≥ 64 |
| 1000×452 | ≥ 8 | ≥ 13 | ≥ 30 |
| 390×844 | ≥ 9 | ≥ 15 | ≥ 40 |

2. 尺寸：1920×1080、1440×900、1280×720、1000×452、400×225（pop-out S）、390×844、425×812、320×568。
3. 狀態：待機、中獎計數中、FG（買入／押注消失後不留孤零零的控制項）、自動轉進行中、重播、選單開、押注清單開、自動轉面板開、hover／按下。
4. 長金額 MX$、阿拉伯文、德文／芬蘭文（長字）各看一次。
5. 工具：`new-games/hairpin-heat/qa/review-1203/qa_tools/`（`selfcheck.mjs` 的 center／amounts／replay／sizes、`hover.mjs`）；文字置中 0 偏移。
6. 不壓盤框墨線、不壓人物腳底（keep-out 照舊）。

## 回報

改前改後並排圖（1920×1080、1000×452、390×844 各一張，放 `new-games/hairpin-heat/qa/review-1206/bar/`）、上面那張量測表、改了哪些檔、
沒做到或沒驗的事。寫進 app `HANDOFF.md` 新的一節「1206 下注列重排」。開過的伺服器和瀏覽器用完關掉。
