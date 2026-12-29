# obsidian_sun — Obsidian Sun（黑曜之日）

2026-11-12：Stone「規格跟龍潮一模一樣，數學也先一樣」。這個資料夾是 `dragon_tide` 的副本，只改了
`game_id`／`game_name`／`working_name`。

- `library/publish_files/` 是龍潮 **math v3** 的 publish 檔（APFS clone，md5 與 `upload/DragonTide/math` 相同），**沒有重跑模擬**。
- 程式（`game_*.py`、`run.py`…）與龍潮相同，docstring 仍寫 Dragon Tide；要改數學時再一起改名、重跑。
- 驗證：`stakecli compliance`（見 `new-games/delft-tulips/SPEC.md` 第 1 節）。

## math v2（2026-11-24，未上傳；平台仍是 math v1）

Stone 11-24：換主題時「BUY bonus 第二檔改成丟球機率提升」（選 2 倍）＋「這台數學也一起改好了，起伏加大」（選大幅、全部模式、FS 維持約 250 手）。

- **第二檔（super_bonus, 200×）**：FS 改用 `reels/FRS.csv`（FR0 每輪多 8 顆 M，2%→4%，其他格子相同；`make_super_reels.py`），寶石倍數改一般表，空丟寶石也用一般表。重新模擬 5 萬局（`resim_super.py`，114 s）。實際 book：FS 開局每盤寶石 第一檔 0.602、第二檔 1.206 顆。
- **起伏**：`game_optimization.py` 的 `BASE_V3`／`ANTE_V3`／`BONUS_V3`／`SUPER_V3`（只重排權重，主遊戲／加注／第一檔的 book 沒重跑，原始查表從 `dragon_tide/library` 複製，逐筆贏分相同）。上限是 Stake 2 星的 ETL 40x ≤0.8（＝40 倍以上贏分佔的 RTP），所以靠 FS 內的分佈形狀（小結算多、1000×+ 多）拉波動，不是把 RTP 塞進 FS。
- 結果（RTP 不變 96.03／96.04／96.06／96.08）：

| 模式 | 標準差 v1→v2 | 中獎率 | ≥1000× v1→v2 | ≥5000× v1→v2 | ETL40（stakecli） |
|---|---|---|---|---|---|
| base | 17.5 → 33.5 | 26.7% → 23.7% | 1/52,015 → 1/17,439 | 1/645,884 → 1/122,340 | 0.638 → 0.693 |
| ante | 15.1 → 28.6 | 26.8% → 23.8% | 1/48,452 → 1/15,323 | 1/638,009 → 1/100,130 | 0.616 → 0.610 |
| bonus（× 價格） | 2.2 → 3.1 | — | 1/63 → 1/31 | 1/21,867 → 1/4,674 | 0.005 → 0.026 |
| super（× 價格） | 2.2 → 2.6 | — | 1/21 → 1/20 | 1/3,056 → 1/917 | 0.009 → 0.019 |

- 驗證：stakecli `check_math_compliance` 0 FAIL、2 星＋3 星都符合；SDK `execute_all_tests` 通過（購買兩檔的 etl 警告是 SDK 沒按價格換算，v1 的 super 也一樣）；`check_books.py super_bonus` 5 萬局 0 差異。base／ante／bonus 的舊驗證 sidecar 是重繪寶石前的 book，改名 `*.stale_v3books`，檢查改成整份讀 book 逐筆比對。
- 備份 v1：`_upload_backups/PlumedAltar-math-v1-20261124/`。
- **上傳前**：前端第二檔文字要先改（「每顆 ×10 以上」→「寶石出現機率 2 倍」），`design/sync_math_config.mjs` 重跑。
