# Tan Lines — 過渡中的東西（打包前這份要清空）

每條寫成條列（preflight A7 只數 `- ` 開頭、沒有劃掉的行）；換好的行改成 `- [x]` 或用 `~~` 劃掉。

- [x] 美術：符號、背景、盤框、下注列（bar kit）、大獎、轉場、購買卡、開場卡已換成 Tan Lines（批次 B–E，12-17）。
- [x] 數學：tan_lines v1 全量（25,000×、加注兩檔、購買四檔），stakecli 2★／3★ 過。
- [x] 文案：購買卡、規則（含 16 語操作說明，12-17）、16 語已改。
- [x] 角色反應：兩隻逐格動作全上（王牌 win01／02／03＋扣殺跳躍組、隊長 win025／03＋發球跳躍組，120 張含中間格，c1e00a72，12-17）。
- [x] 圖騰逐格動作（C1b）：H1–H4、四張 WILD、Scatter 各 8 格（symbolFrames/，build_acts_F.py），待機招牌動作、得獎開場、Scatter 落地都播（game/symbolFrameAct.ts，12-17）。
- [x] 音效：Tan Lines 自己的合成音（static/assets/audio/tan_lines，design/generate_tan_lines_audio.py，12-17）。
- [x] 舊機台路徑名：唯一還在用的 blank.png 搬到 sprites/tanLines，沒人引用的 sprites/wildAlchemy*（舊符號、HUD、場景）刪掉（12-17）；玩家看得到的網址不再含來源名。
- [x] 商店圖：縮圖一隻角色（王牌）、封面 BG＋FG 兩隻（design/build_store_art.py，12-17）。
- [x] favicon：排球（static/favicon.svg，12-17）。
