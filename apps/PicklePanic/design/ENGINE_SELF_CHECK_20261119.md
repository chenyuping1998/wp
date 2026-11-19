# Pickle Panic — 官方送審自檢（2026-11-19）

受檢版本：`apps/PicklePanic/build`（commit c2d11385 = 已發布 front v19 + 重播中按轉修正），
試玩包 `dist/picklepanic-1119`（:4189，假 RGS）。數學：`upload/PicklePanic/math`（= 平台 math v2）。
方法：無頭 Chrome 實跑（只送鍵盤／滑鼠），假 RGS 另做一份自檢版（請求紀錄、開場餘額、自訂下注級距、
未完成局續局、百萬級注額），只放在 scratchpad，不動試玩包。腳本：scratchpad `tools/sc_*.mjs`。

## 1. 總結

官方條目 41 條：**38 PASS · 0 FAIL · 0 AT RISK · 2 NEEDS A HUMAN · 1 N/A**（[195] 原為 AT RISK，同日修正後 PASS，見第 2 節）。
除 [275]、[213]、[223] 是讀 build 檔判定，其餘都在無頭 Chrome 實跑。
house 檢查：置中 0 偏差、角色殘影 PASS；兩項這輪沒重做。

另外修了一個不在官方清單、但審核看得到的問題：**閒置重播中按轉，亮著的 Wild 跟著轉輪往下滑約
0.5 秒，0.54 秒時畫到盤框外面**（v19 每次都會發生）。修正後按下的那一刻亮框就收回，
按下後還畫在「中獎層」的格數從 27–28 格降到 0（5 次實測，按下瞬間都有 2–8 格亮著）。
對照圖：`design/qa/selfcheck_1119/重播中按轉_前後對照_1119.jpg`。

> 更正（同日）：c2d11385 的 commit 訊息寫 v19「30/73 格有整格空洞」，那是量測工具的誤判——
> 亮著的圖騰被搬到中獎層後，工具沒把只有 1–2 格的那一欄算進去；按下前就已經量到。
> 影片裡沒有空格，真正的毛病是上面說的圖騰滑出盤框。

## 2. FAIL／AT RISK

**[195] 小視窗 400×225 — 原 AT RISK，同日已修（Stone 11-19 選「修」）**
- 找到的：注額選單在 400×225 一次只看得到 2 列（列表可以捲），DONE 鈕在面板外、看不到，只能按 × 關；
  購買確認一打開只看到說明和「100×」，**金額 $100.00 和 CONFIRM 在視窗下方**，要在視窗內往下捲才出現，
  沒有提示。800×450、手機、桌面都完整。圖：`design/qa/selfcheck_1119/小視窗400x225_注額與購買確認_1119.jpg`。
- 修好的樣子：`InlineBetMenu.svelte` 在高度 360 以下縮成 4 欄、列表自己縮，DONE 固定在底部；
  `ModalBuyBonusConfirm.svelte` 同條件下金額和 CONFIRM 並排在底部。另外橫拿手機（844×390）的購買選單
  BUY 鈕原本被切在底邊，`ModalBuyBonus.svelte` 在高度 440 以下把插圖條縮到 58 px，按鈕完整。
  改前改後：`design/qa/selfcheck_1119/面板與小視窗_改前改後_1119.jpg`。

以下是畫面品質方面的風險（不是官方條目，但上次退件理由有
「Low quality assets」「Game Info could be more polished」）：

- ~~設定面板、餘額不足提示仍是灰底範本樣式~~ —— 同日已改成購買確認那套紙張樣式（Stone 11-19 選「換」），
  共用的錯誤卡、自動玩訊息也一起換；小視窗設定三列都看得到。改在 `Modals.svelte` 最後一段，只套共用面板。
- **小獎金額票蓋在盤面中央**（$5.35 壓住第 2–3 列圖騰）。位置由 Stone 決定。
- 說明頁一句用字不對：「every round bought from the **bet menu**」——買的地方是左邊罐子開的功能選單。
- 小獎字樣「1 WAYS」單複數。

## 3. 全表

| ID | 條目 | 結果 | 證據 |
| --- | --- | --- | --- |
| 181 | 開場向 RGS 驗證 | PASS | 第一個請求就是 `/wallet/authenticate`；`rgs_url=example.com` 時實際打到 `https://example.com/wallet/authenticate`（自己補 https）。bundle 裡的 twist-game／s3 網址是共用套件的範本常數，實跑從未請求。 |
| 274 | rgs_url 錯誤 | PASS | 停在「Sorry, something went wrong. / TypeError: Failed to fetch」，不繼續載入。 |
| 183 | 按下注送出 play | PASS | 空白鍵與轉輪鈕都送 `/wallet/play {amount, mode}` 並播完。 |
| 275 | 沒有 Stake Engine 載入畫面 | PASS | build 內搜 stake engine／powered by stake 等 0 筆；載入與重播都是自己的開場卡。 |
| 213 | 名稱 | PASS | Pickle Panic，無禁用字。註：index.html 沒有 `<title>`。 |
| 217 | 不當內容 | NEEDS A HUMAN | 看過角色與圖騰：兩位醃黃瓜廚師都是成人樣貌，FG 穿背心；H4 是酸黃瓜條（不像葉子）。 |
| 253 | 和現有作品區隔 | NEEDS A HUMAN | — |
| 242 | 下注參數照 authenticate | PASS | 改給 1/1.25/1.5/2、預設 1.5：開在 $1.50，上下只在範圍內、到頭停，選單只列這 4 個，送出 1.00。 |
| 187 | 未完成局恢復注額 | PASS | 一般局與免費遊戲局（注額 2.00）續局後都顯示 $2.00，下一注送 2。 |
| 219 | 幣別 | PASS | €／CA$／MX$／¥ 都正確，兩位小數（日圓照 10-23 規定也兩位）。 |
| 273 | 一分以下獎金 | PASS | 0.01 注、0.3 倍 → WIN 顯示 $0.003。 |
| 221 | 零獎不送 end-round | PASS | 連兩局 0 倍：只有兩個 play；6.8 倍那局才送 end-round。 |
| 222 | 餘額不足不送單 | PASS | 開場 0.50：轉輪鈕、空白鍵、自動玩 START、購買卡（變灰顯示 INSUFFICIENT BALANCE）都 0 個 play，跳提示；開場 2.50 長按空白鍵 22 秒：打 2 局停在 $0.70 並跳提示，0 個 ERR_IPB。 |
| 228 | 空白鍵下注 | PASS | 送單，頁面不捲動。 |
| 227 | 主畫面不捲動 | PASS | 四個尺寸滾輪後 scrollY 仍 0。註：文件比視窗高 4–5 px，靠 overflow hidden 鎖住。 |
| 104 | 自動玩要確認 | PASS | 按一下只開「AUTO SPIN」面板，0 個 play。 |
| 31 | 高價模式要確認 | PASS | 按購買卡只開確認視窗，寫明「100× / $100.00」，0 個 play。 |
| 107 | 可完全靜音 | PASS | 靜音後兩個 AudioContext 的輸出 RMS 閒置與轉輪中都是 0（攔在輸出端，任何聲音都會經過）。 |
| 25 | RTP 與最高獎 | PASS | 說明頁 96.02／96.04／96.06%、10,000×；查表算出 0.9602、96.04/100、144.09/150，最高都是 10000。 |
| 24 | 每個圖騰賠率 | PASS | 9 種圖騰 3/4/5 連和 game_config.paytable 逐一相同；罐子數值（一般 1–50×、免費 1–250×）和數學相同。 |
| 26 | 中獎方式 | PASS | 1,024 ways、左到右相鄰、數量相乘、同圖騰只算最高。 |
| 27 | 每個模式有說明與價格 | PASS | Diner Service 100×、Extra Dill 150×，和 index.json 的 cost 一致。 |
| 29 | 免費遊戲與重觸發 | PASS | 3/4/5 Scatter 給 10/12/15 轉，不能重觸發，計量表 4/8/12 各 +10，與數學一致。 |
| 235 | 每個按鈕都有說明 | PASS | 購買罐、選單、Info、Pay table、Settings、音量、餘額、注額、上下、轉輪（含空白鍵／Stop）、自動玩、加速。 |
| 185 | 免責聲明 | PASS | 完整一段。 |
| 266 | Mystery 機率 | N/A | 沒有顯示機率的功能。 |
| 193 | 1024×576 | PASS | 下注、中獎、截圖 vp_1024x576_*。 |
| 195 | 400×225／800×450 | PASS | 兩個尺寸都能下注、開自動玩、開購買選單＋確認、選單→Info。400×225 的注額選單 DONE 原本看不到、購買確認要捲才看到金額，已修（見第 2 節）；另驗 844×390、740×360。 |
| 194 | 425×812 手機 | PASS | 觸控點轉輪送出 1 個 play；注額選單（到 $1,000,000.00）、自動玩、購買＋確認、選單→Info 都完整，Info 42 張圖全載入。 |
| 223 | 禁止雙擊縮放 | PASS | `maximum-scale=1, user-scalable=no`。 |
| 239 | 英文 | PASS | 沒有翻譯鍵、undefined、NaN。 |
| 240 | 不支援的語言 | PASS | lang=zz 全部英文。 |
| 77 | 社交用字 | PASS | 稽核器先塞「a pay-anywhere slot」反向測試抓到；開場、主畫面、選單、Info 與 Pay table 捲到底、購買選單與確認（「Enter 10 FREE SPINS directly for 100× your amount」）、免費遊戲開場、結算（TOTAL WIN 17.86 SC）、大獎、餘額不足提示、注額選單、自動玩、設定全部 0 筆。 |
| 78 | SC／GC 沒有 $ | PASS | 1,005.80 SC／GC。 |
| 225 | 模式名稱 | PASS | Diner Service／Extra Dill；社交模式選單標題 FEATURES。 |
| 188 | 重播社交用字 | PASS | 重播卡：Play Replay、Base Play、Feature Multiplier、Total Play Amount、No plays will be placed。 |
| 171 | 重播能播 | PASS | 只呼叫 `/bet/replay`，0 個錢包請求；整局播完結果留在畫面；下注列只剩重播鈕。 |
| 172 | 選填參數 | PASS | currency=EUR&amount=5000000 → 注額 €5.00、總贏 €21.00。 |
| 173 | 可再看一次 | PASS | 按重播鈕重新播同一局。 |
| 174 | 顯示成本與倍率 | PASS | 購買模式：Feature Multiplier 100x、Total Play Amount 100.00 SC。 |
| 243 | 小視窗重播 | PASS | 400×225 購買模式重播整局播完（11.90 SC）。 |

其他：執行時只連 localhost（沒有外部字型／CDN）；全程 0 個主控台錯誤；中獎金額等於注額×倍率（6.8× → $6.80、4.2×€5 → €21.00）。

## 4. house 檢查與要人看的

- 文字置中（ui_center_audit）：桌面主畫面、注額選單（預設級距）、購買選單、自動玩、選單、設定、提示 0 偏差。
  注額選單 4 位數以上的金額量到低 1.5 px 是逗號往下伸的量測假象；手機 Info 操作說明裡「BET」小圖示的字
  本來就在上方（仿下注列的 BET 框）。購買選單的「×」超出外框 5 px，但它沒有可見外框，看不出來。
- 角色殘影（check_cast_underlay）：MG、FG 都 PASS（手肘以下 0–0.2%）。
- 演出卡片上的角色要動：開場三張卡在動（0.5 秒內 8.3 萬像素變化）、最大獎牌匾兩位廚師在晃；免費遊戲開場卡上沒有角色。**FG 砍圖騰插入動畫這輪沒拍到**（程式 10-16 驗過後沒改；10-21 換粗廚師圖時驗過）。
- 角色整體驗收（各肢體圖層、全部動作逐格）：這輪沒重做；角色圖從 11-01 後沒改。

要 Stone 做的：
1. 聽第三版音效（上次退件有「Bad sound design」）。
2. 用實體手機玩一輪：音效解碼後約 140 MB，看會不會卡或重載。
3. 決定小獎金額票的位置。
4. 看改前改後圖，決定這版（重播修正＋紙張面板＋小視窗）要不要上傳發布；上傳後在網站送審。

## 5. preflight（11-19）

1 FAIL · 5 WARN：
- FAIL A3：聲音開啟圖示被當成「懸停圖和靜止圖同檔」——已知誤判（那是開啟狀態的圖示，不是懸停）。
- WARN A1：build 鏈沒有 check_symbol_idle。
- WARN A5：bgobj_steam_0/5、button.png 被判為平塗（蒸氣是刻意的墨線雲）。
- WARN A9：ModalBuyBonus.svelte 一行註解提到 Go Banandit（玩家看不到）。
- WARN B3：staged 前端 ≠ 新 build —— 這版還沒打包，預期中。
- WARN B6：封面背景亮度接近門檻（p10 = 23）。
