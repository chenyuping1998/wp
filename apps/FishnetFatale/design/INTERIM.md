# Fishnet Fatale — 過渡中的東西（送審前這份要清空）

每條寫成條列（preflight A7 只數 `- ` 開頭、沒有劃掉的行）；換好的行改成 `- [x]` 或用 `~~` 劃掉。

- 美術：符號、倍數籌碼、背景（分層會動）、盤框、UI、橫幅、大獎、購買卡、開場卡、轉場圓窗已換（12-13，art/2026-12-13-batch1）。五個圖騰逐格動作（F 批，batch1 tools/build_acts.py，12-13 已進遊戲 a1729c49，遊戲內實看待做）。**還沒換：兩位角色（現在是 Delft 的祭司、女祭司；手繪動作接口 castDrawn 已接好 eedf9d25，資料待匯出）**。擋在角色 manifest 檢查。
- 音效：現在是 Delft 的 92 個 → 錄音原創（SPEC 7）。擋在 check_audio。
- [x] 字型：Monoton＋Righteous（Stone 12-13 選 D），Delft 的四款已刪。
- [x] 文案：Fishnet Fatale、四張購買卡＋加注、六個模式、16 語（commits 10aab35c、444d13db）。
- 商店圖已做（design/build_store_art.py → upload/FishnetFatale，check_thumbnail PASS）；**favicon 還沒查**。
