# Static Shift v34 候選／math v3：官方自查「讀程式」那一半（2026-12-29）

由 stake-compliance 子代理只讀程式做的，沒開瀏覽器。原始結果：**32 PASS、0 FAIL、1 AT RISK、7 要人看、1 不適用（41 條）**。
審的是 09:52 的文字檔＋09:53 的暫存包；之後的修正列在下面，修完用字掃描重跑一次。

## 一項有風險：[171] 重播讀取失敗
- 原本：`ResumeBet.svelte` 沒有局也把 `stateReplay.waiting` 設成 true，按空白鍵／Enter 進去後，「0x／贏 0.00」的重播卡（z 160）蓋住錯誤框（z 50）。
- 已修：`stateReplay.waiting = !!stateBet.betToResume`。實機結果見 REPORT.md。

## 建議事項的處置
| # | 內容 | 處置 |
|---|---|---|
| 1 | 不開放購買的地區，橫式購買牌還點得開 | 已修（`BuySign.svelte` 看 `disabledBuyFeature`） |
| 2 | 非英文重播卡的模式名是英文 | 已修（`ReplayIntro.svelte`） |
| 3 | 用鍵盤觸發免費遊戲後購買牌卡在亮著 | 已修（`BuySign.svelte`、`MummyBar.svelte`） |
| 4 | iPhone 換曲時新的一首從靜音開始，可能被暫停 | 已改（`setMediaLevel` 第三個參數看玩家音量），要真 iPhone 才能確認 |
| 5 | 英文購買選單寫「FREQUENCY SELECT」 | 改成 BASE BET，社交版 PLAY AMOUNT |
| 6 | 數字格式沒指定語系（德文瀏覽器 10.000×／10,000× 混用） | 已修，一律 en-US |
| 7 | 錯誤框開著時快捷鍵會把它換成規則頁 | 已修（`StaticUI.svelte`） |
| 8 | Shift+A 開的是共用的自動轉視窗，有停損／停利，規則頁沒寫 | 沒改（共用件，各款都這樣） |
| 9 | 遊戲描述檔寫了 RTP 和最大獎（G11 不准） | 已拿掉；`5x4` 改寫成 5 reels, 4 rows |
| 10 | 沒有 `<title>`、`MAX_WIN` 手打、規則頁只有英文 | 補了 title；規則頁英文是各款慣例，沒改 |

## 數學對文字：全部相符
base 96.050000%、bonus 96.070000%、superbonus 96.090000%，最大 10,000×（1/981,660、1/19,558、1/13,021）；27 個賠率值、20 萬本的派彩、觸發局數、收集規則都對過，另抽 2.8 萬本重算 ways。

## 社交用語
每個 HTML 面板 × 16 語言＋br／不明／空白 × XSC、XGC × 網址開或地區設定開，共 1,824 段：0 個禁字、0 個 `$`、0 段非英文。修完上表後重掃一次，結果相同。畫布上的字是讀程式確認，另跑 `design/check_social_words.mjs` OK。

## 要人看的
[217]、[253] 美術與相似度；[107] 真 iPhone 聽音量；[193]、[194]、[195]、[243] 由實機那一半看（見 REPORT.md）。
