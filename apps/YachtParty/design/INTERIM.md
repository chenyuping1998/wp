# Starboard Sweetheart — 過渡資產清單

在正式美術、音效、文案到位之前暫時頂著用的東西，一項一行。**送審前這份清單必須是空的**（house-rules；Turf War 的「暫時」轉場撐了三週、17 個發布版本）。
還是來源遊戲內容的東西記在 INHERITED.md，不記在這裡；來源的圖換成這款的灰版佔位圖時，才從 INHERITED.md 移到這裡。

| 項目 | 檔案 | 頂替什麼 | 何時拿掉 |
|---|---|---|---|
| 遊戲名稱已定 **Starboard Sweetheart**（12-04）；只剩 logo 圖未到 | 玩家看得到的地方都已換：`src/app.html` `<title>`、`ModalGameRules.svelte` 標題、`locales/*.json` 的 `intro`（16 語）、畫面右上的字牌（下一行）。內部識別字照舊（資料夾 `apps/YachtParty`、package 名、gameID／數學 game_id `YachtParty`、launch 設定名），玩家看不到 | 正式名稱的 logo 圖（logo art pending） | 正式 logo 到位（下一行一起拿掉） |
| 全頁灰階濾鏡（D5） | `src/app.html` `body { filter: grayscale(1) }` | 灰階過渡版：畫面、DOM 選單、共用套件的顏色一律去色，正式色票（SPEC §3 S2 Riviera）沒到前不出現任何顏色 | 正式美術＋色票接上時拿掉，同時把 `uiTheme.ts` `UI_GREY`、`constants.ts` `GREY` 換成正式色 |
| 新符號佔位圖 19 張 | `static/assets/yacht/yp{H1–H4,L1–L5,F0–F4,S1,S2,W,BOOTH,SEAT}.png`（`design/make_greybox.py` 產生） | 跑車／香檳／玫瑰／名錶、A K Q J 10、女生（F0 一般遊戲無值；F1–F4 四級，星數＋灰階深淺分級，倍數由程式印在牌上）、情書 S1、VIP 卡 S2（放射星形＋SCATTER 帶，C6）、型男 W、包廂、空座位 | 正式符號圖到位，同檔名覆蓋 |
| 來源遊戲的圖全部轉灰 | `static/assets/tunnel/**`、`castSpine43/**`、`castDrawn/**`（207 張，`make_greybox.py --grey-inherited` 依亮度轉灰，保留 alpha） | 背景（礦坑／金庫）、盤框、下注列零件、MG 礦工＋BONUS 出納兩個角色、轉場、大獎牌 | 各自換成 Riviera 正式圖（背景、盤框、UI、MG 把妹高手＋FG 女船長、轉場） |
| 臨時 logo＋favicon | `static/assets/tunnel/ttLogo.png`（"STARBOARD / SWEETHEART / GREYBOX" 程式字牌，`make_greybox.py` 產生）、`static/favicon.svg`（"SS"） | 來源遊戲的 logo | 正式 logo 到位 |
| 音效全部借來源遊戲的檔 | `src/components/Sound.svelte` CUES：本作 31 個新 cue（scatter_land_*、card_*、balloon_*、level_up_*、spotlight、fireworks、guest_collect、tower_*、booth_collect…）都指到 `static/assets/audio/tunnel/` 的礦坑音效；BGM／環境音也是礦坑＋金庫 | 本作的音效＋配樂 | 音效單做完、換檔 |
| BONUS 盤面是程式畫的灰色方塊 | `src/components/BonusBoard.svelte`（Rectangle 底板、RESPINS／TOTAL 條、香檳塔是疊起來的長方形） | 宴會廳 5×3 座位＋包廂列的正式盤面、香檳塔動畫 | 正式 BONUS 盤面圖＋香檳塔逐格到位（D8：正式版不可用程式畫框） |
| FREE GAME 抬頭條、等級表、氣球、特色字卡是程式畫的 | `src/components/YachtFx.svelte`（局數／型男數／×1 ×2 ×3 ×10 階梯、LEVEL UP 牌、6 顆氣球、SPOTLIGHT／FIREWORKS／REEL IN 標題、聚光燈光柱、煙火圈、收集算式條） | 正式的等級表、氣球、聚光燈、煙火、收線動畫 | 正式美術＋逐格動作到位 |
| 重轉中的格子用「半透明符號閃動」代替轉輪 | `src/components/YachtFx.svelte` spinningCells | 單格轉輪（裁切遮罩＋模糊條） | 正式符號圖到位時一起做單格轉輪 |
| 符號沒有逐格動作 | `src/game/symbolFrameAct.ts`（FRAME_SYMBOLS 空）、`symbolIdleMotion.ts`（只有呼吸縮放） | C1b 的待機／落地／中獎逐格動作 | 正式符號圖＋逐格到位 |
| 結算面板、開場面板、大獎牌沿用來源遊戲的木框面板（轉灰） | `BonusPanel.svelte`、`BigWin.svelte` 用 `ttPanel`、`ttWinTier*` | 本作的面板 | 正式 UI 到位 |
| 名稱「Free Game／Bonus／Extra Bet」是英文工作名 | `src/game/socialTerms.ts` MODE_NAMES（社交版 Extra Play） | SPEC 的買特色名稱 | 名稱定案 |
