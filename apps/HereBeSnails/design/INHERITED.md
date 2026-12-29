# Here Be Snails — 沿用了什麼

從同一個庫的上一款遊戲複製出來；機制、版面、名字、圖、聲音都換掉了。還沿用的只有：

| 項目 | 處理 |
|---|---|
| 下注列（`ui/MummyBar.svelte`、`mummyBarGeometry.ts`、`BarIcon`、`BetStepper`、`InlineBetMenu`） | 留：排版照舊，圖讀 `barKit.ts` |
| 彈窗外殼（`ui/Modals.svelte`、`ModalSettings*`、`ModalMessage`、`htmlKit.ts`） | 留：板子和顏色是本作的 |
| 狀態機、事件匯流排、`stateLayout`、`EnableGameActor` | 留 |
| `NineSlice`、`SymbolWinAnim`、`WinBursts`、`cardBeat.ts` | 留：通用畫法 |
| `audioEngine.ts`、`src/vendor/spine-core-4.3.13`、`castSpine43.ts` | 留：播放器 |
| 長按空白鍵、續局、重播、桌面比對、快捷鍵的共用修正（`packages/`） | 留 |
| `design/` 的檢查 | 每一支都改成檢查本作的東西；`pnpm check:prove` 證明它們會響 |
