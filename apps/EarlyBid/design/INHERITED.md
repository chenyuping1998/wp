# Sold to the Swan — 從 Tan Lines 繼承了什麼（2026-12-23）

來源：`wp-tanlines/apps/TanLines` 工作樹（唯讀複製）。機制全部換掉；下面是**還沿用**的部分。

| 項目 | 處理 |
|---|---|
| 下注列（`ui/MummyBar.svelte`、`mummyBarGeometry.ts`、`BarIcon`、`BetStepper`、`InlineBetMenu`） | 留：第三版，已過 B17；圖改讀 `barKit.ts` 的 `swan/bar` |
| 彈窗外殼（`ui/Modals.svelte`、`ModalSettings*`、`ModalMessage`、`htmlKit.ts`） | 留：版型照舊，顏色和板子是本作的 |
| 狀態機、事件匯流排、`stateLayout`、`EnableGameActor` | 留 |
| 期待感焦點（`anticipationFocus.ts`、`ReelMotion.svelte`、`reelMotion.ts`） | 留：和機制無關的轉輪手感 |
| `WinLinePaths`、`WinLines`、`winBursts`、`BoardWinLayer`、`NineSlice` | 留：通用畫法 |
| 聲音（`Sound.svelte`、`sounds.json`、`static/assets/audio/tan_lines`） | **全部重寫**：`game/audioEngine.ts` 直接用 AudioBufferSourceNode 播，檔案是本作的；舊檔已刪 |
| `src/vendor/spine-core-4.3.13` | 留：角色骨架播放器 `game/castSpine43.ts` 用（沿用 Tan Lines 的寫法，動作表 `castActs.ts` 是本作的） |
| 設計檢查 | `package.json` 的 `check:design` 列的 16 支都改成檢查本作的東西；`pnpm check:prove` 證明它們會響 |
