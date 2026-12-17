# Tunnel Teller

發行範圍：Only on Stake（house-rules G8；Stone 12-03：每一款都只上 Stake）

正式包：/Users/stone/stake-engine/upload/TunnelTeller/。

平台 silver-stars / tunnel-teller：**前端 v11、數學 v3 已發布（2026-12-04）**（v11 前端 30 actions：上傳 28（新 JS 包、版本檔、index.html、環境音 2 檔、背景物件與大獎零件 22 件 webp、ttBonusBack.webp）、刪 2（舊 JS 包、ttBonusBack.png）；上傳後重新計畫 0 差異；數學沒動；審核 locked、open:false 未動，未送審）。

v11（12-04，Stone：「參考最近上線的那幾款的優點還有星城抄錄的範本來瘋狂優化 我要超越 達到專業遊戲大廠的水準 直接做到上傳發布先不要問我」；節奏與數學都沒動，報告 new-games/tunnel-teller/polish-1204/REPORT.md）：
- 背景會動的東西重做（舊的是左上角三個貼紙小圖示）：Codex 照底圖線條畫一套物件（art/2026-12-04-polish），放回底圖自己的位置——MG 橫梁吊燈＋光暈閃爍、礦車沿鐵軌從隧道開出再退回、橫梁落砂、金脈閃光；BONUS 銀行吊燈、金庫門轉輪、門邊與門框閃光、時鐘（空間夠才畫）。每樣只畫在碰不到盤面、人物伸手範圍、下注列的地方（game/scenery.ts），各尺寸 3–5 樣。大獎時背景壓暗。
- 橫式 MG 的 logo 用鐵鏈吊在橫梁下、掛在盤面上方；其他情況角落 logo 定時閃光。
- 停輪盤框震＋落塵（炸藥、火花命中、觸發更大）、BONUS 落幣與開岩震動。
- 大獎：畫的放射光＋木刻光芒外圈、金塊金幣噴泉逐級變密、每級開場震動、木刻印刷字標題、退場往下掉；點一下／Space／Enter 跳到最終金額（畫面、等待、音效、角色收手一起跟）。
- 開場揭幕（按 START 後 1.1 s：落砂、五輪由左到右落下）；兩根炸藥預告時音樂收成低通；線獎金額跑數字；中獎線改成畫的引信繩（取代程式畫的線）。
- 環境音：礦坑（滴水、遠處敲石、木頭吱響）、銀行大廳（掛鐘、遠處櫃台鈴），本機 CC0 錄音。
- 自動轉選中次數改墨色大字。
- preflight 剩 4 WARN：A5 格底平塗（ttBoardWells 只在牌卡下面，靜止與轉動都被蓋住，打包版轉動格看過）＋直式轉鈕列層級（同 v10）；A9 六個檔只有內部歷史名稱；B11 整包 72 MB（數學 67 MB 為大宗，ttBonusBack 已改 webp）；B13 X 宣傳包送審前做。

v10（12-03，Stone：「都換 我要專業專案的水準」）：所有程式畫的介面改成一套畫好的木刻零件（Codex 生圖 art/2026-12-03-ui-kit，九宮格 PaintedPlate.svelte＋CSS border-image）：下注列底板、購買按鈕（含 hover）、BET 框與等級槽、± 鈕、選單／自動轉面板、選項按鈕、音量槽與黃銅燈旋鈕；BONUS 頂條木牌＋黃銅局數燈、紙票數值標籤、安靜深色底板＋層架；EPIC 金額紙票、「按任意處繼續」吊牌、載入進度槽；錢袋 WILD×n 紅牌；小圖待機火星與燭火改畫的閃光；所有 HTML 彈窗（購買、確認、下注金額、自動轉、設定、通知、賠率、說明、重播卡）木框＋紙票＋紅鈕，不再有灰色預設按鈕。preflight 0 FAIL（WARN 同一組）；打包版 BONUS 一手＋線獎一手 0 錯誤、0 讀取失敗。報告 new-games/tunnel-teller/review-1203-chrome/。

前一版：**前端 v9、數學 v3**（v9 前端 5 actions：新 JS 包、版本檔、index.html、ttTeaseFrame.webp；刪舊 JS 包；上傳後 plan 0 差異；發布前審核 locked、open:false 未動，未送審）。

v9（12-02 晚，Stone：「兩根炸藥的預告框和橫幅還是程式畫的框 可以處理嗎」）：兩根炸藥預告改到轉動的輪子上面，用卡片木框改金色拼成整欄的框（ttTeaseFrame）、兩顆火花沿框繞、火星往上飄，其他已停的格子連格底一起壓暗、只留兩根炸藥亮（炸藥身上程式畫的圓圈改成畫的放射光＋發亮）；預告只在前面的輪都停了才出現。MAX WIN 橫幅改成大獎第 4 級的金色畫板（字墨置中在金面）。中獎壓暗時格底也一起暗（圓形圖騰後面不再露出米色格底）。check_review_tags 程式畫框的兩條 WARN 消失。preflight 31 PASS／4 WARN（A5 剩格底平塗＋直式轉鈕列、A6、A9、B11）／1 INFO／0 FAIL。打包版拍差一根沒補上 #5231、補上第三根 #11、大圖線獎 #153：0 錯誤、0 失敗請求。報告 new-games/tunnel-teller/review-1202-tease-banner/。

前一版：**前端 v8、數學 v3**（數學 70.6 MB 合規 pass、前端 8.7 MB／scratch 318 檔，publish changed=true；發布前審核 locked、open:false 未動）。前一版：前端 v7、數學 v2；v7＝字墨置中的字距量法改成和 pixi 相同（舊 Safari 不支援 canvas letterSpacing 時標題不偏），4 actions。v6：數學上傳 8 actions（4 書檔＋4 查表，合規 PASS）、前端 90 actions（86 張手繪角色格、新 JS 包、版本檔；刪舊 JS 包），上傳後 plan 0 差異、publish changed=true、get_game 確認 front v6／math v2。approval=null、各版 approved=[]；未送 Start Approval，未核准上線。

v8＋數學 v3（12-02 晚，已發布）：
- 數學 v3（Stone：「buy bonus 後面兩個是 80 跟 250 倍，250 的起伏要比 80 的大」「fg 硬幣轉出率可以低一點點，才不會那麼拖」）：Vault Bonus 55→80×（錢袋＋女出納 ×2，即舊 79× 那檔）、Grand Vault 79→250×（錢袋 ×2、炸藥 ×2、女出納 ×12）；BONUS 掉幣率 0.08→0.07，上排銅堆 874 權重移給銀堆補回價值（自然 BONUS 12.8→12.0 輪）。RTP 不變 96.03／96.04／96.05／96.07%，最高 15,000×。發布後每成本：80 檔 sd 3.16、中位 0.58、≥成本 22%；250 檔 sd 3.35、中位 0.22、≥成本 14%、≥5 倍 4.1%。stakecli 2★／3★ PASS，check_books 160000/160000。紀錄 math-sdk/games/TunnelTeller/design/logs/*v3*_1202.log；v2 備份 library/_v2_backup_1202/。前端：16 語購買說明、購買卡片（grandWeights／highVolatility）、config.ts。
- front（12-02 v7 退件『Poor animations ×2：The symbol win animations could be improved』）：圖騰中獎重做，節奏不動（每段仍 1.0 s）。沒中的格子壓深；中獎格蹲→1.3 倍→停 1.12＋白閃、放射光（獨立一層、裁在盤面內）、四顆金星、卡框換成自己的木框改金色（取代程式畫的細框），結束 160 ms 緩回；畫的火花沿線跑、中獎格一格一格點亮；小圖礦石／齒輪／繩子和彩金礦石新增手繪中獎逐格（Stone 選手繪，程式切件版不進遊戲），大圖等原逐格中獎時 1.25 倍速；金額牌放在中獎最少的那一列；閒置時每 1.6 s 整組中獎格重演（不擋下一手）；待機逐格只從第一張開始。驗證：autoplay 109 手週期對 12-01 差 ≤0.064 s；中獎逐格正常／turbo 共 115 個全部 2→7 演完；報告 new-games/tunnel-teller/review-1202-symbol-wins/REPORT.md。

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
