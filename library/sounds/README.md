# 音效庫總入口（wp/library/sounds）

**任何 AI 要做、改、挑音效之前先讀完這份。** 這裡列出工作區所有能用的音效來源、老虎機事件該從哪裡找、處理規矩、檢查工具和踩過的坑。

試聽：用瀏覽器開 `listen.html`，可以搜尋、篩選。它會把 Kenney、各款的 CC0 原始錄音、Lumina 渲染樣本全部列出來，點一下就播，同時把路徑複製到剪貼簿。

## 一、來源總表

| 來源 | 位置 | 數量／型態 | 授權 | 強項 |
|---|---|---|---|---|
| **Kenney** | `kenney/` | 10 包、753 個 OGG | CC0 | 籌碼、介面 click、撞擊、數位 powerUp、短樂句、英文語音 |
| **各款 CC0 原始錄音** | `cc0-raw/` | 121 個原始錄音（WAV／OGG／MP3），從各款 `design/source/*_audio` 收來、已去重 | 全部 CC0（每支的作者與網址在 `cc0-raw/catalog.json`） | **真樂器單音**（VCSL、VSCO-2-CE：鼓、打擊、鋼琴、豎琴、木笛、提琴、銅管）、75 支碎裂／落下撞擊（OGA）、bigsoundbank 與 freesound 實錄 |
| **Lumina SFX** | `lumina-sfx/` | 2,882 個可調參數的程式化配方（要渲染） | 引擎 MIT；音效可放進遊戲出貨、免署名，**不能整批再散布**；錄音素材 CC0 | 爆炸、雷雨、碎裂、whoosh 轉場、介面 tactile、魔法／電、機械、動物、環境 loop |
| Lumina 渲染樣本 | `lumina-renders/` | 9 支 WAV | 同上 | 已渲染好的金幣、chime、轉場、雷、爆炸，用來先聽音色 |
| 自家合成產生器 | 見「四、產生器」 | Python／numpy 程式 | 自製 | 原創 BGM、角色非語言聲音、主題音色 |

- 用途索引：**`LUMINA_INDEX.md`** 依老虎機事件列出 Lumina 候選 id（按鈕、金幣、停輪、落地、收集、計數、期待、碎裂、爆炸、轉場、魔法、雷、環境、動物、機械），另列全部類別。
- 更新：
  - Kenney：在 `wp/` 跑 `python library/sounds/fetch_kenney.py`。
  - 各款原始錄音：`python library/sounds/build_raw_pool.py`。新款加了 `design/source/<x>_audio/LICENSES.json` 或 `SOURCES.json` 之後重跑；它也會重產 `catalog_extra.js`。
  - Lumina 索引：`python library/sounds/build_lumina_index.py`。
  - Lumina 本體：在 `lumina-sfx/` 執行 `git pull`。

## 二、老虎機事件要去哪裡找

| 事件 | 第一順位 | 其次 | 備註 |
|---|---|---|---|
| bar 按鈕、選單、開關 | Kenney `interface-sounds`／`ui-audio` | LUMINA_INDEX「bar 按鈕」（Tactile menus 的胡桃木、黃銅、軟木 detent） | 要短（< 150 ms），1–4 kHz 要清楚 |
| 押注加減、籌碼、Buy 確認 | Kenney `casino-audio` | Lumina `coin-counter-*` | |
| 轉輪開轉 | 依主題自己合成或疊層 | Lumina「轉輪開轉／拉桿」 | |
| **停輪** | Kenney `impact-sounds`（wood/plank/plate）＋ cc0-raw 打擊（Darbuka、Timpani、Tamb） | Lumina「停輪／卡榫落定」 | 五輪要有微小音高差；Turbo 也要聽得清楚 |
| 獎圖落地、Scatter 落地 | cc0-raw 樂器單音（依盤面位置升音） | Lumina「獎圖落地」 | Scatter 第 1–5 顆逐級升高 |
| 小獎、收集、飛字入表 | cc0-raw 鋼琴、豎琴、Marimba、Fing_Cymb | Kenney `digital-audio`、Lumina `coin-pickup-chime` 等 | |
| 跑分計數 | Kenney tone 系列、Lumina「跑分計數」 | | 要能循環、能被下一手切掉 |
| 期待音（2 Scatter 後） | Lumina「期待音／蓄力」、Kenney phaserUp | 自家合成 riser | |
| 消除、碎裂 | cc0-raw `oga-75-cc0-breaking-falling-hit-sfx` | Lumina「消除／碎裂」 | |
| 大獎重擊、爆炸 | Lumina「爆炸」＋ cc0-raw Timpani、銅管 | Kenney `impact-sounds` bell | **Lumina 的爆炸和雷幾乎全是低頻**，一定要疊高頻層 |
| FG 轉場、過場 whoosh | Lumina「轉場 whoosh」 | Kenney `sci-fi-sounds` | 跟過場動畫對拍 |
| 魔法、電、能量主題 | Lumina「魔法／能量／電」 | Kenney `sci-fi-sounds`、`digital-audio` | |
| 背景環境 loop | Lumina「背景環境 loop」（`--format wav` 後裁 loop 點） | | 要 gapless |
| BGM | 自家產生器＋ cc0-raw 樂器單音取樣 | Kenney `music-jingles`（只當短句） | 要能跟 musicClock／beatClock 對拍 |
| 角色聲音 | 自家合成的非語言聲音（`wp/tools/build_new_game_audio.py`） | Kenney `voiceover-pack`（**有禁句**） | |

## 三、處理規矩（每支都要過）

1. **不要原音直接上。** Kenney 很多遊戲在用，原樣放會有「素材庫感」。至少做到：變調 ±1–3 半音、EQ 補 1–4 kHz、跟主題音色疊一層，或把兩三支混成一支。
2. **每款都要有自己的音色。** 不同款不能用同一支成品；只換音量或音高也算重複。`cc0-raw/` 收的是原始錄音，不是別款的成品；別款的 `static/assets/audio` 不要直接搬。
3. **手機喇叭要聽得到。** 400 Hz 以下的聲音手機放不出來。重要的聲音（停輪、中獎、大獎、按鈕）1 kHz 以上的能量要夠。之前忍者停輪、刀聲、Putt 有十幾支同頻譜的都出過事。量法可以參考下面的 QA 工具。
4. **音量。** 上機回饋說太小聲，所以要接 masterBus、整體拉大。峰值不要超過 −1 dBFS；chime 類素材的原始峰值大多只有 −14 dB，要拉上來。
5. **節奏。** 中獎、計數、停輪、大獎逐級要跟 BGM 拍子對齊（各款的 musicClock／beatClock 做法見記憶與該款程式）。
6. **生命週期。** 收集、獎金這類聲音要在下一手淡出；FG 結束 BGM 要切回去；循環音要注意解碼競態。
7. **容量。** 一款的音效包大約 10 MB 就滿了。只拷用到的檔，SFX 用 PCM16 44.1k 或 OGG，BGM 用 OGG／M4A。
8. **審查。** 評審講過「AI 音效」和「便宜感」。用真錄音（cc0-raw、Lumina 錄音配方）加處理，比純合成更不容易被說。
9. **語音禁句。** `kill_*`、`loser`、`you_lose`、`war_*` 以及任何賭博字眼都不能用，送審前對照 Stake social 受限字表。
10. **出處。** 用到的外部素材記在該款 `design/source/<x>_audio/LICENSES.json`（`output_filename`、`source_url`、`author`、`license`、`sha256`），或 `design/CREDITS_*.md`（Lumina 範例見 `MagneticPulse磁脈衝/design/CREDITS_LUMINA.md`）。
11. **換完要重 build。** 使用者上傳的是 `build/`，只換 static 等於沒換。

## 四、產生器與 QA 工具（已存在、可沿用）

| 工具 | 位置 | 做什麼 |
|---|---|---|
| 取樣編曲引擎 | `E:\stake\tools\build_sampled_theme_audio.py` | 只用 CC0 錄音（不用振盪器）編出整套 SFX＋BGM；維京、夜博物館、塗鴉猴用這支 |
| 取樣音效驗收 | `E:\stake\tools\check_sampled_theme_audio.py` | 檢查每支輸出都有授權紀錄、loop 點、電平 |
| 原創合成 | `wp/tools/build_new_game_audio.py` | 確定性樂器合成＋非語言角色聲音、32 小節同步分軌（Purrfia、鸚鵡） |
| 主題合成 | `wp/tools/build_three_theme_audio.py`（借 Diner 的 `build_audio.py` DSP） | 舊茶樓系列；**別再拿舊 three_theme 產生器做新款** |
| 像素機甲款產生器 | `wp/apps/MechaSquad機甲小隊/design/build_mecha_squad_audio.py` | 晶片音＋銅管＋機械錄音；有音高的音效跟著曲子換調。注意 VSCO 的 `MOHorn_sus_C3`、`Sum_SHTrumpet_stac_C3` 實際發聲是 C4（midi 60） |
| 音量／頻譜量測 | `wp/tools/audit_new_game_audio.py`、`measure_three_theme_audio.py`、`E:\stake\tools\profile_audio_polish.py` | 峰值、RMS、LUFS、容量預算、頻譜 |
| 混音情境預聽 | `E:\stake\tools\render_audio_polish_scenarios.py` | 把一手的事件序列渲染成混音檔來聽重疊 |
| Sound.svelte 範本 | `wp/tools/install_new_game_sound.py` | 新款的音效元件與事件型別 |
| Lumina 渲染 | `lumina-sfx/scripts/remix.mjs` | 見下節 |

Python 工具讀 ffmpeg 用 `imageio_ffmpeg`；`check_sampled_audio` 要用 `E:\stake\tools\pyshim` 墊片。

## 五、Lumina 快速用法

在 `lumina-sfx/` 下執行，用 `E:\stake\tools\node-v22.23.1-win-x64` 的 node：

```powershell
node scripts/search.mjs --intent "heavy stone slab settles" --limit 10
```

```powershell
node --experimental-strip-types scripts/remix.mjs coin-pickup-chime --id my-coin --pitchShift 3 --space small_room --wetness 0.2 --format wav --dest E:\stake\wp\apps\<遊戲>\design\source\<x>_audio\lumina
```

- 一定要給 `--id`，不然會報 `Expected a hyphenated sound id`（訊息很誤導）。
- 可調參數：`--punch`、`--size`、`--distance`、`--space`、`--wetness`、`--grit`、`--speed`、`--pitchShift`、`--fit-seconds`（配合動畫長度）、`--params '{...}'`（配方自己的參數）、`--spec design.json`（2–4 層疊）。完整說明在 `lumina-sfx/SKILL.md`。
- 授權細節見 `../LIBRARIES.md` 的 Lumina 段落。只拷用到的那幾支進 app，不要把渲染出來的一整批檔案打包給別人。

## 六、可以再拉的上游（目前只收了部分）

- **VCSL**（github.com/sgossner/VCSL，CC0）：完整版有上千個樂器取樣，`cc0-raw/VCSL` 只有用過的 28 支。
- **VSCO-2-CE**（Versilian Community Sample Library，CC0）：管弦樂取樣，目前只收 6 支。
- **OGA 75 CC0 breaking/falling/hit**：已全收。
- 要拉新的庫：先問使用者，確認授權後放在 `wp/library/sounds/<名稱>/`，並登記到這份 README 和 `../LIBRARIES.md`。
