# 帳房狐阿稻 逐格接法（2026-12-05）

原圖：`../art-source-20261205/fox-oine/`（Codex 生圖，洋紅底、有地線）。重跑：

```
python design/fox_frames/cut_fox.py      # 去背、逐欄清地線（腳下留 4 px 當鞋底線）、切格 → D:/stake-tmp/fox/cut
python design/fox_frames/export_fox.py   # 統一比例、停格表、寫 webp／castDrawnData.ts／assets.ts／castDrawnExtents.json
node design/measure_cast.mjs             # 版位重量（full=true 時只看畫格）
```

- 比例：每張圖依「該張原圖的站姿高度」縮到 600 px（`SHEET_REST`；只有歡呼的 61/70/71 用歡呼高度 ÷1.015 推）。錨點＝地線上的腳中間，所以起跳三張保留離地高度。
- 每段的第一張和最後一張都用 `00-rest-master.png`，片段之間、回待機都是同一張圖。
- 待機：定稿長停＋眨眼。眨眼原圖是整隻重畫，ECC 對齊頭部後只把兩隻眼睛貼回定稿（`blink_faces`），身體不抖。尾巴 4 張（10_）沒用：整隻重畫會抖，要用得先重畫成只有尾巴的分件。
- 停格表照 TANUKI_動畫需求單，加總＝骨架片段長度；win_big／loop／end 骨架是 1.4／1.2／1.0 s（需求單寫 1.6／1.6／0.8），已等比換算。gaze 第 4 張 0.60 s 出手，對 throw 0.62 s。
- 火花起點：沒有引信，Cast／Transition 從人物靠盤面的墨跡邊、身高 63%（gaze 4 指尖）飛出。
- 舊的 Tunnel 女出納／礦工畫格移到 `design/_castDrawn_tunnel_old/`（不打包）。
- 中間格：`make_inbetween.py` 產生 21 張編輯輸入圖到 `fox-oine/inbetween/`（說明在那裡的 README）；回來後 `cut_inbetween.py`，`export_fox.py` 會自動換 15 張停格表。
- 12-05 中間格已收：21 張切好，撥算盤 15 張、指盤面 14 張（gaze_m3 畫成雙拳在胸前、不是手伸一半，拿掉，時間併給關鍵格 3，出手仍 0.60 s）、大獎 15 張（頂點仍 0.40 s）。win6／winm6 腳下的地線虛線由 export 的 `drop_ground_dashes` 清掉。畫格共 65 張、4.1 MB。
- 12-06 第二批中間格單：小反應、失望、跳舞循環、收尾共 25 張（`make_inbetween.py react dud loop end`，說明在 `fox-oine/inbetween/README.md` 第二批）。收圖後 react/dud 換成 15 張、loop 12 張、end 11 張，總長不變。
