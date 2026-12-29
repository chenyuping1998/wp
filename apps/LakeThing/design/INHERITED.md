# LakeThing — 沿用了什麼

從同一個庫的上一款遊戲複製出來。機制、版面、圖、聲音、事件和文案都換掉了；還沿用的只有：

| 項目 | 處理 |
|---|---|
| 下注列（`ui/MummyBar.svelte`、`mummyBarGeometry.ts`、`BarIcon`、`BetStepper`、`InlineBetMenu`） | 留：排版照舊，圖讀 `barKit.ts` |
| 彈窗外殼（`ui/Modals.svelte`、`ModalSettings*`、`ModalMessage`、`htmlKit.ts`） | 留：板子和顏色是本作的 |
| 狀態機、事件匯流排、`stateLayout`、`EnableGameActor`、`ReplayModeGuard`、`ResumeBet` | 留 |
| 落下引擎 `createTumbleReel.svelte.ts` | 改：每輪等待秒數、麵包和果醬的數字跟著格子走、`sink()`、`raise()` |
| `NineSlice`、`InkText`、`PopIn`、`SymbolWinAnim`、`WinBursts`、`cardBeat.ts`、`cardRules.ts`、`fitText.ts` | 留：通用畫法 |
| `flowWarp.ts`、`actTimeline.ts`、`idleBreathe.ts` | 留引擎；每種圖騰的動作重配（暫代，見 INTERIM） |
| `audioEngine.ts`、`src/vendor/spine-core-4.3.13`、`castSpine43.ts`、`RigView`、`Figure`、`Lead` | 留：播放器 |
| 長按空白鍵、續局、重播、桌面比對、快捷鍵的共用修正（`packages/`） | 留，一個字都沒改 |
| `design/` 的檢查 | 每一支都改成檢查本作的東西；`pnpm check:prove` 證明它們會響 |

複製後刪掉的檢查：量盤面旁怪物的版面檢查、量主角與怪物動作外框的角色檢查、從骨架算靜止圖的工具。版面改由 `check_page_layout.mjs` 量；
角色的檢查等骨架交件再寫（見 INTERIM）。
