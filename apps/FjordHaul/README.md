# Fjord Haul

原創冰釣老虎機的本機點數版。五軸三列、四個盤外冰格、獨立釣竿與手繪風魚種。固定回放可逐局核對數學結果。

以工作區工具鏈從開發機啟動。

```powershell
& E:/stake/tools/node-v22.23.1-win-x64/corepack.cmd pnpm --dir E:/stake/wp/apps/FjordHaul dev
```

本機入口為 `http://127.0.0.1:3096/`。第一個 Standard 回合使用已驗證的多格破冰例子。可從 Fixed round 下拉選單重播 LootLine、黏冰加轉、三種免費遊戲和最高獎，回放不扣本機點數。啟用 Quick play 可縮短同一組事件。

- [建案與美術規格](SPEC.md)
- [數學與重建指令](math/README.md)
- [數學套件索引](math/library/publish_files/index.json)
