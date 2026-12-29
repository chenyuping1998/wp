# Starboard Sweetheart — 過渡資產清單

在正式美術、音效、文案到位之前暫時頂著用的東西，一項一行。**送審前這份清單必須是空的**（house-rules；Turf War 的「暫時」轉場撐了三週、17 個發布版本）。
還是來源遊戲內容的東西記在 INHERITED.md，不記在這裡；來源的圖換成這款的灰版佔位圖時，才從 INHERITED.md 移到這裡。

| 項目 | 檔案 | 頂替什麼 | 何時拿掉 |
|---|---|---|---|

（12-06 清空。）

## 已拿掉的（紀錄）

- ~~FREE GAME 與 BONUS 香檳塔的特色演出還沒有逐格招牌動作~~：12-06 Stone 決定「只畫香檳塔」——香檳塔倒酒（酒瓶飛入、一層層溢下、瓶子抬走）與倒塌（每個杯子傾倒、酒從低的杯緣灑出）改逐格 8 張（`src/game/towerFrames.ts`、`static/assets/towerFrames/`，製作 `new-games/yacht-party/art/2026-12-06-tower-frames/`）；聚光燈掃台、煙火、收線框是光束、粒子和框，維持第 B 批手繪零件＋程式動作（Stone 同日選定）。桌機、直式＋turbo 實機逐格看過：`new-games/yacht-party/qa/2026-12-06-tower/`。
- ~~符號沒有逐格動作~~：12-06 H1–H4、F（五階各自的圖）、W、S1、S2 的逐格已上（check_symbol_idle：13 個動作、72 張逐格、一個動作 800 ms）（`symbolFrameAct.ts` FRAME_SYMBOLS、`static/assets/symbolFrames/`，製作 `new-games/yacht-party/art/2026-12-06-symbol-frames/`）；check_symbol_idle OK，打包版逐格紀錄（actlog）見上傳前檢查。
