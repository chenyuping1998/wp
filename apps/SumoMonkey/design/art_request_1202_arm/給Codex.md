# 相撲猴 2026-12-02 出拳伸直的前手臂（換圖用）

Stone 選「A 伸直時換圖」（診斷：design/qa/arm_1202/）。Codex 只生圖；送單用
`codex_imagegen.py batch items.md --out-dir delivery`（一項一次）。

| 項目 | 輸入圖 | 候選 |
|---|---|---|
| mg-arm | inputs/mg-arm-input.png（出拳停住那格 seq f52，1:1，洋紅底、綠洞） | 3 |
| fg-arm | inputs/fg-arm-input.png（seq f50） | 3 |

## Claude 紀錄段（收圖要做的事，不是給生圖端的）
1. 內容：手肘彎角（MG 內角約 130°、FG 約 116°）、手肘下面不能有垂肉／球／縫線、前臂收進袖口、毛向沿手臂、成年。
2. 洞外沒動：和 inputs/<c>-render.png 相減；用 fit_hole 做洞周顏色＋位移對位後只取洞內。
3. 拆成 arm_front_upper_ext（上臂骨）＋ arm_front_lower_ext（前臂骨），手肘重疊不描邊、羽化；袖口裡補底。逆轉回圖層座標（inputs/<c>-geom.json 的骨頭點）。
4. 接進骨架：punch 的手肘打開那幾格換圖（MG seq f45–f58、FG f45–f59），遊戲端支援換圖。
5. 驗收：換圖格前後 30 fps 逐格、亮暗底＋遊戲背景、check_outline_ink、silhouette_diff 對 v48、after-render 複查、桌機＋直式。
