# Hot Lap handoff

## 2027-01-01 起轉、車手出力與獎圖落點

- 主遊戲起轉時記住按下當下的速度，鏡頭推進一般 16.2%、快轉 11.1%。引擎、盤框及中間向外亮起的光帶共用 1 倍或 1.28 倍速度。一般速度在 228 ms 到頂，換檔敲擊在 226 ms，快轉約在 178、177 ms。車手頭部一側不畫外射線。減少動態模式停用鏡頭和光帶。
- 車手換重心時先下沉再站穩，左右傳遞的節奏略有不同。出手用腳下支撐、軀幹前送、手腕甩出與回震四段，保留 460 ms 放招和原有手臂切換。平滑軀幹後再計算道具位置。重產仍用下節的 motion-only 方式。
- 沿用 Raygun Riot 免費實玩中先發射、後命中和給分的順序。氣動卡榫、V8 起轉與卸壓聲由本案的素材及產生器製作。重製用 `python -B design/build_hotlap_audio.py spin burn_clutch`，接 `node design/check_audio.mjs --install`。首瓶和點火棒的離手聲各與其原音共用時間戳，後續連投只播飛行聲。
- 獎圖起跳依照各自的機械零件動作，落地時間在 `skillTiming.ts` 的 `seatTime`。回落時壓縮、亮起接地光、彈回。只讓最高得分線的代表獎圖補一次低音量短敲，連線重播及無獎演出維持靜音。使用 `node --experimental-strip-types design/check_skill_timing.mjs` 核對一般、免費遊戲快轉及主遊戲快轉。

## 2027-01-01 重心擺動與連投銜接

- 兩位車手的八秒循環使用不同的換腳速度。髖部先動，腰、肩和視線依序跟上，腳底維持在 root。出手、得獎和慶祝轉場先對軀幹的轉向做平滑處理，再計算髮尾、配件和裝備特效起點。重產請沿用 `python -B design/build_hotlap_cast.py --motion-only --no-sheet`，保留原有圖集與網格。
- `driverMotion.ts` 將連投時間換算為骨架時間。460 ms 出手，長連投期間手掌在 460 到 660 ms 的姿勢之間平順減速、再加速。主盤車手和道具光效共用 Pixi 更新順序，免費遊戲特寫由原轉場時間軸取樣。兩處 SpineProvider 都關閉自動播放，避免重複推進。
- `node design/check_cast_motion.mjs` 驗證 30、60、120 Hz 的連投時序及 60 Hz 的動作銜接。待機轉技能前 25 格的最大位置二階差分，Roxy 由 2.76 降至 1.87，Jade 由 2.78 降至 2.16，單位為骨架像素／格²。另跑 `node design/verify_hostess_rig.mjs` 及 `node --experimental-strip-types design/check_cast_faces.mjs`。本輪 1,474 筆取樣最大頂點誤差低於 0.026 px，兩套骨架均無著色三角形翻折。
- 桌機 1280 × 720 固定局驗收 Roxy 239、81 和 Jade 35、657，包含一般速度、快轉、免費遊戲進場與連投。四次錄影共 18 組命中音效起音與尾音排程相同。並排待機預覽為固定時間步進取樣，與即時錄影幀率分開計算。

## 2026-12-31 表情與命中第二輪

- 兩位車手沿用原有八張表情和加權網格。由眉眼先行、嘴角和下顎稍後到位。兩層表情共用動作路徑的中點，眨眼維持原節奏。Roxy 側提嘴角，Jade 往內壓眉。起轉與出手帶動視線，減少動態模式停用額外視線動作。
- 低階獎圖靜止與骨架共用五種底色。反光跟著分片移動。高階獎圖的雙頭燈、渦輪、鏡片及煞車以原本 1.7 秒骨架為準。音效取該次最高得分線的代表獎圖，避免同盤重複播放。無獎落地只做視覺動作。
- 沿用 Raygun Riot 免費實玩筆記中的起手、命中、彈出和得分順序。火星上拋、氮氣側噴、短暫壓縮和尾擊回彈為本款設計。倍率置於噴氣上層，最後一擊和同格疊加才推近鏡頭，同時命中只算一次推近。保留原事件和計分。
- 新增的棘輪蓄力、金屬咬合與洩壓短聲由本案音效產生器混製。修改後可用 `python -B design/build_hotlap_audio.py burn_charge burn_bite nitro_crack` 及 `node design/check_audio.mjs --install` 重製。車燈雙聲另跑 `act_h1`。每次命中在讀取音檔前取得同一個 Web Audio 時間，短聲與尾音分軌，用同一時刻播放。一般、快轉和免費遊戲的獎圖對拍用 `node --experimental-strip-types design/check_skill_timing.mjs` 檢查。

- 本輪桌機驗收 1280 × 720，Roxy 239 一般及快轉、81 無獎、Jade 35 一般及快轉、657 免費遊戲。四段錄音共 18 組起音與尾音的 Web Audio 排程在毫秒記錄中相同，錄音均無削波。建置通過，保留原本 11 個型別基線錯誤與社群用詞送審警告。

## 2026-12-31 車手、獎圖與技能節奏

- 桌機 1280 × 720 固定局。Roxy 239 看四次 WILD 與十二條衝線，26 看交叉線，81 看無獎落地。Jade 35 看兩瓶分投，319 看五格折返，657 進免費遊戲後按繼續，看第二轉三瓶、累加和 EPIC。競品取樣依下節的 Raygun Riot 筆記，只參照蓄力、命中、彈出及得分的先後。聲音、行車路線及秒數是本款設定。
- Jade 垂手素材上臂有一塊在原姿勢被身體遮住。`design/jade_upper_arm.py` 從她同一張圖集的投擲臂取完整肩部，用肩骨帶動，和出手共用插槽。建置骨架請用下方的 `--motion-only --no-sheet`。比對程式現在使用加完 follow 動作的姿勢，包含收手的上臂。重產後跑 `node design/verify_hostess_rig.mjs`。兩套骨架合計 1,474 筆取樣，最大頂點誤差低於 0.03 px。
- Jade 每瓶各自讀取當下手的位置，間距 190 ms，飛行 360 ms。快轉乘 0.55。連投只延長開掌段。瓶子落地後原獎圖側讓、倍率放大收回，冷霧和閥門噴氣在數字下面。Roxy 出手、燒胎落地、逐格轉 WILD 分別發聲，格子先壓縮再彈出。用 `node --experimental-strip-types design/check_skill_timing.mjs` 重查兩種速度。
- 每條線都跑車和回刷黑白旗。一般速度依音樂八分音錯開發車，密集支線收窄旗面。83 ms 內的重疊衝線聲只播一聲。原本的引擎起轉配方已產出並裝入遊戲，起轉鏡頭一般推進 11.9%，快轉 7.6%。無獎盤面也播放零件動作和金屬反光。
- `pnpm build` 通過。型別檢查仍有與上次相同的 11 個基線錯誤。送審前仍須處理刻意保留的社群用詞，這次沒有改它。

## 黑白旗連線與車庫動態

- 更新角色動作請在遊戲目錄執行 `python -B design/build_hotlap_cast.py --motion-only --no-sheet`。它比對現用骨架、插槽和網格，只更新兩份 Spine JSON 的 animations，保留車庫版貼圖。用 `node design/check_cast_motion.mjs` 和 `node --experimental-strip-types design/check_cast_faces.mjs` 重查切換。
- Roxy 先換重心再回眸，Jade 以左右肩高低差帶出腰部反向旋轉。動作在配件彈簧、手持道具邊界和 propTip 解算前加入。`BoostFlash.svelte` 以點火棒和氮氣瓶為蓄力位置，`BloomBoardLayer.svelte` 接續輪胎火痕和冷霧命中。桌機固定盤面用 Roxy 第 239 局檢查四格火痕，Jade 第 35 局檢查兩瓶分投與臉部避讓。

- 競品參照見 `archive/research/raygun-riot/動畫節拍對照.md`。免費試玩截圖中，命中亮點、獎圖彈出、得分聚焦和大獎走數有先後。Hot Lap 沿用這個順序，車速與旗布時間依本案盤面調整。
- `garageMotion.svelte.ts` 用開轉和實際停輪事件帶動車庫、車手配件與五盞燈。一般停輪看暖黃或藍燈，紅燈保留給 Red Light Respin。無獎也播放落地回彈。
- `WinLines.svelte` 選出最高獎的主線，亮完最後一格後展成彎道。`LineSprint.svelte` 讓車按曲率降速，車後四排黑白旗過終點時展寬，再沿得分線回刷。一般速度三至五格行車約 0.67 至 1.03 秒，回刷 0.51 秒，另留 0.205 秒收尾。音效沿用本案的 burn_spread 與 line_draw，分別對應加速和衝線。支線照常顯示，獎金仍讀取原局事件。`node --experimental-strip-types design/check_sprint.mjs` 驗證全部 90 種長度及路線的過彎、命中、終點與時長。
- 桌機 1280 × 720 固定盤面驗收。Roxy 第 81 局一般與快轉無獎，第 26 局多線交叉，第 66 局快轉大獎，第 699 局免費遊戲。Jade 第 319 局五格折返，第 7 局快轉安全帽，第 657 局快轉進免費遊戲。先前的 HotLap-checkered 和 HotLap-line-slow 影片對應上一版旗布。

## 車庫版車手與獎圖

- 兩套角色沿用既有 Spine 骨架與表情網格。新版全身概念圖和實際分件原圖分別存於 `proposals/HotLap地下賽車/cels/HL-A-*-garage.png`、`HL-*-garage-atlas.png`。原版貼圖保存在 `HL-*-ink-atlas.png`，也是 UV 邊界遮罩。重新執行 `design/build_hotlap_cast.py` 會寫回舊畫風。在本遊戲目錄設定 `FFMPEG` 或使用 PATH 中的 ffmpeg，再執行 `node design/pack_garage_cast.mjs` 生成桌機與手機貼圖。若骨架重新排版，需同步核對新圖集位置。
- `src/game/reelFinish.ts` 控制低階獎圖的靜態色、反光與亮邊。高階物件與低階字母的比例在 `constants.ts`。主線按最高得分選擇，支線共用的路段只畫一次，計分依舊由原事件決定。
- 道具與連線沿用自家 `wp/library/wins/lines/styles` 的 fire、ice 兩套 beam 圖集。免費遊戲過場在 `BloomFeatureEntry.svelte` 讀取 propTip，發射時固定起點，煙幕蓋住時交還場上人物。
- 桌機測試可用 base_roxy 第 26、553、699 局與 base_jade 第 31、7、657 局。前兩局檢查低高階獎圖與連線，第三局進免費遊戲。

2026-12-22 從 MidnightBloom午夜花開 複製。規格見 `proposals/HotLap地下賽車/HOTLAP_SPEC.md`。

**2026-12-22 現況**：前端介面、玩法演出、文案與數學完成，build 通過；沙盒看過桌機主要流程。
- 玩法：Red Light Respin、Roxy 火痕／Full Burn、Jade 氮氣瓶／Overheat；14 個模式（Active 1.5×/5×/10×、買入 100×/300×/500×）。
- 本款專屬演出：發車燈期待效果、低飛輪胎火花爆發、頭燈掠過的節點光、車燈＋分層煙霧進場。
- 美術 12-26、音效 12-27 都已換完（見下）。角色語音關著（`Sound.svelte` 的 `VOICES_READY=false`），新台詞到了再打開。
- **音效**：全部由 Claude 做完並接入（12-27，見下）。
- **接圖後**：更新 `assets.ts`、跑 `design/build_lite_textures.py`、再 `corepack pnpm build`。
- **本機看畫面**：launch.json 的 `hotlap-sandbox`（`wp/tools/local-sandbox/serve.py`），`window.__want` 可指定下一局。
- **已看過（沙盒）**：重播頁、BIG／SUPER／MEGA 大獎、免費遊戲結算與離場。**未驗證**：真手機、EPIC／MAX 大獎。
- **2026-12-22 大獎背景**：`BigWinFx` 改用柔邊貼圖（`design/build_bigwin_*.py` 產生），硬邊線條已拿掉。

- **!! 刻意留的限制詞 !!（使用者 12-22 決定，讓這版先不過審）**：社群模式的功能選單說明句含「cost」（`src/game/socialTerms.ts` 的 `featureMenuLede`）。**正式送審前**：把社群側改成跟一般側同一句、清空 `design/check_social_words.mjs` 的 `DECOY`、重新 build。
- **2026-12-22 送審前自檢**：沙盒逐鈕點過（1024×576、手機直式、400×225）。已修：押注清單的午夜花開紫色、社群模式獎表名稱統一為 WIN TABLE、規則頁補 Change 按鈕、1024×576 功能選單一頁排完、400×225 左上角標題不再壓盤面、設定滑桿改本款色、限制詞檢查擴到所有介面檔。Full Burn 說明由 add 改為 multiply。
- **送審前還要做**：封面；重跑一次自檢；真 iPhone 12 跑完整場買入免費遊戲；拿掉故意留的限制詞 cost。

## 2026-12-26 美術接入

97 張已切件接入：主場景與兩個免費遊戲場景、盤框與車燈、12 套獎圖骨架（含兩種 WILD）、逐格特效、Roxy／Jade 骨架、讀取頁、三格說明、選角、大獎牌、免費遊戲牌、規則頁頁首。

**產圖腳本（都在 `design/`，讀 `proposals/HotLap地下賽車/cels/`，直接寫進 `static/assets/`）**
- `build_hotlap_background.py`、`build_hotlap_frame.py`、`build_hotlap_ui.py`、`build_hotlap_fx.py`（逐格特效 192 px 一格，畫面用 `Cel.svelte` 播）
- 獎圖：`build_hotlap_symbols.py [h1 h2 …]`（分件在 `hotlap_symbol_parts.py`）
- 人物：`hotlap_cast_layers.py [roxy jade]` 切層 → `build_hotlap_cast.py [roxy jade] [--no-sheet]` 出骨架 → `node design/verify_hostess_rig.mjs` 用 spine-core 逐點比對
- 換任何圖後：`python design/build_lite_textures.py` → `corepack pnpm build`
- **不要再跑**（午夜花開舊鏈，會蓋掉新人物）：`build_hostess_rig.py`、`install_hostess_rig.mjs`、`assemble_mb_layers.py`、`align_mb_layers.py`、`prepare_jade_layers.py`

**人物**：Spine 4.2，1 骨架單位 = 0.75 圖上像素。動作 idle／idle2（偶爾玩點火棒、扛扳手）／win／cast（.46 秒出手，對 `CAST_RELEASE_MS`）／bigIn → bigwin 循環 → bigOut。軀幹整塊動，沒有沿用午夜花開的胸臀彈簧。站位與大小在 `Hostess.svelte` 的 `RIG`。
**沒用到的交付圖**：`HL-B-roxy-arm-throw`（多一隻手）、兩張 `no-front-leg`、`jade-no-props`、`HL-D-edge-h/v`、`HL-C-obj-drum`、`HL-C-obj-reflection`。

**還缺**
- 音效：見「2026-12-27」一節。
- 封面。
- 購買選單的六張小插圖仍是程式畫的線條圖。
- 真手機、MAX 大獎目視；送審前自檢。

**補圖 5 張（同日接入）**
- `cel-burnout-v2` → `hl_burnout`：Roxy 燒胎，每格一組雙火柱，踩在兩條胎痕上，從轉輪底部往上依序點燃（`BloomBoardLayer.svelte` 的 `burnouts`）。蔓延與 Full Burn 仍用 `hl_flame`。
- `cel-overheat-v2` → `hl_overheat`：Jade 過熱，累到 10× 的格子爆閥一次，畫在氮氣瓶下層，不擋倍率數字（`blows`）。
- `cel-bigwin-v2` → `hl_exhaust`：只取左焰，噴口對齊同一點，右側用鏡像。`ExhaustBurst.svelte` 畫在大獎牌後面，牌落下與每次升級各噴一次，MEGA 以上每 2.3 秒再噴。
- 讀取頁背景改成專用圖，橫式 `poster_bg`、直式 `poster_bg_tall`，`LoadingPoster.svelte` 依畫面比例選圖。
- 大獎金幣的花朵徽記（午夜花開殘留）改成五輻輪圈，`build_bloom_coins.py`。
- 圖都比需求單小（特效 1254²、背景 1672×941／941×1672），實際顯示尺寸夠用。
- `build_lite_textures.py` 的 webp 改用 method 4（原本 method 6＋exact 一張小圖要 28 秒），中斷也不會留下空檔。

- 沙盒看過：桌機燒胎、過熱、BIG 與 MEGA 排氣焰、讀取頁；直式讀取頁與主畫面。直式的特效、EPIC／MAX 與真手機沒看。
- 「PRESS ANYWHERE」提示字離開底邊（直式 60、橫式 14），`PressToContinue.svelte`。
- `BloomBoardLayer` 內要壓在別人下面的特效，得放進固定存在的 `Container`：pixi-svelte 會把後掛載的元件放到最上層。

**看畫面**：Claude 桌面 app 的瀏覽器窗格若掉到軟體繪圖（`Microsoft Basic Render Driver`），遊戲會跑到每秒 3 格並吃滿 CPU，連建置都會變慢。改用獨立設定檔的無頭 Chrome 截沙盒。

以下是繼承的歷史紀錄。

## 2026-12-27 音效完成＋清掉前幾款殘留
- **音效**：71 支（`bgm_main` 112 BPM、`bgm_fs_roxy`／`bgm_fs_jade` 126 BPM、其餘 cue 與環境循環），約 4.5 MB，在 `static/assets/audio/hotlap/`。產生 `design/build_hotlap_audio.py [cue…]` → 檢查 `verify_hotlap_audio.py` → 安裝 `node design/check_audio.mjs --install` → 試聽頁 `preview_hotlap_audio.py`（`proposals/HotLap地下賽車/音效試聽.html`）。沒有人實際試聽過遊戲內的混音。
- **停輪對拍**：`stateGame.svelte.ts` 的 `planRow()` 在每排起轉時排好五輪的落點（八分音一輪，`landAt`）。沙盒量到一般轉與免費轉都在 ±0.02 拍內。Turbo 不對拍，沿用轉輪第一版自己的快表。
- **殘留**：從 `static/` 移走 769 個沒人用的檔（吸血鬼、木乃伊、午夜花開、GoBananas），60 多個死元件／模組與 160 多個素材登記也刪掉；`build/` 87 MB → 25 MB，桌機解碼圖 447 → 143 MB、手機 132 → 44 MB。備份在 `D:\AI-work\temp\hotlap\before_cleanup\`。
- **看得到的殘留已改**：旋轉光柱（紫月光 → 暖色車燈）、停輪沙塵 → 輪胎煙、押注／自動／設定選單的石頭棕邊 → bar 的鋼灰配橘、favicon。
- **守門**：`design/check_leftovers.mjs`（在 build 裡）：`static/` 有沒人用的檔、素材登記沒人用、玩家文字有舊主題字就擋 build；`--list` 列出檔案。舊的 `check_fang_*`、`check_count_performance` 已移除。
- 還沿用的中性共用檔：柔光／暗角／光暈貼圖、Nunito 字型。資料夾與程式內部名稱（`fangUi`、`mummyFx`、`bloom*`）沒改，內容都是本案的。

## 2026-12-27 兩位車手全身動作
- `cast_rig_engine.py`：`stand()` 是共用的 8 秒待機（重量換腳並停住，腰→胸→肩→頭依序晚一點；一輪三次呼吸、吸快吐慢、每次深淺不同），`overlap()` 讓動作由骨盆先動、胸和頭跟上，`into()` 讓每個動作的結尾直接長成下一個動作（姿勢與速度都接得上）。
- `idle2` 改成 8 秒、疊在同一個待機上，`Hostess.svelte` 在待機循環接縫才播。混接秒數在 `Hostess.svelte` 的 `MIX`，`design/check_cast_motion.mjs`（在 build 裡）用同一組數字，兩邊要一起改。
- 改骨架後的順序：`build_hotlap_cast.py` → `verify_hostess_rig.mjs` → `build_lite_textures.py` → build。胸、臀沒有單獨的彈簧，也不做。
- 修改前的骨架與腳本：`D:\AI-work\temp\hotlap\before_motion\`。

## 2026-12-27 表情改成五官移動（不再換圖）
- `src/game/castFaces.ts`：兩人八種表情各標 19 個五官點（虹膜、眉、眼瞼、鼻、嘴、下巴、頰），`warp()` 算出任兩張臉之間的平滑變形，`FaceMotion` 讓舊臉和新臉一路彎成同一個形狀，中段才交疊。`CastFace.svelte` 掛在 `Hostess` 與 `BloomFeatureEntry`。
- 骨架多一張 `f_base`（身體上原本的臉）和插槽 `faceTop`；動畫仍只寫「要哪個表情」，不用管過渡。眨眼 .1 秒閉、.1 秒開，情緒變化約 .2 秒。
- 換表情圖或新增表情：要重標 `FACES` 的點，再跑 `design/check_cast_faces.mjs`（在 build 裡，查一格內的位移、新圖顯示量與翻面）。
- 修改前：`D:\AI-work\temp\hotlap\before_faces\`。

# Fang Frenzy handoff

- **2026-12-19 iPhone 12 當機（Engine 評語：換押注、開 Game Info、遊戲中不定時當掉）**：①`src/game/renderBudget.ts` setMaxResolution(2)，Game.svelte 第一行 import；②背景 BlurFilter antialias 'off'；③assets.ts 拿掉死素材（symWin* 備援序列、WinBeams/MummyAmbience/TombAtmosphere 未掛載元件的圖、gbBgHoldAndSpin），桌機解碼 644→508 MB。注意 pixi-svelte AssetsLoader 會把 preload:false 也在進場前全部載完，改旗標不省記憶體；④手機/平板改載半解析度：`design/build_lite_textures.py` 產 `<name>@0.5x.webp`（背景 0.75）與 `<atlas>.lite.atlas`，對照表 `src/game/liteTextureMap.ts`（生成檔），`liteTextures.ts` 依 device 參數或觸控小螢幕切換；@0.5x 讓 pixi 回報原尺寸，切格/骨架 UV 不用改。手機解碼 147 MB。**換任何美術後要重跑 build_lite_textures.py**（守門會擋過期檔）；⑤Popup 的 backdrop-filter blur(30px) 與整頁 blur 進場在 Modals.svelte 關掉（只限本款），Buy 確認與重播卡也拿掉。`design/check_memory_budget.mjs` 已進 build。QA 殼 425×812 device=mobile 跑過 spin／押注清單／Game Info，無錯誤；未上真 iPhone。限制詞（cost）已拿掉。慢速伺服器（launch.json fang-slow）手機模式進場＋兩場買入 FG：無黑畫面／錯誤，貼圖 108 MB 持平、節點與 heap 回到開局水準，無洩漏。
- **2026-12-12 伯爵動作＋動作音效第三輪**：mascot-rig lib/acting.ts 新增 Fang 專屬 nailBuff（端詳指甲、在衣領擦三下、抬下巴得意）與 sniffAir（嗅三下聞到大蒜、舉手擋臉發抖），inject→natural_fix→smooth→guard_fix（nailBuff 縮到 90%），audit_rig 74 支 0；countPerformance 加臉與披風反應，待機/無聊袋子換進新動作；有 W 的中獎改從 vanity 袋（整領/擦指甲/敬月/指尖）。動作逐拍音效 src/game/countFoley.ts（拍手、敲擊、拍腿、踏腳、重踏、指尖撥弦、碰杯、擦衣、鞠躬鞋跟），跟著動作的對拍位移一起排程；被打斷的動作尚未響的擊點用 soundCountCancel 取消；重複擊點交替兩個 take＋±3% 音高。新音效 count_clap_1/2、knock、slap、step_1/2、stomp、tap、clink、rub 由 build_fang_audio_v3.py count_foley()（`--count-foley` 只重產這批）用 VCSL 拍手、Kenney 腳步/木頭/玻璃/布料做，木頭與腳步原本 1 kHz 以上幾乎沒聲音，已加高頻層＋PHONE_TARGET。CountActor 驚嚇類切換 .08–.12、愛面子/華爾茲 .24–.3。原骨架備份 design/source/fangCount_pre_vampire3_20261212.json。
- **2026-12-12 獎圖中獎三拍**：design/fang_win_beats.mjs 把 11 張中獎骨架的 itemBase 換成 PP 三拍（.15 蹲、.40 彈出最大、.80、1.20 漸小、1.60 回靜止；落在主遊戲八分音），起跳拉長落地壓扁、底部貼地、左右交替傾斜；單調三次曲線 30fps 烘焙（原本每 .1s 直線段）；低獎 65%、W/S 110%；各圖專屬小戲保留。build_fang_spine_wins.mjs 結尾會呼叫它；原骨架備份 design/source/fangWins_before_beats/。build 過，未上機。
- **2026-12-12 中獎不換圖**：中獎骨架（fangWins，分件另一版畫）和盤面靜態圖（fangPolished/h1–h4,w,s）不是同一張畫（大蒜表情、棺材光影、偏 5px），中獎一開始就像換圖。design/dump_rig_rest.mjs＋design/bake_static_from_rigs.py 用骨架靜止姿勢重產靜態圖（2x 超取樣，差距 ~10→~2/255，原圖在 design/source/static_before_rig_bake/）；FangSymbolWin 拿掉交叉淡化（骨架第一格整個接手、最後一格整個交回）。重建中獎骨架後要重跑這兩支。build 過，未上機。
- **2026-12-12 轉輪效果 v1（照噴漆猴）**：constants REEL_FX_V1_ON＋reelFxV1SpinOptions（啟動回拉、停輪時間表、落地過衝；Turbo 走 v1 的快表），一般/H&S 的停輪表再由 onTheBeat 放到 BGM 八分音（第一軸 = 260ms 後第一個八分音）；spinBreath.svelte.ts（盤面呼吸、鏡頭推近 3.5%/Turbo 2%）、BoardFrame 閃光、FangMoonSweep（斜灑月光束，不是噴漆猴的直粉紅光柱）、SplitBar spin 鈕按下下沉。build 過，未上機。
- **2026-12-12 音效對拍＋吸血鬼動作＋得分線＋介面 polish**：停輪改用引擎 reelStopSchedule 對 BGM 八分音（stateGame onTheBeat：間隔＝八分音、一格＝1/6 間隔、reveal 先 toGrid(1/3)）；伯爵動作重音表 countAccents.ts（design/count_accents.py 從骨架算、新動作手設），play() 延後最多一個八分音讓重音落拍，動作音效與語音同拍；新增 5 支吸血鬼動作 steeple/toastMoon/capeSwirl/draculaBow/waltz（mascot-rig lib/acting.ts GAME_ONLY，inject→natural_fix→smooth→guard_fix，audit_rig 72 支 0，順修 wave/cheer/fistPump/shock/waveBoth 右臂破圖），動作清單拿掉空氣吉他/機器人/親肌肉等通用動作，大獎跑分改華爾茲、結束改宮廷鞠躬；得分線改 FangMoonThread（月光銀絲＋流光＋月塵＋格後月光），共用 Blender 光束不再預載；Buy 選單加 ACTIVE 狀態、餘額不足說明、每卡 RTP/最高贏分、卡片依序進場；info 外框加章節高亮、閱讀進度線、底部淡出、焦點框、段落進場。build 通過，未上機（本機無假 RGS）。
