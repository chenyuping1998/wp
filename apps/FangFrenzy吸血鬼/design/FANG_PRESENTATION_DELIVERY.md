# Fang Frenzy 主遊戲與演出接入

此為第一輪接入紀錄。後續已完成關節式獎圖精修、專用絨布過場與瀏覽器演出驗證，最新狀態以 [FANG_ACTING_V2.md](FANG_ACTING_V2.md) 為準。

2026-11-09。本輪延續既有 FangFrenzy吸血鬼，完成可編譯的主題接入；尚未宣告整款通過實機驗收。

## 過場與得分線

- 過場使用伯爵同一張酒紅披風材質與五隻拍翅蝙蝠，1.3 秒完成。畫面遮滿後才執行原有 cover 回呼；進出畫面皆有覆蓋範圍檢查。減少動態時改為 220ms 紫色淡入淡出，切換點有全遮蓋平台。
- 得分線只經過 book 實際有付獎的位置，不把三連線延伸成五連線。銀色細線靠近符號腳邊，最多三隻蝙蝠依獎額沿線飛過，留下酒紅短尾跡；月牙印與哥德金額牌避開臉部。
- 每格只觸發一次符號動作；最後亮起的格子保留完整 1.5 秒動作時間，依一般 / Turbo / FG Turbo 速度換算。新的演出、取消或卸載都會清理舊時計。
- H1 棺材有獨立棺身與棺蓋；H2 杯傘、吸管與液面局部動；H3 蒜芽與臉頰動；H4 翅膀動；W 換笑臉與眨眼；S 護身符獨立拍翅；低階字母從固定牌面浮起翻轉。
- 大獎牌改成銀紫哥德牌面與月光底，實際銀色月光幣有十個翻面格。移除原有星星噴發及硬邊擴散光環，改為成對蝙蝠。

## 主遊戲素材

- 主遊戲、FG 鐘樓、Hold & Spin 地窖都有本款底圖。動態採獨立窗簾、程式燭火、懸鐘、鐘舌、鏈條、飛蝙蝠及可開啟棺蓋；底圖先移除對應火焰與棺材，避免雙影。
- 伯爵使用正面 mascot-rig 模板，八個動作、三個表情與獨立披風網格；角色站位避讓第四版下注列。保留原有 throw / release 事件介面。
- 輪盤、買入牌、下注列及彈窗改成夜紫、銀藍與酒紅。內部 Mummy / Scarab / Sun 的 ID 保留相容性，不影響數學模式名稱。
- 35 個原創程序音檔：三段哥德華爾滋循環、伯爵非語言反應、披風與蝙蝠聲、月光升級與大獎短句。一般按鈕、停止輪等通用聲仍使用原有具授權素材。音源腳本與 SHA256 清單在 source/fang_delivery/audio/。
- 保留來源 PNG 版本及原有授權資料。仍有未使用的木乃伊 registry / 舊網格檢查素材，不將其當作新素材的驗證證據。

## 本輪驗證

- check_fang_presentation：實際付獎路徑、一般與 Turbo 最後一格時序、過場遮蓋、四種局部網格 181 幀逐三角形檢查。曾檢出翅膀、蒜芽、杯傘接點翻折，已修正權重與擺幅；最小三角形面積比 0.229，沒有翻面。
- check_fang_art：透明邊界、256px 規格、中央亮度對比、八個人物動作與三個表情。低階字改用實際可呈現粗字的 Lilita One，避免可變字型被渲染成細線。高階最低亮度 71.1、低階最高 61.1。
- verify_fang_audio：35 檔通過 44.1kHz、峰值、循環接縫、片尾、BGM 響度及 SHA256；含原通用素材的 runtime 音效共 5,501,372 bytes，低於 10MiB。
- 最新型別基線檢查通過；保留 22 個繼承錯誤，沒有提高容許基線。
- 完整建置已通過，紀錄在 E:/stake/tmp/fang-build-final.log；輪盤配色微調後再次打包的紀錄在 E:/stake/tmp/fang-build-palette.log。
- check_production_assets：172 個素材 URL 在網站根目錄與多層上傳目錄都維持正確相對路徑，伯爵所有 atlas 頁及十格銀幣圖集均存在。

## 檢視與限制

演出預覽：http://127.0.0.1:4355/design/qa_presentation/index.html

在遊戲目錄執行 node design/serve_presentation_preview.mjs 可啟動。直接載入正式 FangScene、FangSymbolWin、WinLines、TransitionAnimation、FxBurst，只替換版面與事件來源；沒有帳戶、RGS 或下注。可切換三種背景、重播符號動作、得分線、披風與 Turbo，並手動開啟本款音效。

本輪瀏覽器及 Windows 驗收工具連線逾時，因此尚未取得新版主遊戲的瀏覽器實際截圖，也未完成正式 RGS 整局、手機與輪盤結算的人工畫面驗收。已有讀取頁的舊版驗收紀錄與截圖仍僅代表讀取頁。不得把素材接入與程式檢查通過，當作整款視覺驗收完成。

素材總覽：source/fang_delivery/symbol_contact.png。主要重建腳本：prepare_fang_art.mjs、install_fang_textures.mjs、install_fang_count.mjs、build_fang_ui.mjs、build_fang_audio.py。
