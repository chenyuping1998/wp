"""Zombie Siege 第 1 批生圖單：第 0 批人物修改 5 張＋風格合成樣張 9 張。

產生 proposals/ZombieSiege殭屍圍城/ZOMBIESIEGE_第1批生圖單.md。改這支腳本再重跑，不要手改產出的檔案。
依據：美術需求單 §1（畫風、色票）、§3–§5、§8；第 0 批收圖檢查（2026-12-27）。

規則：
- 每項只生 1 張。這批只有靜止圖；逐格等樣張點頭、鎖色票後一次開齊。
- 底色：有綠色的（殭屍、W）用純洋紅，其他用純綠；背景畫滿。
"""
from pathlib import Path

from write_zombie_batch0_sheet import HERE, ROOT, STYLE

OUT = ROOT / 'proposals' / 'ZombieSiege殭屍圍城' / 'ZOMBIESIEGE_第1批生圖單.md'
SRC = HERE / 'source' / 'zombie-siege'
(SRC / 'batch1').mkdir(parents=True, exist_ok=True)

GREEN = ('Background: one flat pure green #00ff00 everywhere, edge to edge, no gradient and no noise. Do not use green '
         'anywhere in the object.')
MAGENTA = ('Background: one flat pure magenta #ff00ff everywhere, edge to edge, no gradient and no noise. Do not use magenta, '
           'pink or purple anywhere in the object except the dark outline.')

# ---- A. 修改（圖片編輯，不重畫） ----
KEEP = ('Edit the attached image. Keep everything that is not listed below exactly the same: same face shape, same pose, same '
        'body, same size and position on the canvas, same square pixel size, same outline, same light and orange rim light, '
        'same flat background colour. Change only the following.')
PLAIN = 'No text, no logos, no brand marks, no glow, no ground shadow.'
EYE = ('Each eye has a clear dark pupil, a block about 2 art pixels wide and 2 to 3 tall, fully inside the white of the eye with white '
       'visible on both sides of it, looking RIGHT.')

EDITS = [
    ('SH-ref-v2', '退休警長：補瞳孔', '`batch0/SH-direction.png`',
     [KEEP, 'The eye: it is blank white now. Keep the same heavy, half-closed, unimpressed eyelid and white eyebrow. ' + EYE, PLAIN]),
    ('CH-ref-v2', '啦啦隊長：瞳孔、鞋子', '`batch0/CH-direction.png`',
     [KEEP, '1. The eye: ' + EYE,
      '2. The shoes: remove the curved pink mark from the side of both shoes. The sides are plain white. Keep the pink soles '
      'and white laces.', PLAIN]),
    ('CR-ref-v2', '外送員：瞳孔、鞋子', '`batch0/CR-direction.png`',
     [KEEP, '1. The eyes: ' + EYE + ' He still looks wide-eyed and nervous.',
      '2. The shoes: remove all diagonal stripes from the sides of both shoes. The sides are one plain grey panel. Keep the '
      'white toes, soles and laces.', PLAIN]),
    ('ZO-ref-v2', '殭屍上班族：換裝', '`batch0/ZO-direction.png`',
     [KEEP,
      '1. Remove the suit jacket completely. He wears a teal (#1f7a7a) knitted sleeveless sweater vest with a simple zigzag '
      'band across the chest, over a white long-sleeved shirt with rumpled sleeves and one small tear at the elbow. The '
      'torn bottom edge of the vest hangs a little loose.',
      '2. Remove the red tie completely. Instead he wears an orange lanyard round his neck with one blank white ID card that '
      'swings out behind his shoulder to the right.',
      '3. The trousers are sand-coloured (#a8743a), with one small tear at the knee.',
      '4. Both feet wear the same brown shoe. No sock foot.',
      '5. The square glasses sit properly on the nose in front of both eyes, only slightly crooked, thin dark frame, the eyes visible through '
      'them.',
      'Keep the green face, the messy hair with the tuft, the reaching arms and the open brown briefcase.', PLAIN]),
    ('ZJ-ref-v2', '殭屍慢跑者：拿掉三條線', '`batch0/ZJ-direction.png`',
     [KEEP,
      '1. Remove every parallel stripe from the whole figure: headband, sleeves, trousers, socks and shoes.',
      '2. The headband is one plain solid blue.',
      '3. The track jacket is made of big plain colour blocks: cream body, solid blue shoulders and collar, one single wide '
      'orange band around the upper arm, plain cream lower sleeves.',
      '4. The trousers are plain solid blue with no side stripe, with the same tear and the same rolled-up leg.',
      '5. The socks are plain white. The shoes are plain blue with cream soles and nothing on the sides, one lace still undone.',
      'Keep the green face, the ginger hair, the orange headphones with the wire, the water bottle and the pose.', PLAIN]),
]

# ---- B. 風格樣張 ----
MATCH = ('Match the attached character sprites exactly in outline thickness, shading, saturation and light direction, so it '
         'clearly belongs to the same game.')
OBJ_STYLE = STYLE.replace('Original character design, an adult, not based on', 'Original design, no person in the picture, not based on')
LIGHT = 'Light: the key light comes from the top-left. No coloured rim light on this object.'
ICON = ('Canvas 1254x1254. Draw it as a sprite on a 42x42 pixel grid, scaled up so that every art pixel is one crisp square '
        'block of the same size (about 25 screen pixels). One object only, centred, filling about 85% of the canvas width or '
        'height.')
CELL = ('Canvas 1254x1254. Draw it on a 60x44 pixel grid, scaled up so that every art pixel is one crisp square block of the '
        'same size (about 19 screen pixels). The drawing area is a rectangle 60 wide by 44 tall (15:11), about 1140 screen '
        'pixels wide and 836 tall, centred, with empty background above and below it.')
BUST = ('Shown from the waist up only: the flat cut at the waist lies exactly on the bottom edge of the drawing area, and the hair '
        'or hat nearly touches its top edge. The head is big, about half of the drawing height, so the face reads at 70 '
        'pixels wide. The arms stay inside the drawing area.')

SAMPLES = [
    ('B1-Z', 'Z 殭屍上班族（盤面用）', '60×44', '第 2–5 輪的擋線符號；看縮小後夠不夠顯眼', '`batch1/ZO-ref-v2.png`',
     [STYLE, MATCH, CELL,
      'Object: the exact zombie from the attached image, same face, hair, glasses, teal vest and lanyard, side view facing LEFT, '
      'both arms reaching out to the LEFT, bent at the elbows so they fit. Leave out the briefcase.',
      BUST, 'Light: the key light comes from the top-left, a thin dawn-orange rim light on the right-hand edges.', MAGENTA]),
    ('B1-SV', 'SV 倖存者警長（盤面用）', '60×44', '第 1 輪的倖存者；看能不能一眼跟殭屍分開', '`batch1/SH-ref-v2.png`',
     [STYLE, MATCH, CELL,
      'Object: the exact sheriff from the attached image, same face, hat, moustache, vest and star, side view facing RIGHT, '
      'the toy-like revolver held in front of his chest pointing RIGHT.',
      BUST, 'Light: the key light comes from the top-left, a thin dawn-orange rim light on the right-hand edges.', GREEN]),
    ('B1-W', 'W 被射倒的殭屍（Wild）', '60×44', '準星先畫金色，粉、黃兩色由程式換色；下緣留給倍率徽章', '`batch1/ZO-ref-v2.png`',
     [STYLE, MATCH, CELL,
      'Object: one wide rectangular tile that fills the whole drawing area, straight-on front view: a deep green (#2e4a1e) '
      'panel with a thick bright lime (#a6d24a) border. In the upper 70% of the panel the head of the attached zombie, seen from the front, is '
      'knocked out in a funny cartoon way: both eyes are simple X shapes, the tongue hangs out sideways, the glasses are askew. '
      'Around the head sits one bold round golden (#ffd23a) target ring with four short bars pointing inwards, '
      'like a fairground shooting target; the ring frames the face and does not cover it.',
      'The bottom 30% of the panel inside the border is one completely plain dark green band with nothing on it: the game '
      'writes there. This is the brightest, most eye-catching tile of the set.', LIGHT, MAGENTA]),
    ('B1-H1', 'H1 霰彈槍', '42×42', '疊在程式畫的底卡上', '`batch1/SH-ref-v2.png`',
     [OBJ_STYLE, MATCH, ICON,
      'Object: one chunky, toy-like cartoon pump shotgun, lying diagonally from the bottom left to the top right, much '
      'shorter and fatter than a real one: a bright orange-brown wooden stock and pump handle, a thick blue-grey steel '
      'barrel with a wide round mouth, one gold band. Simple shapes, no realistic detail, no smoke.', LIGHT, GREEN]),
    ('B1-L1', 'L1 汽水罐', '42×42', '其餘低獎之後照這張的完成度畫', '`batch1/SH-ref-v2.png`',
     [OBJ_STYLE, MATCH, ICON,
      'Object: one fat short soda can standing upright, seen slightly from above so the oval steel lid and pull tab show. '
      'Dull steel-blue body with one wide plain cream band and one small dent. No fruit, no letters, no brand. '
      'Calmer and less saturated than the characters, because it is a low-value symbol.', LIGHT, GREEN]),
    ('B1-S', 'S 信號彈（Scatter）', '42×42', '火光是固定形狀，不加光暈', '`batch1/SH-ref-v2.png`',
     [OBJ_STYLE, MATCH, ICON,
      'Object: one hand-held emergency flare standing slightly tilted: a thick bright red stick with a cream band and a dark '
      'grey grip, and at its top one large solid flame, about half of the object height, in three flat hard-edged layers: red outside, orange in '
      'the middle, pale yellow in the core. It must read as a burning flare, not as dynamite, a candle or a torch. No '
      'sparks and no glow around the flame.', LIGHT, GREEN]),
    ('B1-dawn', '天亮計燈泡（3 種狀態）', '每顆 20×20', '盤面上方排 10 顆，由程式切換', '`batch1/SH-ref-v2.png`',
     [OBJ_STYLE, MATCH,
      'Canvas 1792x1024, three separate objects in one row with wide empty gaps, all exactly the same size and shape, each '
      'drawn on a 20x20 pixel grid and scaled up so every art pixel is one crisp square block of the same size (about 22 '
      'screen pixels).',
      'Object: a chunky round outdoor light bulb hanging straight down from a dark grey socket, as on a rooftop string of '
      'lights, front view. Left: switched off, dark purple-grey glass. Middle: switched on, warm yellow glass with a cream '
      'highlight. Right: dawn state, bright orange glass with a pale yellow half sun shape inside. The light is shown only '
      'by the glass colour; nothing outside the bulb is lit.', LIGHT, GREEN]),
    ('B1-frame', '盤框左上角（超市貨架）', '96×96 裡：邊條厚 14、角塊 24×24', '切成角塊和可重複的邊條，其他三角由程式鏡射', '`batch1/SH-ref-v2.png`',
     [OBJ_STYLE, MATCH,
      'Canvas 1254x1254, drawn on a 96x96 pixel grid, every art pixel one crisp square block of the same size (about 13 '
      'screen pixels).',
      'Object: the TOP-LEFT corner of a rectangular game board frame built from supermarket shelving, straight-on front view. '
      'A square corner block 24x24 art pixels, wrapped in crossed strips of tan packing tape, sits in the top-left corner of the canvas. From it one '
      'straight horizontal bar runs along the top to the RIGHT edge of the canvas, and one straight vertical bar runs down '
      'the left side to the BOTTOM edge. Both bars are exactly 14 art pixels thick: blue-grey steel shelf rail with a thin '
      'cream line along the inner edge and one small dark slot every 16 art pixels, the same pattern repeating so that a short piece '
      'can be tiled. On the horizontal bar hangs one single small blank cream price tag that stays inside the bar thickness.',
      'The whole area inside the corner (bottom-right) is empty background.', LIGHT, GREEN]),
    ('B1-bg-mg', '主遊戲背景：黃昏的超市屋頂', '512×300（中間 480×270 是安全區）', '疊在盤面後看左右可見區；分層版之後另開', '`batch1/SH-ref-v2.png`、`batch1/ZO-ref-v2.png`',
     [STYLE.replace('Original character design, an adult, not based on', 'Original scene, not based on'),
      'Use the attached characters only for pixel style and colour mood. Do not draw any person or zombie.',
      'Canvas 1792x1024, drawn on a 512x300 pixel grid, every art pixel one crisp square block of the same size (3.5 screen '
      'pixels). The scene fills the whole canvas, no key colour. Dithering is allowed in the sky only.',
      'Scene: the flat roof of a supermarket at dusk during a comic zombie outbreak, wide landscape view. LEFT quarter: a big '
      'wooden water tower on steel legs, and beside it a barricade of tipped shopping trolleys and cardboard boxes. RIGHT '
      'quarter: a tall rooftop sign frame holding one large neon shape of a shopping trolley, half of its tubes unlit, a '
      'washing line with one pale bed sheet, and far behind it a few city blocks with thin smoke columns. MIDDLE half: only plain dusk sky '
      'above and plain concrete roof below with very low detail, because the game board covers it.',
      'Light: a warm orange dusk band low on the horizon, purple sky above it. Overall mid-tone brightness with clear '
      'detail, not a dark picture, no large near-black areas. In the lower left, where a character will stand, the roof is plain '
      'mid-tone lilac-grey concrete with nothing on it. The bottom 15% across the whole width is plain concrete, because buttons '
      'sit on top of it.']),
]

RESULTS = [
    ('退休警長', '小修', '眼睛只有眼白'),
    ('啦啦隊長', '小修', '鞋側的勾形像運動品牌標誌；瞳孔貼邊。體格和臉型保留'),
    ('外送員', '小修', '鞋側有三條斜線；瞳孔貼邊'),
    ('殭屍上班族', '換裝', '西裝＋紅領帶＋少一隻鞋，太像知名殭屍遊戲的角色'),
    ('殭屍超市店員', '採用', '不用改，之後的動作都附 `batch0/ZC-direction.png`'),
    ('殭屍慢跑者', '改衣服', '三條線像運動品牌商標'),
]


def main():
    out = []
    w = out.append
    n = len(EDITS) + len(SAMPLES)
    w('# Zombie Siege 殭屍圍城 — 第 1 批生圖單（人物修改＋風格樣張）\n')
    w('2026-12-27 開單，交 Codex。由 `wp/apps/ZombieSiege殭屍圍城/design/write_zombie_batch1_sheet.py` 產生，**不要手改**（改腳本再重跑）。')
    w('依據：[美術需求單](ZOMBIESIEGE_美術需求單.md) §1–§5、§8，[規格書](SPEC.md)。\n')
    w('## 0. 第 0 批收圖結果（使用者已確認造型）\n')
    w('| 人物 | 結果 | 說明 |\n|---|---|---|')
    for r in RESULTS:
        w('| ' + ' | '.join(r) + ' |')
    w('\n## 1. 這批做什麼\n')
    w(f'- 共 **{n} 張**：A 段修改 {len(EDITS)} 張、B 段風格樣張 {len(SAMPLES)} 張。每項只生 1 張，不出候選。')
    w('- 全部是靜止圖。收圖後 Claude 拼成 1920×1080 的真盤面給使用者看，點頭後鎖 32 色色票，再把其餘的圖連同中間格一次開齊。\n')
    w('## 2. 交件方式\n')
    w(f'- 存到 `{SRC}\\batch1\\`，檔名照代號，例如 `ZO-ref-v2.png`。附圖路徑從 `{SRC}\\` 算起。')
    w('- **A 段用圖片編輯**，以附圖為底，只改列出的地方。整個人被重畫就算不合格。')
    w('- 交原始輸出：不去背、不裁切、不縮放、不修圖。不合格的單張重生，覆蓋同一個檔名。')
    w('- **底色**照提示詞：有綠色的（殭屍、`B1-Z`、`B1-W`）用純洋紅 `#ff00ff`，其他用純綠 `#00ff00`，背景畫滿。')
    w('- **順序**：先做完 A 段。B 段要附改好的 `SH-ref-v2`、`ZO-ref-v2`。\n')
    w('## 3. 清單\n')
    w('| 代號 | 項目 | 縮到（點） | 收圖後怎麼用 |\n|---|---|---|---|')
    for code, title, *_ in EDITS:
        w(f'| `{code}` | {title} | 站高 150 | 定稿，之後所有動作都附這張 |')
    for code, title, size, use, *_ in SAMPLES:
        w(f'| `{code}` | {title} | {size} | {use} |')

    def block(k, code, title, refs, parts):
        w(f'### {k} {title}\n')
        w(f'**`{code}.png`**　附圖：{refs}\n')
        w('```text\n' + '\n\n'.join(parts) + '\n```\n')

    w('\n## A. 人物修改（整段貼上，不要改寫）\n')
    for i, (code, title, refs, parts) in enumerate(EDITS, 1):
        block(f'A-{i}', code, title, refs + '（以這張做圖片編輯）', parts)
    w('## B. 風格樣張（整段貼上，不要改寫）\n')
    for i, (code, title, _, _, refs, parts) in enumerate(SAMPLES, 1):
        block(f'B-{i}', code, title, refs, parts)
    w('## 4. 收圖驗收（Claude 用，不必交給 Codex）\n')
    w('1. **A 段**：跟第 0 批疊圖比對，除了列出的地方，其他部位沒有移動或變樣。全身沒有平行條紋、勾形或品牌標誌。')
    w('2. **盤面**：70 px 下，Z、SV、W 三種一眼分得開；亮度由低到高是低獎、高獎、Z、S、W。')
    w('3. **W**：下緣 30% 完全留白，放得下 x10 徽章；準星換成粉、黃後還是清楚。')
    w('4. **S** 不像炸藥或蠟燭；**H1** 是玩具比例，不像真槍。')
    w('5. **盤框**：邊條厚 14 點，花紋能重複拼接。')
    w('6. **背景**：主要物件只在左右兩側，整體不會太暗；三位倖存者站左下角都看得清楚；第五版下注列的白字壓得住。')
    w('7. 沒有文字、數字、品牌、血、光暈和星星粒子。')
    OUT.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(OUT, n, 'images')


if __name__ == '__main__':
    main()
