"""Pixel Heist 第 1 批生圖單（12-24）：人物定稿修正 2 張＋風格合成樣張 12 張。

產生 proposals/PixelHeist像素金庫/PIXELHEIST_第1批生圖單.md。改這支腳本再重跑，不要手改產出的檔案。
依據：美術需求單 §1（畫風、色票）、§3–§5、§8；規格書 §4；第 0 批三張方向稿的收圖檢查（2026-12-24）。

規則：
- 每項只生 1 張，不出 a/b/c 候選。
- 底色一律純綠 #00ff00：這批沒有綠色物件，紫色和紅色邊光用洋紅底會被吃掉。
- 這批只有靜止圖。逐格（關鍵格＋中間格）等樣張點頭、鎖色票後，一次開齊。
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / 'proposals' / 'PixelHeist像素金庫' / 'PIXELHEIST_第1批生圖單.md'
SRC = 'E:\\stake\\wp\\apps\\PixelHeist像素金庫\\design\\source\\pixel-heist'

HK, LS, DM = 'hacker-direction-v1.png', 'locksmith-direction-v1.png', 'demolition-direction-v1.png'

STYLE = (
    '1980s neon heist caper in 16-bit pixel art, crisp hard-edged square pixels on one strict grid, every pixel the same '
    'size, limited palette of about 32 colours, key light from the top-left, a near-black outline, 3-4 shading steps per '
    'material, no anti-aliasing, no blur, no glow, no gradients. Big chunky readable shapes. No text, no letters, no numbers, no logos, no real currency, no '
    'real brands, no guns, no sparkles, no particles, no ground shadow.'
)
MATCH = ('Match the outline thickness, shading and colour mood of the attached reference sprites exactly: near-black '
         'outline, blue-grey steel, saturated purple, warm orange, bright cyan.')
RIM = ('A thin alarm-red rim light runs only along the RIGHT-hand edges of the figure, drawn INSIDE the near-black '
       'outline.')
NO_RIM = 'No coloured rim light on this object.'
KEY = ('Background: one flat pure green #00ff00 everywhere, edge to edge, no gradient and no noise. Do not use green '
       'anywhere in the object.')

ICON = ('Canvas 1254x1254. Draw it as a sprite on a 42x42 pixel grid, scaled up so that every art pixel is one crisp square '
        'block of the same size (about 25 screen pixels). One object only, centred, filling about 85% of the canvas width '
        'or height, straight-on front view.')
CELL = ('Canvas 1254x1254. Draw it as one wide tile on a 60x44 pixel grid, scaled up so that every art pixel is one crisp '
        'square block of the same size (about 19 screen pixels). The tile is a rectangle 60 wide by 44 tall (15:11), '
        'centred, about 1140 screen pixels wide, straight-on front view, with empty background above and below it.')
PLATE = ('The bottom part of the tile is one completely plain rectangular price plate, 52 wide by 14 tall art pixels, flat '
         'single colour with a thin border and nothing drawn on it: the game writes the amount there.')

VAULT = ('Object: a compact bank vault door, a little wider than tall, that fills the whole tile, seen straight from the front: a thick outer '
         'frame with a hinge on the left side, and in the upper part a round handwheel in the centre.')


# (代號, 名稱, 縮到幾點, 收圖後怎麼用, 參考圖, 提示詞各段)
PEOPLE = [
    ('LS-ref-v2', '開鎖高手定稿（重畫）', '160×160，站高 150', '取代第 0 批那張，之後所有動作都附這張', f'`batch0/{LS}`（認人）、`batch0/{HK}`、`batch0/{DM}`（比例和畫風）',
     [STYLE,
      'Redraw the adult male safecracker from the first attached image so that he belongs to the same cast as the other two '
      'attached characters.',
      'Keep from the first image: a slim adult man, a ribbed dark beanie, a knitted mask covering nose and mouth, sharp '
      'confident eyes, a zipped catsuit, black gloves, a cyan stethoscope round his neck, side view facing RIGHT, feet '
      'apart, nobody else in the picture.',
      'Change the proportions to match the other two characters: the head with the beanie is 30% of his total height (it was '
      '23%), the arms and legs are about one and a half times thicker, the hands and shoes are bigger and chunkier, the '
      'shoulders a little wider. He is still clearly the slimmest of the three, with long legs.',
      'Change the colours so he reads on a dark background: the catsuit is mid blue-grey steel (#4a5066 base, #6e7484 light '
      'planes, #b4bac8 on the shoulder and knee edges), not black. Add large flat cyan areas (#1a6a7a and #5ae0f0): a wide '
      'cyan chest strap with a lock-pick pouch, cyan knee pads, thick cyan glove cuffs and cyan shoe soles. The stethoscope is '
      'thick and clear, its big round silver chest piece held up in the hand that is nearer to the '
      'right edge of the picture, in front of his body.',
      'Canvas 1254x1254, one full-body figure, centred, feet on a line at 92% of the canvas height, the figure 84% of the '
      'canvas height, drawn 150 art pixels tall so each art pixel is about 7 screen pixels.',
      RIM,
      KEY]),
    ('DM-ref-v2', '爆破手定稿（只改邊光）', '160×160，站高 150', '同上', f'`batch0/{DM}`（以這張做圖片編輯）',
     ['Edit the attached image. Keep the character exactly the same: same face, same orange hard hat, goggles and mask, same '
      'curly hair, same jacket, tool belt with the orange detonator, knee pads and boots, same pose, same size and position, '
      'same pixel-art style.',
      'Change only two things. First, the light: remove the red rim light from the LEFT-hand edges (hat, hair, back sleeve, '
      'trouser leg, boot) and paint those edges in the normal colour of each material; put the same thin alarm-red rim light '
      'on the RIGHT-hand edges instead (hat brim, mask, front sleeve, front trouser leg, front boot), inside the near-black '
      'outline. Second, the background: ' + KEY[len('Background: '):],
      'No text, no glow, no ground shadow.']),
]

SYMBOLS = [
    ('B1-H1', 'H1 金條堆', '42×42', '疊在深紫底卡上（底卡由程式畫）',
     [ICON, 'Object: a pyramid stack of three thick gold bars, two below and one on top, each bar a chunky trapezoid block '
      'with a bright top face, a mid gold front face and a dark gold side. The bars are plain, with no stamp or writing.']),
    ('B1-L1', 'L1 圓形保險櫃轉盤', '42×42', '疊在深鋼灰底卡上；L2–L4 之後照這張換成方、三角、星形',
     [ICON, 'Object: one round combination dial from a safe: a thick blue-grey steel ring with short plain tick marks, and a '
      'big raised knurled round knob in the middle in dull red with one white pointer notch at the top. No clock hands and '
      'no digits: it must read as a safe dial, not as a watch or a clock, at 70 pixels wide.']),
    ('B1-W', 'W 面罩（Wild）', '42×42', '疊在亮紫底卡上；下緣的「WILD」由程式疊',
     [ICON.replace('One object only, centred, filling about 85% of the canvas width or height, ', 'One object only, centred left to right, '),
      'Object: an empty robber ski mask seen straight from the front, no person inside: a rounded dark charcoal knitted '
      'hood shape with a thick bright neon-purple (#e05aff) trim around the outer edge, two big slanted eye holes filled '
      'with solid bright yellow-white so they look lit from inside, and a cheeky zigzag stitched grin. Cute and mischievous, not scary. '
      'The mask sits in the upper 75% of the canvas; the lower 25% stays empty background, because the game adds a word '
      'there. The eyes are the brightest thing in the picture.']),
]

CELLS = [
    ('B1-V1', 'V 金庫：1–10×（鋼門）', '60×44', '盤面與 Hold & Spin 共用；金額由程式寫在牌上', None,
     [CELL, VAULT + ' This is the plain tier: blue-grey steel, four rivets, a simple dark three-spoke handwheel.', PLATE
      + ' The plate is pale steel.']),
    ('B1-V2', 'V 金庫：15–50×（金門）', '60×44', '同上', '`batch1/B1-V1.png`',
     [CELL, VAULT + ' Same door, same size, same frame, hinge and plate position as the attached steel vault, but this is the '
      'rich tier: polished gold metal, a thicker double frame, eight rivets and a big five-spoke gold handwheel with round '
      'knobs on the spoke ends.', PLATE + ' The plate is pale cream gold.']),
    ('B1-V3', 'V 金庫：100× 以上（鑽石鑲邊門）', '60×44', '同上', '`batch1/B1-V1.png`、`batch1/B1-V2.png`',
     [CELL, VAULT + ' Same door, same size, same frame, hinge and plate position as the attached vaults, but this is the top '
      'tier: deep purple metal with gold edges, a row of large square-cut pale blue diamonds set all around the frame, and '
      'instead of the handwheel one huge faceted diamond in a gold claw setting.', PLATE + ' The plate is white.']),
    ('B1-K', 'K 鑰匙', '60×44', 'Hold & Spin 特殊格；收來的金額寫在牌上', '`batch1/B1-V1.png`',
     [CELL, 'Object: a wide dark teal metal tile with a thin bright cyan border, and on its upper part one big chunky old-style '
      'key lying horizontally, bright cyan (#5ae0f0) with white highlights: a round ring handle on the left, a thick shaft, '
      'two big square teeth pointing down on the right.', PLATE + ' The plate is very dark teal.']),
    ('B1-D', 'D 炸藥', '60×44', 'Hold & Spin 特殊格；沒有金額', '`batch1/B1-V1.png`',
     [CELL, 'Object: a wide very dark charcoal metal tile with a thick orange border, and on it a bundle of three fat orange-red dynamite '
      'sticks standing upright, tied with a black strap, one short curled fuse on top with an unlit tip. The sticks fill most '
      'of the tile height. They must read as dynamite, not as candles. No flame.']),
    ('B1-A', 'A 警報', '60×44', 'Hold & Spin 特殊格；沒有金額', '`batch1/B1-V1.png`',
     [CELL, 'Object: a wide very dark red metal tile with a bright red border, and on it a squat round red alarm beacon: a '
      'glossy red glass dome with a lighter lamp shape inside, on a wide steel base with two bolts. The dome is wide and low. '
      'No light beams.']),
]

SCENE = [
    ('B1-lamp', '重轉計數燈（3 種狀態）', '每顆 20×20', '盤面上方排 3 顆；暗、亮、警報紅由程式切換', None,
     ['Canvas 1792x1024, three separate objects in one row with wide empty gaps, all exactly the same size and shape, each '
      'drawn on a 20x20 pixel grid and scaled up so every art pixel is one crisp square block of the same size (about 22 '
      'screen pixels).',
      'Object: a small round bank-vault indicator lamp in a square steel socket with four screws, straight-on front view. Left: '
      'switched off, dark blue-grey glass. Middle: switched on, bright warm yellow glass with a white highlight. Right: alarm '
      'state, bright red glass with a white highlight. The light is shown only by the glass colour; nothing outside the '
      'socket is lit.']),
    ('B1-frame', '盤框左上角（金庫門框）', '96×96 裡：邊條厚 14、角塊 24×24', '切角塊與可重複的橫條、直條；其他三角由程式鏡射', None,
     ['Canvas 1254x1254, drawn on a 96x96 pixel grid, every art pixel one crisp square block of the same size (about 13 screen '
      'pixels).',
      'Object: the TOP-LEFT corner of a rectangular bank vault door frame used as a game board frame, straight-on front view. '
      'A square corner block 24x24 art pixels with one big round bolt sits in the top-left corner of the canvas. From it one '
      'straight horizontal bar runs along the top to the RIGHT edge of the canvas, and one straight vertical bar runs down '
      'the left side to the BOTTOM edge. Both bars are exactly 14 art pixels thick: blue-grey steel, a thin gold line along '
      'the inner edge, one small rivet every 16 art pixels, the same pattern repeating so that a short piece can be tiled. '
      'The whole area inside the corner (bottom-right) is empty background. Slim and sturdy, no gears, no wheel, no cables.']),
    ('B1-bg-mg', '主遊戲背景：銀行大廳（夜）', '512×300（中間 480×270 是安全區）', '疊在盤面後看左右可見區；分層版之後另開', f'`batch0/{HK}`',
     ['Canvas 1792x1024, drawn on a 512x300 pixel grid, every art pixel one crisp square block of the same size (3.5 screen '
      'pixels). The scene fills the whole canvas, no key colour.',
      'Scene: the inside of a grand 1980s bank lobby at night, wide landscape view, no people. LEFT quarter: a marble teller '
      'counter with brass bars and a small brass desk lamp, and a security camera on a bracket high on the wall. RIGHT '
      'quarter: tall double entrance doors with glass panes showing a purple night city outside, and one neon sign above '
      'them made of a simple abstract diamond shape in neon purple and pink. MIDDLE half: only a plain dark indigo wall and '
      'plain floor with very low detail, because the game board covers it.',
      'Light: purple neon spill from the right, a little warm lamp light on the left. In the lower left area, behind where a '
      'character in dark clothes will stand, the wall and floor are plain mid-tone lilac-grey marble so that a dark figure '
      'stands out clearly. Deep indigo shadows, no pure black areas.']),
]

BATCH0_ROWS = [
    ('駭客', HK, '採用，不重生', '紫色剪影清楚，70 px 認得出來。背後那塊紫色看起來像捲起來的睡墊，下一批動作會讓她把它打開成筆電'),
    ('爆破手', DM, '採用，邊光改一次', '剪影最清楚。紅色邊光約八成畫在左邊，另外兩位在右邊，三人站在同一個場景會打架'),
    ('開鎖高手', LS, '重畫', '頭約佔身高 23%，另外兩位約 32–34%，不像同一組人。衣服接近全黑，在深色場景和 70 px 下會糊成一條'),
]


def prompt_of(parts, icon=True):
    return '\n\n'.join(([STYLE, MATCH] if icon else []) + parts)


def main():
    lines, w = [], None
    w = lines.append
    count = len(PEOPLE) + len(SYMBOLS) + len(CELLS) + len(SCENE)
    w('# Pixel Heist 像素金庫 — 第 1 批生圖單（人物定稿修正＋風格樣張）\n')
    w('2026-12-24 開單，交 Codex。由 `wp/apps/PixelHeist像素金庫/design/write_heist_batch1_sheet.py` 產生，**不要手改**（改腳本再重跑）。')
    w('依據：[美術需求單](PIXELHEIST_美術需求單.md) §1、§3–§5、§8，[規格書](SPEC.md) §4。\n')
    w('## 0. 第 0 批收圖結果\n')
    w('| 人物 | 檔案 | 結果 | 說明 |\n|---|---|---|---|')
    for row in BATCH0_ROWS:
        w(f'| {row[0]} | `{row[1]}` | {row[2]} | {row[3]} |')
    w('\n- 三張都是側面朝右，之後的動作照這個方向畫。')
    w('- 三張的像素格大小不同（每格約 9.5、10、7 px），底色是藍灰色，不是透明。藍灰底和開鎖高手的衣服太接近，去背會吃到衣服，所以這批一律改用純綠底。\n')
    w('## 1. 這批做什麼\n')
    w(f'- 共 **{count} 張**，每項只生 1 張，不用出候選。不合格的才單張重生，覆蓋同一個檔名。')
    w('- 全部是靜止圖，用來**定風格和色票**。收圖後 Claude 拼成 1920×1080 的真盤面給使用者看，點頭後鎖色票。')
    w('- 之後的人物動作、其餘獎圖、Hold & Spin 逐格、背景分層和介面，會連同中間格**一次開齊**。\n')
    w('## 2. 交件方式\n')
    w(f'- 存到 `{SRC}\\batch1\\`，檔名照每項代號，例如 `B1-H1.png`。')
    w('- 交原始輸出：不去背、不裁切、不縮放、不修圖。')
    w('- 底色一律純綠 `#00ff00`。不要用洋紅，紫色和紅色邊光會被吃掉。背景圖例外，要畫滿。')
    w(f'- 參考圖在 `{SRC}\\batch0\\`。獎圖、特殊格、介面和場景沒有另外註明的，都附 `{HK}` 和這批修好的 `DM-ref-v2.png`。')
    w('- **順序**：先生 `LS-ref-v2`、`DM-ref-v2`，再生 `B1-V1`。`B1-V2`、`B1-V3` 和 K、D、A 要附 `B1-V1` 當參考。其他不分先後。\n')
    w('## 3. 清單\n')
    w('| 代號 | 項目 | 縮到（點） | 收圖後怎麼用 |\n|---|---|---|---|')
    for code, title, size, use, *_ in PEOPLE + SYMBOLS + CELLS + SCENE:
        w(f'| `{code}` | {title} | {size} | {use} |')
    w('\n## 4. 提示詞（整段貼上，不要改寫）\n')
    default_ref = f'`batch0/{HK}`、`batch1/DM-ref-v2.png`'
    n = 0

    def block(code, title, refs, prompt):
        nonlocal n
        n += 1
        w(f'### 4-{n} {title}\n')
        w(f'**`{code}.png`**　參考圖：{refs}\n')
        w('```text\n' + prompt + '\n```\n')

    for code, title, _, _, refs, parts in PEOPLE:
        block(code, title, refs, prompt_of(parts, icon=False))
    for code, title, _, _, parts in SYMBOLS:
        block(code, title, default_ref, prompt_of(parts + [NO_RIM, KEY]))
    for code, title, _, _, refs, parts in CELLS:
        block(code, title, default_ref + (f'、{refs}' if refs else ''), prompt_of(parts + [NO_RIM, KEY]))
    for code, title, _, _, refs, parts in SCENE:
        tail = [] if code == 'B1-bg-mg' else [NO_RIM, KEY]
        block(code, title, refs or default_ref, prompt_of(parts + tail))

    w('## 5. 收圖驗收（Claude 用，不必交給 Codex）\n')
    w('1. **人物**：三人並排縮到 150 點高。開鎖高手的頭佔身高 28–32%，在深紫底和 70 px 下看得到手腳與聽診器。三人的紅色邊光都在右邊，爆破手除了邊光其他地方沒有變。')
    w('2. **獎圖**：70 px 下，轉盤不像手錶、炸藥不像蠟燭、面罩不像開鎖高手本人。W 是整盤最搶眼的一格。')
    w('3. **V 三個等級**：外框、鉸鏈、金額牌位置相同；只看灰階也分得出三級。')
    w('4. **金額牌**：52×14 點內沒有任何圖案，程式能寫下 1,000 倍等級的金額。')
    w('5. **特殊格**：V、K、D、A 縮小後，靠形狀和顏色都分得開。')
    w('6. **盤框**：邊條厚 14 點，橫直條能重複拼接，不會把盤面縮小。')
    w('7. **背景**：主要物件只在左右兩側；三位深色衣服的人物站在左下角都看得清楚。')
    w('8. 沒有文字、數字、品牌、真實貨幣、光暈和星星粒子。\n')
    w('## 6. 收圖後的步驟（Claude）\n')
    w('1. 去背、縮到點網格、統一像素大小。從第 0、1 批抽色，鎖成 `design/palette_heist.json` 32 色。')
    w('2. 拼 1920×1080 樣張：主遊戲和 Hold & Spin 各一張，三位人物輪流站左邊。另外出 1440×900 和 390×844 檢查可見區。')
    w('3. 遊戲目前每格是 64×42 點，要照美術需求單改成 64×48。V、K、D、A 用 60×44 的整格圖，其他獎圖維持 42×42。')
    w('4. 使用者點頭後，一次開齊其餘生圖單和中間格單。\n')
    w('## 7. 開下一張單之前要使用者決定的\n')
    w('這幾項不影響這一批：')
    w('- 要不要加 Mini／Minor／Major 固定獎。加的話，介面要多三塊獎牌。')
    w('- 下注列外觀，建議由程式畫成 80 年代銀行櫃台風。')
    w('- 轉輪效果版本和特效風格。')
    w('- 模式的中英文名稱。')
    OUT.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(OUT, count, 'images')


if __name__ == '__main__':
    main()
