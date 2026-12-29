# LakeThing — 過渡中的東西（打包前這份要清空）

一行一項；換好的行改成 `- [x]`。「擋」＝沒換好時，哪一支檢查會擋下打包。

## 名稱與設定
- [x] 遊戲名稱、六個模式和兩個免費遊戲的顯示名都定了：名稱只在 `src/game/gameName.ts`，模式名在 `src/game/lakeCopy.json` 的 `ui`；模式鍵不改
- [x] LOGO 是定稿
- [x] `static/favicon-32.png`、`favicon-180.png`：一扇蜂蜜色櫃門，由 `design/slots/make_favicon.py` 從零件板畫

## 圖（擋：`build_slots.py check --release`，0 格灰階）
- [x] 圖騰 13 張 `symbols/`：定稿。`cabinet_art.py` 不再寫 B、H1、SCATTER 這三張，重跑它不會蓋掉
- [x] 盤格底 6 張 `cells/`、盤框 `board/frame`：定稿。盤面的底是墨色，格子之間不透出牆
- [x] 牆上 20 張 `lake/`：定稿，全部由 `cabinet_art.py` 照 `art/s8/cabinet.py` 畫。變暗的凳子沒有另外的圖，用透明度加一點冷色近似
- [x] 圖騰的逐格 48 張 `acts/`：定稿，384×384。每個圖騰照零件剪開各自動，不再整張彎（`design/acts/`、`game/flowWarp.ts`）
- [x] 螺絲紙袋 5 張 `jam/`：定稿。破掉的袋子在盤面上的大小（`constants.ts` 的 `EMPTY_BAG`）量過：封口和滿的袋子一樣寬、一樣高
- [x] 光和顏料 6 張 `fx/`：定稿（12-27 加了期待光欄 `tease`）
- [x] 下注列 `bar/` 38 張：定稿。每一種狀態都有自己的圖（一般、滑過去、按著、不能按），滑過去是變亮，沒有變灰；轉鈕按下去只有中間的箭頭轉，圓盤不轉
- [x] 牌子與卡 `hud/`：面板、局數牌、兩張特色卡、總額卡都是定稿；LOGO 有白天、半夜、清晨三色（`logo`、`logo_hold`、`logo_big`），跟場景換。大獎的標題直接印在紙上，`title_plate` 這一格拿掉了，畫好的那張不用接；滿寬的 `logo_full*` 也不用接，現在的寬度和核可圖一樣
- [x] 規則插圖 9 張 `rules/`：定稿
- [x] 背景 14 張 `scenes/`：定稿，橫直各一；TALLER THAN THE DOOR 的天花板、屋頂、裂痕、天空、地板也是
- [x] 背景裡會動的東西 25 張 `scenes/`：定稿。窗洞（`sceneArt.ts` 的 `PANE`）和對面大樓的窗（`BLOCK`）照真的圖量過；窗簾三張圖交替，換圖時輪廓差 3 px 以內（`curtain_sides.py --check` 擋），破頂時被吹歪的那張接在 `CURTAIN.blown`
- [x] 夜房左緣那條門縫的光（`patch_door`）拿掉了；每種視窗、每個場景看得到又一直在動的仍至少三樣
- [x] 兩個主角的靜止圖 `cast/`：骨架的靜止姿勢
- [x] 直式的矮牆 3 張 `scenes/low_*`：定稿
- [x] 大獎 `win/` 14 張：定稿都接好了（12-27 加了紙邊 `edge`）。印刷的櫃子三種由 `cabinet_art.py` 畫，和交件是同一張。第一級的「圖拿反」是程式轉的，不另畫
- [x] 轉場 `fold/` 3 張：定稿（12-27 加了印在頁上的四步圖 `steps`）
- [x] 購買卡 6 張 `cards/`：定稿
- [ ] 盤框、人物、卡片、大獎這些大圖的槽位不到桌機畫面的兩倍；原稿照兩倍畫，要不要放大槽位等量過舊手機的記憶體再定。`build_slots.py memory` 現在的加總：222 槽 273.2 MB；舞台會畫的 266.8 MB，開場就載的 138.4 MB。直式頁只用得到 217.6（開場 130.5）、橫式頁 194.8（開場 122.9）。家規 G10 量的是整頁（閒置 1150 MB 以內），沒有單獨給圖的上限，要打包後用探針量
- [x] `src/game/palette.ts`、`uiTheme.ts`、`barKit.ts`、`artMetrics.ts` 換成定稿的顏色與框邊、字區
- [x] `src/game/constants.ts` 的 `VALUE_FIELD`：B 和 J 都照定稿的每一格量，取每一格都還乾淨的那一塊

## 字型
- [x] 標題就用 Josefin Sans（`src/game/fonts.ts`、`static/fonts/`），不另選。`LakeTimes.ttf` 只有一個乘號字形，照 `art/s8` 的畫法：高是數字的六成、圓頭、比較細；門上的卡榫是程式畫的兩條線，形狀一樣

## 動作
- [x] 13 種圖騰的落地、中獎動作換成圖單的九行表，彼此、和姊妹款都不再太像（`check_symbol_motion.mjs` 0 項）
- [x] H1–H5、B、J、S 的逐格換成定稿，每一格停多久照真的畫面重調過（`game/actTimeline.ts`，總格數沒變）；L1–L5 沒有逐格。畫面一格一格的印樣用 `qa_tools/acts_film.mjs` 重做
- [x] 兩個主角的骨架接好了：男主人 21 骨 26 圖 18 段、鄰居 15 骨 17 圖 19 段（`build_game_cast.py --check --release` 會過）
- [x] 直式人物的動作空間用兩具真的骨架量過（`check_cast_room.mjs`），沒有碰到任何東西，最緊的一處不到 .1 px（412×915，頭髮和時鐘）
- [x] `build_game_cast.py` → `check_cast_room.mjs` 整條用替身畫成 PNG 跑過一次（打包、量外框、檢查），和直接算的差不到 .001 個人高
- [x] 鄰居進場：程式把真的骨架推進來、往壓條上一頓，板子下緣對得上壓條，頓的那一下是 `nod`；`feature_start` 只用在進場卡上
- [x] 上方那一排的結構和動作：六個虛線框、凳子、有腳的長櫃、每輪固定的裝錯（先裝正、站定才掉歪）、卡榫、標籤（立起來就有乘積）、兩座中間的「＋」、短句、再找一次的傾斜和搖晃、變暗寫 1、加高與壓扁（`LakeRow.svelte`、`LakeSection.svelte`、`LakeDoor.svelte`）。位置和 `art/s8` 逐部件對過（`check:cabinet`）
- [x] 待機時一次一扇：好門自己開一點再關，壞門抖一下（幅度是 `HUNG.*.jolts`）
- [x] 直式進場的 `nod`：第一轉的 `ready` 等它做完才起手，最多 .35 秒，轉輪不等（`castActs.ts`、`check_cast_room.mjs` 有反例）。真的骨架看過了
- [x] 紙袋爆完空袋留到下一轉，續局和重播也一樣
- [x] 轉場：八摺、四拍，圖是定稿

## 大獎
- [x] 說明書四級有了（`components/WinSheet.svelte`）：第一級拿反、第二級轉正少一節、第三級完整、第四級往外一直攤，封頂時紙越捲越快。金額和摺紙同一個時鐘。圖是定稿

## 聲音（擋：`GREYBOX` 標記檔、`sync_audio.py --check --release`）
- [x] 正式的 89 支（含三首音樂）搬進來了；有命中點的聲音照命中點對時間（`sound(名字, { hitIn })`）
- [x] 交件再改過就重跑 `design/sync_audio.py`。`design/greybox_cues.json` 是它的備用清單，不會進包

## 文案（擋：`sync_copy.py --release`）
- [x] `src/game/lakeCopy.json` 16 語各 69 條；`rulesCommon.ts` 的買特色、押注按鍵兩條也換成新版（`design/sync_copy.py --release` 會過）
- [x] 開場卡、特色卡、購買卡、規則頁的英文已經換成定名後的版本，320×568 看過放得下；七句短句（牆上三句、進場卡和結算卡各兩句）接好了，手機上 12 px
- [x] STILL MISSING 不用：停留時間讀不完
- [x] ALL ONE CABINET 改短之後 16 語、35 種視窗都放得下（總數五位數以內），`TOO_LONG` 是空的
- [x] 開場卡十六語的字：320×568、844×390、1024×768 都是 13 px，360×640、390×844、1440×900 更大（`play.mjs --keep-loading --lang all --size …` 過）
- [x] 開場卡 667×375、740×360：十六語 13 px 以上（12-27 縮短六語的第三張卡；橫放手機「最高贏分」和「點擊繼續」排得進同一行；插圖在手機上只開牆上那一截，標籤的數字才讀得到）
- [x] MAX WIN 提示任何尺寸、任何語言 ≥ 11.5 px：總數旁邊放不下就移到 WIN 上方
- [x] LOOK AGAIN 和 TECHNICALLY A STOOL 16 語在每個尺寸都放得下

## 檢查工具與打包鏈
- [x] `ship.sh` 第 3 步要的試玩資料：數學那邊的 `build_stub.py` 有了，用正式牌本、照第 3 步的參數單獨跑過；`playtest_stub.js` 讀得到七個模式，每個情境下注、結束回合、重播都對
- [x] `ship.sh` 整條跑過（12-27、12-28 共四次，all clean）。之前它的每一步（檢查牌本與數學包、做試玩資料、建置、整理前端、寫清單）都單獨對暫存夾跑過，全過；打包版接假伺服器也開過，三種視窗的面板、下注列、按鈕反應、兩個人物的動作都量過
- [x] `ui_shots.json`、`verify.json`、`motion_boxes.json`、`motion_boxes_neighbour.json` 對著試做的包跑過；`play_matrix.json` 每個牌局名稱都找得到，跑過 `idle`、`dead`、`holdstill`、`thisbig` 四個場景（橫式），其餘的打包後再錄
- [x] `qa_tools/play.mjs`、`flows.mjs` 的 17 條、`card_text.mjs` 都跑過，全過
- [x] `cards_fit.mjs` 全部語言 × 1440×900、390×844、320×568 和三種橫放手機（844×390、740×360、667×375）都過
- [x] `panel_audit.mjs` 12-27 起會捲到底逐頁量、有東西就 exit 1，英文四種視窗都過；德文、俄文在 390×844 還會報 `BESTÄTIGEN` 1.3 px 和四個俄文標題 7–10%，是 Ä、Й、Д、Ц、Щ 的附加符號和下伸，不是字放歪
- [x] `turned.mjs` 門檻 1%，時鐘停住再拍，反例抓得到
- [x] `qa_tools/` 的 `bar_words`、`buy_menu`、`copy_audit`（含 `--social`）、`panel_audit` 接上定稿圖之後跑過，過不了的都修到過。`bar_captions` 只印數字、沒有門檻：400×225 下注列的字是 8.0–8.3 px（英文大寫字高約 6.1–6.4），比一般視窗小很多，送審前自己決定能不能接受
- [x] `qa_tools/boot.mjs` 也只印經過、沒有門檻：一般、慢網路（1500 與 6000 kbps）、圖第一次斷掉、登入失敗、登入沒回應、中途整條停掉都跑過。缺一張圖永遠抓不到時（試的是盤框），重試四次後遊戲照開，那張圖就是空的，沒有提示
- [x] `qa_tools/matrix.py`：196 場（六種視窗、兩段加速裡最快的一段）全部和牌本對得上，讀到 9,316 個字串
- [x] `qa_tools/listen.mjs` 跑過並改成逐格比對：停輪、落地、櫃子升起的聲音和畫面差 22 ms 以內，沒有哪個聲音放在別的事件裡，最大音量 0.62、限幅器沒有動作、最多同時 8 個單次音效。好不好聽還沒有人聽過（HANDOFF「送審前要人看或聽的」）
- [x] 兩個人都是真的骨架；直式的特色卡和總額卡上只有一個鄰居（牆後那個在卡片期間收掉）

## 庫外的登記
- [x] 遊戲與兩個角色登記了；上傳腳本寫好、沒執行過。動作複查的播放設定寫成一段備用（在庫外），複查前要貼進去

## 店面
- [x] 縮圖、封面（底圖＋前景兩層）、媒體圖、團隊 LOGO、上傳資料夾的說明檔、送審描述都有了，`ship.sh` 第 6 步放進包裡
- [x] 宣傳素材錄自要發布的那一包（12-28，`docs/x-posts/LakeThing/`）
