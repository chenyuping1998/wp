# mg 手腕／手勢檢查（mg-poses.json，60 fps，每格量畫出來的手）

門檻：手指對前臂 ≤ 12°、指的方向在水平下 40° 到上 60° 之間且朝盤面（left）、手腕後手掌寬 ≥ 前臂 0.72 倍、手腕後沒被手蓋住的前臂 ≤ 0.05×前臂寬²、手肘不反折。

**結果：FAIL**（536 / 1636 個手×格有旗標）

| 動作 | 手 | 格數 | 時間 | 圖 | 最差 |
|---|---|---|---|---|---|
| idle_fidget | hand_r | 28 | 0.50–1.40 s | hand_r_pinch | forearm end bare past the wrist: 270 px² = 0.050× width² (> 0.05) |
| gaze | hand_r | 55 | 0.47–1.37 s | hand_r_pinch | forearm end bare past the wrist: 284 px² = 0.053× width² (> 0.05) |
| gaze | hand_l | 55 | 0.52–1.42 s | hand_l_open, hand_l_point | forearm end bare past the wrist: 463 px² = 0.085× width² (> 0.05) |
| gaze_dud | hand_l | 51 | 0.15–0.98 s | hand_l_open | forearm end bare past the wrist: 498 px² = 0.091× width² (> 0.05) |
| gaze_dud | hand_r | 6 | 0.15–0.98 s | hand_r_open | forearm end bare past the wrist: 284 px² = 0.053× width² (> 0.05) |
| win_big | hand_r | 66 | 0.32–1.40 s | hand_r_grip, hand_r_hatheld | forearm end bare past the wrist: 275 px² = 0.051× width² (> 0.05) |
| win_big | hand_l | 54 | 0.52–1.40 s | hand_l_open | hand 0.57× the forearm width at the wrist (< 0.72) |
| win_big_loop | hand_l | 70 | 0.00–1.20 s | hand_l_open | forearm end bare past the wrist: 476 px² = 0.089× width² (> 0.05) |
| win_big_loop | hand_r | 73 | 0.00–1.20 s | hand_r_hatheld | forearm end bare past the wrist: 333 px² = 0.063× width² (> 0.05) |
| win_big_end | hand_l | 39 | 0.00–0.68 s | hand_l_open | forearm end bare past the wrist: 476 px² = 0.089× width² (> 0.05) |
| win_big_end | hand_r | 39 | 0.00–0.63 s | hand_r_grip, hand_r_hatheld | forearm end bare past the wrist: 333 px² = 0.063× width² (> 0.05) |

## 每個動作的範圍（全部格）

| 動作 | 手 | 手指對前臂 | 指向仰角 | 手掌重心 | 手腕寬比 | 前臂外露 | 手肘 |
|---|---|---|---|---|---|---|---|
| idle | hand_l | — | — | +13…+13 | 1.11…1.15 | 0.032 | +106…+112 |
| idle | hand_r | — | — | -7…-7 | 0.78…0.79 | 0.021 | -166…-156 |
| idle_fidget | hand_l | — | — | +13…+13 | 1.14…1.15 | 0.030 | +110…+111 |
| idle_fidget | hand_r | — | — | -7…+82 | 0.76…1.85 | 0.051 | -180…+180 |
| gaze | hand_l | +20…+34 | -46…-38 | -107…+20 | 0.47…1.80 | 0.119 | +43…+135 |
| gaze | hand_r | — | — | -7…+99 | 0.76…1.85 | 0.055 | -180…+180 |
| react_small | hand_l | — | — | +13…+13 | 1.14…1.15 | 0.030 | +110…+111 |
| react_small | hand_r | — | — | -12…-7 | 0.77…0.79 | 0.045 | -180…+180 |
| gaze_dud | hand_l | — | — | -107…+13 | 1.14…1.34 | 0.091 | +93…+111 |
| gaze_dud | hand_r | — | — | -50…-7 | 0.79…0.95 | 0.053 | -162…-94 |
| win_big | hand_l | — | — | -126…+13 | 0.57…1.15 | 0.030 | +49…+129 |
| win_big | hand_r | — | — | -9…+84 | 0.49…1.76 | 0.068 | -180…+180 |
| win_big_loop | hand_l | — | — | -126…-107 | 0.57…1.33 | 0.089 | +43…+135 |
| win_big_loop | hand_r | — | — | -17…+105 | 0.51…1.74 | 0.073 | -180…+180 |
| win_big_end | hand_l | — | — | -126…+13 | 0.57…1.33 | 0.089 | +51…+134 |
| win_big_end | hand_r | — | — | -17…+71 | 0.49…1.75 | 0.070 | -180…+180 |
