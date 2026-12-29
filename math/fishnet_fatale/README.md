# fishnet_fatale — Fishnet Fatale（拉斯維加斯秀場）

2026-12-13 從 `delft_tulips`（龍潮機台）複製，改名並重跑；繼承下來的歷史在 `README-delft-history.md`（Delft／Obsidian Sun／龍潮的版本紀錄，只供查）。
企劃與發布數字：`new-games/fishnet-fatale/SPEC.md` 第 3 節（3.1a 是全量 v1 的實測）。

- **math v2（12-14，SPEC 3.1b，house-rules A10）** 模式：`base` 1×、`ante`（FRONT ROW）**3×**（BRB：BR0 每輪 S 6→10，FS 約每 34 手）、
  `ante_vip`（VIP BOOTH，新）**6×**（BRV：S 6→15，FS 約每 15 手；兩檔加注的贏分與封頂都算在 1× 押注上）、`matinee` 50×（10 局）、
  `bonus`（LATE SHOW）100×（15 局）、`super_bonus`（HEADLINER）200×（15 局、籌碼兩倍 FRS）、`gala`（MIDNIGHT GALA）500×（20 局、每顆籌碼 ×10 以上、FR0）、
  `revue`（SHOWSTOPPER，新；12-14 定名，原擬 ALL-STAR REVUE 撞字）**1,000×**（GALA 的 20 局＋×10 以上籌碼，放在 FRS）。RTP 96.03／96.04／96.045／96.05／96.06／96.07／96.08／96.09，封頂 25,000×。
  v2 只重跑 `ante`、`ante_vip`、`revue`；其他五個模式的 books 與機率表和 v1（平台上那份）逐 byte 相同。v1 的 ante 檔在 `_backup_v1_modes_1214/`。
- v2 的腳本：`make_ante_reels.py`（BRB／BRV）、`probe_v2.sh`（1 萬本探測）、`full_v2.sh`（全量＋最佳化，SKIP_STATS）、`run_opt.py`（MODES 必填；`STATS_ONLY=1` 只跑設定檔＋統計＋格式檢查）、`check_books_reverse.py`（v2 斷言的反向測試）。
- 最佳化器**每次跑結果不同**（同設定兩次，revue 中位數÷價格 0.44／0.63）：最後一次最佳化之後才跑 published_numbers、check_books、stakecli、hash；之後不要再對任何模式重跑最佳化。
- 各購買模式的局數在 `game_config.py` 的 `fs_spins_by_mode`（沒寫的照主遊戲觸發 15 局）；GALA 的籌碼表是 `super_pearls`（`gala_values` 匯出給前端）。
- 前端讀 `export_fe_extras.py`（S 賠率、FS 局數、`buySpins`、`galaValues`、籌碼值）：`wp-fishnet/apps/FishnetFatale/design/sync_math_config.mjs` 會驗證每個購買模式都有局數。
- 驗證：`stakecli compliance`（v1 12-13 2 星＋3 星 PASS）、`check_books.py`（v1 40 萬本 0 差，含局數與 GALA 籌碼下限的斷言；v2 加了 revue 局數／籌碼下限／FRS、每個盤面來自該模式的轉輪、加注兩檔的 FS 週期、封頂算在 1× 押注、每模式都有 25,000× 的書）。v2 的結果見 SPEC 3.1b。
- 記憶體：4 執行緒 × 每批 1,250、一次一個模式（math-sim-speed）。
