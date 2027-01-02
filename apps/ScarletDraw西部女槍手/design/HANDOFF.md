# SCARLET DRAW 交接

規格：`proposals/ScarletDraw西部女槍手/SCARLET_SPEC.md`；美術單：同資料夾 `SCARLET_美術生圖需求單.md`；數字：`SCARLET_數學報告.md`。
午夜時期（含更早的吸血鬼）的紀錄在 `HANDOFF_午夜花開舊紀錄.md`，只供查做法。

## 2027-01-01 開案
- 從 `MidnightBloom午夜花開` 複製並改名（人物鍵 scarlett／delilah，模式鍵 DUEL5／DUEL10），port 3102／6102。
- 數學全新完成：14 模式、96.00～96.06%、封頂 10,000×，書庫在 `math-sdk/games/ScarletDraw西部女槍手/library`。
- 音效守門需要 scipy，用系統 `python`，不要把 PYTHON 指到 math-sdk 的 venv。

## 2027-01-01 玩法接完（替代圖）
- 人物定稿採布料少的 v2：`cels/SD-A-scarlett-v2.png`、`SD-A-delilah-v2.png`，需求單參考圖已全部改指 v2。
- 事件：`hostessAct`（Hired Gun）、`bountyCollect`、`secondShot`、`moonRespin`（High Noon Respin）、彈巢與續玩還原，都在 `src/game/bookEventHandlerMap.ts`；狀態與節奏常數在 `src/game/bloomBoard.svelte.ts`。
- 畫面：`ShowdownLayer.svelte`（盤上演出）、`Cylinder.svelte`（彈巢）、`PosterValue.svelte`（懸賞單金額）、`HostessPropFx.svelte`（槍口光）。舊午夜層留在 `design/source/BloomBoardLayer.midnight.txt` 供查。
- Delilah 的第二槍前後兩個盤面**都會**算獎線（書庫實際如此，規則頁照寫）。
- 選單、規則、賠率表、三格說明、讀取提示的文案已換；300×／500× 暫名 Outlaw／Legend Free Spins。
- `pnpm build` 全過。用本機沙盒（真實書庫）無頭截圖看過兩位主遊戲、免費遊戲桌機與直式、買入選單與確認。沒有上平台、沒有試聽。

**替代品**：懸賞單 `sprites/scarletStandin/b1~b3.webp`（`design/build_standin_posters.py`；換圖時改 `assets.ts` 的 gbB1～gbB3）、彈巢（程式畫）、新動作音效（`Sound.svelte` 標 STAND-INS，借午夜音檔）。人物、獎圖、背景、盤框、Logo、字標、大獎與過場仍是午夜的；賠率表文字已先用本款獎圖名，所以目前圖文不符。

## 2027-01-01 下注列第五版＋需求單開齊
- 下注列：`ui/GlassBar.svelte`（由殭屍圍城移植），自動轉／注額／選單／設定／提示／規則／賠率表共用 `ui/GlassSheet.svelte`。配色只在 `game/glassBar.ts`（accent `#ffb35c`、panel `#1b0e0b`），面板用字在 `game/barText.ts`，買入圖示（左輪彈巢）在 `game/buyIcon.ts`。
- 本款加的：選單旁的女主角切換鈕、選角中與進場前擋住旋轉／空白鍵／自動轉。
- 購買選單、確認、重播卡、選角頁底色同步成深皮革。選角卡框和卡片插圖仍是午夜的圖。
- 舊下注列與舊規則外殼留在 `design/source/bar_v3/`。
- 美術單補到 146 張（A 段 2 張已定稿，待生 144 張），新增封面單 `SCARLET_封面需求單.md` 10 張。三格說明卡、六張購買插圖、五級大獎牌、次數牌、計分牌、讀取計、套索、殘角、金幣翻轉都對照目前前端補的。
- build 全過；沙盒截圖看過桌機、直式、400×225、各面板、社交版與重播卡。旋轉鈕會蓋到女主角小腿，換人物時一起調站位。

## 2027-01-02 正式美術接入、動態與音效加強
**美術**：140／144 張可用，切件與打包在 `design/scarlet/`（人物 `cast_layers.py`→`build_cast.py`，動作表 `src/game/castRig.ts`）。
- 缺 4 張：`E-H1-parts`、`F-revolver-fp-parts`、`F-rifle-fp`、`F-rifle-fp-parts`。現在用既有圖替代，不必重生。
- 不合規、已用替代做法：`B-scarlett-no-vest`、`B-scarlett-no-hair-back`、hold-ring、poster-torn、coin-spin（綠幕）、lantern-flame。
- 封面 10 張放在 `proposals/…/封面圖/`，還沒驗收。

**動態**：彈簧門進場（`SaloonDoors`）、槍口接沙塵牆轉場（`DuelEntry`、`DustWall`）、轉輪光效（`NoonLane`）、獎圖待機小戲（`IdleActs`）、懸賞單（`PosterSymbol`）。

**音效**：`static/assets/audio/west/`，114 檔 5.65 MB，出處在 `design/source/west_audio/{manifest,SOURCES,LICENSES}.json`。
- 產生：`design/scarlet/build_west_audio.py`（`--only a,b` 單獨重產）、`build_west_voices.py`（兩位各 16 句，本機 Kokoro）；檢查：`verify_west_audio.py --table`。
- 音樂：主遊戲 100 BPM、Scarlett 免費遊戲 126、Delilah 108，E 小調。改速度時 `musicClock.ts` 的 PULSE 要一起改。
- `audioClock.ts` 補輸出延遲；停輪點擊、收集槍聲、倍數音都提前送出。
- 主遊戲音樂先載、免費遊戲音樂在觸發鐘響時先抓，處理午夜留下的音樂晚到問題。

**修正**：共用 `ParticleEmitter` 收不到 `emit=false`，計數結束後金幣不會停。本款在 `WinCoins.svelte` 用 `maxParticles=0` 收掉，結算金幣也移到牌子後面。其他款可能有同樣問題，未查。

**素材清理**：前幾款遺留檔約 65 MB 移到 `D:/AI-work/temp/sd-play/bak/unused_static/`（沒有刪除），build 103→32 MB。午夜音效與舊腳本在 `bak/audio_bloom/`，改前的 src 在 `bak/src_before_art/`。`design/dump_rig_rest.mjs` 仍指向已移走的舊檔。
掃未使用素材時，`assets/audio/` 與 `sprites/scarlet/buy/` 是用樣板字串組路徑，不能只比對檔名。

**驗證**：build 與 11 支 `design/check_*.mjs` 全過。沙盒截圖看過讀取頁、進場、購買選單、兩位的免費遊戲進場、結算出場、直式、重播。
結算出場是把書庫中間的免費轉刪短後看的；直式只看到免費遊戲第 3 轉。

## 2027-01-02 兩位人物動作重做（Spine）

- 產生器 `design/scarlet/build_cast.py`＋`limb_rig.py`，用系統 python：`python -X utf8 design/scarlet/build_cast.py <scarlett|delilah> --quick`。同一位不要同時跑兩個程序（會搶寫同一張 rig_*.png）。之後重跑 `build_lite_textures.py`、build。
- 一條虛擬手臂（肩、肘、腕、槍口）驅動所有手臂圖；換圖用 attachment 單格硬切，當格各張圖的肩肘腕在同一位置，所以不淡入、不雙影。腿是兩段骨、腳固定。
- 為了不扯破，手臂圖再切件：`proposals/…/cels/cast/<who>/rig_*.png` 是產生器寫出的衍生檔，原圖沒動。Delilah 的外套內襯（hip_back）與被槍托擋住的上臂（rifle_arm）放在身體後面；飛吻的肩膀取自插腰圖。
- 動作長度改過，`src/game/castRig.ts` 的 CLIP_MS 要與產生器的 `dur` 一致；Scarlett 中獎對空鳴槍在 .86 秒（`HostessPropFx.svelte` 的 SKY）。
- 產生器會印每支動作的關節偏差。只剩換圖那 1–2 格前臂朝向鏡頭時的長度比會超出，屬正常透視縮短。
- 已在本機沙盒逐格看過：兩位出槍、收槍，Delilah 中獎，Scarlett 大獎與兩位免費遊戲進場；沒上平台。

## 2027-01-02 動態加強＋音效對拍

**原則**：先算結果落在哪一拍，再往回推起手。時間表全在純函式 `src/game/beatPlan.ts`，守門 `design/check_beat_plan.mjs`；沒有音樂或快轉時用固定毫秒表。
- 聲音事件帶 `at`（聽到的時刻，`performance.now()`），`Sound.svelte` 會提前送出並扣掉輸出延遲。新演出要配聲音時照用，不要到點才播。
- `announceSpin(reels, anticipation)` 每次轉動前一定要呼叫，停輪表由它決定。
- 停輪：五輪踩十六分音符、第五輪落正拍；期待輪每輪 3 拍、最後一輪 4 拍。
- 收集：槍響、海報命中、乘算、總額各落拍，金額飛入 WIN 後 WIN 才開始加。
- 大獎：每級 4 拍、最後 8 拍，牌子落下那刻金額剛好到該級門檻；五級特效每級多一種（齊射、交叉彈道與彈殼、飛海報、沙塵牆、轉動彈巢）。號角有 .75 拍弱起，第一塊牌要留足這段時間。
- 免費遊戲：鐘聲 → 第一槍（沿用主遊戲拍子）→ 木牌落地（沿用該槍、換成免費遊戲速度，同時起音樂）。對時用 `bloomFeatureEntry.ts` 的 `entryCue`。免費遊戲音樂多一軌鼓組（`bgm_fs_*_drive`），隨彈巢倍數變大聲。
- 反震：`recoil.svelte.ts` 的 `jolt()`，盤面全幅、街景 .45；燈籠、招牌、門跟著晃。減少動態設定下關閉、快轉減半。
- 音檔現為 135 檔 6.48 MB（上限改 8 MB）。有速度版的音效檔名尾 `_126`／`_108`，改 BPM 要一起重產。

**修正**：第二槍重轉時五輪同時停（停輪表收到空陣列）；爆光蓋住金額；大獎號角慢約 40 ms；在大獎或結算畫面按空白鍵會誤播起轉聲並切斷音效。

**驗證**：build 與 12 支檢查全過。沙盒用虛擬時鐘拍片，並記錄每個音效的排定時間：停輪、槍響、命中、乘算、大獎牌都在拍點 4 ms 內（以排定時間計，沒有錄實際喇叭輸出）。看過兩位的收集、免費遊戲進場、Scarlett 完整免費遊戲與結算出場、第二槍、大獎、跳過大獎、快轉。EPIC／MAX 是把沙盒回傳的金額改大後看的。

## 2027-01-02 台詞語調、獎圖動態、人物動作加強

**台詞**（`design/scarlet/build_west_voices.py`，兩位各 27 句，新增 idle4、spin4、tease、nice、big、level）
- 每句拆成短語分段演：`P(文字, 速度, 升降半音, 旋律寬度, 走向, 拉長位置…)`。每段唸三次挑最活的一次，再單獨改音高線、拉長重音；依 close／talk／call 三種語氣做母帶。
- 唸過的原聲快取在 `D:/AI-work/temp/sd-acting/takes`，改表演或母帶重跑約一分多鐘；快取沒了要重唸（一位約 25 分鐘）。
- 同一支會寫 `src/game/voiceLines.ts`：每句長度與每秒 30 格的口型（0–9 張開、a–i 咧開）。換音檔一定要由它重產，口型才對得上。
- 執行：`Sound.svelte` 播台詞時呼叫 `src/game/speech.ts`；`HostessVoice.svelte`（掛在 SpineProvider 內）開嘴、點頭。頭部位移是加在動作之後的，每格要先扣掉上一格加的，不然脖子會越來越長。
- 新台詞時機：期待輪（六成機率）、贏線 1 倍以上、彈巢升級、大獎。期待落空不說話，只有鬆口氣的動作。

**獎圖**（`design/scarlet/build_symbols.py`）：12 張的中獎、落地、待機全部重寫；軟的部位（緞帶、帽簷、靴筒、頭髮、辮子、皮革字）是多節加權網格；警徽與兩枚浮雕翻面會看到背面，懷錶蓋會闔上彈開。中獎擊點時間沒動，`SymbolAccents.svelte` 與 `act_*` 音效仍對得上。

**人物**（`design/scarlet/build_cast.py` 的 `extras()`）：新增 watch（盯著還在轉的輪）、nod、ease、glance、toss、cheer 六支，手臂圖不換，所以隨時能切。中獎與大獎循環的軀幹、頭髮加大。
- `Hostess.svelte` 分大小動作：小動作可被大動作打斷。小獎點頭、中獎踩兩拍彈跳、2 倍以上才對空鳴槍；每 7.5–14 秒一個小戲，不連續重複。

**驗證**：build 與 12 支檢查全過。逐格看過獎圖表、兩位新動作、遊戲內口型特寫、收集、期待輪、免費遊戲進場、大獎、快轉；停輪、槍響、中獎擊點仍在拍點上。咬字用 Windows 英文辨識器比對：54 句有 53 句認得出來（Scarlett 的 "Oh! I like that." 認不出，未加工的原聲也一樣）。沒有人耳試聽。

## 2027-01-02 人物動作改順

- **曲線**（`build_cast.py` 的 `flow()`）：每支動作照樣用關鍵姿勢寫，輸出前再把每條通道做短窗平滑（不延遲，落點時刻不變），加上握槍手的拖曳與過擺、持續的呼吸與重心。`soft`／`trail`／`life` 可逐支調。後座力走 `after=shots(...)`，在平滑之後才加，維持原本的脆度。
- 烘焙改每秒 60 格（只在本檔設 `_base.FPS`，不影響午夜那支）。每位 json 約 1.3 MB。
- **換手臂圖**：單格硬切改成約 .05 秒重疊（`LAP`）：新圖疊上來時舊圖不透明，新圖滿了舊圖才淡掉，中途沒有破洞。換圖時刻挑在兩張圖最像的瞬間；Delilah 收放步槍時用 `SWING` 讓兩把槍的握點和槍口對上。
- Scarlett 平舉圖的腋下內襯，手臂放低時會折成黑色鋸齒，已放寬權重。
- 放下槍改慢：win 3.0 秒、lower 1.25 秒（`castRig.ts` 的 `CLIP_MS` 同步改）。開火與鳴槍時刻都沒動。
- **銜接**（`Hostess.svelte`）：各動作混合時間拉長。新增 `hold`（舉著槍、不開火的循環）；`winInfo` 先看這一局會不會出大獎牌，會的話中獎動作舉起後就一直舉著，不再放下又舉一次。

## 2027-01-02 整款演出與節奏再加強
- 鏡頭與明暗（`src/game/stage.svelte.ts`）：期待輪、大獎前、免費遊戲觸發時，街景逐拍變暗、盤面逐拍靠近。快轉減半，減少動態設定下不動。
- 提早抽槍：最後一輪落定時就抽槍（`bookEventHandlerMap.ts` 的 `leadIn`、`beatPlan.ts` 的 `leadInPlan`），停輪到第一槍由 1.5 拍縮到 1 拍，釘完到收集也是 1 拍。
- 海報逐張掀起、其他格變暗（`bloomBoard.spot`）。鎖輪的馬具在最後一輪站穩後的下一拍扣住。
- 大獎前加一小節蓄勢（`buildPlan`、`plaqueCue`、`winBuild`）：三下踏步各送一次子彈，最大線 → 前三線 → 全部，得分線撐到大獎牌落下。快轉沒有這一小節。
- 大獎牌跟拍脈動、逐級換背景色；SUPER 起中央齊射，MEGA 再加內側兩支，收尾三向齊射。
- 免費遊戲改成正午對峙：鐘聲 → 黑邊（`Standoff.svelte`）→ 懷錶 → 第 4 拍開第一槍 → 沙塵。沙塵有風滾草和懸賞單飛過，木牌跟著沙塵尾巴落下。
- 只有收集獎金的小獎不再重滾一次數字。
- 新音效五個：`win_build`（＋`_126`、`_108`）、`tease_run`、`standoff`，由 `build_west_audio.py` 產生。
- 沙盒量測（一般速度）：停輪、槍、釘、乘算、贏線、大獎牌、鼓點都是 0 ms。仍有誤差：起轉聲跟按鍵走；人物對空鳴槍約 +7～10 ms；FG 進場 `gun_up` −30、`storm` +20～25；Delilah 的 `fg_intro_108` −28（原因未查）。
- 快轉與中途按停：不套拍點，走快速節奏，這是設計。
- 看過：一般速度、快轉、中途按停、兩位的免費遊戲進場、FG 收集到 SUPER 收尾。build 與 12 支檢查通過。未試聽、未上平台。

## 2027-01-02 人物銜接、機制音效、大獎掉格

- **人物銜接改由 `src/game/castMotion.ts` 負責**（元件 `HostessMotion.svelte`，掛在 SpineProvider 內）。Spine 自己只硬切（`mixDuration` 1e-6），換動作時把「目前位置＋速度」接到新動作。呼吸重心（骨架片段 `sway`）用不中斷的時鐘疊加；後座力（`fire` 減第一格）用 `motion.kick(at)` 疊在 `aim` 上，連開幾槍會累加；頭髮、辮子、流蘇是即時彈簧。
- 彈簧參數 `src/game/castSprings.ts` 由 `design/scarlet/build_cast.py` 產生，不要手改。重建骨架後要重跑 `design/build_lite_textures.py`，再 build。
- `Hostess.svelte` 的 `mix` 現在代表「新動作花幾秒接手」。手臂圖舊圖留到新圖滿；角度差超過 45° 時重疊縮到約 2 格，避免看到兩把槍。
- `DuelEntry.svelte` 改每個畫面更新一次（原本 16 ms 計時器會跳格），並從場邊的姿勢接進場。
- **大獎數字**：`GoldCount.svelte`＋`goldGlyphs.ts`，每個字形只畫一次。原本 `GoldText` 每格重畫三張圖。會滾動的數字用 GoldCount，靜態字繼續用 GoldText；會連寫的文字自動退回 GoldText。
- **機制音效**：`build_west_audio.py` 的 `slam()` 疊低頻下滑、大鼓、木頭撞擊、爆裂、街道回聲；名單在 `HEAVY`。27 個機制音效＋6 個槍聲重做。`Sound.svelte` 的 `stillness(at)` 在大撞擊前 0.17 秒把音樂壓低，總輸出最後加一級限幅。
- 量測：被打斷時單格速度跳動約 70 → 10 px；大獎段最長一格 133～349 ms → 16 ms。27 個機制音效 0.2 秒最大響度多 1～7 dB；低頻多數多 6～40 dB（`second_shot`、`bigwin_hit` 原本就重，只多 2～3 dB）；6 個槍聲幾乎不變。檢查 12 支與音檔檢查全過。**未試聽、未上平台。**

## 2027-01-02 撞擊的重量

上一輪把機制音效加重了，畫面沒跟上，這輪補「落下去那一刻」。**拍點時刻全部沒動**，只加反應。

- `src/game/impact.svelte.ts`（一個模組管三件事，`clearBloomBoard` 會一起清掉；快轉減半、減少動態設定下不演）：
  - `strike(reel,row,power,at,column?)`：被打中的格壓扁回彈，鄰格依距離每格晚 36 ms 跳離牆面；`ReelSymbol` 只在輪子停住時讀 `waveAt`，由 `SymbolWrap` 的 `kick` 套上。盤面靜止時 `clock.now` 是 0，不花效能。
  - `throwChips`／`throwDust`：碎木、紙條、釘子、銅鉚釘、皮屑與沙塵，由 `Debris.svelte` 用一個 Sprite 池自己移動（上限 90 片）。沙塵放這裡才會播完，不會因為原本的物件收掉而突然消失。
  - `split`：獎圖後面的裂痕（`BoardCracks.svelte`），1.3 秒內收掉，快轉 0.6 倍。
- 圖由 `design/scarlet/build_impact.py` 從本款美術切出：`fx/chips.webp`（4×4）、`fx/split.webp`。
- 各處：海報翻飛落下再拍平；女槍手徽章像銀幣一樣由大轉小砸下，帶落影與殘影；鎖輪馬具落地後帽子與槍套續擺，整輪獎圖壓扁；計分牌由上甩下、每張懸賞單到時推一下，最後一擊加裂痕；彈巢升級退出六顆彈殼、轉兩圈、數字砸上；第二槍打到被留住的女槍手；懷錶與女槍手停輪時鄰格微震。
- `ShowdownLayer` 分三層固定順序：格子上的東西 → 碎屑 → 計分牌。**碎屑永遠在金額後面**，新增東西要放對層。
- `FxWarm.svelte`：進場時把這些圖逐格送進顯示卡、先編譯轉輪模糊，原本固定出現在開槍那刻的約 45～55 ms 停頓沒了。剩下每幾秒一次的 30～60 ms 偶發停頓，前幾輪的量測也有，來源未定。

## 2027-01-02 配件擺動

原因：長褲流蘇、兩個蝴蝶結、槍套、腰鍊墜子、腿側綁帶、領巾都跟身體畫在同一張圖，動作再大也不會甩。

- **`design/scarlet/trims.py`**：從身體圖切出這些配件、把底下補畫好（`MEND` 清掉殘影），輸出 `rig_body.png` 與 `rig_<配件>.png`；`build_cast.py` 會自動呼叫。換身體圖時先重看多邊形座標，`sheet()` 可出檢查圖。
  - Scarlett：`chaps_l/r`（長褲流蘇，每側四段）、`holster_l/r`、`bow`、`tie`。Delilah：`charm_a/b`、`lace_l/r`、`scarf`。
- **骨與彈簧**都在 `build_cast.py` 的 `scarlett()`／`delilah()`。夾克流蘇改兩節（`two_fold`，骨名加 `2`），下半截晚一拍。臉側髮束 `lk`、辮子蝴蝶結 `bw` 也有自己的骨。
- **`castMotion.ts`**：彈簧多了 `from`（長褲流蘇掛在幾乎不動的腿上，改由臀部的動作帶動）與共同陣風 `gust`（約每 7～11 秒一陣，依 `ph` 先後吹過各配件）。
- 調參數時別只看擺幅：一直頂在 `max` 會像硬板。夾克流蘇原本兩三成時間頂住，改小 `g`、第二節 `gravity` 設 0 才鬆開。
- `build_cast.py` 的 folds 檢查改成把所有配件推到最大角度再量；彈簧不再離線模擬（遊戲即時算）。
- 身體其他部位（胸、臀）刻意不加任何單獨晃動。

## 2027-01-02 長槍槍托、倍率補槍、音樂跟局面走

使用者：繼續加強動畫與音效節奏；正面人物的長槍槍托看起來插在身體裡。

- **槍托**（`design/scarlet/stock.py`，`build_cast.py` 呼叫）：原圖的木托在肩膀前被斜切斷，沒有托底也沒有陰影，上臂皮膚也缺一塊。改成一支完整木托放在身體**後面**、靠肩處變暗，真正的上臂與袖子蓋在前面；轉槍、舉槍、吹槍口時換成全亮的木托放到身體前面（姿勢 `swing`／`hoist`）。`arm_free.png/json` 刪掉就會重切。
- **倍率補槍**：以前射完懸賞單她就收槍，最重的兩下蓋章時人物站著不動。現在一直瞄準到最後一下，每蓋一次開一槍打在牌子右端（`Hostess.svelte` 的 release effect、`ShowdownLayer.svelte` 的 `plateShot`、音效 `plateShot`；最後一下的 `tally_total` 本來就含槍聲，不再疊）。盤上女槍手的槍火移到牌子後面，不蓋金額。
- **人物受震與跟拍**（`castMotion.ts` 的 `blows`／`beats`／`groove`）：power 4 以上、往下的重擊（`recoil.svelte.ts` 的 `shocks`）會從臀部傳到頭；有音樂時 `sway` 每 8 拍一輪並在拍上輕點頭，免費遊戲隨彈巢倍率加大。換音樂時速度用估測值慢慢追，不跳。
- **連射節奏** `beatPlan.ts` `volley()`：2～6 發改馬蹄節奏（長、短短），但只在「不會讓後面那一下多等一拍」時才用，否則維持連續十六分；`check_beat_plan` 有守。
- **主遊戲鼓層** `bgm_main_drive`（4 小節馬蹄鼓）：轉動 .5、等最後一輪 .62、她開槍時 .72、平常靜音；免費遊戲原本的鼓層也在轉動時再加一點（`Sound.svelte` `driveLevel`）。
- **音高跟和弦** `src/game/harmony.ts`：停輪、接懸賞單、畫線改取當下小節的和弦音。和弦表與 `build_west_audio.py` 必須一致，改音樂要一起改，新守門 `design/check_harmony.mjs`。
- 風滾草落地在拍上；`FxWarm` 多預熱得分光與免費遊戲木牌。
- 13 支檢查全過，音檔 163 個 7.50 MB（上限 8 MB）。沙盒逐格看過兩位一般速度與快轉、Delilah 免費遊戲進場與大獎。**沒試聽、沒上平台。**

## 2027-01-02 小獎、彈巢與結算：每一筆錢都有來處和去處

使用者：繼續加強動畫與音效節奏。這輪先拍普通轉動、小獎與免費遊戲中段，補最常看到卻空著的拍子。

- **連線提早**：一般中獎的最後一格改落在半拍（原本一拍），停輪到連線亮起約少 300 ms；接大獎牌的仍是整拍（`linePlan`）。
- **小獎**（winLevel 1～3）不再於盤面中央另跳一次數字：每條線的金額牌依序落進 WIN，十六分音符一枚，最後一枚在半拍（`payPlan`、`WinLines.svelte` `payOut`）。`setWin` 對這種局直接略過。中獎（4～5 級）仍在盤面滾數字，滾完落進 WIN（`Win.svelte` `dropAt`）。落點與落下曲線共用 `src/game/winFoot.ts`。
- **彈巢**（`Cylinder.svelte`）：子彈從計分牌飛進上方彈室（`rounds`）；滿巢先轉 330 ms，新倍率在拍上蓋下（`LEVEL_WIND_MS`，也是 `cylinder_up_*` 第二聲的位置，以前那聲落在拍子外）；計分輪到彈巢倍率時，數字從彈巢飛到牌子上（`throwAt`）。
- **免費遊戲結算**：總額改成每拍往上跳一階，木牌跟著震；大獎的最後三拍加她的槍聲。最後一轉的次數會跟著拍子跳，鼓也加強。
- **新音效** `coin_in`（錢落進 WIN）、`cylinder_throw`（重音在 .42 秒，送出時要帶 lead）；裝彈加一條跟和弦往上爬的低音弦。
- **金色數字其實一直是白的**：`gradientFill.ts` 的終點是 1.7×字級，但 pixi 8.8 的漸層座標是 0～1，只看得到第一個顏色。已改成 0～1；`GoldText`／`goldGlyphs` 預設色也從前一款的銀紫改成金色。其他沿用這支檔案的款很可能有同樣問題，未查。
- 免費遊戲沙盒：`want` 用 delilah 655（彈巢升級、倍率飛出）、2422（12 轉、結算 15.9×）；小獎 34、1115，中獎 341，大獎 1517。
- 13 支檢查全過，音檔 165 個 7.52 MB。**沒試聽、沒上平台。**

## 01-02 人物不再換圖（使用者：表情切換、手臂移動看得出切換圖層）

之前各節提到「手臂姿勢各一張圖、同一格交接」「臉淡入 .1 秒」的做法已作廢，以這節為準。

- **插腰手固定不動**：兩位的插腰手所有動作都留在腰上。壓帽簷、送飛吻、吹槍口等要換手的動作改成眼神、歪頭、把槍口抬起來散煙。
- **持槍手一張圖用到底**：`design/scarlet/one_arm.py` 從定稿的手臂做出 `rig_arm_gun`；Scarlett 的手換成背後看得到手背的握法 `rig_gun_hand`。動作只彎關節，幅度收小，時長與開火時間點不變。
- **Delilah 的步槍會翻面**：手與步槍有正反兩面，`r3.scaleY` 從 1 走到 −1，換面發生在槍身側成一條線的那一格。
- （已被下一節取代）**表情用變形**：`src/game/castFaces.ts`，每張臉 19 個標點，眼、眉、嘴從上一張彎到下一張再交疊；眨眼一定經過半閉。說話時 `HostessVoice` 只寫 `talk.open / wide`，嘴由同一支程式變形。
- 對空開火的火光跟著槍口方向轉（`HostessPropFx.svelte`）。沒有收集時連續中獎，Scarlett 會多瞄 .5 秒再放下，不會放下又馬上舉起。
- 守門：`design/check_cast_faces.mjs`（每格位移、三角形折疊、眨眼順序）。
- 重建：`build_cast.py <who> --quick` → `build_lite_textures.py` → build。同一位不可同時跑兩份，會互相覆寫圖檔。

## 01-02 表情改成五官自己動、酒館開場、左側門重做

使用者四點：背面的 Scarlett 改正面重生、開場要看到房子跟門、背景左邊兩扇門疊在一起、表情看起來仍是切圖。

- **表情**：每位只有一張臉（slot `face` 永遠是 `f_base`），不再換圖也不交疊。眉、臉頰、下巴用薄板樣條場帶動；上眼皮（`lid_near/far`）從摺線往下滑；嘴是同一張嘴的輪廓在動，牙齒舌頭留在後面被露出來。每個五官各有一條彈簧。動畫用 slot `mood` 的 point attachment 傳表情名（`f_joy` 等），本身不畫東西。
  - 標線在 `design/scarlet/face_marks.py`（改完跑它，產生 `src/game/castFaceMarks.ts`），圖層由 `build_cast.py` 切，動作在 `src/game/castFaces.ts`。
  - 守門 `design/check_cast_faces.mjs`：別的圖進了臉部、單格跳太遠、看得見的摺疊、眨眼沒閉合、表情沒有位移，任一項就失敗。
- **酒館**：`design/scarlet/saloon_front.py`（Blender，CUDA 用不到時約 3 分鐘一層，CPU 用 `-t 8`）算出牆、門廊、店內、單扇門；`design/scarlet/build_saloon.py <資料夾>`（算好的圖在 `proposals/ScarletDraw西部女槍手/cels/saloon/`）打包成 `scene/saloon_*.webp`，並把同一扇門照街景透視烘成 `door_l/r.webp`、`door_room.webp`。
- **開場**：`SaloonEntry.svelte`＋`SaloonDoors.svelte`，時間在 `src/game/greenhouseEntry.ts`（3.1 秒，點一下變三倍速）。酒館正面 → 走上前（每層依自己的距離放大）→ 1.7 秒門往內甩開、燈光與沙塵 → 穿過門口露出盤面。腳步聲 `amb_steps`、門聲 `doors`。系統開了「減少動態」時直接進遊戲。
- **左側門**：兩扇各自貼在門框兩側、中間留縫，門後是點燈的店內。位置尺寸在 `WestScene.svelte` 的 `DOOR`，要跟 `build_saloon.py` 印出的數字一致。
- **等圖**：`proposals/ScarletDraw西部女槍手/SCARLET_正面人物重生圖需求單.md`（33 張，由 `wp/tools/pinup-sheets/scarlet_front_sheet.py` 產生）。收到後要做：新骨架（持槍手臂只有一份圖，肩肘腕轉動；插腰手固定）、`castRig.ts` 的 middle／hit／hand、`facing` 相關的槍口位置、選角卡、讀取頁海報、Delilah 臉部分件換成乾淨底臉。

## 還沒做
1. 音樂、音效、語音都沒有試聽，只有量測。
2. 沒有上平台、沒有實機。
3. 封面驗收；名稱是暫名，未查商標。

## 維護備註
- 重產手機貼圖：`build_lite_textures.py` 的 webp `method=6` 很慢。換人物或獎圖後要重跑。
