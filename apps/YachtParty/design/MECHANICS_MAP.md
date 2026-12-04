# Starboard Sweetheart — 機制對照：哪些從 Tunnel Teller 改、哪些要新寫

2026-12-04，step 1。事件格式以 `new-games/yacht-party/EVENTS.md` 為準（改那份要同時改數學與前端）；節奏以 SPEC §2 為準（照參考遊戲的原值）。
FREE GAME 的收集表演參考 `apps/PicklePanic`（它的 WILD 收集與等級表），只讀不改。

## 0. 先知道的兩件事

1. **這個 app 沒對應的事件不會卡住，會被跳過。** `src/game/utils.ts` `playBookEvent`：找不到 handler 就 `console.error('Missing bookEventHandler for:')` 然後跳過。所以拿新數學的 book 放進現在的 handler，畫面會跟贏分對不起來，但不會停。`design/check_book_events.mjs` 在數學出來後會逐一點名缺的。
2. **FREE GAME 和 BONUS 的 reveal 都是 `gameType: "freegame"`**（EVENTS.md），只能靠前一個 `freeSpinTrigger.bonusType`（FREE／BONUS）分辨；BONUS 的盤面是 5×4（第 4 列是 BOOTH）。來源的寫法是「所有 freegame reveal 都進 `bonusRound()`」「freegame 的 winInfo 就是 BONUS 結算」（`bookEventHandlerMap.ts` reveal／winInfo），這兩處都要改成先看是哪一種特色。續局（`createBonusSnapshot`）也要從事件裡的 `freeSpinTrigger` 判斷。

## 1. 事件對照（EVENTS.md 的 22 種）

| 事件 | 來源有沒有 | 怎麼處理 |
|---|---|---|
| `reveal`（一般遊戲） | 有 | 改：補墊格、轉輪、預告慢停都留；炸藥光暈改成「同一種 SC 兩個」的光暈（分 S1／S2） |
| `reveal`（FREE GAME，5×3，F 帶倍數） | 沒有（同名但會被送進 BONUS） | 新分支：走一般 5×3 轉輪，F 畫成女生＋回應牌與數字 |
| `reveal`（BONUS，5×4） | 有（6×5 金庫盤） | 改：`bonusRound()`／`applyBonusReveal()` 改成 3 列座位＋包廂列，拿掉上排滑入滑出 |
| `scatterRespin` | 沒有 | 新：見 §2 |
| `cardHook` | 沒有（近似 `cloverKey`） | 改寫自 `cloverKey`：見 §3 |
| `winInfo`（一般遊戲，每一盤都可能有） | 有 | 改：來源一手只播一次線獎；這款每次重轉後都有，WIN 要逐盤累加；拿掉礦石獎 |
| `winInfo`（FREE GAME：線獎＋收集一筆 `meta.wildCollect`） | 沒有（會被當成 BONUS 結算） | 新分支：線獎照一般遊戲播，收集那筆不重播（已在 `wildCollect` 演過），只更新金額 |
| `winInfo`（BONUS 結算：每間包廂一筆 `meta.bonusCell`） | 有 | 留：來源的結算流程（停一下 → 白閃 → 大獎或淡出） |
| `setWin` | 有 | 留；但 SPEC §1.3「FREE GAME 結束不播大獎」和 EVENTS.md FG 結尾的 `setWin {winLevel}` 要先講定怎麼演 |
| `setTotalWin` | 有 | 留 |
| `finalWin` | 有 | 留 |
| `wincap` | 有 | 改：橫幅留；20,000× 之後的局不演（數學已停）；FG 也要能結束在這裡 |
| `freeSpinTrigger` | 有（只進 BONUS） | 改：依 `bonusType` 分兩條：FREE → SC 變粉紅氣球 → 氣球選獎；BONUS → 金色門票 → 面板 → 走進包廂。面板、自動開始、轉場的程式留 |
| `balloonPick` | 沒有 | 新：見 §4 |
| `freeSpinRetrigger` | 沒有 | 新（小）：只更新局數顯示（氣球的 +2 局） |
| `levelUp` | 沒有 | 改寫自 PicklePanic `banditMeter`：見 §5 |
| `updateFreeSpin` | 沒有 | 照 PicklePanic `updateFreeSpin`＋`FreeSpinCounter.svelte` |
| `reelIn` | 沒有 | 新：見 §5 |
| `spotlight` | 沒有 | 新：見 §6 |
| `fireworks` | 沒有 | 新：見 §6 |
| `wildCollect` | 沒有 | 改寫自 PicklePanic `collect`＋`BanditCollect.svelte`：見 §5 |
| `freeSpinEnd` | 有（BONUS 結算面板） | 改：FREE GAME 要自己的結算面板（CONGRATULATIONS／金額／IN N FREE SPINS）與回港轉場；BONUS 留來源流程 |
| `bonusRespins` | 有 | 改：payload 只有 `respins`（沒有 `totalMultiplier`）；開局先減 1、落座後回到 4 的判斷照來源 `roundStartPending` |
| `seatDrop` | 有（來源叫 `bonusDrop`） | 改：女生直接帶牌與數字落座（沒有上排把倍數「給」下來那一拍）；牌的外觀分 4 級 |
| `champagneTower` | 沒有 | 新：見 §7 |
| `boothCollect` | 沒有（近似 `bonusVault` collect） | 改寫自 `bonusVault`：見 §7 |

來源有、這款不會出的 handler（之後刪，連同型別與 `check_book_events` 的 action 檢查）：`coinReveal`、`potMultiplier`、`cloverKey`（內容搬去 `cardHook`）、`bonusUnlock`、`bonusCollect`、`bonusCollector`、`bonusVault`（內容搬去 `boothCollect`）。`createBonusSnapshot`（前端自己的續局事件）留，但改成 FREE GAME 與 BONUS 都能重建。

## 2. 兩種 SC 的重轉（SC 往下移一列）

- **可以改的**：一般遊戲 `reveal` 的轉輪流程；炸藥光暈 `stateGame.glow`；預告慢停 `stateGame.teaseReels`＋`TeaseColumns.svelte`＋`Sound.svelte` 的低通；角色「沒中」聳肩。
- **要新寫的**：
  - 共用轉輪 `packages/utils-slots` 只能整輪轉，沒有「一格不動、同輪其他格重轉」。成對的 SC 那一輪，SC 要往下移、同輪另外兩格要重轉。最近的現成做法是來源 BONUS 盤的單格轉動（`fx.bonusSpin` 的 `cells`／`stops`，`BonusBoard.svelte` 約 80 行），可以搬到一般盤面當覆蓋層。不能改共用 package。
  - SC 往下移一列的動作（1.0 s，照參考遊戲）。
  - 每一盤之間的節奏（SPEC §2.1：重轉 1 次沒贏 9.53 s 等）。
  - 判斷「這個 reveal 是重轉」：前一個事件是 `scatterRespin`。不在 `moves` 裡的 SC 留在原位、不轉。

## 3. 預告慢停、名片（`cardHook`）

- **預告慢停**：來源已經照 `reveal.anticipation` 做了（`teaseReels`、慢停、整輪光、低通、turbo 0.7 倍保留）。要改的是：分 S1／S2 兩種光；慢停長度照 SPEC（2.5 s）；MG 型男「期待」循環動作。
- **名片**：來源 `cloverKey` 幾乎同形（`{reel,row,fromSymbol,toSymbol}`；兩個 SC 發光 → 從角色手上飛到目標格 → 彈出）。改成：`toSymbol` 是 S1 或 S2，只亮那一種；飛的是型男丟出的名片（`castHooks.fuseTip` 改成拿名片的手）；長度照 SPEC（垂下 1.0 s＋停 1.0 s）。
- **順序不同**：來源 `cloverKey` 在線獎之前；這款 `cardHook` 在最後一盤的 `winInfo` 之後（線獎用換之前的盤面），所以線獎先演完才丟名片。

## 4. 氣球選獎（`balloonPick`）

- **全新**；來源與 PicklePanic 都沒有點選畫面。
- 6 顆氣球，玩家點；獎項照 `prizes` 的順序翻出（點哪顆都一樣），最後一定是 `end`；10 s 沒點自動點。自動轉、重播、續局都不能卡在這裡。
- 氣球位置、翻開順序的表演亂數用 book id＋局數當種子，重播每次一樣（SPEC §1.6）。
- 之後可能接 `freeSpinRetrigger`（+2 局）、`levelUp`（LEVEL 2）。
- 可沿用：來源 `BonusPanel.svelte` 的 START 與倒數自動開始、`PressToContinue.svelte`。

## 5. FREE GAME：收集的型男與等級表

- **局數**：PicklePanic `updateFreeSpin` handler＋`FreeSpinCounter.svelte`。
- **收集（`wildCollect`）**：PicklePanic `collect` handler 與 `BanditCollect.svelte` 是最接近的：收集者頭上掛總數牌、每個值錢的格子錯開飛過去、由小到大、最大的最後到、到的時候盤框震一下、最後蓋倍數章。要改的：
  - 這款是「Σ 倍數 × 等級倍數 × 型男數」，PicklePanic 是每個收集者各收一次；畫面要讓 ×等級、×型男數看得出來。
  - 每位約 1.2 s（照參考遊戲）；第 4 級（鑽戒盒）出現時全場暗、聚光燈、停 0.6 s 再收（SPEC §0）。turbo 保留 0.6–0.8 倍。
  - 飛的方式：釣線勾走回應牌（不是拋物線丟過去）；女生留在原地舉杯／揮手。
  - **最後落在 `wildCollect.win`（數學的值），不是表演時加出來的數字**。來源 `bonusCollector` collect 就是這個寫法（先跑 `steps`，最後 `setCell` 用數學的 `multiplier`）。
  - 金額：PicklePanic 在 `collect` 裡把金額加進 WIN；這款 `wildCollect` 後面還有 `winInfo`（含收集那筆）和 `setTotalWin`，只能在一個地方加，不要加兩次。
- **等級表（`levelUp`）**：PicklePanic `banditMeter` handler＋`BanditMeter.svelte`（格子填滿、升級演出、角色動作）。改成：左側等級表 0／4／8／12 個型男 → ×1／×2／×3／×10；分級 ×2 小、×3 中、×10 全螢幕震＋停頓；FG 女船長開香檳。payload 只有 `{wilds, multiplier}`，比 PicklePanic 簡單；每局落下的型男數要從 reveal／`reelIn` 自己數來顯示，但以事件的 `wilds` 為準。
- **鉤子（`reelIn`）**：全新。型男從船上甩竿，把一整輪換成 `toSymbols` 的 3 格（裡面有型男，F 帶倍數）。可沿用 `cloverKey` 的「角色手上飛出 → 落到格子」與 `kick()` 震動；整輪換掉的動作要新寫。
- **FG 背景、角色、轉場**：遊艇出港（進）、滿載回港（出），全新。

## 6. 探照燈（`spotlight`）與煙火秀（`fireworks`）

- **全新**；兩招出手前型男格先亮 0.3 s（預兆）。
- 格子翻成「拿牌的女生」：可沿用來源礦石翻面（`coinReveal` 的 `flippedAt` 與 `Symbol.svelte` 的翻面插值）。
- 探照燈：掃描約 4.45 s、每格翻出 0.2 s（照參考遊戲）；掃描路線用種子決定。
- 煙火秀：約 3.81 s，在甲板**上空**炸開（不朝人），火花落到的 3–6 格翻出；粒子可沿用 `bigWinFx.ts` 的噴泉與 `stateFx` 的 `fly()`／`burst()`。
- 都在 `wildCollect` 之前；同一局最多一個特殊事件；線獎與收集都用特殊事件之後的盤面。

## 7. BONUS：座位＋包廂（落座、香檳塔、收桌）

- **進場**：來源 `freeSpinTrigger` → 面板 → 轉場 → `BonusBoard` 的流程留，面板文案與轉場（走進包廂）換。
- **盤面**：`BonusBoard.svelte` 改成 5 輪 × 3 座位＋每輪一間包廂（來源是上排＋4 列＋金庫列，金庫列的位置正好對應包廂列）。空座位的單格轉動與逐輪停（`fx.bonusSpin`）、`applyBonusReveal` 以 reveal 為準的做法都留。
- **`seatDrop`**（來源 `bonusDrop`）：落座的程式留；拿掉上排把倍數「給」下來的那一拍（`giveMultipliers`），牌直接帶數字。牌的外觀分 4 級（1–2／3–5／8–10／20–50）。
- **`champagneTower`（香檳塔）**：全新。倒向某一輪：成功時該輪的牌與包廂 ×2（用事件給的 ×2 之後的值），停 0.5 s；失敗也演 0.5 s（照參考遊戲）。
- **`boothCollect`（收桌）**：改寫自來源 `bonusVault` collect（格子的牌一張張飛進下方那一格、數字從 `countFrom` 滾到 `countTo`、最後落在數學的值）；三人舉杯離座、座位清空可用來源 `bonusCollect` 飛走時 `setCell(EMPTY)` 的寫法。包廂總和以事件的 `booth` 為準。
- **結算**：每間有分的包廂一筆 `winInfo`（`meta.bonusCell`）→ 來源的結算流程。座位上剩的不算。
- **續局**：`createBonusSnapshot` 改成重建 5×4 盤與包廂值。

## 8. 模式與下注列

- **EXTRA BET ×1.5（`ante`）**：共用狀態支援 `type: 'activate'` 的模式；下注列 `MummyBar.svelte` 已經會在購買格上顯示 ON、點一下關掉（約 106、226、452 行），但**沒有打開它的入口**。要在購買選單加一個 EXTRA BET 項目（或另做開關），`betModeMeta.ts` 加 `ANTE`（activate，cost 1.5）。押注顯示 ×1.5，贏分與大獎門檻照 1 倍。
- **購買**：`ModalBuyBonus.svelte`／`ModalBuyBonusConfirm.svelte` 改成買 FREE GAME、買 BONUS 兩項（價格等數學）。
- **大獎**：`winLevelMap.ts` 與 `BigWin.svelte` 的四級留（SPEC §2.5），美術換。

## 9. 共通

- 表演亂數（氣球位置、探照燈路線、同級牌被收的順序）全部用 book id＋局數當種子；來源墊格用 `Math.random()`，那個不影響結果，可以留。
- 每加一個事件：`typesBookEvent.ts` 的型別與 `BOOK_EVENT_TYPES`、handler、devBooks 一起改（`check_book_events.mjs` 會比）。
- 數字（線數、盤面、倍數範圍、局數表、最高贏分）一律從 `config` 讀，不打在字串裡。
