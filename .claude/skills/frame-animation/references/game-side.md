# 遊戲端怎麼播逐格（範本程式與數字）

2026-12-04 從遠端分支讀出來的做法。數字是當時的值，接新款前用 `git show origin/<branch>:<path>` 再看一次原始碼。

## 共通

- 一個動作一張圖集（pixi spritesheet），每格帶錨點（腳底／後腳／不動部位），所有格放同一個舞台點就對齊。
- **停格表**＝每張畫停幾個 60 fps 格。播放元件依「圖集裡實際幾張」挑表，不寫死張數。
- **turbo**：每張 ×0.55、最少 2 格；只停 1 格的不再縮（Hairpin `FAST_HOLD`）。整段加速時出手那張仍要看得到。
- 程式加的效果不畫進圖：白閃（整個 sprite 換白 1–3 格，同時遮切換）、刀光弧與殘影（16 格內淡出）、落定過衝（幾 px、3 格衰減）、命中短震 0.25 s、命中定格 `hitFeel` 0.14 s（turbo 0.10）。

## 圖騰招牌動作 `symbolFrameAct.ts`（Hairpin／Pickle／Bounty／Static Shift／Sumo／Hypno）

- 8 張：第 1、8 張＝遊戲現用的圖，第 2–7 張是畫的。**只播一次**（循環會「沸騰」，因為重畫的線每張差一點）。
- 停格表例：`[5,4,5,12,6,6]`（第 2–7 張）；高點那張（通常第 5 張）程式加放大回彈。
- 用在：落地（只有特殊圖騰）、中獎（從第 2 張重播）、待機招牌動作（隨機挑格、相位表錯開）。
- 等待保護：`actsRemainingMs()`／`landActsRemainingMs()` 記所有落地／中獎動作演完的時刻；自動下注、按住空白鍵的下一局、沒中獎的免費遊戲下一手、收集演出開頭先等它（最多一個動作長）。玩家自己按的下一局不等。
- 待機動作開始條件：`isIdle()`、這格看得到視窗開頭（`frame.actT < 50`）、`now + actMs + 34 <= winReplay.nextShowAt`（`winReplayClock.ts`）。
- 伸出格子：`frameActLive.svelte.ts` 把格子搬到不遮罩層（`ReelSymbol liftForAct`），開轉前放回；陰影副本用 `ActShadowClip.svelte` 截在盤框左右下緣（上緣不截）。
- 陰影與描邊是原圖的染色複本，逐格播放時要換成同一組畫。
- Static Shift：整張有框的卡只換主體那一層，卡框當對位基準。

## 側邊角色大反應 `castBigTimeline.ts`（Bounty／Hairpin）

- 第 0 張與最後一張＝骨架的靜止圖，骨架↔逐格直接換、不混接。
- `sequence`：播放順序可重用畫（揮兩下＝那兩張來回）。
- `low` 版：上方有天花板放不下高舉姿勢時改播低動作版，人物不縮小。
- `peakS`：播到高點那張送一次音效 cue。
- `CAST_BIG_FIT`：逐格疊在骨架位置上的校準。
- 狀態機（Hairpin 1127 v6）：`win_big` 播放中再收到 `win_big` 讓它演完；中途收到 `watch`／`win_small` 也演完才接。

## 骨架照跑、畫面換手繪 `castDrawn.ts`（Tunnel Teller 2026-12-02；Yacht Party 複製）

- 骨架片段照常在 track 0 播：時間長度、`throw` 等事件、`win_big → win_big_loop → win_big_end → idle` 佇列、Cast 的混接都不動。
- 該片段有登記手繪時，`CastSpine43` 隱藏骨架部位，依片段的 trackTime 顯示對應畫格。停格表加總＝骨架片段長度，事件那格對到事件時間（甩炸藥＝throw 0.62 s）。
- 每格資料（`castDrawnData.ts`，由 export_game.py 產生）：`key`、錨點 `ax/ay`（骨架原點在圖中的比例）、`scale`（貼圖 px→骨架單位）、墨跡範圍 `left/right/top`（舞台夾邊與伸手量測讀這個，不讀骨架外框）。
- 從待機直接接手繪；從別的骨架片段途中切入先混接 0.16 s 再換。手繪→手繪中途切斷會跳格：待機小動作不排在會被事件切斷的時段，同一招不重播。

## 人物整輪對決 `duelTimeline.ts`（Bounty）、`volleyTimeline.ts`

- 出刀 15 張：`[5,3,3,2,2,2,2,2,2,2,2,2,16,5]`；倒下 `[9,5,5,5,5,5,5,5,5,5,5,5,5,6]`。
- 連擲進場 15 張 `[16,4,8,4,10,4,10,4,8,4,8,4,22,4]`；只有 8 張時 `[20,12,14,14,12,12,26]`。
- 鏡頭跟隨 `DUEL_TRACK = 0.75`：只有刀能出框，人不衝出輪寬。

## 小物件起步＋循環 `carTimeline.ts`（Hairpin）

- 起步 `sequence [0,1,2,3,2,3,4,5,6]`、停格 `[8,10,5,5,4,4,6,7,5]`，第 7 步起程式位移；行駛循環 4 張。
- 程式位移的物件要「留下東西」（變路面）時，新圖沿移動方向跟著物件尾端鋪出來，邊緣藏在煙後面，不要整格淡入。

## 相撲猴 `sumoFrameTimeline.ts`（go-banandit）

- `holdsFor()`：依圖集張數挑停格表（8 張版／15 張版）。
- 補進來的中間格（`q_` 開頭）切分前一張的停格，總長不變。
- `holdBreath()`：長停（斬完停 16 格那種）讓人物微微脹起，避免死掉。
- `cheerTrack`：歡呼由起勢、揮動 ×N、收勢分段組成，揮動段可依獎額重複。
- 中間格自動校正（`fit_scale.py`）在仰頭、手擋頭時會讀錯，要用站距、腳掌寬複核（坑 16）。

## 驗收工具（Pickle／Hairpin／Tunnel 的 qa 資料夾）

- 逐格錄影：手動時鐘每 1/60 秒抓一格（`cast_check.mjs --every=1`），量頭頂高度、每張實際停格數。
- 逐格完整度：`new-games/_symbol-frames-rollout/actlog.mjs`＋`summarize.py`（`bonus` 整場免費遊戲、`hold` 按住空白鍵、`--passive=1` 只記錄不截圖、`--tail=40` 回合後繼續記錄）。
- 這些 qa 工具多數在 Stone 的 Mac 的 `new-games/` 下，本機沒有；本機能做的是守門腳本（如 `check_car_timeline.mjs`、`check_symbol_motion.mjs`）與 build。
