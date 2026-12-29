# Sold to the Swan — 過渡中的東西（打包前這份要清空）

每條寫成條列（preflight A7 只數 `- ` 開頭、沒有劃掉的行）；換好的行改成 `- [x]`。圖一律照 `new-games/early-bid/ASSET_SLOTS.md` 的檔名和像素換檔，不用改程式；換完跑 `python design/slots/build_slots.py check`，結尾要是 `0 still placeholder`（12-23 21:23：252 個槽位、247 到位、5 占位）。

- [x] 12-23 新圖都在遊戲裡看過，牌子的文字欄位量過（`src/game/artMetrics.ts`）；六個尺寸由 `design/qa_tools/matrix.py` 跑。
- [x] 占位圖清空：光暈三張自己畫（`fx.py lights()`），兩張角色占位拿掉。`build_slots.py check` → 0 still placeholder。
- [x] 角色動作的 Claude 複查（A16）：12-24 00:31 對最後一版重跑，逐格和前一版相同，0 項待確認、10 項第二輪判定非缺陷。骨架或播放程式再改就要重跑。
- [x] 商店縮圖、封面：在 `upload/SoldToTheSwan/{thumbnail,cover}`；背景往青綠退，白鳥才跳得出來（Stone 12-23）。
- [x] 舊手機記憶體（B16）：12-24 00:36 對打包版量，最高 761 MB（預算 1350）、GPU 掉線能還原，PASS。
- [x] WILD 牌面的 WILD 字、Scatter 緞帶的 SCATTER 字：已烘進圖（21:22）。
- [x] 計數牌、標題牌、商標、落槌、SOLD 章、場景活動零件與觀眾、`sale_tall`、購買卡、大獎底圖與掉落物、轉場門：檔案已到位（21:22）。
- [x] 符號與逐格動作、競標者 5 隻 × 8 種樣子、座位框、格子、盤框、下注列、特效、場景：正式圖。
- [x] 主持人（MG 鵜鶘、FG 天鵝）：骨架已進遊戲（`design/build_game_cast.py`）。
- [x] 音效、音樂：99 個檔全部是自己的（`design/sync_audio.py`）。還沒有人聽過。
- [x] favicon（`static/favicon.svg`）：羽毛競標牌。
