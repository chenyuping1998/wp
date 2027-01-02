"""產生第 1 批生圖單與像素大小參考圖。 python design/write_batch1_sheet.py"""
import re, sys, tempfile
from pathlib import Path
from PIL import Image
D = Path(__file__).resolve().parent
PROP = D.parents[3] / 'proposals' / 'BrickHogs三隻小豬'
if not PROP.exists(): PROP = Path('E:/stake/proposals/BrickHogs三隻小豬')
STYLE = re.search(r'### 1-3.*?```text\n(.*?)\n```', (PROP / 'BRICKHOGS_美術需求單.md').read_text('utf8'), re.S).group(1)
SRC = D / 'source' / 'batch-00'
i = Image.open(SRC / 'B3-brick-house.png').convert('RGB')
sys.path.insert(0, str(D / 'cels'))
sys.argv = ['x', tempfile.mkdtemp()]
import pig_batch0 as P
h = P.res['B3-brick-house'][1]
ref = Image.new('RGB', (1254, 1254), (0, 255, 0)); u = P.up(h, 20); ref.paste(u, ((1254 - u.width) // 2, (1254 - u.height) // 2), u); ref.save(SRC / 'ref_pixelsize.png')

GREEN = 'Background: one flat pure green #00ff00 everywhere, edge to edge, no gradient and no noise. Do not use that pure green anywhere in the subject.'
MAG = GREEN.replace('pure green #00ff00', 'pure magenta #ff00ff').replace('that pure green', 'that magenta')
TWO = 'Two drawings are attached. `P3-mason.png` shows the material, outline, paper rim and light to match. `ref_pixelsize.png` shows only how BIG the pixels must be: every art pixel is one 20x20 square block. Do not draw that pig or that house.'
SMALL = 'Canvas 1254x1254. The object is a small sprite, at most 42 art pixels wide and 42 tall, and every art pixel is a 20x20 screen pixel block on one grid. One object only, centred, with empty background of at least 16% of the canvas on every side. No detail smaller than 2x2 art pixels, except the outline, the paper rim and highlights. No card, no plate and no frame behind it.'
A2 = '`batch-00/P3-mason.png`、`batch-00/ref_pixelsize.png`'
ITEMS = [
 ('S1-H1', 'H1 滾湯大鍋', '42×42', A2, '鍋、蓋、湯勺是三件；鍋蓋和鍋身之間看得到縫', TWO,
  'Object: a fat round iron cauldron on three stubby legs, three-quarter view from slightly above, full of thick orange soup with two big vegetable chunks. Two ring handles stand clear of the sides. A round iron lid leans open at the back, and a long wooden ladle sticks out to the upper right. Cauldron, lid, ladle and soup surface are separate shapes, because the lid will jump and the ladle will stir. Rich and important: this is the highest paying symbol.', SMALL, GREEN),
 ('S1-L1', 'L1 橡果', '42×42', A2, '殼帽和果身是兩件；明顯比 H1 低調', TWO,
  'Object: one plump acorn standing upright and leaning slightly, a dark brown scaly cap with a short stem, a smooth golden-brown nut below. Cap and nut are separate shapes with a clear line between them, because the cap will pop off and spin. Plain and quiet: this is a low-value symbol.', SMALL, GREEN),
 ('S1-S', 'S 立體書', '42×42', A2, '一眼看得出是打開的立體書；小房子不能太細', TWO,
  'Object: an open pop-up storybook seen from the front and slightly above, thick dark red covers, cream pages, and one simple little paper house with a red roof standing up from the middle fold. Left cover, right cover, pages and the pop-up house are separate shapes, because the book will open and shut. No writing on the pages, only two or three plain thick tan bars. It must stand out as the special symbol.', SMALL, GREEN),
 ('S1-W2', '大野狼吸氣（同比例重畫）', '高 132', '`batch-00/W1-wolf-idle.png`、`batch-00/W2-wolf-inhale.png`', '頭、腳、短褲跟 W1 一樣大；腳跟離地', 'Two drawings of the same wolf are attached. `W1-wolf-idle.png` is the master: copy its exact size of head, muzzle, ears, hands, shorts, feet and its pixel size. `W2-wolf-inhale.png` shows the swollen chest and cheeks to use.',
  'The wolf from `W1-wolf-idle.png`, facing LEFT, at the peak of a huge breath in. The head, hands, feet and shorts are exactly as large as in W1 and the feet stand on the same line. Only the chest and cheeks are swollen like a balloon, pushing the head up and back. Heels clearly off the ground, standing on tiptoe, ears pinned back, both arms held out away from the body, tail straight out behind.', 'Canvas 1254x1254. Whole figure visible with at least 8% empty background on every side.', GREEN),
 ('S1-frame', '盤框左上角', '96×96', '`batch-00/P3-mason.png`', '邊條粗細一致、縫線間距一致，可以重複接', 'The attached drawing shows the material, outline and light to match. Do not draw that pig.',
  'Object: the TOP-LEFT corner of a rectangular game board frame that looks like the cover of an old cloth-bound storybook, straight-on front view. A triangular brass corner cap with one round rivet covers the corner. From it one straight brick-red cloth bar runs along the top to the right edge of the canvas and one runs down the left side to the bottom edge. Both bars are exactly 12 art pixels thick, with one evenly spaced cream stitch line along the middle and a thin cream paper edge on the inside. The bars are perfectly straight and repeat cleanly.', 'Canvas 1254x1254, art pixels are 13x13 screen pixel blocks on one grid. The corner cap touches neither the top nor the left canvas edge: leave 6 art pixels of background outside the frame. Everything inside the frame is background.', GREEN),
 ('S1-bg-main', '主遊戲背景底圖', '512×300', '`batch-00/P3-mason.png`', '中央低細節；兩側草地平台高度對；樹冠和葉片要留空', 'The attached drawing shows the outline, paper layers and light to match. Do not draw that pig.',
  'Scene: a sunny pop-up storybook countryside made of stacked paper-cut layers, wide view. Blue sky with two or three flat clouds, pale paper hills far away, darker green hills nearer. Each layer has a thin cream paper edge. LEFT 18% of the width: a thick bare apple tree trunk with two short branches and NO leaves, and a short piece of white picket fence behind it. RIGHT 26% of the width: a cream stone windmill tower at the far right edge, with a blue window, a door and a round wooden hub, and NO sails. On both sides the flat grass where characters will stand begins at 62% of the height from the top and stays clear and even from there down. The middle 56% of the width is hidden by the game board: only sky and very simple hills there, no objects. The bottom 15% is plain darker grass for the buttons. Calm, clear colours, a little quieter than the characters.', 'Canvas 1792x1024, art pixels are about 3.5 screen pixels. Full picture to every edge, no border, no characters, no animals.', None),
 ('S1-bg-parts', '背景的可動物件', '樹冠約 104×92；葉片約 76×76；雲約 60×22；草叢約 40×18', '`batch-01/S1-bg-main.png`', '4 件分開不相碰；葉片是正十字、四片一樣', 'The attached picture is the scene these parts belong to. Match its pixel size, outline, paper edge and light. Do not draw the scene.',
  'Four separate loose parts, far apart, none touching: (1) top left, a full round apple tree crown made of three big leaf clumps with five red apples; (2) top right, a windmill sail wheel seen straight from the front, four identical cream canvas sails with a brown wooden lattice in a perfect upright cross, round red hub in the exact centre; (3) bottom left, one flat paper cloud; (4) bottom right, one clump of tall grass.', 'Canvas 1536x1024, art pixels are 6x6 screen pixel blocks. Every part complete, with empty background all around it.', MAG),
]
o = ['''# Brick Hogs 三隻小豬 — 第 1 批生圖單（風格樣張）

2027-01-02 開單，交 Codex。由 `wp/apps/BrickHogs三隻小豬/design/write_batch1_sheet.py` 產生，**不要手改**。
依據：[美術需求單](BRICKHOGS_美術需求單.md) §0、§1、§5、§6。第 0 批收圖結果見該單 §7。

## 1. 這批做什麼
- 共 **7 張**，每項 1 張，全部是靜止圖。
- 收圖後 Claude 自己檢查，合格就鎖色票，再把其餘的關鍵格和中間格一次開齊。

## 2. ⭐ 要做成方便製作動態的形式
- 會動的部件是獨立的一件，有自己的外框線：鍋蓋、湯勺、殼帽、書封、樹冠、葉片。
- 主體輪廓外留動作空間，不碰畫布邊。底卡由程式畫，圖裡不要有卡片。
- 背景拿掉會動的物件，那個位置的天空和山丘要畫完整；物件另外一張交。
- 光從左上方來。不畫影子、光暈、灰塵和風。
- **像素要夠大**：獎圖一律每點 20×20 px，大小照 `ref_pixelsize.png`。
- **紙邊畫在外框線外面**，跟小豬、草屋、木屋一樣；不要像磚屋那樣外面再包一圈黑線。

## 3. 交件方式
- 存到 `E:\\stake\\wp\\apps\\BrickHogs三隻小豬\\design\\source\\batch-01\\`，檔名照代號。
- 附圖路徑從 `E:\\stake\\wp\\apps\\BrickHogs三隻小豬\\design\\source\\` 算起。
- 交原始輸出：不去背、不裁切、不縮放、不修圖。不合格就整張重生，覆蓋同一個檔名。
- **順序**：`S1-bg-main` 做完，再做 `S1-bg-parts`。其他可以同時做。

## 4. 清單

| 代號 | 項目 | 縮到（點） | 附圖 | 收圖時特別看 |
|---|---|---|---|---|''']
o += [f'| `{c}` | {n} | {z} | {a} | {k} |' for c, n, z, a, k, *_ in ITEMS]
o += ['\n## 5. 提示詞（整段貼上，不要改寫）']
style = STYLE.replace('a thin cream paper rim just inside the outline like die-cut card', 'a thin cream paper rim just OUTSIDE the dark outline like a die-cut sticker, with no second outline around it')
assert style != STYLE or 'OUTSIDE' in STYLE
for q, (c, n, z, a, k, att, obj, canvas, bg) in enumerate(ITEMS, 1):
    st = style
    if 'bg-main' in c: st = st.replace('generous empty space around the silhouette', 'clear space around each shape').replace('limbs stand clear of the body, joints slightly bent, ', '')
    o.append(f'\n### 5-{q} {n}\n\n**`{c}.png`**　附圖：{a}\n\n```text\n' + '\n\n'.join(x for x in (st, att, obj, canvas, bg) if x) + '\n```')
(PROP / 'BRICKHOGS_第1批生圖單.md').write_text('\n'.join(o) + '\n', 'utf8', newline='\n')
print(len(ITEMS), 'items')
