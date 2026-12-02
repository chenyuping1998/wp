# Tunnel Teller

正式包：/Users/stone/stake-engine/upload/TunnelTeller/。

平台 silver-stars / tunnel-teller：**前端 v7、數學 v2 已發布（2026-12-02）**；v7＝字墨置中的字距量法改成和 pixi 相同（舊 Safari 不支援 canvas letterSpacing 時標題不偏），4 actions。v6：數學上傳 8 actions（4 書檔＋4 查表，合規 PASS）、前端 90 actions（86 張手繪角色格、新 JS 包、版本檔；刪舊 JS 包），上傳後 plan 0 差異、publish changed=true、get_game 確認 front v6／math v2。approval=null、各版 approved=[]；未送 Start Approval，未核准上線。

v6＋數學 v2（12-02，Stone：「tunnel動作很怪 全面檢視 必要的話也可以向相撲侯改成逐格影片，還有我想要ＷＩＬＤ翻倍數多出一點，然後翻出的倍數好像沒有置中」「這個數字也沒置中 全面檢查各種框」）：
- 角色：七個動作改手繪逐格（礦工 指盤面點引信／沒補上聳肩／大獎舉炸藥／碰帽簷；女出納 伸手收集／大獎舉印章蓋章／碰帽簷），每個 8 關鍵＋最多 7 中間格，頭尾＝骨架靜止圖；骨架照跑（時間、throw 事件、佇列不變），只有待機呼吸循環仍畫骨架。86 張 webp 5.9 MB（static/assets/castDrawn）。骨架舊摸帽時女出納印章會消失，已不再出現。B18b 複查 report 20261202-103635-6b6b21：0 待確認。
- 大獎：四級牌各自版位；EPIC 金額加紙牌底（不壓插圖）。
- 數字：字墨置中（src/game/inkCentre.ts）＋照美術空白欄位放：倍數礦石 ×n、金塊 WILD（進緞帶）、SCATTER、錢袋 WILD ×n、BONUS 下排銀幣（原本低 12 px）、上排／錢袋／女出納／金庫 ×n 牌、計數列、大獎四級牌（各級各自版位）、BONUS 開場／結算面板。
- 數學 v2：倍數礦石每 12.33 手一次（v1 已發布 88.6 手），倍數照舊 2–30×（平均 5.4×）；線獎賠率 ×0.70（取 0.1 格點，5 WILD 15→10.5）；base 中獎欄位照原始形狀再微傾（reweight_bonus.py --base-fence，run.py 已接）。RTP 不變 96.03／96.04／96.05／96.07%，base 命中 1 in 3.343、BONUS 1 in 200，stakecli 2★／3★ PASS，check_books 160000/160000。

v5（12-01 下午，Stone：「還有 loading 頁、UI BAR 那些、FG 版面顏色有點太亂」）：載入頁換成木刻版（全亮礦坑背景、墨框進度條、三張手繪木框玩法板，直式直排、長語言自動縮字）；轉鈕在自動轉／待開始／停止時改用素面轉鈕（不再把方塊蓋在箭頭上，拿掉「+1000」）；BONUS 盤面背板內部壓成一片深色底（蓋掉對不上格子的抽屜與金球柱）、上排放在暖棕層架上、倍數改奶油牌黑字、鎖格退後；「×」在小字處改用標題字型（顯示字型的 × 小到像一點）。只改這些元件，演出時間、數學、角色都沒動。

v4（12-01 上午）：

（Stone：「摳爹接手亂改，節奏跟轉場要照參考遊戲」）演出照參考遊戲逐格重做——進／出 BONUS 轉場改成一鏡到底（火花飛進隧道→炸→從金庫的隧道口拉出；金幣噴出→閃白→礦坑裡金幣落下→紙霧）、BONUS 落幣改成「下排停在空白幣→上排把倍數打下來」、BONUS 結束改全螢幕閃白接大獎、大獎與面板放大到畫面約 70% 寬、三根炸藥發光加強、圖騰落地動作改兩倍速（一般遊戲每手回到參考 ±0.15 s）。轉場音效照新時間重做（只有 transition_in／transition_out 兩檔變）。數學、角色骨架與圖、盤面版面、背景未改。

驗收：new-games/tunnel-teller/revision-1201-rhythm-transitions/REPORT.md（參考／前版／新版對照圖在 evidence/）。

角色：B18b Claude 動作複查 report 20261201-125729-55ec6e（16 clips，12 項逐項處置；骨架與圖和前版逐位元相同，觸發原因是演出程式 bookEventHandlerMap.ts 改了）。

四模式 base 1×、buy_coin 30×、bonus 55×、bonus_plus 79×；RTP 96.03／96.04／96.05／96.07%，最高 15,000× 基本下注。數學仍為已驗 160000 books／reference 1000 局的 v1，未重算或重發。

最終 preflight：32 PASS、4 WARN、1 INFO、0 FAIL（與前版同一組）。A5：Banner／TeaseColumns 提示邊線、WinLines 線框、凹槽底是既定程式畫元素，正式盤框為原畫；A6：檢查器沒認出 Background.svelte，MG／FG 各有 3 個會動的物件；A9：6 檔只有內部歷史名稱，stage 掃描無玩家可見來源字；B11：ttBonusBack.png 3.8 MB 保留木刻原畫解析度；C1：31 處 shared 差異未改（本輪沒動 shared）。

實體 iOS／Android／Safari 與真錢 RGS 未測。平台回應：new-games/tunnel-teller/revision-1201-rhythm-transitions/platform/。
