# 冰灣大漁 · Fjord Haul

前端由《磁脈衝》的工作區套件、SvelteKit 靜態建置、路由及 Stake Engine 驗證入口重建。原版五軸三列、四個盤外冰格、LootLine、跨轉保冰、收魚倍率和完整釣竿及大獎演出以同一套事件播放。

從 `E:/stake/wp` 執行：

```powershell
& E:/stake/tools/node-v22.23.1-win-x64/corepack.cmd pnpm --filter ./apps/FjordHaul冰灣大漁 build
& E:/stake/tools/node-v22.23.1-win-x64/corepack.cmd pnpm --filter ./apps/FjordHaul冰灣大漁 test
& E:/stake/tools/node-v22.23.1-win-x64/corepack.cmd pnpm --filter ./apps/FjordHaul冰灣大漁 preview
```

前端交件使用 `build/`。本機預覽的 Fixed round 選單可重播 10,000×、黏冰加轉及買入案例。使用 `?replay=bonus50` 可重播 Harbor Thaw 的首轉解冰。平台透過 `rgs_url`、`sessionID` 啟動錢包模式，官方回放透過 `replay=true` 與平台回放參數啟動。上述模式使用平台事件書和餘額。

- [原創玩法與動畫規格](SPEC.md)
- [Math SDK 產書與驗證](../../../math-sdk/games/FjordHaul冰灣大漁/README.md)
