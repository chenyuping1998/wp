# 下注列第五版（透明玻璃）— GlassBar

2026-12-26 建立，使用者看過設計稿後定案。版面是第四版的拆分式，外觀換成透明玻璃片（方向取自競品 Trench Diver，圖示用自己的）。還沒有遊戲正式套用。

## 長相

| 位置 | 內容 |
|---|---|
| 左下 | 大塊透明買入鈕，上方小方塊選單鈕，下方 BALANCE |
| 右下 | 大塊透明旋轉鈕，右邊上下疊「自動、快轉」，下方 − BET + |
| 底部中央 | WIN（沒中獎顯示 0）；直式放在兩塊大鈕中間 |

- 兩塊大鈕上下邊往畫面中央收（透視感）；細白線＋很淡的黑底，圖示全白
- 讀數沒有底板，靠左右下角與底邊的柔和暗角＋文字陰影保持清楚
- 每款只換一個主題色：標籤、滑過、開啟中、贏分
- 回饋只變色不縮放；金額太長整組等比縮小
- 小視窗（400×225、橫拿手機）按鈕與字會自動放大，尺寸連續變化

## 檔案

| 檔案 | 放到該款的位置 |
|---|---|
| `GlassBar.svelte` `BetMenuAnchor.svelte` `InlineBetMenu.svelte` `BuyMenuBetPill.svelte` `BarIcon.svelte` | `src/components/ui/` |
| `inlineBetAnchor.svelte.ts` `inlineBetLayout.ts` | `src/game/` |
| `glassBar.example.ts` | `src/game/glassBar.ts`（主題色、面板底色、暗角強度） |
| `buyIcon.example.ts` | `src/game/buyIcon.ts`（買入圖示，跟第四版同一種格式，可直接沿用） |

`design/` 是設計稿（`design.html`＋重拍腳本 `shots.mjs`），`preview/` 是設計圖。

## 套到某款遊戲

1. 照上表複製檔案
2. 字型：`static/fonts/Nunito.ttf`＋OFL、`app.html` 的 `@font-face`、`src/game/fonts.ts` 的 `BAR_FONT`（700／800／900 要先載入），照 VoltMonster 複製
3. `src/game/glassBar.ts` 填三個值。主題色要亮（它要在場景上當小字）；亮而花的背景 `scrim` 用 0.62
4. `src/game/uiTheme.ts`：`setUiTheme({ customLayout: GlassBar, barHeight: 190, betBarLayout: 'compactBottom' })`
5. `ui/Modals.svelte` 用 `InlineBetMenu` 取代共用的 ModalBetMenu
6. 購買選單接 `BuyMenuBetPill`（拿掉標題旁的 BetMenuAmountToggle、選單 max-height 留 92px），選單配色改用同一個主題色與面板底色
7. 規則頁的操作說明用 `BarIcon`。**文字也要改**：第四版寫的「箭頭改注額」「黑底金色閃電」在這版不對，應寫「− / +」「亮起主題色」
8. 買入圖示依主題重畫，規則見 `../ui-bar-v4/README.md`「買入按鈕圖示」。這版是白色圖案，鏤空處是深色
9. 跑完整 `pnpm build`

## 注意

- 右下角旋轉鈕會疊到站在盤面右側的人物腳邊，跟第四版一樣要調人物位置
- 中獎畫面若有「點一下跳過」的全螢幕層，那一下會先被它吃掉（遊戲原本行為，跟下注列無關）
- 漸層與暗角貼圖都只在元件建立時做一次，不要搬進 `draw()`，會一直佔用記憶體
