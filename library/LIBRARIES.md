# 效果庫總表（2026-11-27）

做新遊戲或補特效前先看這張表：每個庫是什麼型態、能拿來做什麼、能不能出貨、怎麼接進我們的 pixi 遊戲。
自家整理的動作／連線／獎圖演出庫的細節在同資料夾的 [README.md](README.md)。

## 一覽

| 庫 | 位置 | 型態 | 授權 / 能否出貨 | 一句話用途 |
|---|---|---|---|---|
| 自家動作與特效庫 | `wp/library/`（characters、wins、symbols） | 逐格圖集（webp）、Spine 動作、Svelte 元件範本、`gallery.html` | 自製，可出貨 | 角色動作、角色疊加特效、Line／Ways 連線、獎圖演出範本 |
| **音效總入口** | `wp/library/sounds/README.md` | 所有音效來源、事件對照、處理規矩、QA 工具；`listen.html` 一頁試聽全部 | — | **做任何音效前先讀** |
| Kenney 音效 | `wp/library/sounds/kenney/` | 753 個 OGG 音效（10 包），`listen.html` 試聽 | CC0，可出貨 | 籌碼、介面、撞擊、數位、樂句、語音（有禁句） |
| 各款 CC0 原始錄音 | `wp/library/sounds/cc0-raw/` | 121 個原始錄音，從各款 `design/source/*_audio` 收來、已去重（`build_raw_pool.py`） | CC0，可出貨 | 真樂器單音（VCSL、VSCO-2-CE）、75 支碎裂撞擊、實錄 foley |
| Lumina SFX | `wp/library/sounds/lumina-sfx/` | 2,882 個**程式化音效配方**（TypeScript）＋離線渲染引擎（Node 22），要渲染才有 WAV／Opus | 引擎 MIT；音效庫是 Lumina Open Game Audio License 1.0：**渲染出來的音效可放進遊戲出貨**、不用署名；**不能把整包或一批渲染音檔當音效包再散布**；443 段錄音素材全是 CC0 | 爆炸／雷電／撞擊／whoosh／轉場、介面 tactile、天氣環境音；能調 punch／size／space／pitch 做出不同款不同音色 |
| Effekseer | `wp/library/Effekseer/` | 粒子特效引擎原始碼（C++/C#）＋範例 `.efkproj`＋177 張範例貼圖 PNG | 本體 MIT；範例貼圖 CC0（希望標註 Effekseer 與投稿者），**貼圖可出貨** | 只拿**貼圖**：魔法陣、冰柱、雷電、水晶、火焰、風線、光弧、集中線……在 pixi 用 Sprite／FxSheet 重做動作 |
| **pixelfx** | `wp/library/pixelfx/` | 244 種像素特效與角色招式，每種一支 JS；`tools/render.mjs <分類>/<名稱> --sheet` 輸出透明圖集＋Aseprite JSON；吃 `palette` 換色；附 Claude skill 做新特效 | MIT（Patch、Hugo Duprez），**可出貨**；`gallery/fonts` 的 Patch Pixel 字型不在 MIT 內、不能用 | 像素風款的主力特效：火、爆炸、打擊、刀光、寶箱、升級、轉場、小生物（Loot Knight 第一個用，清單見 `proposals/LootKnight像素地城/LOOTKNIGHT_素材庫盤點.md`） |
| Ink Studio | `wp/library/ink-studio/` | JavaScript 工具包（Node CLI＋WebGL2／WebGPU 瀏覽器渲染），無相依套件 | MIT，程式碼可用（要保留授權聲明） | **50 種全螢幕轉場 shader**、光暈／重打光／水面倒影等特效配方、粒子與風場；本體是 SDF 雕刻＋像素風高斯點雲 |
| Hacksaw 角色動態參考包 | `E:\stake\hacksaw-character-motion\` | Claude skill＋Python 工具＋Spine 3.8/4.x 播放器＋235 隻角色動作包 | **研究用、不出貨**（`rig/PROVENANCE.md`）；其中 #7 香蕉猴骨架是自家的、可出貨 | 選角色姿勢、寫角色美術需求單、量動作節奏表、看原版動作套在我們的圖上 |
| PP Sweet Loot 拆解 | `wp/.claude/skills/slot-motion-recipes/` | skill 文件＋逐格表圖庫＋拆解腳本 | 研究用（量出的數字可用，素材不出貨） | 獎圖待機／中獎／破框、人物 Spine、背景、過場的節奏與做法 |
| 競品實玩研究 | `E:\stake\archive\research\<遊戲>\` | 實玩筆記、截圖、節奏拆解 | 研究用 | Raygun Riot、Hexblast、Sweet Loot 等的獎圖／FX／節奏／音效拆解 |
| 星城抄錄 | `E:\stake\星城抄錄\` | 從 App 解出的素材、設定、封包＋錄影節奏抄錄 | **研究用、不出貨** | 天使奧丁／東海龍王／血月伯爵的規則、時間軸、音效節奏 |

## 各庫細節

### Effekseer（`wp/library/Effekseer/`）

- **型態**：遊戲粒子特效引擎（MIT）。範例在 `Release/Sample/01_*`（AndrewFM、NextSoft、Pierre01/02、Suzuki），每個範例是 `.efkproj`（XML 參數）＋ `Texture/*.png`。
- **限制**：`.efkproj` 要用官方編輯器才能轉檔或輸出圖片；本機沒有編譯環境，也沒下載編輯器執行檔（要先問使用者）。WebGL 執行環境另外要 wasm，而且跟 pixi 共用畫布風險高。
- **做法**：挑貼圖 → 轉成白底透明（卡通款要先切成兩三階上色，寫實柔光直接蓋會像煙或灰雨）→ 在 pixi 用 Sprite／FxSheet 照範例的動作重做，或在 Blender 烘成圖集。範例的 `.efkproj` 可以讀，用來參考時長、縮放曲線、用了哪張貼圖。
- **已用過**（記在各款 `design/CREDITS_EFFEKSEER.md`）：
  - 塗鴉猴：NextSoft `Shock_wave001`（放射集中線）、AndrewFM `actionlines`（轉輪速度線）
  - 夜博物館：NextSoft `MagicCircle1`、`Shock_wave_ring001`，Pierre `Glass`（金箔）、Pierre02 `Line1`（轉輪光痕）；百搭轉換（2026-12-25）用 Pierre01 `Burst_1`／`Burst_2`（光柱）、Pierre02 `Line3`／`Line4`／`Line5`（反光紋）、NextSoft `LazerMain01`（光束流光）、Pierre02 `Feather`（金箔捲片）
  - 維京：NextSoft `Icicle001`、`Thunder10`、`Crystal001`，Pierre02 `Line_2`（風線）、Pierre01 `Fire`（卡通火舌）
  - 飛碟：NextSoft `Sonic_wave_ring005`（繞圓成中獎電波環）、AndrewFM `Shock_wave_ring002`（繞圓成落地衝擊環）；另用自家 neon 連線風格（`build_saucer_winsignal.py`）
  - 爵士猴：Pierre01 `Splash`（墨漬）、NextSoft `Line02`（聲波），切成平塗印刷墨色（`build_swing_ink.py`）
  - 玉茗茶樓：AndrewFM `Wind01`（筆刷圓相，切成 8 格逐筆畫出）、Pierre01 `Smoke`（蒸氣雲形，邊緣改成雲頭捲），平塗墨線（`build_tea_fx.py`）
- **陷阱**：Pierre01 `Wind.png` 是旋渦不是風；LA 格式的圖亮度在 L、透明在 A，要相乘。

### Ink Studio（`wp/library/ink-studio/`，2026-11-27 拉）

- **型態**：純 JavaScript 工具包（`@shapeshift-labs/ink-studio`，MIT，Node 18+，沒有相依套件）。核心是 SDF 雕刻 → 烘成像素風高斯點雲，另有材質、打光、動畫、粒子、物理、程序生成；Node／CLI 用 CPU 出圖，瀏覽器用 WebGL2（另有 WebGPU）。
- **對我們最有用的**：
  1. **50 種全螢幕轉場**（`docs/transitions.md`、`examples/transitions/`）：黑場與淡入淡出、睜眼／眨眼、圓形與菱形 iris、擦除與開門、方塊翻轉、螺旋、像素化重組、溶解、記憶沖刷、漣漪……每個是 GLSL shader＋時間軸＋音效提示點（cue）。可移植成 pixi Filter，做 FG 進出場、大獎轉場。
  2. **特效配方**（`docs/effect-recipes.md`）：光源光暈（beacon halation）、局部放大（detail window）、提燈重打光（lantern relight）、掃描線、水面倒影＋漣漪，每個是可編輯的 render graph。
  3. **粒子、風場、光照排程**（`src/airflow.js`、`splat-effects.js`、`light-schedule.js`）：可參考演算法。
- **不適合直接拿的**：整套像素風點雲渲染器跟我們的 pixi 卡通畫風不同，不要整包塞進遊戲；它的渲染器會另開 WebGL 畫布。
- **怎麼用**：在本機看 `examples/transitions/index.html`（要開本機伺服器）挑效果 → 讀對應 shader 與時間軸 → 改寫成 pixi Filter／遮罩動畫放進該款 app。CLI 可以 `node cli/ink-studio.js help` 查（執行前先讀過要跑的腳本）。
- **出貨**：改寫後的程式碼可出貨，檔頭註明出處與 MIT 授權。

### Kenney 音效（`wp/library/sounds/`）

- **型態**：Kenney.nl 10 個音效包、753 個 OGG，CC0。`sounds/README.md` 有老虎機用途對照，`listen.html` 試聽。
- **陷阱**：語音包有禁句（Stake 社群限制字）；Kenney 有些音色低頻多、手機喇叭聽不到。

### Lumina SFX（`wp/library/sounds/lumina-sfx/`，2026-11-28 拉，v1.5.0，commit 9ee6301）

- **型態**：LuminaBench 的「給 coding agent 用的離線音效工作室」。`recipes/*.ts` 是一支支音效配方（合成＋錄音素材），`catalog.json` 是目錄（id、長度、loop、tags、可調參數），`engine/` 在 CPU 上渲染成 WAV／Opus，另有 web／Godot／Unity 等安裝器。總共約 206 MB。
- **授權（`LICENSE`）**：程式與文件 MIT；`engine/hrtf/` 是 Apache 2.0（要散布那張表才需附它的 LICENSE／NOTICE，我們只出 WAV 用不到）。音效庫：可在商用遊戲裡渲染、剪輯、疊層、出貨，免署名；團隊與外包可共用工作副本；**禁止**把配方庫或一批渲染音檔當成音效包、樣本庫、訓練資料或 Agent Skill 再散布。`sources/recordings.json` 列的 443 段錄音全是 CC0（freesound 等）。
- **對老虎機有用的類別**：Field explosions and breakage、Destructible scenery、Stereo thunderstorms、Launch video · Transitions（whoosh／揭幕）、Interface · Tactile decisions、Creator · Edit punctuation、Game Combat · Arcade scenes、Sci-fi · Systems and anomalies、Space · Fictional hardware，以及雨／火／風／水環境音。**沒有**現成的 jackpot／fanfare／金幣瀑布／樂句，那些仍從 Kenney 或自己合成。
- **用法**（在本資料夾、用 `E:\stake\tools\node-v22.23.1-win-x64`）：`node scripts/search.mjs <關鍵字> --json` 找（`--collection "<類別>"` 列整類）→ `node --experimental-strip-types scripts/remix.mjs <id> --id <輸出名> --format wav --dest <絕對路徑>` 渲染。**一定要給 `--id`**，否則報 `Expected a hyphenated sound id`。可加 `--punch`、`--size`、`--space`、`--pitchShift`、`--params` 等（見 `SKILL.md` 控制表）；`--format ogg` 也支援。渲染完放進該款 `static/assets/audio/`。
- **2026-11-28 本機試跑成功**：九支樣本在 `wp/library/sounds/lumina-renders/`（金幣 ×3、獎勵 chime ×2、轉場 ×2、近雷、爆炸前緣），每支 0–6 秒渲染完，44.1 kHz／16 bit。安全檢查：`remix.mjs` 只刪自己的暫存資料夾、不連網（`fetch` 只在瀏覽器執行時的 `live-listening.ts`）。
- **手機喇叭注意**：雷聲、爆炸幾乎全是低頻（1 kHz 以上只佔 1–2%），手機放不出來，要疊中高頻的碎裂／劈啪層或補 EQ；金幣、chime、轉場的高頻夠。chime 類峰值約 −14 dBFS，進遊戲前要拉音量。
- **陷阱**：只拷用到的那幾支進 app，不要把渲染出的整批檔案另外打包給別人；用到的記在該款 `design/CREDITS_*.md`（非必要，但方便追）。
- **已套用（2026-11-28，WildAlchemy 三款）**：各款 `design/add_lumina_sfx.py` 把渲染檔裁切、正規化成 `sfx/theme_*.wav`，登記進 `design/source/<theme>_audio/LICENSES.json`（license `LuminaOGAL-1.0`）；音效檢查已接受此授權。塗鴉猴＝噴霧扳機（出手）／紙張撕開（退場）／卡通爆破（大獎牌）；夜博物館＝發條上緊鬆開（退場）／木櫃門吱呀（大獎牌）；維京＝近雷剪 1.5 s（出手）／鐵砧（大獎牌）／營火 2.6 s（大場面）。同支腳本也把 11 支長音效轉成 AAC m4a，三款音效包從 ≈10 MB 降到 4.7–5.4 MB。清單在各款 `design/CREDITS_LUMINA.md`。

### 自家動作與特效庫（`wp/library/` 其餘資料夾）

見 [README.md](README.md)：角色動作（mascot-rig 24＋1 支）、角色疊加特效、Line 連線 12 種風格、Ways 連線、遊戲端元件範本、三款的獎圖 Blender 演出範例。用 `gallery.html` 瀏覽，`build_library.py` 更新目錄。

### 研究用參考（不出貨）

- **Hacksaw 角色動態參考包**：選角色姿勢、角色美術需求單、分層接入、從參考量動作表。原版動作包只能本機比對，出貨一律用量出來的自家動作表。
- **slot-motion-recipes**：PP Sweet Loot 拆出來的獎圖／人物／背景／過場做法與數字；做任何主題動態前先讀。
- **archive/research、星城抄錄**：競品實玩與封包抄錄，用來對節奏、規則、演出順序。

## 共通規矩

- 不同款不要用同一種效果；只換顏色或換貼圖、動作一樣也算重複。
- 不要小星星、硬邊光環、方框特效；煙霧要有足夠動態。
- 外部素材用到哪張，就記在該款 `design/CREDITS_*.md`。
