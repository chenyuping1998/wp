# Fishnet Fatale — 過渡中的東西（送審前這份要清空）

每條寫成條列（preflight A7 只數 `- ` 開頭、沒有劃掉的行）；換好的行改成 `- [x]` 或用 `~~` 劃掉。

- [x] 美術：符號、倍數籌碼、背景（分層會動）、盤框、UI、橫幅、大獎、購買卡、開場卡、轉場圓窗（12-13，art/2026-12-13-batch1）。
- [x] 圖騰逐格動作五個（F 批，a1729c49／ec1f50d7）；12-13 打包版 actlog（new-games/fishnet-fatale/qa/1213-package/actlog）：FS 一輪、連轉 10 秒＋停下 35 秒（1920／390）看得到的動作全部演完；只演一張就斷的都在盤面上下的遮罩墊格。
- [x] 兩位角色：頭牌（MG）、酒廊歌手（FG）骨架＋手繪逐格（ee6b070b、26b49ef5），Claude 複查 0 待確認（驗收紀錄.md）。
- [x] 音效：錄音版 92 個（8b3b5e44；new-games/fishnet-fatale/audio/來源與授權.md）。Stone 還沒試聽。
- [x] 字型：Monoton＋Righteous（Stone 12-13 選 D），Delft 的四款已刪。
- [x] 文案：Fishnet Fatale、四張購買卡＋加注、六個模式、16 語（commits 10aab35c、444d13db）。
- [x] 商店圖（design/build_store_art.py → upload/FishnetFatale，check_thumbnail PASS）；favicon 用霓虹星 Scatter（48fdc721）。
