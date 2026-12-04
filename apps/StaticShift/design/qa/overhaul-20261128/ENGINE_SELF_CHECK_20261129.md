# Static Shift：本輪 Engine 自查與驗收

2026-11-29。來源 `wp-banandit/apps/StaticShift`；成品 `upload/StaticShift`，實際打包版在 `dist/staticshift-playtest`。數學 v1 未改，7 個檔案逐 byte 對來源 publish_files 一致。

本輪是既有遊戲的動畫、聲音與資訊介面修正。下面區分本輪重測、沿用既有邏輯的靜態複核與尚未重測的部分；不把 11 月 14 日的整機報告當成本輪實機結果。

## 本輪通過

- 完整 build guard 鏈、資產、36 個音效映射、社交文案、12 種圖騰待機、兩位角色圖層/atlas 一致性通過。型別維持 7 個既有共用套件基準錯誤，本輪未新增。
- 動作工具 77 個測試通過（含新增的指向時序與持物聳肩回歸）；Claude 複查工具 36 個測試通過（含使用遊戲實際逐格次序/停格表的回歸）。
- 兩位角色每秒 60 格檢查，實際會播的 5 個骨架動作各 0/1198 手×格旗標；大獎另查真實逐格表的單次、循環及收勢，並非檢查已停用的舊大獎骨架。
- Claude 檢查涵蓋兩位各 7 組演出。15 個觀察項已逐項對照完整合成、來源層、60fps 測量、輪廓差分與遊戲 renderer；原報告及判讀完整保留在 `qc-hub/claude-review/acceptance/static-shift.md` 與本資料夾 `manual-character-review.md`。API 完成不等於人工驗收；風格意見也不保證未來評審會接受。
- 對最後發布 v21 的 atlas 與動作做比較：來源圖像/atlas 逐 byte 不變；只有 gaze、gaze_dud 骨架時序更新；idle/idle_fidget/react_small 沒有變。兩位 idle_fidget 輪廓差分均 0；gaze/dud 全部 LOST/GAINED 群組已看，都是手勢時序與主持人保留麥克風的預期變化，無露底缺角。
- 桌機 1440×900、1280×800、1024×768；直式 390×844、425×812、320×568；pop-out 400×225、800×450：購買、規則、獎表共 24 張畫面，無橫向溢出。規則與購買頁在短視窗內可垂直捲動。
- 打包版實際開機無例外、無 404。購買卡必須進確認頁後才會開始；只選卡時 wallet play 次數 0，對應 [31]/[222]。
- [107] 音樂與音效都通過同一音量設定。分析器測到正常 BGM 非零；在仍播放時將主音量調至零，連續 RMS = 0；見 `audio-mute.json`。新增的疊音亦追蹤音量，限制同時 12 個聲部，場景音樂採 650ms 交接。
- [25]/[24]/[26]/[27]/[29]/[235]/[185]：完整規則文案、控制說明、各模式 RTP/上限/價格、27 組派彩值與法律聲明均保留，改為可選分頁；數值仍由 config 產生。Base/Bonus/Super：96.05/96.07/96.09%，價格 1/100/150×，上限 10,000×。preflight 的數學 compliance 0 FAIL。
- [77]/[78]/[225]：靜態社交文案守門通過；打包版 XGC/social=true 購買頁 runtime audit PASS，顯示 GC、PLAY 與 TOTAL MULTIPLIER，沒有 `$`、BUY 或 BET。

## 保留的限制

- 本輪未拿實體手機驗證；使用獨立 Chrome 與直式/觸控尺寸。不能宣稱真機測試完成。
- 未重跑完整幣別矩陣、真實 RGS 斷線/續局、所有語言和每個 replay URL；這些程式路徑未改，仍參考既有整機自查，送審前需保留人工覆核。
- 400×225 的下注列小字可讀性屬既有風險，本輪三個資訊選單可捲動且不溢出。
- 本輪不變更數學、機率或最高獎金；角色繪格與電台題材原稿保留。這次改善不代表平台審核已通過。

## preflight 的逐條處置

- A5：Anticipation/FreeSpinCounter 的框與 v21 相同；SymbolWinAnim 新線條是繪製在既有繪製卡框外的收訊標記，非替代美術的空框。直式下注列使用本款 MummyBar v3，舊 portraitMenuScale/portraitStepScale 不控制這個版面。八尺寸已看。
- A9：來源名稱只在 constants、Modals 的註解及 vendored runtime README；沒有出現在玩家畫面。
- C1 INFO：與主 wp 的 31 處共用差異為既有工作樹狀態；本輪沒有修改任何 wp/packages 或 wp-banandit/packages，角色工具新參數預設行為維持不變。

preflight：0 FAIL、2 WARN、1 INFO、33 PASS。平台版本與上傳後的零差異結果另外寫在發布紀錄。

## 打包版最高獎流程補驗

實際打包版用已發布數學的 BASE book 1875，下注 1，本機測試錢包由 1000 → 999 → 10999，完整結算 10,000×。測試中按下跳過長計數與待確認牌，以驗證結算流程；演出完整幅度/逐格另由角色報告、實際 renderer 錄影與前段最高獎直式截圖佐證。不是平台真實錢包交易。數據與每次停牌文字見 packaged-max-progress.json。
