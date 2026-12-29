# Tan Lines 落地緩衝 2026-12-29

本機修改。平台及 upload 仍為 v17。兩人都保留原素材、觸地 0.2 秒、沙塵音效與 1.2 秒總長，蹲至最低由觸地後 3 格延至 6 格，站起時以頭、腰、膝、腳踝引導網格，胸部慣性計入起身高度。切回 Spine 的第一格延續最後一張手繪圖。

- game60.mp4 為本機測試版桌機遊戲擷取，依序為主遊戲、免費遊戲。1440×900 取場邊區，牌本 9 與 62588，60 fps 共 366 張。另測 390×844 直式 65 張，沿用原本無場邊人物版面。三次均無瀏覽器錯誤，非實體手機。
- compare60.mp4 左為上一輪本機晃動版，右為本次。先原速再三分之一速。固定腳下原點看動作，移入畫面請看遊戲實拍。兩人各 72 對畫格，逐格比對手繪網格，翻面 0。觸地至站起（第 12 至 36 格）的相鄰整畫面 RGB 平均絕對差峰值，主遊戲 16.3 → 9.0，免費遊戲 23.6 → 14.7。這是畫面跳動幅度，非裝置幀率。
- silhouette_diff 對上一輪本機版，106 格共 1166 LOST、1188 GAINED。regions.json 為逐區記錄，changes 圖按畫格合看所有區域（紅減綠增）。差異對應蹲姿緩衝、起身、手臂接球與轉身時機，未見新增破口。接球原圖手臂與排球仍有明顯換姿，慢放可辨。
- [Claude 複查](../../../../../../qc-hub/claude-review/reports/tan-lines/20261229-131848-cd1c95/index.html) 沿用相同原畫證據，待確認 0。17 項風格建議中，兩人的 trans_back 首次換姿已以執行時網格及時間曲線處理。主遊戲 idle 手腕與服裝兩項維持原圖，前輪已查。主遊戲 win_01、win_02、win_03 兩項、trans_in、trans_out 共六項，免費遊戲 win_025、win_03 兩項、trans_in、trans_loop、trans_out 兩項共七項屬其他表演節奏，維持原設定。
- 驗證指令為 node design/check_landing.mjs、node design/check_cast_follow.mjs、node design/check_board_keyed.mjs。重建網格使用 /Applications/anaconda3/bin/python3 design/build_landing_grids.py。
