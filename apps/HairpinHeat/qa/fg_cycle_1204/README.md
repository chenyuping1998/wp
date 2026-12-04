# Hairpin Heat 免費遊戲週期 222 → 120 手（2026-12-04）

Stone：「降到120」。只換 base 機率表（math-sdk/games/hairpin_heat/design/fg_cycle.py，已接 run.py），book 與四個購買模式不變，front v13 不變。
PUBLISHED math v3。備份 _upload_backups/HairpinHeat-before-fgcycle-20261204-142825/。

| 項目 | 改前 v2 | 改後 v3 |
|---|---:|---:|
| 免費遊戲 | 每 222 手 | 每 120 手 |
| FG 平均／中位 | 89.1× / 14.3× | 50.4× / 5.3× |
| 10× 以下的 FG | 45% | 61% |
| SFG（四個 Scatter） | 每 2,000 手 | 每 1,203 手 |
| 贏 100× 以上（每手） | 1/678 | 不變 |
| 主遊戲賽車／對決 | 每 14／22 手 | 不變 |
| 至少回本 | 每 12.7 手 | 每 14.2 手 |
| RTP / SD | 96.03% / 17.54 | 96.03% / 17.54 |

驗證：SDK 5 模式 SHA／派彩 OK、stakecli 0 FAIL 0 WARN、preflight 0 FAIL（2 舊 WARN）、replan 0。
