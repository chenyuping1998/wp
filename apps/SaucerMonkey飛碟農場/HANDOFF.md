# SaucerMonkey飛碟農場 交接

## 2026-12-26 照夜博物館做法優化：人物重做、停輪落拍、獎圖與音效（Claude）

使用者：「參照另一個 session 對博物館做的優化方式，來優化飛碟，特別是人物動作要更多樣、流暢、自然」。

- **人物骨架整個換掉**（兩位都是，key 不變 `gbBandit`／`gbLookout`）：`design/cast_v2/`。`cut_mg.py`／`cut_fg.py` 從定稿切件並補畫關節底圖 → `build_rig.py`（上臂、前臂、手、大腿、小腿、尾巴、披風、天線、網子分開；腿用 IK；披風／天線／網子／尾根走 Spine 物理）→ `acts.mjs`（動作內容）＋`flow.mjs`（姿勢 → 單調曲線 → 逐關節彈簧，髖先手後）→ `build_acts.mjs --ship`。一鍵：`npm run cast:build`（系統 python）。貼圖比舊的小（每位約 6 MB，舊的約 26 MB）。
- **每位 33 支動作**：共用 27 支；艦長專屬 salute、checkRemote、tapHelmet、heroPose、floaty、capeSwirl；小猴專屬 wave、scratchHead、potSlip、skySearch、shiver、netSwing。`Mascot.svelte` 的 `REPERTOIRE` 分兩位各自的待機／無聊／小中大獎／落空袋子。
- **動作對拍**：`mascotMotion.ts` `mascotAccent` 記每支動作的打點秒數，`playOnBeat` 等到打點落在拍上才播；dance／control 用 `trackTime` 接進音樂所在的拍。FG 小猴改聽 `mascotZap`（跟第一個計分拍同時）。
- **站位**：`Mascot.svelte` 人物往盤面靠 5 %（gap 的 0.447）、縮小 3 %，因為 16:9 下張開的自由手原本會被螢幕右緣切掉。`build_acts.mjs` 的 `EDGE`／`tuckIn` 讓手臂揮過最外側時自動收近；`audit.mjs` 右緣超過 342 就擋 build。改站位時兩邊數字要一起改。
- **人物清晰度**：DropShadowFilter 解析度改 `inherit`（原本 1，高 DPR 螢幕會糊）。
- **停輪落拍**：`stopPlan.ts`／`reelBeat.ts`／`musicClock.ts` 的 `msToBeat`、`msForAccent`；最後一輪落在拍上，平均停輪時間不比原本長（普通 112 BPM 1132 ms，原 1200）。**依賴 `packages/utils-slots` 尚未 commit 的 `landAt`／`reelLaunch`**（夜博物館那邊加的），commit 時要一起。
- **獎圖**：`SymbolCelAct.svelte` 的 `CARRY`：八張畫格之間補連續動作，各圖不同（雷射槍後座、頭盔左右晃、錫箔帽抖、汽水搖瓶後噴、WILD 側轉、飛碟升空傾斜）；蹲下、拉長、跳高 0.12→0.17 格。畫格與時長沒動。
- **音效**：`design/build_impact_audio.py`（audio:build 最後一步，系統 python）：停輪、乳牛離盤、艦長落地用 Kenney CC0 錄音重做，中獎短曲補泛音，讓手機喇叭聽得到；停輪改走 WebAudio 低延遲聲道。出處：Kenney impact-sounds（CC0）。
- **守門**：build 用 `cast_v2/audit.mjs --ship`（翻面、拉伸、越過盤面、缺動作）取代 `check_cast_flow.mjs`，另加 `check_reel_rhythm.mjs`。舊的 `design/arms/*`、`build_saucer_cast.py`、`wp/tools/build_cast_mesh.py Saucer` 是舊骨架用的，**不要再跑，會蓋掉新人物**。
- **本機試玩殼看過**（假 RGS、無聲、約 10 fps）：一般中獎、收集、期待、觸發、整段 10 轉免費遊戲，無錯誤。**沒看過**：真機、聲音實聽、直向。
- 逐格表：`node design/cast_v2/frames.mjs mg|fg <暫存png> "動作 動作:張數"`。

## 2026-12-05 收圖：獎圖逐格已接進遊戲（Claude，人物圖還沒到）

- 收到 14 張獎圖圖（sym_*），人物 15 張（cast_*）**還沒有**。
- `design/逐格_20261205/process.py`：切格 → 以底部不動部位（腳點＋ECC）對位到 `sushiSymbols/<code>.png` → 不動區用原圖 → 出 `static/assets/sprites/symbolCels/<code>_cel.webp`（3×2、每格 384＝圖 1.5 倍視窗，第 2–7 張）。總覽條在 D:/stake-tmp/saucer_cels（暫存）。skill 內的 process_symbol 對位會跑掉，別換回去。
- `src/components/SymbolCelAct.svelte`：停格表 [4,6,5,6,14,7,7]（60fps），第 5 張＝打點（CEL_HIT_MS），跳起／放大回彈／落地壓扁由程式加，只播一次；CEL_WIN_MS 1100。
- Symbol.svelte：中獎優先走逐格（isCelWin），沒有圖集才回 Blender／網格。乳牛 P 不得分 → 停輪反應（stop:true 的 idleAct）演一次 MOO，hop=0 讓價格牌對得上；之後待機挑到仍走網格小動作。
- WinWays actorAt：有 cel 用 CEL_HIT_MS／CEL_WIN_MS。
- pnpm build（含守門）通過；未上機。

## 2026-12-05 逐格第一批生圖單（Claude，等使用者生圖）

使用者：「獎圖動態、人物動作都用逐格影片來做，讓動態大一點」→ 問過可否用現有圖做，使用者選「等我生圖」。
- 生圖單在 `design/逐格_20261205/`（README.md、prompts/ 29 張、refs/、order.json；`build_order.py` 重產）。獎圖 H1–H4、S、P 各兩張四格（第 1–8 張），W 圓牌兩張三格（第 2–7 張）；人物 mg zap／cheer／throwit、fg ping／taDa 各三張三格的 8 張關鍵格。
- 生圖結果放 `design/逐格_20261205/out/<名稱>.png`。收圖後：獎圖用 skill frame-animation 的 symbol_frames.py；人物用 castDrawn 接法（骨架照跑、畫面換手繪），關鍵格看過再出中間格單。
- 做法與坑：`wp/.claude/skills/frame-animation`。

## 2026-12-05 審查評語：人物互動／獎圖中獎動畫（Claude）

評語："The character could be more interactive."、"The symbol win animations could be improved." 使用者選「照建議做」：電波環＋落地衝擊環＋霓虹細線取代跟 Putt 共用的 ways 光效，艦長得分時拿遙控器對準盤面。

- **素材**：`design/build_saucer_winsignal.py` → `static/assets/sprites/winSignal/`（signal.webp＝Effekseer NextSoft01 Sonic_wave_ring005 繞圓、shock.webp＝AndrewFM01 Shock_wave_ring002 繞圓變細，兩邊羽化；neon_beam/head＋glow 從 wp/library/wins/lines/styles/neon 拷來，neon_node 沒用）。出處記在 `design/CREDITS_EFFEKSEER.md`、`wp/library/LIBRARIES.md`。舊的 `static/assets/sprites/winWays/` 已刪（Putt 那份還在、仍在用）。
- **光效**：`src/game/winLight.ts`、`src/components/WinLight.svelte` 重寫，item kind 名稱不變（WinWays/Win 時間表不用改）：glow＝每個中獎圖案在打擊拍發出兩圈電波環（under 層，間隔 170ms、各 720ms）；impact＝落地地面扁衝擊環（移到 under 層）；bead＝霓虹細線逐格畫過去、到達後保留 1.4s；flare/score＝金額下霓虹底線由中間往兩邊畫。都畫在中獎圖案下面，圖案動作仍是主角。
- **人物互動**：艦長新動作 `zap`（`design/arms/build_saucer_acting.mjs`，`bodyFrom: 'throwit'` 借身體前傾，遙控器 0.57s 亮、天線 0.59s）。WinWays 算好第一個打擊拍後送 `mascotZap {at,total}`（重播不送），Mascot 提前 570ms 播 zap，讓按鈕剛好在電波環發出時亮；小獎 75% zap、25% 原本小反應袋，中/大獎 zap 結束後接原反應（`afterZap`，在 settle 接手）；大獎（winUpdate big）或按 Spin 會取消排隊。FG 小猴維持 ping。mascotMotion 加 zap 混合 0.14s。
- 驗證：zap smooth 100、check_seams 0、audit_rig 0、check_reach -326（同 throwit）、check_cast_flow 全過；`pnpm build` 全部守門通過（`design/build_20261205_signal.log`）。坑：zap 前臂起手若比 throwit 快（0.2s 到 8°），借來的身體會在 0.07s 開出手肘縫，要跟 throwit 一樣 0.24s。
- **未上機**：光效強度（under 層 strength 0.7、霓虹寬度 0.2 格）、zap 跟第一拍對不對得上、牽引光束（LaserMain02）先不做，都要使用者看過再決定。

## 2026-11-22 審查評語：獎圖靜態／人物生硬／連線太簡單（Claude，照 Volt 做法）

- **人物（評語：待機／期待／中獎切換生硬、要 easing／交叉淡入／次級動作）**：共用 `wp/tools/build_cast_mesh.py` 新增 14 支動作（lookout、peek、weightShift、headBob、dance〔循環〕、stretch、nodOff、hopHop、wiggle、taDa、bow、sigh、shakeHead、anticipation〔循環〕）。單張圖網格關節空間小，幅度放在 root（以腳為支點傾身、跳、擠壓），軀幹晚 0.05s、頭晚 0.1s、配件再晚（錯時＝次級動作）；曲線改 `flow`（Catmull-Rom，中間鍵不死停）與 `hump2`（sin²，起訖速度 0）。產生器輸出的 30fps 鍵現在都帶 Catmull-Rom 貝茲曲線（循環在接縫處繞回）。每支動作仍由產生器的蒙皮檢查自動縮到不撕圖。
- **狀態機**（`src/components/Mascot.svelte`，照 Volt）：待機 9–16 秒抽一次待機變化（袋子抽、不連續重複），40 秒沒轉就換無聊動作（伸懶腰、打瞌睡）；中獎依金額分小／中／大三袋；期待＝peek→anticipation 循環，期待落空 70% 機率嘆氣或搖頭；大獎＝跳（或大笑）→ 計數期間 dance 循環 → 結束鞠躬；轉動開始偶爾 peek。`src/game/mascotMotion.ts` 依目標動作給混合時間（進打擊點 0.1s、回待機 0.38s）。**待機重播（replay）不再觸發反應**（Volt 當時的舊病：同一筆中獎每兩秒反應一次）。
- **連線（評語：太簡單）**：`src/game/winLight.ts`＋`src/components/WinLight.svelte`，用庫存 `wp/library/wins/ways` 的 Blender 光效（`static/assets/sprites/winWays/`）：中獎格背光（掛在 Board.svelte 的 WinScrim 後面＝壓暗的格子上、中獎獎圖下）、格到下一軸同符號格的光點導引、金額下的光痕。
- **獎圖（評語：Static symbols）**：H1–H4、W、S 改用 Blender 物件演出（`wp/tools/blender-fx/acts_putt_saucer.py`，render_acts.py 載入；中獎 36 格 1.5s、待機 24 格 1s，320px，win VIEW 1.5 可出格、idle 1.25）→ `static/assets/sprites/symbolActs/*_win.webp`／`*_idle.webp`，`src/components/SymbolFlipWin.svelte` 播放（完成走計時器、吃 Turbo／編舞速率、格間補間、畫中獎框）。`Symbol.svelte` 有圖集就用、沒有退回網格；落地、Scatter 期待、P、低獎仍是網格。
- 備份：`design/source/_before_20261122/`（四個骨架、Mascot、WinWays）。
- 驗證：`pnpm build` 全部守門通過（`design/build_20261122_motion.log`；型別錯誤數低於基準）、check_cast_flow／check_seams／check_reach 全過、獎圖逐格總表看過。Blender 一鍵重跑：`python wp/tools/blender-fx/build_putt_saucer_acts.py`。
- **未上機**：動作節奏、光效強度、出格大小需要上機看。
- 本款特有：艦長遙控器／空手、小猴手電筒與鍋蓋燈號在 `design/arms/build_saucer_acting.mjs` 的新 clips（小猴手臂維持不動）。小角度（2–10°）轉艦長前臂會在手肘外側露縫（check_seams），細膩動作改只轉手腕；taDa 的伸展只在空中（伸展＋後仰會把小猴切口剪開）；小猴伸懶腰收尾時背網物理上限 ×0.45（CLIP_LIM）。循環動作的身體鍵若是產生器原始線性鍵會重烤成貝茲（resmoothLoop）。連線原本另有逐軸升起的牽引光柱，使用者覺得整軸亮光很怪，同日拿掉（連 pillar 圖集一起移除）；字牌輪播每換一個符號，該符號的路徑光點重跑一次、字牌下光痕。WinWays 的 winLinesShow 型別加 `replay`，utils.ts 待機重播帶 `replay: true`。
- 獎圖演出：雷射槍蓄力、後座、三圈光環射出、槍口冒煙；太空頭盔跳、天線彈、燈泡發出電波；錫箔帽接收電波（往帽尖收）、錫箔顫、轉一圈；汽水被搖、氣泡變多、從吸管噴出再落下；W 眨眼、天線彈＋電波、臉轉向玩家；飛碟艙蓋掀起、邊燈追逐、放下牽引光束再收回。
- 重建順序：`python ../../tools/build_cast_mesh.py Saucer` → `node design/arms/build_saucer_acting.mjs` → `check_reach.mjs`／`check_seams.mjs`（art:build 已含）。

### 同日第二輪（使用者：光太重、要圖案本身動作大、停輪每個圖案都要動、讀取頁照吸血鬼）
- **獎圖幅度加大**：acts_putt_saucer.py 的共用抬升 DEP/SCL 加大（最高 0.48、放大 1.18）、所有傾轉 ×1.4（ROT_GAIN）；待機小戲每張加一個小跳（IDLE_DEP/IDLE_SCL）並加大招牌動作（風車轉半圈、恐龍連咬兩下、球桿跳高、檸檬片轉一圈、帽子掀一下、天線彈…）。用 `python wp/tools/blender-fx/build_putt_saucer_acts.py <暫存資料夾>` 重算。
- **停輪反應**：Symbol.svelte 在格子從 land 回到 static 時立刻播該格的待機小戲（高獎用 Blender idle、其他用網格 idle），每列晚 55ms 像漣漪；有中獎就由中獎演出接手。
- **讀取頁照 FangFrenzy**：`LoadingPoster.svelte`（背景＋`game/loadingVeil.ts` 暈影，取代米白薄霧；主遊戲人物 `static/assets/sprites/<款>Loading/poster_hero.webp`＝cast mg normalized.png 加印刷錯版影子，站右側淡入上升＋呼吸）、`LoadingGauge.svelte`（主題讀取計，用獎圖自己的精靈圖）、`LoadingScreen.svelte`（字標、規格行、讀取計、提示輪播；讀完仍是 FeatureIntro → PressToContinue → 原本的轉場）。
- 本款：整軸牽引光柱拿掉（使用者覺得整軸亮光很怪）；背光 strength 0.7、光點保留。海報背景畫月暈呼吸＋遠方飛碟信號燈閃（海報像素座標）。讀取計＝金飛碟懸停、牽引光束把乳牛（P 獎圖）吸上去，滿格吸進艙。人物站 0.75W（避開讀取計、月亮在天線右上）。舊 LoadingScreen 備份在 design/source/_before_20261122/。

### 同日第三輪（使用者：高爾夫的揮桿不見了、人物動作再頻繁一點）
- （高爾夫）推桿不見的原因：收集時 bookEvent 先觸發大笑（chestbeat，LOCKED），緊接著 BanditCollect 的 mascotCollect 想播推桿（cheer）被鎖擋掉；一般中獎袋裡也沒有推桿。修：mascotCollect 強制播推桿（收集本來就是他把球推進腳下球洞）；cheer 加進中、大獎反應袋（各兩份），待機袋也加兩次「練習推桿」。
- 頻率（兩款）：待機變化 9–16s → 4–8s（FG 下限 2.8s、隨計量表升級更短）、無聊門檻 40s → 30s、轉動開始 peek 機率 0.2 → 0.4（閒置 3.5s 後）、FG 中獎反應門檻 2× → 1×、間隔 8s → 4s。飛碟 cheer（遙控器叫飛碟）加進大獎袋。
- pnpm build 兩款通過（design/build_20261122_pass3.log）；未上機。

### 同日第四輪（使用者：還是沒看到人物動作）
- **根因**：Mascot.svelte「換角色時重設待機」的 `$effect` 裡呼叫 `play('idle')`，而 play() 會讀 `animationName`（鎖定檢查）和 gameType → 變成這個 effect 的依賴；人物每開始一個動作，effect 就重跑把他拉回 idle，所以畫面上從來沒動過（守門腳本全綠）。修：`cast.key; untrack(() => play('idle'))`；期待的 effect 也只讓 `watching()` 當依賴。兩款都修。
- **實機驗證**（本機假 RGS 試玩殼 build-playtest，`design/prepare_local_review.py`；飛碟新增 launch.json `saucerplay` port 4197）：在頁面記錄人物 Spine 軌道名稱——高爾夫 idle→cheer（練習推桿）→idle→lookout→weightShift→peek（轉動開始）→nod（中獎）；飛碟 weightShift→alert→peek→chestbeat（收集）。停輪那 3 秒內同時最多約 9 格 Blender 小戲＋11 格網格小戲在播（停輪反應有作用）。

### 同日第五輪（使用者：人物動作幅度再大一點，但不能破圖）
- **只放大不會撕圖的部分**：build_cast_mesh.py 新動作＋nod/glance/alert/flinch 的 root 傾身／位移／跳 ×1.7（spec 可設 root_gain）、頭 ×1.35（head_gain，仍夾在量到的上限內）；軀幹、手臂、root 擠壓不放大（那些會剪開切件關節）。朝盤面傾的 lookout／peek／bow 用較小底數，讓 check_reach 不越框。
- **破圖檢查加嚴**：產生器的蒙皮檢查原本只看實色三角形，audit_rig 抓到高爾夫猴頭部輪廓（含透明區）有 7–12 個翻面 → 產生器改成**所有三角形不得翻面**（實色的仍要 0.58–1.5），頭部上限自動收到不翻面（高爾夫猴往盤面 2°）。golfer 腳本寫死的推桿／比距離頭部角度壓到 2.6°；球童 signal 前臂 ×0.4（原本 33 個翻面，改前就有）；taDa 配件甩動收小（球童尾巴毛巾拉開到 167%）；飛碟 taDa 拿掉軀幹轉動、艦長 throwit 前臂預備 14°→8°（縫隙）。
- 高爾夫猴手部 IK 加 `ride`：library 動作的手跟著 root 傾身走，不會黏在原位。
- 結果：兩款 audit_rig 翻面 0、check_cast_flow 全過、飛碟 check_seams 0／check_reach 無越框、離線逐格圖目視無撕裂；pnpm build 兩款通過（design/build_20261122_pass5.log）。

## 2026-11-06（第三輪）背景乳牛走來走去（Claude）

- 使用者：「讓獎圖的那隻牛在背景有幾隻牛走來走去」→ 選「切說明圖乳牛來做」。獎圖 P 是胸像沒有腳，所以取三格說明 `design/source/saucer/intro/intro_collect.png` 中間那隻全身側面乳牛。
- **美術** `design/build_bg_cows.py`（系統 python，要 cv2；已接在 art:build 最後）：GrabCut＋手畫提示筆畫去掉光柱（flood fill 會從斷掉的墨線漏進牛身）、光柱照綠的肚子與遠側腿改成冷色陰影、轉正 12°、調成夜色、塗掉遠側後腿殘段（近側後腿要掃過它，單一網格必折）。輸出 `static/assets/sprites/saucerNight/cow_walk.png`（320 畫布、蹄在 y292），assets 鍵 `night_cow`。
- **骨架** `src/game/meshWin/bgCows.ts`：body（含乳房、胸垂）、head（含左耳與鈴鐺）、tail、三條腿（nh/nf/ff）。`STAND` 把漂浮姿勢的腿往前擺回站姿並拉長到同一地平線（後腿保留 12° 後傾）；走路＝近側後腿與近側前腿交替，遠側前腿跟近前腿同向半幅（真正的對角步態兩條前腿會在網格上夾折）；吃草＝頭往前下伸（不是捲進去，捲會把下巴壓進胸垂）、啃兩下、尾巴加快。
- **檢查** `design/cows/check_cow.mjs`（已接進 build）：只看「中心有畫」的三角形，折返 < -25% 或單姿勢擠壓 <30% 超過 6 個就失敗。牛沒放進 check_mesh_wins：那支只要三角形碰到墨就算，腿掃過透明縫一定會報。另外修了 check_mesh_wins 讀 art 時寫死 256 畫布的問題（改讀 spec.rig.canvas）。
- **演出** `src/components/BgCows.svelte`（Background 兩個場景都掛，在 BgNight 後、BgEvents 前，所以薄霧會從牛腳前飄過）：三隻，各自在一段範圍內 漫步 3.5–7s → 吃草 5–9s 或站 2.5–4.5s → 再走；走到範圍邊緣停下轉身（紙片式翻轉 0.45s）。遠近縮放 0.32/0.36/0.41、柔和接觸陰影。範圍避開兩角的前景玉米。大獎吸乳牛也改用這張牛（原本是程式畫的牛，已刪 drawCow）。
- **位置改到盤面右側**（使用者截圖：中間被盤面擋住）：三隻的範圍改成 plate x 1230–1740（艦長周圍與後方），右端停在前景玉米之前（玉米在 y600 約 x1840、y680 約 x1730 開始）；左端會稍微藏到盤面邊後。
- 離線預覽：`design/qa/bg_cow_frames_20261106.png`（站姿／走路八格／吃草）、`design/qa/bg_cow_walk_20261106.gif`；產生腳本 `design/cows/dump_cow.mjs`＋`sheet_cow.py`、`gif_cow.mjs`。`npm run build` 通過（`design/build_20261106_cows.log`）。未上機。

## 2026-11-06（第二輪）背景：移除探照燈與月前雲、照 Putt 加強風場（Claude）

- 使用者：「外星人的光線跟會飄動的一片雲朵都移除，看起來太像 AI」。`bgEvents.ts`／`BgEvents.svelte` 刪掉左上小飛碟掃穀倉的探照燈、每 46 秒橫過月亮的程式畫雲（含全場變暗）。大獎吸乳牛保留，但光柱網點與吞入星爆拿掉。
- 照 Putt（`PuttMonkey迷你高爾夫` bgProps／BgMotion）加強：前景玉米 2.3°→4.2–4.4°、穀倉後玉米列 1.4°→2.4°、兩棵大樹 2.2°→3.6° 且樹冠傾斜時上抬（lift 0.8）；新增 `bg:treeLine`（田中央樹林，直向手機唯一看得到的植物；只在 base，x 890–1110 避開玉米列網格與村莊固定燈光層，山稜線 avoid）；新增蝙蝠群 `drawBats`（Putt 海鷗的夜晚版，每 14 秒一趟、方向與高度交替，墨線筆畫不發光）。
- 小飛碟 hover 試過 10px/4° 與 8px/3°：前者網格 43% 不過閘門、後者 bg_mesh_tear 看得到船身被擠扁，維持原 6px/2.5°。
- check_mesh_wins 全過；bg_mesh_tear 最壞幀看過玉米、樹、樹林、小飛碟。`npm run build` 通過（`design/build_20261106_bgmotion.log`）。未上機。

## 2026-11-06 動態／音效節奏加強、拿掉粗糙光暈與亮點（Claude）

使用者：「動態跟動畫跟音效節奏方面要更強，不要有粗糙的光暈或亮點」。

**拿掉的粗糙特效**
- `meshWin/saucerFx.ts` 重寫：刪網點光暈、星爆（天線/槍口/汽水）、虛線訊號圈、電波弧、靜電折線、飛碟底燈圓點、氣泡白點。保留「光打在畫上」：演出零件 add 加亮（`flash`）、整張圖 add 複本跟拍子亮一下（`rim`，峰值 ≤0.22）、9 條 bell 曲線羽化的光澤帶（`gloss`，取代兩條硬白條，add）。物件本身的動作保留：H1 綠色光束（變細、無星爆）、H4 氣泡與噴濺（無白點）、S 光柱（三段漸淡、一道光帶往下走，無網點/地面橢圓）。
- `BgNight.svelte`：螢火蟲、光柱上升光點、星星閃爆全刪；星星縮小變暗（0.1–0.34）；流星 23 秒一次、三段漸細、無白色頭點；月暈降到 0.13。
- `ImpactDust.svelte`：落地奶油色圓盤拿掉；`fxGlow` 是**硬邊圓**，改用新的 `fxSoft`（`sushiFx/fx_soft.png`，alpha smoothstep 到邊）＋灰藍色、低 alpha、會擴散的煙。
- `SackBadge.svelte`：金色硬圓光暈→`fxSoft` 柔和背光、拿掉 fxStar。`BanditMeter.svelte`（FG 升階）：光柱 14 顆亮點→一道羽化光帶、金色硬邊衝擊環→地面揚塵、旋轉金色光芒→柔和背光。`BanditCollect.svelte`：收集光柱 24 顆亮點→兩道往上走的光帶、紅色硬環→標籤自己彈一下。
- `Mascot.svelte`：觸發預告原本在頭盔畫三層半透明方框（還釘在 idle 靜止位置）→改播 `alert` 反應＋`tease_blip` 音效。

**動態**
- `meshRig.ts`：`inOut` 改成 Spine 預設貝茲 [.25,0,.75,1]（slot-motion-recipes：三次方太硬）。`leap` 頂點不再死停 430ms，改成持續上飄到 1.1 再回落、gravity 落地；起跳/落地擠壓加深（0.16/0.2）、二次小跳 0.36。
- `saucerWins.ts`：跳高 ×1.3；有餘裕的關節再加大 1.2–1.4×（線圈、兩根天線、錫箔尖、飛碟傾斜/圓頂）。check_mesh_wins 全過（最大 coil 7.5/12、W 天線 11.2/16）。
- **大獎逐級升階**（`Win.svelte`）：BIG→SUPER→MEGA→EPIC→MAX 每級佔計數時間的等分，數字在數學門檻（standard 表 15/30/50/100×）之間跑；每升一級：牌子後拉再砸出、換牌與標題、震動、該級號角接手（前一級 Sound.svelte 快速淡出）。跳過直接到最終級。setWin 的 `winLevelSoundsPlay` 帶 `tierFanfare:false`（Win 自己放）；FG 結算 outro 不變。MEGA 計數 3.6→4.5s（三級各 1.5s）。

**音效**（`design/generate_saucer_punch_audio.py`，已接在 `audio:build` 最後）
- 量頻譜：停輪、大獎重擊、蓋章、FG 升階撞擊、落袋、鐵捲門、門、小獎 95% 以上能量在 400Hz 以下（110Hz 木頭音），收集光柱底音 0%——手機喇叭放不出來，節奏感就是這樣沒的。重做成中高頻為主（全部 ≥59%，腳本內守門 <55% 會失敗）。scatter 1–5 改成一級一級往上的鈴聲。
- 新增獎圖動作對拍音效：`act_rise`（離開卡片）、`act_land`（落回）、`sym_h1` 射線槍 pew、`sym_h2` 彈簧 boing、`sym_h3` 訊號、`sym_h4` 開瓶冒泡、`sym_w` 艦長特雷門、`sym_s` 飛碟；SymbolMeshWin 依動作拍點送 `soundSymbolAct`，Sound.svelte 70ms 內同音合併、連發遞減音量。WinWays 逐輪觸發，所以會聽到一波一波的起跳與落地。
- **回歸修正**：`voice_laugh.wav` 在 10-23 的 audio:build 被 generate_saucer_audio.py 蓋回 0.8s 舊版（10 拍 HA 後面無聲）。已重跑 `generate_laugh_voice.py`（3.73s），並接進 audio:build（要系統 python，math-sdk env 沒有 scipy）。
- check_audio 現在也掃 `playCnSfxLayered(...)`。修改前的音檔備份在 session scratchpad。

`npm run build` 通過（`design/build_20261106_rhythm.log`）。**未上機、沒聽過實際混音**；build-replaytest 是舊的。

## 2026-10-23 使用者六項（Claude）

1. **讀取頁標題去底板**：`design/build_saucer_signs.py` 產 `logo_board.png`＝純字標（SAUCER 上拱、MONKEY 微凹；夕陽漸層＋下半網點＋深藍立體塊＋墨線＋米色外框＋淡綠光暈），無底板無小圖。字標填滿 1600×600，LoadingScreen 改 `LOGO_Y=0.19`、FeatureIntro 橫版寬度降到 520。
2. **觸發 FG 不丟東西**：TransitionAnimation 拿掉 mascotThrow 與飛出去的 gbL1（同 Putt 10-18），飛碟過場直接進。
3. **FG 牌**：同腳本產 `fg_intro/fg_total`：遊戲背景圖（intro=feature、total=base）在上方窗格，下緣用印刷網點散開進卡片紙紋，紅色雙線框住紙面，深藍外框；decor 圖寫空（不再有貼圖）。FreeSpinAnimation PAPER 改 `{100,536,1500,926}`、拿掉 FG_BOARD_DECOR、擺盪改 fgMotion.postcardSwing；Intro/Outro 照 Putt（紅字墨邊、stampSlam、totalPunch）。新增 `src/game/motionKit.ts`、`fgMotion.ts`（抄 Putt）。
4. **FG 小猴手破圖**（`design/arms/cut_arms.py`）：右臂舉高時前臂的手肘墊是袖口格子布、會轉到袖口下 → `fur_elbow`（手肘墊用前臂毛色補畫＋上墨，袖子切口也上墨）；右袖下殘留一條墨線 → `erase`；左手手電筒尾端原本切在前臂上、手腕一轉變紅色碎片 → 拆成獨立零件 `buttL`（掛 handL、畫在前臂上面），前臂該處補毛。check_seams 全過。
5. **升階動畫**（BanditMeter 重寫，`src/game/upgradeMotion.ts`）：在 FG 牌上演：低獎卡彈起 → 飛碟從右上俯衝（越來越快）撞卡、停格 60ms → CardShatter（從 Strike 搬來，新增 `carry`）碎裂＋FxBurst＋框震 → 飛碟彈起晃動懸停 → 光柱把乳牛放進空位落地擠壓＋光芒 → 階梯亮 → 飛走；右側 FG 小猴 Spine 播 control（手電筒打信號），結果播 cheer。曲線檢查加進 check_collection_motion.mjs。標題字 CROP CIRCLE! → SAUCER STRIKE!（comicPop 同改 KA-BLAM!）。
6. **HA 露齒**：`tools/build_cast_mesh.py` 新增 spec `teeth_hold`（Saucer 兩角色開）：第一聲 HA 到最後一聲消失都維持 laugh_teeth；Mascot 的 HA 字只在 animationName==='chestbeat' 時畫（被打斷就不再浮在閉嘴上）。

**同日第二輪**：FG 開場數字擺正（FreeSpinIntro 拿掉 -0.06 傾斜，只留 slam 的回正；升階 +N 也回正到 0）；FG 計數牌標題底色由亮綠改夜空藍 0x1f2a55＋綠細線。**FG 小猴手臂完全不動**（build_saucer_acting.mjs KID `armsStill`：連網格上臂都不 key）；手電筒改「鏡頭發亮＋短漫畫光芒」（cut_arms `light kind='lens'`，不再有光束），鍋蓋天線新增零件 `lightA`（紅球亮）＋`signalA`（左右三道電波，用骨頭 scale 一圈圈脈動），掛 mesh 的 antenna 骨；新片段 `ping`，Mascot 在 FG 的 winLinesShow 播它（主遊戲仍 nod）。第三輪加強：電波 4 道粗弧（r 32–98）、燈泡亮時星形爆光（bulb_burst）、脈動 0.7→1.3、ping 長 1.6s 四次脈衝。control（收集/升階畫面）＝鏡頭脈動＋天線電波循環。

art:build 已接 build_saucer_signs.py（在 build_saucer_art.py 後），整條重跑素材雜湊不變；build ✔ done。未上機。`gbChefCutIn`、`v8Stamp` 現在沒人用（仍在 assets.ts 預載）。

## 2026-10-17 BET 反灰、兩段 Turbo（Claude，使用者要求）

- **BET 字樣與下箭頭在不能改注時反灰**：新元件 `BetLabelDim.svelte`（掛在 Game.svelte）在轉輪中把 `uiTheme.betAccent.label` 換成 #67645c（＝+/- 停用時的灰），停輪換回；共用套件沒改。
- **兩段 Turbo**（圖示選 D 並排雙閃電，示意 `design/qa/turbo_two_tier_options_20261017.png`）：關 → 單顆實心 → 雙閃電 → 關。
  - 共用：`state-shared` stateBet 新增 `turboLevel`（1/2，關閉時歸 1）；`components-ui-pixi` 新增 `turbo.ts cycleTurbo()`（按鈕與 T 鍵共用）、`uiTheme.turboTiers`（預設 1＝原本開/關）、`turboKeylineColor`；UiButton 的 `tier` 2 畫雙閃電。`isTurbo` 在兩段都為 true，其他讀它的地方不變。
  - 本款：`turboTiers: 2`；print 外觀 keyline #2c3a66。Turbo 2 停輪用 `SPIN_OPTIONS_FAST_T2`／`SPIN_OPTIONS_TURBO_FREEGAME_T2`（轉速 ×1.2、輪間隔 ÷1.2）；乳牛收分在 Turbo 2 以 1.5 倍播放（Turbo 1 仍正常速度）。規則頁 Turbo 說明改三段。
  - 空白鍵長按、停止鈕仍只開關 isTurbo；放開後回到 Turbo 1。

## 2026-10-17 工具列微調（Claude，使用者要求）

- **BALANCE／WIN／BET 往上 8 單位**：Anton 數值字比標籤高，整塊下緣貼著工具列框。共用 `components-ui-pixi` 新增 `uiTheme.readoutOffsetY`（預設 0，其他遊戲不變），本款設 -8。
- **Turbo 開啟改成「深藍圓底＋閃電實心」**（使用者選 B，示意 `design/qa/turbo_on_options_20261017.png`）：共用 `UiButton` 新增 `uiTheme.activeByIconOnly`（預設空陣列），列入的按鈕開啟時不換亮底圖、不加填色與外框，閃電用框的顏色填滿。本款只列 `turbo`，自動旋轉仍用綠色開啟底圖。

## 2026-10-17 版面微調（Claude，使用者要求）

- **CONTACT LOG 移到 Buy Bonus 正下方**：`BowlingScoreboards.svelte` 從背景視差座標（貼螢幕左緣）改成共用 bar 的 standard 座標，x 對齊 Buy Bonus 中心（railWidth/2），y 接在乳牛腳下方 14 單位（依 buyBonusButtonScale／PlateScale／RailScale 計算，不寫死）。直式仍隱藏。
- **盤面框外圍的米白底板裁掉**：`frame_bg.png` 原本是滿版 1280 米色方塊，框外露出約 78px 白邊；`design/build_saucer_art.py` 新增 `frame_bg()`，Saucer 時以 frame_edge 外緣圓角（78..1203、r35，4 倍取樣抗鋸齒）當遮罩，框外透明。只重產這一張，沒重跑整支美術腳本；Putt 輸出不變。

## 2026-10-17 優化巡檢（Claude）

- **規則頁／付費表殘留**：「every Captain collects every **Record**」（爵士猴版名詞）三處改成 Cow；「Cows land … on its label」改成 their collar tag。Putt 同樣三處（Record→Ball）一併修。
- **規則頁 Buy Bonus 圖示**改用乳牛按鈕 `buybonus_cow/rest.png`，字落在紙牌上。
- **Q 字色**：`design/make_jade_mesh_layers.py` 的 INK 還是茶樓墨色 #1e1b1a，Q（唯一預烤的字母）比其他字黑；改 #141a33 重產。
- **載入量**：assets.ts 移除 10 個沒有任何程式引用卻預載的項目（logo_stamp、soy_full/empty、title_free/total、fx_leaf、shutter、door、noren、bananas.json），開場少約 0.7MB；圖檔本身沒刪。
- **送審文件**：`design/GAME_DESCRIPTION.md`、`design/cover/game_spec_en.txt`、`SPEC.md` 從保齡球版改寫成飛碟版（數字取自 config.ts）。`design/cover/`、`design/thumbnail/` 裡 Strike/Sushi/Swing/Turf War 的舊圖移到各自的 `_from_base_game/`，避免上傳拿錯。
- **守門**：check_social_words 補上 pixi `text="…"` 屬性規則（Diner 版移植），注入 BETS 驗證會報錯；刪掉重複的 paytable 鍵。
- `pnpm check:claims` 全過（C1–C9，有觸頂 10,000× 的局）。`npm run build` 通過（`design/build_20261017_polish.log`）。
- 未做：標題字型仍 Bowlby One；縮圖只有合成版（沒有分開的 tile BG/FG/logo）；內部名稱 BowlingScoreboards、未用的 strikeWins.ts/BannerMesh。

## 2026-10-17 Buy Bonus 改成「被吸起的乳牛抱招牌」（方案 S-B，Claude）

- 美術：從已核准的三格說明原稿 `intro_receipt_cow_v2.png` 裁出飛碟＋光柱＋乳牛抱紙牌（清掉艦長的手、訊號弧線、地面）。`design/build_saucer_buybonus.py` 一次產出去背圖與 37 張 384px 影格（`static/assets/sprites/sushiUi/buybonus_cow/`，256 色共 1.2MB）：rest、off（光柱暗）、idle×16、hover×9、press×10。動作用加權旋轉的位移場（頭、尾、兩條後腿、飛碟），**紙牌權重為 0、所有影格都不動**，因為字是共用按鈕排的。
- 程式：共用套件沒改。`src/game/buyBonusCow.ts` 在 uiTheme.ts 最後（三種 skin 之後）設定 sprites 與按鈕參數；滑過用共用的 `buyBonusHoverFrames` 一次播放並停在最後一格；`src/components/BuyBonusCow.svelte`（掛在 Game.svelte）換 sprite 對照表播待機（每 6.5–9 秒一次，選單開著、轉輪中、買入模式中、分頁隱藏時不演）、按下（開啟購買選單時，同時播在底板與滑過定格上）、轉輪中切 off。sprites 型別只列 4 個鍵，新增的鍵用 `as` 斷言，型別錯誤數不變。
- 文字：仍由共用按鈕排（BUY BONUS／社交 PLAY BONUS／DISABLE／翻譯），Bowlby 13.4px，BUY/PLAY BONUS 一行、長翻譯兩行，位置量在紙牌中心。合成驗證 `design/qa/buybonus_cow_states_20261017.png`、動態 `buybonus_cow_motion_20261017.gif`。
- 音效：按下時在原 `safe_open` 上疊 `saucer_beam`（0.45）。
- 舊的保齡球招牌 SVG（gbUiBuyBonus*）仍登錄但不再使用。`npm run build` 通過（`design/build_20261017_buybonus.log`）；未上機。

## 2026-10-17 使用者追加四項（Claude）

- **低獎字母不碰電視框**：`constants.ts` 新增 `LOW_LETTER_SCALE=0.78`／`LOW_LETTER_DY=-2/140`（量自 l1.png 奶油色螢幕 x120..395、y137..360／512）。靜態切圖（SymbolSprite）、中獎（SymbolWinAnim）、網格（SymbolMeshWin，root 縮放＋位移）、WinWays 小圖示全部共用。字母網格跳躍高度 22→6，整段動作頂點實測離螢幕邊 ≥5.7（256 畫布），靜止 ≥16。對照圖 `design/qa/low_letters_tv_{before,after}_20261017.png`。Q 字圖 `jadeMesh/l3_subject.png` 仍是純黑（其他字是 #141a33），本次沒動。
- **Turbo 不加速乳牛收分**：`BanditCollect.svelte` 虛擬時鐘拿掉 `isTurbo?2:1`。Turbo 仍縮短轉輪與中獎演出。動畫需求單 220／232 行已同步。
- **笑聲露齒**：`wp/tools/build_cast_mesh.py` 依 `cast_mesh_spec.py` 的 `teeth_split`（mg 237、fg 289）把 laugh_peak 的瞇眼＋grin 的露齒在鼻下 8px 羽化合成 `registered/laugh_teeth.png`，每聲 HA（laughTiming beats）切這張、+0.15s 回 laugh_rising。atlas 改 4×3 頁（2256×2748）。
- **笑時身體晃動加大**：`laugh_gain=2`：根骨每聲 HA 上抖 11px、隔拍以腳為支點左右搖 ±1.6°（根骨不變形），擠壓加倍；關節本身受破圖上限（軀幹 ±4°），配件幅度維持原樣（加大會在手與尾巴重疊處翻面）。自動縮放的誤差值改為翻面時仍可比較，不再卡住。Putt 沒有這兩個 key，重建結果不變。離線影格 `design/qa/laugh_teeth_{mg,fg}_20261017.png`。
- **獎圖網格更生動**：`meshWin/saucerWins.ts` 各圖一次性動作加大（蓄力更深、出手與回彈更明顯），都在 `--limits` 量到的破圖上限一半內；H2 頭盔、H3 錫箔帽多一個整體轉頭／調頻的傾斜；仍是一次動作後靜止，沒有循環晃動。`design/qa/mesh_wins_livelier_20261017.png`。
- `npm run build` 通過（`design/build_20261017_lowfit.log`）；未上機。

## 2026-10-17 動畫與音效覆核

- 收分音效按動作分段：飛碟有獨立週期吸力底音；高爾夫有碰球、草地滾動底音與 91% 動作進度的進洞音，抵達後才響加分音。收分停止／清理會結束循環音，並移除原本重複疊上的高爾夫杯聲。原創合成來源與格式在 `design/source/saucer/audio/collection/`；`audio:build` 已包含新腳本。
- 播放中的單次音效與複製音效即時跟隨靜音；隱藏頁面會暫停自訂播放器與 AudioContext，離開元件會清理複製音效、事件和循環聲。首次互動可恢復瀏覽器音訊。
- 實機抓到並修正：進度小圖直接設 Sprite scale 導致回到原圖大小、遮擋盤面；兩款字圖 +/$ 索引反置；飛碟升級船身與標題碰撞。字圖建置改以 v8Digits 的實際字元排字，不再使用另一份順序表。
- 技術驗收：`animation-audio-verification.log` 全套通過；後續修正型別與聲音門檻見 `animation-audio-final-checks.log`，最終打包 `animation-audio-final-bundle.log`。既有14項型別錯誤，無新增。
- `qa/audio-level-audit.json`：所有本款 PCM 解碼、無削波；兩首 BGM 約 -18 LUFS，真峰值 <= -1 dBTP。僅代表音訊檔技術品質，不等於人工聽感定稿。
- 本機假 RGS 上跑過觸發、轉場、兩收集者收分、兩段升級、免費遊戲結算與回主場景。縮短驗收情境 900010／最高獎 900011 僅放 `build-playtest`，不是正式數學。音訊觀測器、假資料不進 `build/`。
- 最高獎已實機觀測兩款6秒 `win_max.wav` 完整播放與自然結束，記錄 `qa/audio-max-browser-log.json`。長金額縮至版面46%安全寬，標題改深墨色並避開上方主題圖；升級獎勵牌手機尺寸與位置也縮回卡片內。
- 實際瀏覽器播放／停止記錄在 `qa/audio-feature-browser-log.json`；高爾夫已觀測20次進洞與20次抵達加分。靜音按鈕驗收在高爾夫 `qa/audio-mute-browser-log.json`。GIF 為無聲畫面，不能當成音訊錄音。

## 2026-10-17 收尾與使用者追加

- 三格說明頁最高倍率：使用者要求數字必須在紙上且清晰。依本款原稿紙面單獨量測位置，改用深色實心Anton數字；手機第三格插圖加大、說明移到右側。入口 `src/components/FeatureIntro.svelte`。
- 購買按鈕文字回到可見牌面內；背景記分牌避開購買按鈕，窄螢幕隱藏背景記分牌。
- 免費遊戲進度圖示換成實際W，不再畫保齡球瓶；手機上方專注顯示主題收集進度，剩餘局數由下方介面呈現。
- 升級表演已移除保齡球與斜切紙牌：飛碟以光束吸起低獎牌並轉換乳牛，高爾夫以球洞／球旗與滾球完成替換；保留原book事件與計量規則。
- 本機驗收腳本 `design/prepare_local_review.py` 產生 `build-playtest/` 與 `build-replaytest/`，以少量既有book檢查呈現。兩者均不屬於正式數學包、不應上傳；`build/` 不注入mock。測試目錄已排除於型別檢查和Git追蹤。
- 最終建置 `pnpm preview:build` 已通過（exit 0）：資產、音效、引用、文案、型別門檻、mesh、Spine flow、收分路徑、Vite及Spine壓縮。最高倍率桌面／手機實機截圖在 `design/qa/intro_maxwin_*_final.jpg`。
- 完整檢查紀錄 `design/final-verification.log`。型別門檻沿用底版；目前既有14項型別錯誤，無新增，不等於零錯誤。
- 使用者認為飛碟吐紙不自然；另做「被吸起的乳牛死抱巨型獎金紙牌」新版示意。沿用紙面清晰倍率要求，新稿與提詞另存 `design/source/saucer/intro/intro_receipt_cow_v2.png` 及對應prompt，原圖保留。2026-10-17 使用者核准新版，已接入第三格 MAX WIN；美術建置腳本使用 cow_v2 原稿，倍率以 Anton 原生排字對齊紙牌中心（0.669、0.657）、旋轉 -1.5 度。新版使用獨立 runtime 檔名 intro_receipt_cow_v2.png 避免舊圖快取；桌機1440×900、手機390×844皆驗收，截圖 design/qa/intro_cow_integrated_{desktop,mobile}.jpg。完整檢查 cow-intro-verification.log，最終素材路徑打包 cow-intro-vite.log 均成功。
- 收分動態驗收：`design/qa/saucer_collection_mobile.gif`。舊回放截圖不代表本次最高倍率排版的最終畫面。

## 2026-10-16 正式製作（Codex）

使用者已核准兩張風格稿並指示開始製作；其後追加飛碟「太空船吸上去」與高爾夫特色收分動畫，兩款均以專業動畫完成度為目標。

- 正式獨立符號、低獎底牌、背景、角色與8張表情、開場三格、購買海報、UI與封面已製作並替換runtime。原稿、prompt及原runtime備份在 `design/source/saucer/`。
- 低獎：實體雷達控制牌含旋鈕與雷達角標，程式排字保持清楚。
- 本款角色使用連續加權mesh，沒有沿用Strike切割片；動畫由 `design/build_saucer_cast.py` 重建，表情換圖僅更動內臉，身體與外輪廓保持註冊。
- 兩款分別產生自己的47支音樂／音效；音樂母帶與正規化紀錄在 `design/source/saucer/audio/`。動物聲為合成設計，非實錄。
- 專屬收分程式、虛擬時鐘、來源符號暫暗、多收集者、Turbo與逐顆抵達才加分已接入。詳見動畫需求單末節。
- 重建：`pnpm art:build`、`pnpm audio:build`；檢查及完整打包：`pnpm preview:build`。當次紀錄 `design/production-build.log`。
- 資產與前端正在遊戲內驗證；未宣稱上傳或送審完成。

## 2026-10-16 開案（Claude）

- 從 `StrikeMonkey保齡球館` 複製（Strike 的前端在 git 上是乾淨版本，含送審修正、BGM 修正、每手音效截斷、網格動態、觸頂數學）。Strike 的施工紀錄移到 `design/HANDOFF_from_Strike.md`，那裡寫的是保齡球版的歷史。
- game_id `SaucerMonkey`、dev 埠 3039（storybook 6039）、launch.json `saucermonkey-dev`。數學在 `math-sdk/games/SaucerMonkey飛碟農場`，junction `games/SaucerMonkey`（別刪）。
- 已換：玩家可見文字（英中日）、W=艦長 Captain、P=乳牛 Cow、S=金飛碟 Golden Saucer、買入 Close Encounter 100×／Mothership 150×、擬聲字、介面配色、Logo 文字、背景螢幕欄名；保齡球專屬音效 cue 已改名（見音效需求單「轉場與 FG」）。
- 以下為複製當下的歷史；正式資產已依上方施工紀錄替換。原始需求單：`SAUCER_美術需求單.md`、`SAUCER_音效需求單.md`、`SAUCER_動畫需求單.md`。
- `pnpm build` 通過（含全部守門腳本）。

## 還沒做

- 數學 books：只產了前端 config，**上傳前要跑** `run.py --books 100000 --threads 8`（約 12 分鐘），再跑 `pnpm check:claims`。
- 標題字型仍是 Bowlby One；換字型要重烘低分字母網格（Q／J）。
- `design/GAME_DESCRIPTION.md`、`design/cover/game_spec_en.txt`、`SPEC.md` 內文仍是 Strike 的說法，美術定案後改寫。
- 內部相容名稱 `BowlingScoreboards.svelte`（新版已替換視覺）、未使用的底版 `strikeWins.ts`、`FxBurst` 的 `'strike'` 分支等內部名稱未改，動畫需求單裡有對應的替換項目。

## 2026-10-18 art:build 人物還原問題（Claude）

- `art:build` 會跑 Codex 的 `build_saucer_cast.py`，它把 sushiMaster/sushiApprentice 的 Spine 寫回舊版（舊權重、6 拍笑、沒露齒）。已在它後面接上 `../../tools/build_cast_mesh.py Saucer`；重跑後 monkey.json 雜湊與現有檔完全相同，遊戲不變。

## 2026-10-18 笑聲對齊 10 拍 HA!（Claude）
- 笑臉動畫照 `laughTiming.json` 跑 10 拍（首拍 480ms、每 280ms、3650ms 收），舊 `saucer/voice_laugh.wav` 太短（≤1.45s）且無分明音節，第三個 HA! 之後無聲張嘴。比照保齡球猴重做。
- `design/generate_laugh_voice.py`（從 StrikeMonkey 移植，原創共振峰合成，讀 laughTiming.json）：10 聲各對一拍，每聲個別拉平音量、音高中段最高，尾巴吸氣；3.73s。本款音色：較高、帶 6Hz 小顫音的傻氣「嘿哈」（基頻 345Hz、/æ/、每聲 0.19s）。舊檔備份在 session scratchpad。改 laughTiming 後要重跑。接法未動；未上機聽過。
