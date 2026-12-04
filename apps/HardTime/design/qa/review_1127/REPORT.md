# Hard Time 全面優化 — 2026-11-27（驗收中）

平台基準：front v23 / math v3，approval new、locked、closed，尚未核准。本輪授權為直接生圖、修正、驗收、上傳及 publish；未修改審核版本。

## 已實作

- H1 鑰匙、H2 手銬、H3 鐵盒、H4 杯匙、H5 計數布、W 帽、S 鐵門、SW 探照燈各一套八拍招牌動作：原靜止圖 → 六張對位的模型畫稿 → 原靜止圖。共 48 張 384px lossless WebP，2,520,466 bytes。原始生圖、prompt、SIFT 對位與固定區像素比對見 art-generation.json、raw/、frames-export.json。拒用碰到 sheet 邊界的候選；透明區雜訊已清理，未改人物／骨架。
- 待機、中獎與 W/S/SW 落地整合，跨遮罩層的動畫以相同 cell、raw symbol 和時間繼續，陰影與邊緣使用同一張動作圖，減少殘影。自動轉及免費遊戲在換盤前讓已開始的招牌動作結束。
- 修正原本以 animationName 判斷 sprite 動畫、導致中獎層判斷失效的分支。
- Pixi 不支援的四處陣列填色改為真正的 FillGradient，免費遊戲標牌與 GoldText 會顯示完整金屬明暗。
- Spin 圖示、載入畫面與大獎 burst 排程改 rAF；保留原有節奏。SymbolSprite 淡入淡出進度夾在 0..1，處理 rAF frame time 早於 performance.now 起點時造成負色彩的錯誤。
- 補網頁標題、canvas block 與頁面邊界。數學、配表、音效與人物原稿／rig／動作未改。

## 已保留的失敗紀錄

- attempt-before-clockfix/：1024×768 真實遊戲拋出 Unable to convert color；時間邊界修正後重新驗收，不把這份紀錄當通過。
- attempt-modal-navigation/：QA 從確認頁只退一層，回到購買頁後下一尺寸仍被 popup 擋住。工具改為按真正頂層關閉按鈕，循環退完；產品沒有因此修改購買行為。
- build-final.log / build-native.log：Rosetta Python 啟動 universal Node 成 x64，找不到 arm64-only Rollup optional module。直接從原生 shell 執行後型別與 Vite 成功，沒有重裝、清空 modules 或改 lockfile。

## 發布閘門

完整尺寸／book／人物逐格／語系／社交／重播／聲音與靜音仍在驗收中；在收據與 REPORT 明確更新完成以前，本檔不代表已發布。
