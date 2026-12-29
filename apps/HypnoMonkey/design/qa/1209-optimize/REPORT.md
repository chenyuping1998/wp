# 催眠猴 12-09 全面優化：差距報告（對照最近過審款）

Stone 12-09：「催眠猴照最近過審的那幾款的優點全面優化 要大改也可以 不要被過去綁住」。

## 對照對象

- **過審**：Delft Tulips（12-03，和催眠猴同一台機、同一份程式）、相撲猴 v51（12-03）、Bounty Blade v16（11-22，2★）。
- **退件教訓**（當限制，不當優點）：Plumed Altar 11-19／11-24、Hairpin Heat 11-27／12-03／12-06、Tunnel Teller 12-02／12-07、相撲猴 11-23／11-26／11-30。
- 平台現況：催眠猴 front v31／math v4，從未送審。

對照圖：`對照_四款盤面.jpg`、`對照_圖騰卡框_1比1.jpg`、`對照_下注列_1比1.jpg`（同為 1440×900 待機盤面；Delft 為 1600×900）。

## 差距（由重要到次要）

1. **圖騰沒有卡框、盤面底是素灰**。三款過審的每一格都是手繪卡框（Delft 瓷磚、相撲猴木牌、Bounty 布框），催眠猴的圖騰直接貼在灰底上；四個小圖是四色票券，靠顏色分。Plumed Altar 和相撲猴 11-23 的「Low quality assets」都是這一類。
2. **畫風不一致**。角色、圖騰是卡通描線；背景是厚塗寫實帳篷；盤面底是平塗灰。審核文件把「畫風不一致」列為扣分（house-rules G6a）。過審三款從背景到下注列都是同一種線條。
3. **下注列是程式畫的深灰條＋白圓鈕**。這個版型過了四次、被退三次（Hairpin 12-03／12-06、Tunnel 12-07 都是「Poor bet UI bar」）；相撲猴的手繪木牌版型過審，Hairpin v14、Starboard v6 已照它重排。
4. **音效**：遊戲實際載入 71 個檔，其中 57 個和協作者的《梅杜莎凝視》逐位元相同（含落輪、轉動、大獎 1–5 級、Scatter、倍數），梅杜莎凝視自己送審平均 1.44；另外 14 個（音樂、環境、懷錶）是程式合成。角色沒有人聲（梅杜莎的人聲已關）。「Reused assets」「AI generated sound effects」兩個標籤都對得上。
5. **數學**（量發布檔 `upload/HypnoMonkey/math`）：
   - 主遊戲標準差 8.7（house-rules A8 建議 20–50）；FG 每 240 手（A9 建議 ≤150）。
   - 最佳化器把 FG 擠成窄分布：主遊戲 500× 以上的局權重幾乎是 0，1000× 以上每 629 萬手、15,000× 每 1,500 萬手，宣傳的最高贏分在主遊戲等於碰不到。FG 單場平均 96×、中位 97×（自然模擬是中位約 40×、尾巴到 15,000×）。
   - 只重排權重（不重跑模擬、book 不動）就能改，做法和 Delft math v2、Yacht `natural_features.py` 相同。
6. **程式不是瓶頸**：`src/` 和 Delft 幾乎同一份（節奏與表演 11-18、11-30 已兩次移植 Pearl Storm），差的是美術、下注列、音效、數學。節奏不再換參考（製程總表問卷第 4 題就是催眠猴換三套參考的教訓）。

## 待實測（動工時同法量，不靠讀程式）

- 角色在沒中／小獎手的可見動作頻率（依查表加權）：程式是 18 秒一次待機小動作＋40% 主遊戲手空丟懷錶。
- 中獎：放大峰值、閃光、小圖有沒有自己的逐格（現在 H1–H5、S 有，小圖沒有）。
- FG 開場卡、結算卡的靜止時間；背景分區動態。

## 數學試算（只重排主遊戲權重；RTP 96.03 不變）

| 方案 | 標準差 | 中獎率 | FG 週期 | FG 平均／中位 | FG <10× | 100× 以上（每手） | 1000× 以上 | 15,000× |
|---|---|---|---|---|---|---|---|---|
| 現況 v4 | 8.7 | 30.7% | 240 | 96／97 | 1.7% | 1/486 | 1/629 萬 | 1/1,500 萬 |
| FG 每 130＋自然尾巴 | 22.5 | 25.8% | 130 | 65／34 | 6.5% | 1/867 | 1/8.1 萬 | 1/60 萬 |
| FG 每 150＋自然尾巴 | 22.8 | 25.7% | 150 | 75／38 | 5.8% | 1/792 | 1/7.4 萬 | 1/60 萬 |
| FG 維持 240、只放尾巴 | 23.7 | 25.4% | 240 | 120／61 | 4.2% | 1/617 | 1/5.5 萬 | 1/60 萬 |

- 試算法：FG 內每本 book 同權重（模擬的自然形狀）、平均值以上與以下各一個平因子；封頂局固定一個頻率；非 FG 中獎保留現在形狀、只調總量；空盤（含空丟懷錶）等比例。
- 空丟懷錶不受影響（只放大空盤比例：每 29 手一顆 ×100+ 會變約每 27 手）。贏的手最多 6 顆、沒中最多 15 顆照舊（book 不動）。
- 代價：每手看到 100× 以上的機率下降（FG 變常見、單場變小）。
- 正式做時要：stakecli 合規 2★／3★、ETL40 ≤0.8、量發布檔。

## 決定與處理

Stone 12-09 三題都選推薦：

1. **美術**：保留兩隻角色（骨架、逐格動作不動），其餘全部照角色的卡通描線畫風重畫：圖騰卡框（大圖、小圖、Scatter、懷錶）、盤面底與盤框、MG／FG 背景（拆物件層會動）、logo、下注列與面板零件、FG 開場／結算卡、購買卡插圖、商店圖。Codex 只生圖，拆層、九宮格、對位、驗收由 Claude。先過 style frame（`design/art-1209/style-frame/`），Stone 點頭才開整批。
2. **數學**：FG 每 130 手＋放回自然尾巴 → **math v5 已做好並放進上傳包**（`upload/HypnoMonkey/math/lookUpTable_base_0.csv`；工具 `math-sdk/games/hypno_monkey/fg_cycle_1209.py`，紀錄 `library/fg_cycle_1209.json`）。
   - stakecli compliance 2★／3★ PASS、0 failures；RTP 96.03 不變；book、bonus、super 表不動。
   - 標準差 8.72 → 22.52、中獎率 30.72% → 25.77%、ETL40 0.532、FG 每 240 → 130 手、FG 平均 96.2× → 64.9×、中位 96.9× → 33.7×、FG <10× 6.47%；每手 ≥100× 1/486 → 1/867、≥1000× 1/629 萬 → 1/80,677、15,000× 1/1,500 萬 → 1/600,000。
   - 平台還沒上傳（等前端一起，G4a）。
3. **下注列**：照相撲猴版型重排＋馬戲團手繪零件（一條整寬手繪底板；選單、BALANCE、WIN、− BET ＋、轉動、自動、加速；每個數字一塊手繪牌、標籤在上；BUY BONUS 直立手繪牌；直式照相撲猴排法；規則頁控制說明一起改）。

其他處理：

- **音效**：另派背景代理做整套錄音馬戲團音效（`design/audio-1209/out/`，不得有合成層、不得和梅杜莎同檔，sources.json＋授權.md＋響度表＋試聽檔）。收件後接進 `Sound.svelte`，上傳包移除梅杜莎音效資料夾。
- **備份**：`/Users/stone/stake-engine/_upload_backups/HypnoMonkey-before-1209-optimize/`（front v31 上傳包、v4 查表、src 快照、未提交差異）。


### 畫風定錨（style frame）12-09 晚

- 對照圖 `style-frame_對照.jpg`（工具 `design/art-1209/style-frame/mock.py`）。Stone 三題全選推薦：**照這個方向開整批**；MG 背景用 **A**（bg-mg-a）；大圖騰**沿用現有圖＋新卡**（6 組逐格動作保留，只有小圖重畫成四種花色卡）。
- 定稿零件：card-high-a、card-low-a、board-frame-a、bar-console-a、readout-plate-a、bg-mg-a（全部在 `design/art-1209/style-frame/delivery/`）。
- 角色動作：沒懷錶的中獎第一下播 react_small；主遊戲沒中沒懷錶的手 40% 空丟、其餘 idle_fidget（MG 的 fidget 沒換圖，可被下一手打斷）；施法中不插動作（A17）。math v5 權重下主遊戲每手都有角色動作（改前約 48% 的手不動、22% 的手中獎沒反應）。

### 整批重畫（batch1）與接入 12-09 晚

- 生圖單 `design/art-1209/batch1/`（30 項、60 張；參考圖：兩隻角色＋定稿零件表 kit-anchor＋定稿背景）。卡框亮版、盤框、卡片合成圖由 Claude 從定稿圖做（`design/art-1209/install/`）。
- **卡片已接**（`build_cards.py`、`src/game/symbolCards.ts`）：H1–H5 疊在奶油卡上（HIGH_SYMBOL_SIZE 0.98→0.84，和定稿示意一樣 72 % 卡寬）；L1–L4 改成花色卡（星金、月紅、菱青、心紫；`build_suits.py`，suit-sheet-b，月亮較粗）；Scatter 不加卡。卡片跟落地、轉動拉伸走，不跟待機擺動。中獎＝手繪亮卡（D8），拿掉 11-04 的紫色程式框線，留入場閃光＋沿卡邊跑一圈的光點。付費表、開場卡用「卡＋圖騰」合成圖（tile_*）；付費表名稱 Ticket→Card。
- **盤框已接**：定稿 board-frame-a 九宮格（紅白圓章角），盤面底改深梅色 #2e1c2e。
- **背景已接**（`build_bg.py`）：MG 用 bg-mg-plate-b（和定稿 A 地面差 9.5、a 10.6）＋會動的彩旗、三朵雲（飄）、左上氣球（上下浮）；FG 用 bg-fg-plate-b（大帳篷內）＋燈泡串（取代彩旗、亮度呼吸）＋兩道光束（擺動，高潮時變亮）；FG 右側往紙色淡化（人物背後最強，house rule cast-reads-off-background）。
- 驗證（無頭 Chrome、開發版假伺服器）：角色每手都有動作、施法沒被打斷、0 錯誤；桌機 1440×900／直式 390×844 截圖在 `design/qa/1209-optimize/cards/`；check_symbol_idle PASS、check_symbol_frames OK、check_background OK、check_assets 194 OK。
- 舊圖備份：`_upload_backups/HypnoMonkey-before-1209-optimize/`（symbols-old、bg-old、ScatterWins／backgroundScene 改前）。

## 12-09 深夜：batch1 接入進度（額度用完時停在這裡）

批次 60/60 張全到（delivery/ 對過 items.md）。已接進開發版、截圖看過的：
- 懷錶五階＋三色（build_watches.py；640 畫布、錶面中心 320,340）：MedusaThrow 對位、拿掉程式畫的寶石錶面、第 1 階特效色改青綠、碎裂碎片取圖改對錶殼。高倍數、直式、啞錶、未翻開都截圖看過。
- 下注列手繪零件（build_bar_kit.py → barKit.ts）：主條、讀數牌＋亮版、圓鈕、轉動鈕、BUY 牌、手繪圖示（含 turbo2）；紅／深色鈕面上的字改用 onSpin／onDark；直式 BUY 牌 130 寬。規則頁圖示改用手繪圖示。
- 道具（棒棒糖招牌、氣球沙包）＋轉場布幕（build_props.py）。
- 牌子（build_plates.py）：FG 次數牌、FG 開場／結束招牌、累計倍數牌三階、盤面中間 BASE WIN／MULTIPLIER 牌（取代程式畫木牌，紫光掃過保留）、大獎牌五級（MAX 限高 3.9 格）。五級都觸發截圖看過。
- 彈窗零件（build_panel_kit.py → game/panelKit.ts，CSS 變數由 Modals.svelte 設）：押注選單、購買視窗（框、功能卡、按鈕）、付費表、規則、共用彈窗（設定、確認）與按鈕。
- 下注列 Pixi 選單／自動轉面板：手繪框、選項格、START、選單列手繪圖示 —— **剛改完，還沒截圖驗證**。

還沒做：
- 截圖驗證：選單／自動轉面板、確認購買（走真流程開）、自動轉進行中、turbo 1/2、FG 下注列、重播、直式 390 與 1000×452 的彈窗。
- intro-1/2/3（開場頁，貼角色）、fx-sheet（換 medusaFx）、ray-burst（中獎卡與大獎牌後的放射光）。
- 商店縮圖＋封面。
- 清理：DEVLOG-1209 記錄行（Medusa.svelte、bookEventHandlerMap.ts）；static/ 裡沒用到的舊檔（hypnoFrame/、medusa*/、hypnoInterim、bar_strip、button_disc*、buybonus_plate*、ticker_plate 等）與它們的 preload；build_bar_kit.py 不再寫沒人用的圖示（history、home、fullscreen、replay 紅、sound_off）。
- ui_shots.json 點擊座標要重量（BUY 牌變窄）。
- 驗收閘門：after-render 複查、preflight、bar_audit、bar_checks、package_ui_shots、phone_memory_probe、check_review_tags；然後打包、上傳 math v5＋新前端、發布。
備份都在 _upload_backups/HypnoMonkey-before-1209-optimize/。

## 12-21：審核退件（front v31／math v4）＋接著做（只做不吃記憶體的部分）

平台審核串：front v31／math v4 三位評完、退件鎖定，標籤 **Low quality assets ×2、Poor animations ×2、Bad sound design**，沒有評語；`rateableAt` 1798044624621（約 12-24 00:50 台北）之後可重送。被評的是 12-09 優化**之前**的版本（舊美術、57 個梅杜莎音效檔），所以素材與音效兩個標籤正是這份報告第 1–4 項；動畫標籤要等並排拍片再判斷（見下）。

Stone 12-21「參考一樣規格的全面優化」＝照同機台過審款（Delft Tulips）把這輪做完；記憶體題選「先做不吃記憶體的」，所以今天沒開開發伺服器、沒建置、沒截圖。

今天做的（都還沒在瀏覽器看過）：
- **開場頁三張**：`design/art-1209/install/build_intro.py`（intro-1-b／2-a／3-a 裁 4:3、貼核可的角色上半身、圓角＋墨線）→ `static/assets/sprites/hypnoIntro/`；`FeatureIntro.svelte` 的卡片改用手繪彈窗框九宮格（原本是程式畫的圓角框）、拿掉舊圖的 ×100／小盤面疊字、TOTAL ×250 排進圓環。圖 `1221_開場頁三張.jpg`。
- **特效貼圖**：`build_fx.py` → 新資料夾 `hypnoFx/`（手繪星芒、三張手繪錶面裂紋、四張彩紙、放射光；光暈／光條／暈影自己算，不再用梅杜莎的檔）。`BigWinFx.svelte`：程式畫的 12 道金色扇形換成手繪放射光慢轉＋手繪彩紙落下。圖 `1221_特效去背.jpg`（亮底、暗底）。
- **清舊檔**：16 個沒人載入的資料夾（medusa*、hypnoFrame、hypnoInterim、uiSlotsAssetsBespoke、bonusButton、medusa43、winMeterExplosion、medusaUiIcons、medusaFx）、兩張舊圓鈕、五個沒用的圖示、三張圖集沒用到的 PNG 頁移到 `_upload_backups/HypnoMonkey-before-1209-optimize/static-retired-1221/`；static 79 → 46 MB。主題圖示鍵改指手繪圖示；`check_medusa43.mjs`（只檢查來源遊戲骨架）移出建置鏈。
- **商店圖**：`design/store_upload/build_upload_store.py` 用新背景重出縮圖（只有團長一隻，BG 亮度 200.9）與封面（兩隻，197.0），還在 `design/store_upload/`，沒放進上傳包、平台沒換。圖 `1221_商店圖.jpg`。
- 靜態閘門（不含建置）全過：check_assets 208 OK、check_audio 47 檔／31 cue、其餘 13 支 PASS；兩個改過的元件單獨編譯過。

還沒做（都要瀏覽器或建置）：
- 建置＋逐尺寸截圖：開場頁（三張新圖、TOTAL 在不在圓環裡）、大獎五級（放射光大小、彩紙）、錶面裂紋、選單／自動轉面板、確認購買、自動轉進行中、turbo 1/2、FG 下注列、重播、390×844 與 1000×452 彈窗。
- **動畫標籤**：和 Delft 發布版用同一批局並排拍（沒中、小獎、懷錶、觸發、大獎、FG 卡），量角色動作與圖騰中獎演出的差距；需要新的手繪角色格才補得上的話，等同推翻 12-09「角色不動」的決定，要附並排圖問 Stone。
- 音效沒人聽過：`design/audio-1209/preview_1209.m4a`。
- DEVLOG-1209 兩行（開發版才有，量角色動作要用，量完刪）；ui_shots.json 座標重量。
- 驗收閘門：after-render 複查、preflight、bar_audit、bar_checks、package_ui_shots、phone_memory_probe、check_review_tags → 打包、上傳 math v5＋新前端、發布。


## 12-22 00:15：已發布 front v32／math v5（沒送審）

- 12-21 晚接著做：直式大獎牌不超出螢幕（`Win.svelte` 牌寬與放射光加螢幕寬上限）；矮螢幕購買視窗重收（手繪框比 12-07 量測時的 3 px 線厚約 70 px，`ModalBuyBonus.svelte` 高 421–500 規則補上框、標題、按鈕的收薄；1000×452 與 800×450 購買鈕底邊 333）。
- 動畫 API 複查重跑（播放程式 12-09 改過）：18 段查完、2 項結案（團長 win_big／win_big_end 後手一格換手圖）。第一輪撞到 2 美元上限，用 `--retry --budget 3` 續完。
- 新增 `design/build_playtest_stub.py`＋`design/verify.json`（試玩殼 dist/hypnomonkey-playtest；照 Fishnet 的串流抽樣）；`design/qa/1209-optimize/tools/shots.mjs` 加 `--taps`。
- 一鍵驗包全過：B16／B17／D9 PASS，preflight 0 FAIL、5 WARN（處置在 UPLOAD_README）。
- 剩下：Studio 商店圖要 Stone 手動換；`design/ui_shots.json` 1000×452／直式的購買確認點擊座標要重量；設定視窗原生滑桿等 4 處 A21；和 Delft 的動畫並排比對；X 宣傳包；DEVLOG-1209 的 `__castLog` 兩行還在；音效試聽檔 Stone 還沒回。


## 12-22 09:03：和 Delft 發布版並排比對；已發布 front v33（空白卡修正）

做法：兩款的上傳包（Delft 先試算確認＝平台發布版，0 差異）＋試玩殼，同一份計畫 `tools/plan.json`，`play_matrix.mjs` 1440×900 原速。Delft 試玩殼 dist/delfttulips-playtest（`tools/build_delft_stub.py`，沒寫進 Delft 的樹）。

格與格之間有多少畫面在變（480 寬灰階、差 >18）：

| 場景 | Delft | 催眠猴 v32 |
|---|---|---|
| 待機 10 s | 5.10% | 4.60% |
| 沒中 | 1.83% | 2.98% |
| 小獎 | 2.07% | 2.88% |
| 整局 FG | 6.98% | 9.12% |

兩款都沒有完全靜止的時段。素材盤點：圖騰逐格 Delft 5 組×6、催眠猴 6 組×6；背景會動的件 10／11；Delft 大獎每級有場景圖（5 張）＋金幣＋太陽輪、倍數珠有開花逐格，催眠猴是放射光＋彩紙＋五級牌、懷錶五階靜態圖。

抓到的缺陷（已修，v33）：Scatter 落過的格換成大圖騰時圖案消失剩空白底卡（BASE book 43677；`SymbolSprite.svelte` 底卡從 `{#if card}` 改成永遠掛載＋visible）。圖 `1222_空白卡_修正前後.jpg`、`1222_對照Delft_小獎.jpg`、`1222_對照Delft_進免費遊戲.jpg`。
看過不是缺陷：FG 的空白錶面（設計：落下時空白、數值離開後變空，MedusaThrow 註解）；FG 轉與轉之間盤面清空（Delft 一樣）。
沒做：大獎並排（抽樣沒有不進 FG 的 ≥100× book；要看就在 stub 的 KEEP 加大或指定 book）；空白卡修正移植 Fishnet／Tan Lines 與寫成閘門（H1c）；直式比對。
結論照實寫：和 Delft 打平不代表動畫標籤會過（Fishnet 同機台 12-18 仍被退動畫 ×3）。

更正（12-22）：上面寫「空白卡修正未移植 Fishnet／Tan Lines」是錯的。兩款的 SymbolSprite 早就把底卡放在永遠掛載的容器裡（Fishnet 12-15 606d68b52、FG book 13267；Tan Lines 12-17），我只看到 `{#if card}` 字樣沒看外層。實際情況是那次修正沒移植到催眠猴。未做：寫成 preflight 閘門（會後建、疊在圖案上的底卡）。
