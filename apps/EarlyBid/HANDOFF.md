# Sold to the Swan — 交接

平台狀態、版本看 `upload/SoldToTheSwan/README.md`（正本）；規格看 `new-games/early-bid/SPEC.md`（正本）；數學看 `new-games/early-bid/MATH_REPORT.md`。這份只寫「接手的人會踩到的事」。

## 位置

| 什麼 | 在哪 |
|---|---|
| 前端 | `wp-earlybid/apps/EarlyBid`（本機分支 `early-bid`，沒有提交、沒有推；`wp` 是公開庫） |
| 數學 | `math-sdk/games/early_bid`；`design/check_books.py` 會讀 `new-games/early-bid/math-proto/{swan.cpp,params.json}`，這兩個檔不能刪 |
| 圖的來源和製程 | `new-games/early-bid/art/`（`tools/` 是拆圖、組圖程式；交件在 `2026-12-23-*/`） |
| 骨架 | `new-games/early-bid/art/cast/`，遊戲用的由 `design/build_game_cast.py` 產 |
| 聲音 | `new-games/early-bid/audio/`（`generate_audio.py` 全部自己合成；`design/sync_audio.py` 搬進遊戲） |
| 文案 16 語 | 規則和說明：`new-games/early-bid/i18n/*.json` → `design/sync_copy.py`；其餘 `src/game/i18nText.ts`、`rulesCommon.ts` |

## 改東西的順序

- 換圖：照 `new-games/early-bid/ASSET_SLOTS.md` 的檔名和像素 → `design/slots/build_slots.py registry doc check` → `art/tools/squeeze.py`（無損轉 q92，臉和字太糊的自動保留原檔）。
- 改座位的鳥：`build_birds.py` → `swan_patch.py` → `bird_skirt.py`，三支要照順序全跑。
- 天鵝特寫（v4）：`SwanCloseUp.svelte` 用座位 1 的同一套座標放大 3 倍；多清醒由 `seatShow.wake` 一個數字決定（`swanWake.ts`：0–1 睡、4 醒、5 舉牌）。改天鵝座位圖後要重跑 `new-games/early-bid/art/2026-12-24-swan-closeup/{poses.py,pose_warp.py --game}`。
- 圖騰換圖的變形補間（v4）：改 `symbols/acts/*` 後要重跑 `new-games/early-bid/art/2026-12-24-flow-warp/tools/flow_mesh.py --game`，不然舊網格會把新圖拉歪。
- `WarpSprite.svelte` 每種網格尺寸只留一份、換的時候設 `structureDidChange`：不可以改回「換一次建一次、舊的馬上銷毀」，pixi 的 MeshPipe 只比長度，會畫到已銷毀的網格（天鵝碎成條，12-24 實際發生）。
- 開場卡（`IntroFeatures.svelte`）裡會一直動的東西只能動 `transform`／`opacity`，外框不用 `filter`：WebKit 每格重畫整張卡，載入會從 9 秒內變 36 秒。
- 整張桌子的震動在 `boardKnock.svelte.ts`：BoardFrame 算、BoardContainer 跟著動。落槌從左邊進來，因為角色站右邊、同一瞬間也在敲。
- 改骨架或 `CastRig.svelte`：A16 的動畫複查會過期，要重跑 `qc-hub/claude-review/pipeline.py after-render sold-to-the-swan`（約 US$1.3）。
- 測試：`design/qa_tools/play.mjs`（播一局並和 book 對）、`flows.mjs`（六種操作情境）、`boot.mjs`（慢網路、斷線、登入失敗）、`matrix.py`（全部情境 × 六個尺寸）。
- 打包：`static/build-version.txt` 要以 `SoldToTheSwan ` 開頭 → `design/ship.sh`（只改前端加 `--front`）→ `verify_package.py`。

## 人物和背景（Stone 12-23）

兩隻主持人都是白鳥。`src/components/Background.svelte` 的 `CALM` 把每個場景往中間色壓，`src/components/BigWinFx.svelte` 的 `SHADE` 對每一級大獎做同一件事，商店圖在 `art/tools/store.py` 的 `calm()`。加新場景或換背景時，這三處要跟著調。

- 天鵝翅根（12-26，v5）：`new-games/early-bid/art/cast/tools/root_cap.py` 在 `arms.py` 之後跑（`all.sh` 已接好）；原圖存在 `cast/swan/cut/*_open.png`。

## 贏線（12-27，v7，回應第一次退件）

- v8（12-28）：價格牌的字在畫面上會小於 4.4 px 時（`WinLines.svelte` 的 `ticketsReadable`，看金額長度和盤面實際大小），四條以下也改用一塊總額牌（`winLines.summed`）；緞帶照樣留著（`streaming` 只管五條以上）。`play.mjs` 還是預期每條一張小牌，400×225 配長金額會報 MISMATCH，那是工具沒跟上。

- 時間都在 `src/game/winLines.svelte.ts`：一個時鐘 `winLines.at`（毫秒，一般速度），每條線的 `launch`、`paidAt`、每格的 `passes`（第一次是中獎動作，之後的每次是一跳）。`WinLines.svelte` 跑時鐘、畫燕子／羽毛／價牌；`WinLinePaths.svelte`＋`WinRibbon.svelte` 在圖騰下面畫緞帶。
- 四條以內緞帶留著、各掛一張價牌；五條以上飛過就收、一塊牌子加總。價牌由 `hang()` 一起擺：壓到最少中獎格、不互疊、離自己的線近（8,920 種一到四條線的真牌本組合，29,586 張價牌裡 73 張避不開）。
- WIN 由 `winInfo` 的 `onpaid` 逐條加，最後的數字仍以 `updateTumbleWin` 為準（`play.mjs` 會對）。
- 用時鐘算影格編號時，還沒出發的線時間是負的，要先夾到 0，不然會找不存在的圖。
- 圖：`art/tools/line_win.py`；格子底色：`art/tools/cells.py`；BUY 招牌、直式控制台、讀數牌：`art/tools/bar_v7.py`（**`export_b2.py` 的 bar 或 `bar_states.py` 跑過之後要再跑這支**，新的 BUY 牌是 640×391、含頂飾）。

## 下注列狀態色和面板（12-26，v5，house-rules D12–D15）

- turbo 一階／自動轉中＝黃、二階＝紅、BUY＝孔雀藍：`new-games/early-bid/art/tools/bar_states.py` 從手繪的 round／buy 換色（BUY 牌 v7 起改由 `bar_v7.py` 產）。**跑過 `export_b2.py` 的 bar 之後要再跑這支**，不然會蓋回舊色。黃色鈕上的圖示用 `C.iconOn` 染成墨色。
- INFO、賠率表用 `Modals.svelte` 的 `.swan-book`，和 SETTINGS 同一張卡；面板最小字級是 `--swan-least`（`game/htmlKit.ts`）。

## 只有這棵樹有的共用程式修正

12-24 已移植到九款還沒上線的遊戲的**原始碼**（Hard Time、Pickle Panic、Static Shift、Tunnel Teller、Ahoy Sweetheart、Hairpin Heat、Hypno Monkey、Fishnet Fatale、Tan Lines），都還沒打包；已上線的款沒動，仍有這些毛病：

- `packages/state-shared/src/stateBet.svelte.ts`、`packages/components-ui-html/src/components/ModalBuyBonusConfirm.svelte`、`packages/utils-xstate/.../createPrimaryMachines.ts`：開著加注時買特色，特色結束後沒有回到原本的加注；下注被拒之後，下注鈕還停在特色的價格。
- `packages/components-shared/.../EnableSpaceHold.svelte`：按住空白鍵放開後，玩家原本開的加速會被關掉；地區設定禁用空白鍵時沒有照做。
- `packages/components-shared/.../Authenticate.svelte`：登入或重播請求 15 秒沒有回應就當失敗，跳出「連線問題／重新載入」（原本會一直等，開場卡點下去是黑畫面）；伺服器沒給 `jurisdiction` 或少給幾項時用預設值，不會壞掉。
- `packages/components-ui-pixi/src/turbo.ts` 和本作的 `MummyBar.svelte`：照地區設定停用加速、超級加速、自動轉、購買、中途停輪（原本只有定義，沒有人讀）。
- `packages/pixi-svelte`：`AssetsLoader` 圖抓不到會重試三次，並回報載入進度。**遊戲讀的是 `dist/`，`src/` 和 `dist/` 要一起帶。**
- `Authenticate.svelte`（12-24）：**已經結束的上一局不再帶回注額和模式**，開場回到平台給的預設注額（Engine [187]）；社交版的重播連結沒寫幣別時用 SC，不用 $。
- `packages/components-shared/.../OnHotkey.svelte`、`EnableHotkey.svelte`（12-24）：**選單或自動轉面板開著時長按空白鍵，第一下關掉面板，鍵盤自己的重複就會下注**。現在只有新按下的那一次算數。測試：`flows.mjs` 的 `heldmenu`（還原舊程式會失敗）。
- `packages/components-ui-pixi/.../EnableShortcuts.svelte`、`EnableSpaceHold.svelte`（12-24）：地區關掉購買或加速時，Shift+B、長按空白鍵也要照做（`region`）。
- 本作的 `ModalBuyBonus.svelte`（12-24）：餘額剛好等於價格時按鈕不再變灰（1.1×100 的小數誤差，`exact`）。
- `packages/rgs-requests`、`stateBet.svelte.ts`（12-24）：送出的注額和餘額比較都用整數的百萬分之一，避免 0.1×3 這種小數誤差。

## 最小視窗（400×225，Engine [195]）

`isTinyLandscape(canvas)`（橫式、高度不到 360）時，畫面有自己的排法，改版面要一起看：

- 計數牌佔滿盤面左邊的空位，退場數字改成橫排（`hudLayout.ts` 的 `tinyColumn`）。
- 自動轉、選單面板放大到下注列上方放得下為止（`MummyBar.svelte` 的 `popFor`；所有低矮橫式視窗都適用）。`design/ui_shots.json` 用座標點選單，改了選單大小要重量。
- 重播走的是載入頁（沒有開場卡）：這個視窗不畫提示卡，副標題和「PRESS ANYWHERE」放大（`LoadingScreen.svelte`、`PressToContinue.svelte`）；重播卡的字直接寫 px（`ReplayIntro.svelte`）。
- 下注列的小標題和金額字級另有一組（`mummyBarGeometry.ts` 的 `CAPTION`、`AMOUNT`），三塊牌子照「小標題多長＋金額多長」分寬度（`MummyBar.svelte` 的 `withCaptions`；金額最多讓 8%）。量法：`node design/qa_tools/bar_captions.mjs 400x225`，16 種語言＋社交版每個字的大寫高都在 5.7 px 以上（12-24；原本俄文 WIN 只有 4.6 px）。改翻譯或字級後重跑。
- 重播的六項資料佔滿整條下注列，每項一行，欄寬照字的長度分（`MummyBar.svelte` 的 `lines`、`mummyBarGeometry.ts` 的 `tiny`）。

## 購買選單的排法

四顆 BUY 要一打開就在畫面上（house-rules D9，橫式）。`ModalBuyBonus.svelte` 的樣式有三套：一般；高度 640 以下、寬度 736 以上（標題和注額同一列、圖變矮、價格一行）；高度 416 以下、寬度 624–735（橫拿的小手機，兩兩並排、卡片橫放）。改文案後要重量最長的俄文、芬蘭文、德文（`node design/qa_tools/buy_menu.mjs 1000x452,667x375 ru,fi,de`）。直式和更小的視窗是捲動清單。

## 直式手機的盤面和計數牌

- `stateGame.svelte.ts` 的 `PORTRAIT_WIN_TOP = 440` 是下注列 WIN 牌的上緣（標準單位），**改直式下注列的高度就要一起改**，不然盤面會壓到牌，或像 12-24 之前一樣在 320×568、375×667 被無謂縮小。
- RISING RESERVE 時，FREE SPINS 牌站在時鐘右邊（`hudLayout.ts` 的 `besideClock`），所有有角色帶的直式手機都走這條。

## 按鈕文字置中

我們的字型（Josefin Sans）大寫字和數字在行框裡偏高，所以面板按鈕的字往下補 `--face-drop`；中、日、韓、印地、俄文用系統字型，只補 0.45（`routes/+layout.svelte` 設定；阿拉伯文補全量）。新增按鈕時照用，用 `node design/qa_tools/panel_audit.mjs center 1280x800 <語言>` 量（`social` 是社交版限用字）；É、Ä 這類有符號的大寫會量到 1–2 px 偏差，是符號造成的。

## 開場卡

開場卡開著時，鍵盤事件在捕捉階段就攔下，不會傳到下注列（原本按空白鍵會在卡片後面下一注）。素材 20 秒沒有任何一個到，會跳連線問題；線路恢復就自己收掉繼續載。漸層字的標題要留 `padding-top: 0.4em`，不然 Ä、Ậ 上面的符號會被切掉。

## 聲音

99 個檔全部自己合成，沒有任何外來素材（`new-games/early-bid/audio/SOURCES.md`）。檔案、循環點、播放順序、音量限幅都有程式檢查；**沒有人聽過**。最值得先聽的：`bgm_base`、`bgm_sale` 疊 `bgm_sale_drive`、`sfx/swan_wake`、`sfx/swan_snore`、`sfx/gavel_strike_heavy`。

## 沒有驗的

- 真的手機（只有無頭 Chrome 模擬尺寸和記憶體）。
- 非英文的 15 種語言沒有母語者看過。
- 專利：照 `SPEC.md` 的界線做，沒有給專業人士看過。
