# Zombie Siege 殭屍圍城 — handoff

規格與生圖單在 `proposals/ZombieSiege殭屍圍城/`（SPEC、PLAN）。底子是英雄小隊，port 3071。前款的舊交接文件備份在 `D:\AI-work\temp\zombie\removed\HANDOFF-herosquad.md`。

## 第十二輪：警長換手、讀取頁、音效換成 16 位元主機（2027-01-02）

- **警長換手**：`sh_watch` 圖集第 2、11 格畫成另一隻手拿槍，轉輪時又一直循環 11↔10。`CREW_WATCH` 改成每位角色一組，警長跳過這兩格（循環 10↔9），外送員跳過第 2 格（盒子忽然直立）。圖沒改，重切圖集也要記得別用這兩格。
- **讀取頁**：`components/ui/IntroFeatures.svelte` 照奪寶騎士版型重寫。`IntroStage.svelte`＝屋頂底圖（霓虹、帆布會動）＋玩家選的角色對殭屍，一輪 5.4 秒；`IntroScene.svelte`＝四張卡的活場景（92×56 點）；`game/introArt.ts`＝圖片清單與畫法，按下繼續後釋放。整頁以 `--d`（每點幾 px）為單位，`measure()` 依視窗算。英文字，數字取自 config／ZOMBIE_RULES。
  - 素材：`cd design/cels && python build_zombie_intro.py [總表.png]` → `ui/intro/`（大殭屍走路／中槍／翻滾 54 張、小圖、九宮格板子）。會從 scene/fx、symbols/acts、symbols/ko、fx/parts 抄畫格，那些重做後要再跑這支。
  - 看過：1600×900、1280×720、430×932、820×1180、400×225。
- **音效**：使用者說音效和風格不搭。原因是真錄音＋衝浪吉他，沒有像素遊戲機的音色。產生器的樂器全換成 FM／方波／1 位元雜訊，錄音過低取樣率（`dac`），重點音效另加電玩手勢（`ARCADE` 表）。曲子、速度、每支長度都沒變，起音表已重跑。角色和殭屍的人聲沒動。
  - 新舊對照試聽：`design/audio_compare/index.html`。舊包與舊產生器備份在 `D:\AI-work\temp\zombie\audio_0102_before`。
  - 產生器要約一分半鐘；音效包 7.89 MB，上限 8 MB。
- 使用者 01-02 確認音色方向對（16 位元主機），新音效沿用這套樂器與 `ARCADE` 手勢。
- 沒做：沒在實機看、沒 commit。
- 角色與殭屍人聲維持乾淨錄音，是使用者 01-02 的決定，不要套 `dac`。素材檢查仍報字型與機甲小隊、三隻小豬相同（舊項）。

## 第十一輪：角色絕活、殭屍新打飛方式、獎圖受力（2027-01-01）

- **側邊角色**：每槍有後座力（`crewSheets.ts` `kickback`）。一次打中兩隻以上，最後一槍後接絕活：警長帽子彈飛兩圈掉回頭上；散彈槍往後滾翻一圈；啦啦隊後空翻舉砲；大聲公、外送員鍋子跳兩下；外送員等盒子飛回來、跳起接住（出手後兩拍，跟音樂伸縮）。畫格 `design/cels/zombie_stunts.py` → `cast/<sh|ch|cr>_stunt` ＋ `src/game/crewStunts.ts`；音效與揚塵對列號在 `STUNT_CUES`，改了畫格列要一起對。
- **殭屍打飛**：`ZombieStage.svelte` `WAYS`，同一位角色輪流用：警長＝砸在獎圖上再彈走／倒栽蔥插進盤底踢腿；啦啦隊＝灌成氣球再漏氣亂飛／在獎圖上連彈；外送員＝貼上右柱滑下／打陀螺轉出去／掃飛。第三隻以上拍螢幕照舊。得分線最多多等 0.55 秒讓殭屍離場（快轉依倍率縮短）。
- **獎圖受力**：`src/game/cellKick.svelte.ts`。子彈掠過、殭屍砸到或撞過、旁邊獎圖爆炸（`symbolBlasts.ts` 的 `shake`）都會把格子壓扁再彈起；角色、殭屍、W 只晃不離地。
- **音效**：新增 10 支（`ANTICS`），一律 m4a；音效包 7.90 MB，上限 8 MB，再加要先瘦身。
- **重跑**：只改這輪畫格用 `cd design/cels && python -c "import build_zombie_game as g; g.ko(); g.stunts()"`，不動資產登記與布料圖。
- 沒做：音效沒有人試聽、沒在手機實機看。

## 現況（2027-01-01）
- 前端全部接完：美術、bar 第五版（透明玻璃）、轉輪第一版（手電筒掃光）、曳光彈連線、五個模式名稱、規則頁 16 語。前款素材清光。
- 沙盒截圖看過：桌機全流程、自然 FG、BACKUP ARRIVES 直升機、ALL-OUT ASSAULT 坦克、規則／賠率／設定、快轉、直式 390×844、800×450、400×225。
- 技能演出加強後再看過：三位角色射擊、快轉射擊、翻面變 WILD、天亮翻倍、BIG／SUPER／MEGA WIN、免費遊戲結算頁。封頂局只看到 MEGA，MAX 頁沒拍到。
- 切到別的分頁會暫停音樂和音效，回來接著播（Sound.svelte 的 visibilitychange）；只過編譯，沒有實測。
- 01-01 第二輪（打殭屍演出重做）沙盒看過：三位角色慢動作、快轉、免費遊戲抬倍率、坦克、直式 390×844。四排連射、外送員與啦啦隊的抬倍率沒拍。
- 01-01 第三輪（停輪動作重做）沙盒慢放看過：沒得分、有射擊、有得分的盤面與快轉。沒有用原速看過，也沒有量過手機流暢度。
- **沒有**：實機（Stake Engine）看過、試聽、封頂局演到底、重播模式、iPhone 記憶體實測。
- 音效是本款專屬包，見下面「音效」；英雄小隊暫代包已拿掉。全部**未試聽**。
- 封面由 Codex 做（使用者 01-01 決定）。

## 節奏（01-01 第四輪：全部對 BGM 拍點）
- 時鐘在 `src/game/musicClock.ts`：`next(最少幾毫秒後, 每拍幾格)` 給絕對時間，`until()` 等到那一刻，`delayTo()` 換成音效延遲。大獎（132）、結算（126）、天亮（126）有自己的音樂，用 `solo()` 接管拍子、`tutti()` 還回去；期間 `soundMusicHush` 把 BGM 靜音，下一個 `soundMusic` 恢復。
- 停輪 `reelBeat.ts`：第一軸落在拍上，之後每半拍一軸（快轉十六分、三十二分），期待軸一小節。第五軸以「壓到最低點」為準。
- 獎圖動作依曲速縮放（`actPace`），停輪後 1.5 拍必落地；每排錯開改 16 毫秒。
- 停輪小戲與中獎音效對照表在 `landCues.ts`：每軸挑一張獎圖出聲、同盤不重複，落地有一個音，五軸接成一句旋律。快轉只留落地。
- 連線：每軸一個十六分，音階往上；金額飛進 bar 落在拍上。射擊：命中後一拍翻成 WILD。坦克一拍一發、直升機落地在半拍、天亮每軸十六分。
- 量測：網址加 `hmdebug=1`，`__HM_CUES__()` 回傳每個聲音在第幾拍。沙盒第 679、17 局量過，該落拍的聲音誤差約 0.01 拍。
- **還沒量／看**：快轉、期待、免費遊戲全程、直升機、坦克、天亮、10 倍以上盤面數字、BIG／SUPER／MEGA／MAX、結算頁（都只過編譯）；BGM 實際輸出與時鐘的延遲也沒錄音比對；全部未試聽。
- 守門：`node design/check_reel_beat.mjs`（`--table` 印表）。改前備份 `D:\AI-work\temp\zombie\src_0101d\`。

## 音效對準（01-01 第八輪）
改前備份 `D:\AI-work\temp\zombie\src_0101h\`。
- 量到的問題：瀏覽器從送出到聽見約 47 ms，以前沒補，停輪聲比畫面慢約 40 ms；啟動金屬聲跟著按鍵走；幾個漸強的音檔重擊點在開頭後 60～120 ms。
- 做法：`src/game/audioClock.ts` 量輸出延遲，所有音效的 `delay` 都是「要被聽到的時刻」，Sound.svelte 自動提前送；`musicClock` 的拍點也是聽到的時刻。`musicClock.leadMs()` 是最少要提前多久交出去。**不要寫「await 到拍點再立刻播」，一定慢半拍；先帶 delay 送出再等畫面。**
- 起音表 `src/game/sfxAttack.ts` 由 `design/build_sfx_attack.py` 從音檔產生；重跑音效產生器後要再跑一次，`--check` 可核對。
- 停輪聲、照明彈、殭屍低吼、落地小戲由 `stateGame.svelte.ts` 的 `tellStop` 提前排程；玩家急停就改成立即播，每軸只播一次。
- 啟動：條帶由上轉下的那一刻與 `reel_go` 落在十六分格（快轉三十二分格），`reelBeat.start()`。
- 節奏補強：五軸停輪是一段鼓過門（三顆通鼓、小鼓、第五軸整組）、轉動時的衝浪鼓滾奏循環、重擊時配樂瞬間壓低（`PUNCH`）、期待燈條跟十六分拍跑、中彈前牙齒打顫 `scare`、拍在玻璃上 `glass_slap`／滑下 `glass_slide`。
- 實錄結果（桌機 Chrome、一般與快轉、坦克、直升機、天亮、大獎、結算）：停輪聲與畫面差中位約 4 ms、多在 15 ms 內；第五軸刻意等到下壓最低點（約 +85 ms）；每場 97% 以上的音效在預定時刻 6 ms 內。剩下約慢 45 ms 的是按鍵聲、角色喊聲、鐵門、直升機與坦克引擎，都是當下觸發、沒有提前量。
- 急停連停五軸時，五聲仍照 50 ms 間隔排開，最後一聲約慢 0.18 秒（沿用舊規則，沒改）。接續未完成局的第一手，音樂剛啟動，停輪聲可能偏 20～45 ms。
- 量測工具在 `design/audio_timing/`（路徑寫死在 `D:/AI-work/temp/zombie`；沙盒的局號要用書的 id＋1）。
- `bld.sh` 的素材比對現在會報 `ZombieSiegePixels.ttf` 與機甲小隊相同：兩份一模一樣、修改時間也相同，機甲小隊是以本款為底開的；本款沒動，機甲小隊要換成自己的字型。

## 大獎打屍潮、底片燒穿、獎圖特效（01-01 第九輪）
- **大獎畫面**（`Win.svelte`＋`WinHorde.svelte`）：殭屍群走過來，角色在第 1、2、3 拍各開一槍打飛前排，第 4 拍和弦把剩下的炸飛。`KILLS` 是各級每槍打倒幾隻（BIG 5、SUPER 8、MEGA 10、MAX 12），`FLIGHT` 是三位角色的子彈飛行拍數。MEGA、MAX 兩側加火柱。所有位置都由該級的時間算出來，點擊略過直接到最後一級。角色開槍靠 `CrewFigure` 的 `volley` prop，最後一級打完才歡呼。
- **底片燒穿**（`game/filmBurn.ts`＋`FilmBurn.svelte`）：進大獎、每次升級、離開大獎共用。`part="hole"` 是遮罩、`part="edge"` 是火邊；每格 2–7 毫秒。燒穿圖樣在載入後 2.5 秒先算好（約 70 毫秒），改視窗大小會重算。音效 `burn`。
- **獎圖特效**：時間和位置在 `game/symbolBlasts.ts`（跟 `landCues.ts` 的音效拍點對齊），畫在 `BoardBlasts.svelte`，不會被格子裁掉。霰彈槍開火、急救箱愛心、罐頭湯、對講機驚嘆號、汽水噴泉、麥片、電池放電、百搭綠漿、信號彈沖天；膠帶沒有另加特效。
- **數字牌**：每拍打在牌角的火花，最後一拍兩側煙火（提早 `ROCKET_RISE_MS` 發射，剛好在拍上爆開）。大獎前的數字牌留到火燒過去才消失。
- **金額牌**：改飛到 WIN 數字上（以前停在盤面中下方），到位有火花。目標座標是 `barFootprint.winX/winY`。
- **免費遊戲開場**：信號彈照出底邊一排殭屍剪影，照拍子冒出來搖擺；字落地揚塵、震一下。**結算**：蓋章時揚塵；總額 10 倍以上才放三發煙火，只放一次。
- 特效圖集 484 張，解碼 15.6 MB。看效果：`node design/build_siege_fx.mjs <資料夾> 名稱,名稱` 會多印一張接觸表。只重做一支音效：`python design/build_zombie_siege_audio.py --only <名稱>`。
- 坑：pixi-svelte 的 `addToParent` 在 onMount 才掛，自己直接 `addChild` 會被後掛上的背景蓋住；`BufferImageSource` 在這裡更新不出來，改用小畫布貼圖。

## 轉輪啟動與拉近（01-01 第五輪，使用者要更大）
- 啟動回拉約 0.23 → 0.64 格（`reelFxV1.ts` accelBack 2）；免費遊戲從靜止起步約 0.5 格（`reelBeat.ts` LAUNCH），第一軸最早落地因此晚約 0.12 秒。上限是盤面下方那一列隱藏格，超過會露空，守門會擋。
- 回拉轉成往下的那一刻，盤框震一下並出一聲金屬聲（`stateGame.svelte.ts` reelsStart）。
- 鏡頭拉近 9%、快轉 5.5%（`spinBreath.svelte.ts` PUSH）。**之前桌機的拉近其實是 0**：`Game.svelte` 的上限要求整個盤框留在畫面內，盤框本來就貼邊。現在只限制格子不出畫面。
- 沙盒量過：一般 1.09、快轉 1.055；慢動作看過一般轉。快轉畫面、免費遊戲起步、直式沒看。改前備份 `src_0101e\`。

## bar 面板統一（01-01 第七輪）
- 自動轉、注額、選單、設定、規則、賠率表、餘額不足提示，全部用同一個外殼 `src/components/ui/GlassSheet.svelte`：透明玻璃 bar 的深色片＋細白線＋同方向的斜邊，Nunito 字型，標題用主題綠、數字用白。格子 `.gs-chips`、列 `.gs-row`、主要按鈕 `.gs-go` 都在外殼裡定樣式，**不要在個別面板另外定**。
- 位置由 `src/game/barSheets.svelte.ts` 算，讀 `barFootprint`（GlassBar 寫入）：注額與自動轉站在旋轉鈕上方、選單與設定站在選單鈕上方、規則與賠率在中央。高度不夠時蓋到 bar 上；比 1600×900 大的螢幕會等比放大。
- 各面板：`AutoSheet`、`InlineBetMenu`、`MenuSheet`、`ModalSettings`、`ModalGameRules`、`ModalPayTable`、`ModalMessage`；音量列共用 `VolumeRow`（≤4 直接歸 0，圖示是開關、會記住原音量）。從選單進去的三頁都有返回鍵。
- 自動轉與選單開著時 bar 仍可操作（按旋轉鈕＝開始自動轉）；選單開著時空白鍵不會旋轉。
- `ModalError` 仍用共用 Popup（要蓋過開場卡），只換成同色樣式。購買選單、確認視窗、選角卡維持像素美術（使用者 01-01 決定購買選單用像素風，不要改成玻璃），只有右上關閉鈕換成 bar 的樣式。
- 看過：1600×900、2560×1440、800×450、400×225、390×844、阿拉伯文、32 檔注額。沒看：實機觸控、其他語言長字、長幣別、錯誤視窗。改前備份 `src_0101g`。

## 背景燈光與動態（01-01 第六輪）
- **即時打光**：`src/game/sceneLights.ts` 決定每盞燈在哪、多亮；`Background.svelte` 畫。做法是「燈的形狀 × 物件的反光圖」，所以光會照在水塔、鋼架、地面和會動的物件上。分三層：天空（在前景後面）、表面、空氣中的光暈與光束。
- 素材由 `design/build_scene_lights.py` 從底圖切出（front_*、albedo_*、lights）。**底圖換了要重跑**。
- 主遊戲：粉紅招牌照亮鋼架和地面、水塔工作燈會被風吹晃、雲、烏鴉。免費遊戲：月光、城裡火光、雙探照燈、信號彈邊降邊照紅四周。BACKUP／ALL-OUT：塔頂探照燈掃過水塔、車頭燈、遠方砲火。天亮：日光束慢慢轉。
- 跟遊戲連動：槍口火光與坦克砲火（事件 `sceneFlash`）、信號彈落地兩側轉紅、期待時場景壓暗、得分時燈跟拍子亮。
- **雲與烏鴉**（同日重畫）：照底圖煙的畫法，塊狀毛邊、三階平塗、不抖色；白天光從下方來、夜晚光從月亮那側來。烏鴉是 17×13 的側面剪影（深紫身體＋亮一階的翅膀），四張拍翅。雲只放在 y 18–67 的紫色天空，低處轉橘的地方不放，會像髒點。
- **帆布**：`design/build_scene_cloth.py` 布料模擬，60 張、4 秒循環、每秒 15 張；原圖第一張存在 `design/cels/scene_sheet_0.png`（取夾子用）。重跑 `build_zombie_game.py` 會蓋掉帆布，之後要再跑這兩支。
- 混色注意：帶透明度的光圖不能當乘數（會變白光），要先畫光、再乘不透明的反光圖。
- 場景每秒畫 30 次；沙盒桌機約 130 fps。直式不打光，維持原圖。QA：`hmdebug=1` 時 `__HM_SCENE__('freegame','SFG',天亮?)` 可直接切場景。
- 沒看：手機流暢度與記憶體（多約 12 MB 貼圖）、坦克砲火實局、快轉。改前備份 `src_0101f\\`。

## 獎圖動態（評審第一眼）

### 拆件演出（01-01 第十輪，參考奪寶騎士）
- `design/cels/zombie_symbol_parts.py`：把獎圖切成零件（`CUTS`），每件自己動（`ACTS[(獎圖, d/w/i)]` = 起、迄毫秒、函式、走位是否烘進畫格）。整張圖的起跳與落地仍在 `zombie_symbol_motion.py` 的姿勢表，兩邊時間要一起改。
- 單看：`cd design/cels && python zombie_symbol_parts.py out.png L3_d,H1_w 13 2`。只重出獎圖：`python -c "import build_zombie_game as g; g.symbols()"`（整支跑會覆寫布料圖，要補跑 `design/build_scene_cloth.py`、`design/build_scene_lights.py`）。
- 內容：獵槍折開退殼、裝彈、開火；急救箱繃帶探頭；罐頭拋接；對講機天線伸長；汽水翻圈、泡沫噴射；麥片拋接、倒一地再跳回盒；電池分開繞圈放電；膠帶溜溜球；信號彈升空、降落傘；殭屍頭彈飛、脖子拉長、眼珠彈出；警長帽子彈飛、左輪轉三圈；外送員拋披薩盒；海報中獎時殭屍探頭。待機是同一套的小版本。
- `symbolMotion.ts` 的列多了選用第 8 欄 `lift`：走位已畫進畫格時，這一欄只給影子用。`symbolFrameAct.ts` 在有第 8 欄與沒有的兩列之間不補間，否則會抖。
- 圖層：正在演的格子畫在盤面上層，底卡由 `ReelSymbol.svelte` 留在下層，才不會蓋掉鄰格飛出來的東西。是否提到上層看 `<圖>_idle`（殭屍沒有中獎動作，用中獎表判斷會漏掉，頭和脖子就被切掉）。
- 音效拍點在 `landCues.ts`（TRICKS／WINS），動作時間改了要一起改。

### 整張圖的動作
- 動作表在 `design/cels/zombie_symbol_motion.py`：每張獎圖有 WIN（1.3 秒）、LAND（1.3 秒，每次停輪都演，沒中獎也演）、IDLE（約 1.2 秒）三張關鍵姿勢表。手繪畫格當關鍵格，再加旋轉、擠壓、彎曲，產生 30 fps 畫格；位移另存，遊戲內以螢幕更新率補間。
- 改完跑 `cd design/cels && python build_zombie_game.py`（寫出 `symbols/motion.webp/json`、`src/game/symbolMotion.ts`），再 build。只想看接觸表：`python zombie_symbol_motion.py <輸出資料夾>`。
- 倖存者、殭屍是切底的半身，不能離地（dy、rot 保持 0），只用擠壓與彎曲。
- 飛出的小物與落地揚塵在 `src/game/symbolBits.ts`（固定軌跡、不用亂數）。
- **停輪的時間點**：轉輪停下後整排還會彈約 0.45 秒，動作太早做會被蓋掉（原本 0.56 秒的動作就是這樣看不到）。所以 0–330 ms 砸扁蓄力、330–760 ms 起跳演自己的戲、760 ms（`DOWN`／`LAND_DOWN_MS`，兩邊要一致）一定落地，之後是留在格子裡的餘波。贏分線、射擊、快轉、按住空白鍵只等到落地；一般自動轉等整段演完。
- 罐頭和電池在空中是拆件（`PARTS`）：從畫格切出部件各自翻滾，位移畫進點格。
- 沒得分的盤面：全部落地後，有殭屍擋線就由那隻比手勢，沒有的話約一半機率挑一隻嘲笑玩家（`tauntPlayer`，快轉不演）。
- 停輪由最下排往上每排晚 16 ms；快轉播隔張、沒有揚塵和錯開，`LAND_MS` 也縮短，不然起跳時還沒移到遮罩外會被切掉。影子留在底牌上，跳得越高離得越遠。
- 待機頻率在 `symbolIdleMotion.ts`，週期要能整除 520 秒。
- `design/check_zombie_motion.mjs` 守：畫格齊全、收在原位、沒有大於 11 點的跳動、張數下限。

## 技能演出（`src/components/ZombieStage.svelte`）
- 特效圖集由 `design/build_siege_fx.mjs` 產生（PixelFX，MIT；授權在 `design/CREDITS_FX.md`），寫出 `scene/fx.webp/json` 和 `src/game/siegeFx.ts`。硬邊光環、小十字星在 `WITHOUT` 裡拿掉；改參數後重跑再 build。播放用 `play(名稱, x, y)`，大畫面用 `SkyFx.svelte`。
- **打殭屍的順序**（`shoot`）：彈道上的殭屍先嚇到發抖（`scare`，用 block 畫格停在 `SCARED` 那張）→ 側邊角色每排各開一槍，第一槍對半拍、之後每槍隔一拍（快轉四分之一拍）→ 子彈從手上出去、經過格子上的倖存者、沿排飛 → 殭屍定格一下（`HIT_HOLDS`）、整隻帶腿飛出盤面，帽子另外掉 → 空卡跳起翻面變 WILD。
- 三人的差別：警長＝子彈打到盤框立柱反彈進那一排，殭屍向後翻；啦啦隊＝彈球一顆頭跳一顆頭，殭屍像球往上彈；外送員＝披薩盒橫掃出去再飛回手上，殭屍被掃出右邊。參數在 `THROWN`、`FLIGHT`、`HOP`。
- **收尾**（`slap`）：同一排打中三隻以上時，那一排改成最後開槍，最後一隻飛向鏡頭拍在螢幕上、昏倒、滑下去；滑走後才開始算分。一輪射擊最多一次。
- 抬倍率：黏性 WILD 整張牌被打得跳起來（`jolt`），倍率牌翻面；霰彈槍的煙留在盤外，不蓋倍率牌。
- 側邊角色的連續出手在 `crewSheets.ts` 的 `volley()`（兩槍之間的上膛動作在 `RELOAD`）；槍口位置 `CREW_MUZZLE` 是從圖上量的，重切人物圖要重量。中途換動作先走 `settle()` 兩張收勢。直式畫面角色在盤面下方，只由格子上的倖存者開槍。
- 被打飛的殭屍圖由 `design/cels/zombie_ko.py` 產生（手繪畫格＋程式補畫的腿，旋轉與放大都重畫在同一個點格上），經 `build_zombie_game.py` 寫成 `symbols/ko.webp/json`。看總表：`python zombie_ko.py <png>`。
- 慢動作檢查：頁面設 `window.__HM_STAGE_CLOCK__`（秒），舞台和側邊角色一起放慢（`siegeNow.ts`）。
- 直升機進場快、到盤面上放慢，探照燈掃格，落點有四角標記。坦克有煞車、後座力、砲彈煙尾和落地爆炸。
- 天亮由右往左掃過盤面，掃到哪張牌哪張翻倍；煙火只放在盤面兩側。大獎畫面煙火數隨等級增加，MEGA／MAX 兩側有爆炸。

## 音效
- `PYTHONUTF8=1 python design/build_zombie_siege_audio.py`（約半分鐘）產生全部 cue 和配樂；`--spoken-only` 只重切台詞。來源與授權在 `design/source/zombie_siege_audio/LICENSES.json`、`VOICE_SOURCES.json`、`dialogue/manifest.json`。只會刪自己上次寫的檔（記在 `validation.json`）。
- 配樂：一般 118、夜晚 126（十層，每一轉多開一層，`soundNightLayers`）、突襲 134、天亮 126 大調（`soundDawnMusic`）。分層檔載不到時改播 `bgm_night.m4a`。
- 台詞走 Web Audio；出手和嘆氣 6.5 秒內重複時改成沒有字的喊聲。

## 坑
- 選角卡：選完後角色還在亮相就按空白鍵開轉，原本選擇會遺失、轉完再問一次；`HeroPickCards.svelte` 卸載時已補存（01-01）。
- `on?.(++shown)` 沒傳 on 時不會遞增，放在 while 裡會卡死頁面；先遞增再呼叫。
- 小視窗的旋轉鈕維持可按尺寸，會壓到第五輪：`boardLayout()` 依 `barFootprint.right` 把盤面往左讓。
- 續玩清單前面多一個 snapshot，找前後事件要用 `event.index`。
