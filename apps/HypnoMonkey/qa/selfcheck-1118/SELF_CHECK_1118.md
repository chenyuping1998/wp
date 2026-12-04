# Hypno Monkey 官方 self-check（2026-11-18 送審前）

依 `wp/.claude/skills/stake-engine-slot/references/engine-self-check.md`（官方全文＋house notes）。
**實際跑的是打包好的前端**（`upload/HypnoMonkey/frontend` = 平台 front v20，math v4）：本機靜態伺服器 :4311＋假 RGS :4312（`qa/qa-1118/mockrgs.mjs`，局面用已發布 books，記錄每個請求）、無頭 Chrome（`qa/qa-1118/drive.mjs`）。批次腳本 `battery.sh`、`battery2.sh`，證據截圖都在本資料夾。
尺寸：1024×576、彈出 S 400×225、彈出 L 800×450、手機 425×812（device=mobile、觸控）。

## 1. 總結

37 PASS · 0 FAIL · 1 AT RISK · 2 NEEDS A HUMAN · 1 N/A（有實際跑遊戲，不只讀程式）。家規檢查另有 3 個小項。

## 2. AT RISK

- **[195] 彈出 S 400×225：左上角「時間＋遊戲名」那行字壓在 HYPNO 標誌上：AT RISK**
  - 找到：400×225 時共用的時鐘列印得很大（`19:26 HYPNO MONKEY`），白字蓋住標誌的「HYPNO」（`z400-top.jpg`、`p3-card.jpg`）。控制項都在、能下注、重播也正常，只有這兩行字互相重疊。v19 起就是這樣（這次節奏移植沒動版面）。
  - 修：400×225 這一級把標誌往下移或縮小，避開時鐘列（只動彈出 S 的版面）；改完在 400×225、800×450 重拍。

## 3. 全表

| ID | 項目 | 結果 | 證據 |
| --- | --- | --- | --- |
| 181 | 啟動 authenticate | PASS | 只打 rgs_url 帶的主機；所有請求只有 localhost:4311／4312 |
| 274 | 無效 rgs_url | PASS | `rgs_url=example.com` →「Sorry, something went wrong. TypeError: Failed to fetch」，不進遊戲（`s274-err.jpg`） |
| 183 | 下注送 play | PASS | `{mode:BASE, amount:1000000, sessionID}`，演完回合（`s183.log`） |
| 275 | 沒有 Stake Engine loader | PASS | 打包內搜 stake engine／powered by stake／engine-loader 0 筆，沒有 gif／lottie |
| 213 | 標題 | PASS | Hypno Monkey，無禁用字。家規 G7 查名：沒有同名老虎機；「Hypno」只有 Novomatic 的 Hypno Hippo（2013）、bet365 的 The Great Hypno，Stake 上搜不到；「Monkey」在 Stake 上很多（含我們已上線的 Sushi Monkey） |
| 217 | 不當內容 | NEEDS A HUMAN | 主角催眠師猴（成年男性）、FG 助手（成年女性），沒看到可疑內容 |
| 253 | 和現有遊戲區隔 | NEEDS A HUMAN | 6×5 任意位置＋倍數物件屬常見類型；馬戲團海報畫風、懷錶倍數、催眠題材原創 |
| 242 | 下注級距全取自 authenticate | PASS | 改成 1–3 五級、預設 2：開在 $2.00，上停 $3.00、下停 $1.00（箭頭變灰），選單只列 5 級（`b242-grid.jpg`） |
| 187 | 未完成局恢復下注額 | PASS | round.amount 2.5（預設 1）：演完那局（WIN $2.25）、送 end-round、下注顯示 $2.50，下一手送 2500000（`s187-*.jpg`） |
| 219 | 幣別 | PASS | EUR €、CAD CA$、MXN MX$、JPY ¥ 都是兩位小數（家規），無截字（`g2.jpg`） |
| 273 | 不到一分 | PASS | 下注 $0.01、0.2× → WIN $0.002（`sub-strip.jpg`） |
| 221 | 0 倍不送 end-round | PASS | 0×、0× 之間沒有 end-round；0.9× 之後有（`s183.log`） |
| 222 | 餘額不足不送 play | PASS | 按鈕、空白鍵：跳 INSUFFICIENT FUNDS、0 個 play；購買卡變灰標 INSUFFICIENT BALANCE、點了 0 個 play；按住空白鍵 22 s（餘額 2.5、下注 1）只送 2 個 play 就停並提示（`g1.jpg`、`g3.jpg`、`s222h.log`） |
| 228 | 空白鍵下注 | PASS | 空白鍵送 play |
| 227 | 不捲動 | PASS | 四種尺寸頁寬高＝視窗、overflow hidden、捲動量 0 |
| 104 | 自動要確認 | PASS | 按一下只開局數面板（∞／10…1000＋START），0 個 play |
| 31 | 高價模式要確認 | PASS | 購買卡寫 $100.00／$400.00；按下跳確認框寫「for 100× your bet」「for 400× your bet」，按 CONFIRM 前 0 個 play |
| 107 | 能關聲音 | PASS | 所有聲音只走 `Sound.svelte` 一個 AudioContext：音樂、環境乘「總音量×音樂」，音效三軌（主音效／小音效／人聲）乘「總音量×音效」；設定有三個開關＋滑桿 |
| 25 | RTP 與最高贏分 | PASS | 規則表 96.03／96.06／96.08、全部 15,000×；LUT 算出 96.0300／96.0600／96.0800%、最大 15000× |
| 24 | 每個符號賠付 | PASS | 9 個符號 8-9／10-11／12+ 與 math config 一字不差；Scatter 4/5/6+ = 3/5/100 |
| 26 | 中獎方式 | PASS | 8+ 任意位置、消除補落、懷錶只在有贏分時算、主遊戲乘總和、FG 累加總數、Scatter 不乘 |
| 27 | 每個模式說明＋價格 | PASS | Free Spins 100×、Super Free Spins 400×，和 index.json 一致 |
| 29 | 免費遊戲與加局 | PASS | 4+ Scatter 15 局；FS 3+ 加 5 局、無上限 |
| 235 | 每個控制都有說明 | PASS | 購買、選單、Info、Pay table、Settings、音量滑桿、餘額、下注、增減、Spin（含加速）、Auto Spin、Turbo、點擊略過、Esc |
| 185 | 免責聲明 | PASS | 官方全文 |
| 266 | Mystery 機率 | N/A | 沒有 Mystery 模式（index.json 三個模式、規則無機率） |
| 193 | 1024×576 | PASS | 盤面、人物、下注列、購買都在；購買選單要捲一下才看到按鈕，捲得到（`y-buyscroll.jpg`） |
| 195 | 400×225／800×450 | AT RISK | 都能玩；400×225 時鐘列壓標誌（見上） |
| 194 | 手機 425×812 | PASS | 觸控轉一手、送 end-round（`g4.jpg`） |
| 223 | 禁止雙擊縮放 | PASS | `width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no`＋touch-action |
| 239 | 英文 | PASS | 規則、賠率表、選單全英文，無 key／undefined |
| 240 | 無效語言 | PASS | lang=zz → 英文（`zz-grid.jpg`） |
| 77 | 社交用字 | PASS | runtime 稽核（XGC）0 筆：開場、主遊戲、下注選單、購買＋確認、自動、選單、規則、WIN TABLE、設定、大獎、低餘額、買 FS 一整局每 5 秒一次（26 次，含開場牌、進行中、結算牌） |
| 78 | SC／GC | PASS | 「1,000.00 GC」「16.40 SC」，沒有 $ |
| 225 | 模式名 | PASS | 社交：PLAY FEATURE、AMOUNT、WIN TABLE |
| 188 | 重播無禁用字 | PASS | XSC 超級購買重播卡＋播放中 0 筆 |
| 171 | 重播載入播放 | PASS | 只打 `GET /bet/replay/hypno-monkey/4/SUPER/7`，沒有任何錢包請求；播完結果留在畫面 |
| 172 | 參數套用 | PASS | `currency=EUR&lang=fr&amount=5000000` → MISE €500.00、BASE BET €5.00、法文提示 |
| 173 | 可再看一次 | PASS | 播完回到 REPLAY 卡，可再按 |
| 174 | 花費與倍數 | PASS | 一般購買「FREE SPINS／BASE BET €5.00 × 100 = TOTAL COST €500.00」；超級（社交）「BASE AMOUNT 1.00 SC × 400 = TOTAL AMOUNT 400.00 SC」；主遊戲「BASE GAME／BET $1.00」 |
| 243 | 400×225 重播 | PASS | 卡片、播放都在框內（`p3-card.jpg`） |

另外：實測請求只有 localhost；bundle 裡有模板常數的 `staging-1-0.twist-game.app`、`test-fart-cdn-bucket…` 字串（沒被使用，已核准的 Capo、Sushi、龍潮也有）。主控台 0 錯誤（無效 rgs_url 那次是預期的 Failed to fetch）。

## 4. 家規檢查（不在官方清單）

| 項目 | 結果 | 說明 |
| --- | --- | --- |
| 置中（ui_center_audit） | PASS | 桌機 glyphs＋自動／下注選單／購買／確認四個面板、手機 glyphs：0 筆 ≥1 px |
| 角色殘影 | 沿用 | 角色 rig 本輪沒改（Spine 4.3 stand34，最後一次改是 11-03 膝蓋）；#7 腳本不適用此格式 |
| 功能時角色會動 | PASS | FG 開場牌時催眠師 win_big、牌子持續呼吸／光掃；大獎時角色歡呼 |
| 小項 1 | 小 | `index.html` 沒有 `<title>`（Capo 有 `<title>Capo Nostra</title>`；龍潮也沒有仍過審）。修：`src/app.html` 加 `<title>Hypno Monkey</title>` |
| 小項 2 | 小 | Scatter 在規則叫「Hypno Spiral」、賠率表叫「Hypnosis Paddle」，同一個符號兩個名字。修：統一成一個 |
| 小項 3 | 小 | 賠率表懷錶段寫「the whole spin's win is multiplied by it」，主遊戲其實是乘「所有懷錶的總和」（規則頁寫對了）。修：改成 by their sum |
| 小項 4 | 小 | 法文重播卡的「BASE BET／TOTAL COST」沒翻（其他字已是法文）；不影響 [172] |

## 5. 要人看的

- [217]／[253]：看一次商店縮圖、封面、符號、催眠師、助手，確認沒有太像知名遊戲、人物都明顯成年。
- 音效：這次的混音分軌、停輪升調還沒人聽過。

## 6. 建議修正（一次一項，修完重測）

1. [195] 400×225 標誌避開時鐘列。
2. 小項 1–3（title、Scatter 名稱、賠率表懷錶句）。
修完要重新打包、上傳成 front v21。

## 7. 修正後（同日，Stone「do」）

- [195] 寬度不到 600 px（彈出 S、直式）時鐘列只顯示時間、不印遊戲名（照 Capo）：400×225 標誌完整、800×450 照舊、手機只剩時間（`fix/sizes_fixed.jpg`）。
- `<title>Hypno Monkey</title>`；賠率表 Scatter 改叫 Hypno Spiral（和規則一致）；懷錶句改成「最多 6 顆、乘上總和」。社交稽核 base／WIN TABLE 仍 0 筆。
- 法文重播卡的 BASE BET／TOTAL COST 沒改：卡片用的 Rye 字型沒有中日韓、俄、阿拉伯字，翻 16 語會缺字；不影響 [172]（龍潮同樣英文過審）。
- ship.sh all clean、preflight 0 FAIL／3 WARN（同前）→ **PUBLISHED front v21**（math v4 不變，上傳 4.6 MB，scratch 198 檔）。更新後：38 PASS · 0 FAIL · 0 AT RISK · 2 NEEDS A HUMAN · 1 N/A。前端 v20 備份 _upload_backups/HypnoMonkey-frontend-v20-20261118。
