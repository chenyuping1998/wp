# 12-14 轉輪動態＋人物轉輪蓄力（front v30／math v3，12-15 01:00 發布）

起因：v29 審核「Poor animations ×2」。Stone：轉輪動態像相撲猴、轉輪時人物要有蓄力動作。

## 看這幾張
- `v30_evidence.jpg`：v29／v30／相撲猴 v51 開轉 0–0.6 s 對照，以及 4:3、16:10、直式的站／蹲。
- `v30_dead_sheet.jpg`、`v30_win36_sheet.jpg`、`v30_stop_sheet.jpg`：發布版上拍的沒中、3.6 倍中獎、觸發手按停；`sumo_cast.jpg` 是相撲猴對照。
- `host_fg_zoom.jpg`：主持人 FG 站姿（左）和蹲姿，原尺寸兩倍。
- `film/*_head.csv`：頭部追蹤（模板比對；原始逐格已刪）。`r_trig`＝整場 FG、`r_hold`＝turbo 連轉，連續沒中都一直蹲著。
- 混接：從蹲姿接 gaze／react_small／gaze_dud／idle 的中間格（`design/cast_v2/ready/pose_quads.mjs`＋`render_pose.py`，MIX、FROM_T=0.8），兩隻角色亮暗底看過，沒有裂縫。
- `bar_shots/`：下注列字級截圖（B17）。

## 做法
- 轉輪：`src/game/reelMotion.ts`＋`src/components/ReelMotion.svelte`（依速度加模糊，抄相撲猴）、`reelForSpinning.svelte.ts`（backIn 蓄力、`reelStartStagger` 70 ms）、`constants.ts`（速度）。
- 人物：`design/cast_v2/ready/add_ready.mjs` 產生 `ready`／`ready_up`（`--check` 在 npm run build 裡，`build_game_cast.py` 重出角色後會自動再產生）。`Mascot.svelte`：轉輪開始蹲，停輪後蹲 1 秒才站，這段時間又開轉就繼續蹲。
- v29 的角色檔備份在 `_orig/`。

## 量測
- 開轉卡頓（gen_gated，書 164，各 12 手乾淨的一次）：按下那格最長時間中位數 200 → 133 ms、≥100 ms 12/12 → 9/12（`jank/gen_ss1214_base.log`＝動工前試玩版、`jank/gen_ss1214_v30.log`＝發布版）。
- `Object.draw` 的 WARNING 在 v29 基準就有，不是這次造成的。
- 工具：`tools/film_spin.mjs`（單手全速錄影）、`tools/film_round.mjs`（整回合：--book、--stop、--hold）、`tools/track_head.py`（頭部追蹤＋盤面動量）、`tools/sheet.py`。`tools/reel_stops.py` 用欄差判斷停輪，盤面有動畫時不準，不要拿來比秒數。
