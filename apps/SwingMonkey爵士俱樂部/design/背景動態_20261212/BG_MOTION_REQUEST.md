# 爵士猴（Swing Monkey）背景重生＋強動態配件需求單

日期：2026-12-12
交件資料夾：`wp/apps/SwingMonkey爵士俱樂部/design/背景動態_20261212/delivery/`
參考圖：同資料夾的 `layout_guide.png`（現行背景疊上盤面、下注列、人物站位）

---

## 0. 這次要什麼

1. **重生兩張背景**：`bg_base`（主遊戲）、`bg_feature`（免費遊戲）。兩張同構圖、同機位、同光向，只換燈色與氣氛。
2. **背景裡要有「強烈動態感」的配件**：每個配件都要能拆出來單獨動（旋轉、擺動、閃爍、逐格）。現在的背景只有布幕微擺和左側樂隊角，動態太弱。
3. 動態分三級，**強度跟著遊戲事件走**：
   - 待機：持續低速運轉（旋轉類一直轉，其他偶爾動一下）
   - 中獎：配件跟著鼓點一起動
   - 大獎／免費遊戲：全場最強，所有配件一起動
   - 原則：不能一直晃，否則會像 AI 生成的動態（使用者 10-16 回饋）。要嘛轉得穩，要嘛在拍點上猛動一下再停住。

---

## 0.5 風格：跟獎圖、人物同一套 1930 年代膠管卡通（最優先）

現在的 `bg_base` 偏寫實：有柔和漸層、木紋、布料皺褶陰影、做舊顆粒。它跟獎圖、爵士猴的平塗卡通**不一致**，這次重生要改掉。

**風格基準圖**（生圖時一定要附上當參考）：
- `design/source/swing/style_master.png`：卡通版舞台背景，這次要的方向
- `static/assets/sprites/sushiSymbols/h1.png`、`h2.png`、`h4.png`：薩克斯風、低音大提琴、斑鳩琴獎圖
- `design/source/swing/master_full.png`：爵士猴本人

**硬規則**

| 項目 | 要 | 不要 |
|---|---|---|
| 線條 | **深勃艮第色（#4a0012 左右）粗墨線**包住每個物件。配件線寬約 5–7px，遠景布幕、牆約 3–4px（以 1920 寬計）。線條要有毛筆粗細變化 | 沒有外框、細線、黑色硬描邊 |
| 上色 | **平塗＋一層硬邊陰影**（卡通賽璐珞），最多再加一道亮面高光 | 柔和漸層、噴槍陰影、照片光影、寫實反光 |
| 材質 | 用線條示意：木地板幾條平行線、布幕幾條長摺線 | 真實木紋、絨布紋理、做舊顆粒、紙張雜訊 |
| 色票 | 跟獎圖同一組：勃艮第紅 #780018、深酒紅 #480000、奶油 #f0d8c0、淡金 #d8c078、近黑棕 #180000。背景整體比獎圖低一階飽和，讓獎圖跳出來 | 新增藍、綠、紫等主色（免費遊戲版的靛紫只用在燈光色面） |
| 造型 | **膠管卡通的誇張、圓潤、略帶彈性**：喇叭口大一點、鏡面球圓滾滾、吊扇扇葉像槳一樣圓頭、霓虹管粗胖 | 精確透視、真實比例、機械細節 |
| 光 | 追光是**一塊硬邊的奶油色光區**，像舞台卡通 | 體積光、霧、真實光暈 |

**動態也照卡通**：強動態用膠管卡通的語彙，物件**在拍子上整個壓扁、拉長、彈回**。
- 喇叭箱跟著重拍整個鼓起
- 鈸被打到時誇張地彎
- 鏡面球擺到底會壓扁一下
- 霓虹音符亮起時跳起來

這也是逐格配件的中間格重點：要畫出壓扁和拉長，不是硬物件在原地轉。

**交件前比對**：把新背景縮成 1/4，跟獎圖、爵士猴放在一起看。線條粗細、平塗程度和色票要像同一個人畫的，背景只是顏色暗一階、細節少一點。

---

## 1. 版面限制（一定要照）

以 1920×1080 畫布、桌機 16:9 為準，位置見 `layout_guide.png`：

| 區域 | 畫布座標（px） | 規則 |
|---|---|---|
| 盤面 | x 452–1469、y 20–840 | **完全被擋**。只畫低細節色面：布幕的大塊紅、地板延伸。不放亮點、物件、文字 |
| 下注列 | y 840 以下，整條 | 被擋。左下、右下角**不要放任何配件** |
| 左側可見區 | x 0–448、y 0–840 | **主要構圖**：樂隊角＋吊掛配件 |
| 右上可見區 | x 1490–1920、y 0–320 | 天花板／牆面配件（爵士猴頭頂上方） |
| 爵士猴站位 | 約 x 1490–1850、y 330–870 | 人物站在這裡。背後只放低對比的牆面和植物，不放會搶戲的亮配件 |
| 左右邊緣 60px | x 0–60、x 1860–1920 | 其他螢幕比例可能裁掉，重點物件不要貼邊 |

- **亮點偏左右兩側**，中央盤面後方要暗、要安靜，因為符號去框，背景會從格縫透出來。
- 背景不能太暗（Stake 規範）：夜店題材也要保留中間調，不要大片近黑。
- 光向統一：主光是**舞台上方中央的追光**，暖白色；兩側配件的受光面朝向中央。

---

## 2. 強動態配件清單（每張背景 7 個）

`bg_feature` 用同一批配件、同位置，只換燈色。這樣程式只要一套骨架，兩張共用。

### 左側（主要構圖）

| # | 配件 | 位置（約） | 動法 | 強度表現 | 畫法要求 |
|---|---|---|---|---|---|
| L1 | **樂隊角：直立低音大提琴＋爵士鼓組** | x 0–448、y 380–760 | 逐格 | 待機：靜止，偶爾刷一下鈸。中獎：鼓棒敲擊、鈸片大幅震動、低音弦震動。大獎：整組連打 | 沒有演奏者，樂器自己「被演奏」。鈸要畫成**正面略俯視的橢圓**，鈸架要畫清楚。鼓皮朝觀眾 |
| L2 | **鏡面球**（吊在左上天花板） | 中心約 (230, 150)，直徑 160–200 | 逐格自轉＋整顆擺動 | 待機：慢轉。中獎：加速。大獎：狂轉，光斑掃全場（光斑由程式做） | **吊鏈頂端固定點要畫出來**，在球的正上方。球四周留空背景，擺動時才不會撞到布幔 |
| L3 | **落地喇叭箱**（取代現行吉他音箱，1930 年代木箱款） | x 300–440、y 540–740 | 喇叭振膜隨重低音鼓起 | 每個重拍彈一下。大獎連續猛彈 | 正面看，喇叭網畫成**正圓**，振膜另外一層 |
| L4 | **雞尾酒桌**（桌燈＋馬丁尼杯） | x 40–420、y 740–840（下注列正上方） | 燈罩閃爍、酒面晃動 | 大獎時杯子跟著低音震動跳一下 | 酒杯液面畫平。桌子不能伸進 y 840 以下 |

### 右側（爵士猴上方與背後）

| # | 配件 | 位置（約） | 動法 | 強度表現 | 畫法要求 |
|---|---|---|---|---|---|
| R1 | **霓虹招牌：薩克斯風＋三個音符**（不放文字） | x 1520–1880、y 40–260 | 分段點亮、追光跑燈 | 待機：常亮，偶爾閃一下。中獎：音符依拍子一個接一個亮起。大獎：全招牌快速追燈 | **每一段霓虹管單獨一層**（薩克斯風本體、三個音符各一層），另交一張「全部熄燈」的底圖。光暈畫小，大光暈由程式加 |
| R2 | **Art Deco 天花板吊扇** | 中心約 (1700, 40)，扇葉直徑約 260 | 扇葉旋轉 | 待機：慢轉。大獎：轉到糊成殘影（程式做模糊） | 從下往上仰看，扇葉畫成**正圓的投影**、軸心清楚。扇葉單獨一層，馬達座一層 |
| R3 | **追光燈**（掛在右上桁架） | 約 (1600, 290) | 燈頭左右掃動 | 中獎掃向盤面，大獎快速來回掃 | 燈頭單獨一層，轉軸要畫出來。光束不要畫，由程式畫 |

### 舊配件保留

- 布幕流蘇、綁帶穗子、右側棕櫚、壁燈：保留現在的網格微擺（只是陪襯）。新背景照樣畫在兩側即可。

---

## 3. 逐格配件的張數（照 `frame-animation` 技能，張數一律用最多）

| 配件 | 動作 | 張數 |
|---|---|---|
| L1 樂隊角 | 待機（鈸輕晃） | 12 |
| L1 樂隊角 | 中獎（敲擊一小節） | 15 |
| L1 樂隊角 | 大獎（連打＋鈸猛震） | 16 |
| L2 鏡面球 | 自轉一圈循環（首尾要能接上） | 12 |

- 關鍵格和中間格**同一輪一次交齊**，不要只交關鍵格。
- 每一格都要畫成畫布上同位置、同大小。只有動的部分改變，外框不能跳動。
- 中間格要真的畫出過程，不能用前一格縮放或位移代替。

---

## 4. 要交的檔案

`bg_base` 和 `bg_feature` 各交一套，檔名把 `base` 換成 `feature`。

| 檔名 | 內容 |
|---|---|
| `bg_base.png` | 完整背景，1920×1080 |
| `bg_base_far.png` | **拿掉所有可動配件**後的乾淨背景，牆、布幕、地板要補完整，不能有空洞或剪影 |
| `bg_base_obj_<名稱>.png` | 每個可動配件一張：透明背景、**1920×1080 整張畫布**、留在原位。全部疊回 `_far` 要跟完整圖一模一樣 |
| `bg_base_neon_<段名>.png` | 霓虹每段的點亮狀態，一段一張，同樣整張畫布 |
| `bg_base_neon_off.png` | 霓虹全熄的招牌 |
| `band_<動作>_<01..16>.png` | 樂隊角逐格，裁成 x 0–448、y 64–752 的框，每格同尺寸 |
| `mirrorball_<01..12>.png` | 鏡面球自轉逐格，裁成以球為中心的正方形，每格同尺寸 |

配件名稱：`band`、`mirrorball`、`speaker`、`speaker_cone`、`table`、`neon_sax`、`neon_note1..3`、`fan_blades`、`fan_motor`、`spot_head`。

> 生圖工具做不到分層時，至少交完整圖＋`_far`，配件由我從兩張的差異切出來。所以 `_far` 一定要**用完整那張改出來**，不能重生一張。

---

## 5. 生圖提示（bg_base，給生圖用）

生圖時**一併附上參考圖**：`style_master.png`、`h1.png`、`h2.png`、`master_full.png`。提示裡先寫風格，再寫內容：

```
STYLE (most important): 1930s rubber-hose cartoon background painting, matching the attached
symbol and character art exactly — thick brush-ink outlines in dark burgundy (#4a0012),
flat cel colours with ONE hard-edged shadow tone, bouncy rounded exaggerated shapes,
limited palette of burgundy #780018, deep wine #480000, cream #f0d8c0, pale gold #d8c078,
near-black brown #180000; slightly less saturated than the characters;
NO gradients, NO airbrush, NO realistic lighting, NO wood grain or fabric texture, NO paper grain,
NO photographic or painterly realism.

SCENE: an art-deco jazz club stage, wide 16:9, curtains in big simple cartoon folds,
a hard-edged cream spotlight pool from top-center.
LEFT SIDE: a chubby upright double bass and a cartoon drum kit with big floppy brass cymbals
on the stage edge (no musicians); a round mirror ball on a visible chain from the ceiling;
a fat 1930s wooden speaker cabinet with a big round grille; a small cocktail table with a lamp
and a martini glass in front.
RIGHT SIDE (upper area only): a chunky neon sign shaped like a saxophone with three music notes
(no lettering); a cartoon art-deco ceiling fan with paddle-round blades seen from below;
a stage follow-spot lamp on a truss; a potted palm and a deco wall sconce.
CENTER: calm, low-detail flat curtain and floor only, darker than the sides, no props.
Single light direction, readable midtones, not too dark, no people, no logos, no text.
```

`bg_feature`：拿 `bg_base` 當參考圖改色，加上
`same drawing, same layout; after-hours finale: flat indigo and violet light shapes with gold accents, keep burgundy outlines`。
不要另外重生構圖。

---

## 6. 不要做的事

- 不要畫光束、光斑、火花、星星、音符粒子。這些全部由程式做（使用者不要小星星粒子）。
- 不要放演奏者、觀眾、人物。人物只有爵士猴。
- 霓虹不放文字，避免拼字和受限字問題。
- 盤面後方不要有亮點或配件。
- 左下、右下角不要放配件，因為會被下注列擋住。

---

## 7. 交件前自檢

- [ ] **風格**：縮成 1/4 跟獎圖、爵士猴並排看，有勃艮第粗墨線、平塗＋一層硬邊陰影、同色票；沒有漸層、木紋、顆粒或寫實光影
- [ ] 用 `layout_guide.png` 疊圖：7 個配件都落在可見區，沒有一個被盤面、下注列或爵士猴擋住
- [ ] `_far` 和完整圖同構圖，配件拿掉的地方已補完
- [ ] 所有 obj 疊回 `_far` 跟完整圖一致（位置零偏移）
- [ ] 鏡面球吊鏈有固定點；吊扇、喇叭網、鈸是正圓或正確的橢圓投影
- [ ] 霓虹每段分層，熄燈底圖一張
- [ ] 逐格張數達標（12／15／16），中間格是真的畫出來的
- [ ] `bg_base` 和 `bg_feature` 位置完全一致，只差燈色
- [ ] 畫面整體不過暗，中央比兩側暗

---

## 8. 程式端接手（我這邊做）

- 換 `static/assets/sprites/sushiBackground/bg_base.png`、`bg_feature.png`，並重新量 `bgProps.ts` 的網格配件位置。
- 新增配件驅動：鏡面球、吊扇、追光燈、霓虹追燈、喇叭振膜，全部對齊 `musicClock` 的拍子。強度分待機、中獎、大獎三級，大獎和免費遊戲轉場時全場齊動。
- 樂隊角換新逐格：`bandFrames.json` 重切，沿用 `BandAct.svelte`。
- 光斑、光束、殘影由程式疊加，各款不共用同一種特效。
- 驗收：桌機固定盤面一般速度＋快轉，跑 `check_jazz_background.mjs`，然後 build。
