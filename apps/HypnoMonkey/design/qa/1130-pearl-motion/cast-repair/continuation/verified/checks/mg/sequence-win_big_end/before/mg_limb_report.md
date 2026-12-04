# mg 手腕／手勢檢查（mg-win_big_end-sequence.json，60 fps，每格量畫出來的手）

門檻：手指對前臂 ≤ 12°、指的方向在水平下 40° 到上 60° 之間且朝盤面（left）、手腕後手掌寬 ≥ 前臂 0.72 倍、手腕後沒被手蓋住的前臂 ≤ 0.05×前臂寬²、手肘不反折。

**結果：FAIL**（81 / 122 個手×格有旗標）

| 動作 | 手 | 格數 | 時間 | 圖 | 最差 |
|---|---|---|---|---|---|
| win_big_end | hand_l | 42 | 0.00–0.68 s | hand_l_open | hand 0.57× the forearm width at the wrist (< 0.72) |
| win_big_end | hand_r | 39 | 0.00–0.63 s | hand_r_grip, hand_r_hatheld | forearm end bare past the wrist: 358 px² = 0.066× width² (> 0.05) |

## 每個動作的範圍（全部格）

| 動作 | 手 | 手指對前臂 | 指向仰角 | 手掌重心 | 手腕寬比 | 前臂外露 | 手肘 |
|---|---|---|---|---|---|---|---|
| win_big_end | hand_l | — | — | -126…+13 | 0.57…1.14 | 0.030 | +49…+129 |
| win_big_end | hand_r | — | — | -12…+84 | 0.49…1.75 | 0.070 | -180…+180 |
