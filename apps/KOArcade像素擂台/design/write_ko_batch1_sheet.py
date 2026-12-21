"""Write proposals/KOArcade像素擂台/KOARCADE_第1批生圖單.md (batch 1 = style sample, 美術需求單 §9).

Batch 1 is still images only: H1, L1, S, the three WILD tiles, a ring-frame corner, the health bar and the MG
night-market rooftop scene. Claude composites them on a real 1920x1080 board; after the user approves, the
palette (design/palette_koarcade.json) is locked and batch 2 (fighter key frames) opens.
Every prompt is written out in full so it can be pasted as is. Edit this script, not the .md.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / 'proposals' / 'KOArcade像素擂台' / 'KOARCADE_第1批生圖單.md'

REFS = ['drunken-master-c.png', 'wrestler-c.png', 'boxing-robot-c.png', 'mecha-boss-c.png']

STYLE = (
    "1990s arcade fighting game 16-bit pixel art, crisp hard-edged square pixels on a strict grid, every pixel "
    "the same size, limited palette of about 32 colours, key light from the top-left with pink and cyan neon rim "
    "light drawn INSIDE a dark purple-black outline (never a glow outside the outline), 3-4 shading steps per "
    "material, no anti-aliasing, no blur, no glow, no gradients except dithering in the sky, no text and no numbers unless the object below asks for "
    "letters. "
    "Big chunky readable shapes. Match the palette, outline thickness and shading of the attached reference "
    "sprites exactly: deep purple-black outline, saturated hot pink, bright cyan, red-orange, crimson, warm skin "
    "tones, purple-grey steel."
)

KEY_GREEN = ("Background: transparent. If transparency is not possible, one flat pure green #00ff00 everywhere "
             "(not magenta: pink is in the palette).")
KEY_MAGENTA = ("Background: transparent. If transparency is not possible, one flat pure magenta #ff00ff "
               "everywhere (not green: this item contains green).")


def grid(w, h, fill='about 80% of the canvas'):
    return (f"Draw it as a sprite on a {w}x{h} pixel grid, scaled up so that every art pixel is one crisp square "
            f"block of the same size; the object fills {fill}, centred, straight-on front view, one object only.")


ITEMS = [
    # code, title, canvas (art px), what Claude does with it, object paragraph, key, grid override
    ('B1-H1', 'H1 冠軍金腰帶', '42×42', '縮到 42×42，疊在金色底卡上',
     "Object: a professional wrestling champion's belt seen from the front, lying flat in a gentle U curve: a big "
     "oval gold centre plate with a raised rim and one large round crimson gem in the middle, two smaller gold side "
     "plates, a thick black leather strap with gold stitching. No words or letters on the plate. It must read as "
     "a belt, not a buckle or a crown, at 70 pixels wide.",
     KEY_GREEN, grid(42, 42)),
    ('B1-L1', 'L1 紅色街機按鈕 ★', '42×42', '縮到 42×42，疊在深灰按鈕座底卡上；L2–L4 之後照這張換形狀換色',
     "Object: one round arcade cabinet push button seen slightly from above: a glossy red-orange convex cap with a "
     "five-pointed star shape raised on the cap (the star is lighter red), a short black plastic collar, sitting "
     "in a square dark purple-grey metal base plate with four small screws in the corners. Toy-like and chunky.",
     KEY_GREEN, grid(42, 42)),
    ('B1-S', 'S 擂台鈴（Scatter）', '42×42', '縮到 42×42，疊在深靛底卡上',
     "Object: a brass boxing ring bell mounted on a small dark indigo wooden plaque: a wide shallow brass bell dome "
     "facing the viewer, a short brass striker hammer on a lever at the right side, two bolts on the plaque. It "
     "must not look like an alarm clock (no legs, no clock face, no twin bells on top).",
     KEY_GREEN, grid(42, 42)),
    ('B1-W-master', 'WILD 地磚：醉拳老伯', '64×42', '縮到 64×42，四邊要能無縫拼接（Claude 檢查左右、上下邊）',
     "Object: one rectangular floor tile, wider than tall (3 to 2): worn "
     "red-orange wooden floor boards running horizontally, a jagged crack through the middle, a dark spilled rice "
     "wine splash stain, and the big chunky letters K O in cream white with a dark outline stamped across the "
     "centre. The boards continue across every edge so the tile repeats seamlessly in a grid.",
     KEY_GREEN, "Draw it on a 64x42 pixel grid, scaled up so every art pixel is one crisp square block of the same "
                "size; the tile is a 3:2 rectangle touching the left and right edges of the canvas, centred vertically, "
                "straight-on top-down view, nothing above or below it."),
    ('B1-W-wrestler', 'WILD 地磚：摔角少女', '64×42', '同上',
     "Object: one rectangular floor tile, wider than tall (3 to 2): a padded "
     "wrestling ring mat in cream canvas with a hot pink border stripe along the top and bottom edges, a dented "
     "impact crater in the middle with radiating fold lines, and the big chunky letters K O in hot pink with a "
     "dark outline across the centre. The mat and stripes continue across the edges so the tile repeats "
     "seamlessly.",
     KEY_GREEN, "Draw it on a 64x42 pixel grid, scaled up so every art pixel is one crisp square block of the same "
                "size; the tile is a 3:2 rectangle touching the left and right edges of the canvas, centred vertically, "
                "straight-on top-down view, nothing above or below it."),
    ('B1-W-robot', 'WILD 地磚：拳擊機器人', '64×42', '同上',
     "Object: one rectangular floor tile, wider than tall (3 to 2): a dark teal "
     "metal circuit board plate with bright cyan circuit traces and small square solder pads, four rivets, a "
     "scorched dent in the middle, and the big chunky letters K O in bright cyan with a dark outline across the "
     "centre. The traces run off every edge so the tile repeats seamlessly.",
     KEY_GREEN, "Draw it on a 64x42 pixel grid, scaled up so every art pixel is one crisp square block of the same "
                "size; the tile is a 3:2 rectangle touching the left and right edges of the canvas, centred vertically, "
                "straight-on top-down view, nothing above or below it."),
    ('B1-frame', '盤框：擂台角柱＋擂台繩', '角柱 48×48、繩段 32 點', '切出左上角柱與一段可平鋪的橫繩、直繩；其他三角由程式鏡射',
     "Object: the TOP-LEFT corner of a boxing ring seen straight from the front, as a game board frame piece: a "
     "square steel corner post with a padded crimson corner cushion and a steel cap, and three thick ring ropes "
     "(top red, middle cream white, bottom blue) running from the post straight to the RIGHT edge of the canvas, "
     "plus the same three ropes running straight DOWN to the bottom edge. Ropes are perfectly straight and "
     "horizontal or vertical, each rope 3-4 art pixels thick with a highlight line, so a short piece can repeat. "
     "The inside of the corner (bottom-right area) is empty background.",
     KEY_GREEN, "Draw it on a 96x96 pixel grid (the corner post is 48x48 of that), scaled up so every art pixel is "
                "one crisp square block of the same size."),
    ('B1-hp', '血條（外框＋填色條）', '360×28', '切出外框、綠黃紅三段填色條、白色殘影條，長度由程式裁',
     "Object: parts of an arcade fighting game health bar, stacked in five rows with clear empty space between "
     "rows: row 1 the empty bar frame, a long thin rectangle with a chunky dark steel border, small rivets, a "
     "slanted right end, and a square portrait slot on the left end (empty inside); row 2 a full-length fill strip "
     "in bright green with a lighter top line; row 3 the same strip in yellow; row 4 the same strip in red; row 5 "
     "the same strip in plain white. Every strip is exactly the inner size of the frame. Do not use pink.",
     KEY_MAGENTA, "Draw it on a 360x200 pixel grid, every art pixel one crisp square block of the same size; the "
                  "frame is 360x28 art pixels."),
    ('B1-bg-mg', 'MG 背景：夜市屋頂', '512×300（中間 480×270 是 16:9 安全區）', '取左側一段疊在盤面旁；完整的分層版在第 3 批',
     "Scene: a city night-market rooftop at night, wide landscape, no people. LEFT third: a tall wall of neon "
     "signs in hot pink and cyan (abstract shapes and symbols, no readable words) above strings of red-orange "
     "paper lanterns. RIGHT third: a rooftop water tower on steel legs with a small cat sitting on top, and a far "
     "city skyline of dark indigo buildings with small lit windows. MIDDLE: plain dark rooftop floor and a calm "
     "dark sky with a little dithering, very low detail, because the game board covers the middle. Key light "
     "from the top-left, neon spill pink on the left and cyan on the right; the two sides stay darker than the "
     "neon so characters standing there read clearly.",
     "Background: the scene fills the whole canvas (no transparency, no key colour).",
     "Draw it on a 512x300 pixel grid, scaled up so every art pixel is one crisp square block of the same size."),
]


def main():
    lines = [
        '# KO Arcade 像素擂台 — 第 1 批生圖單（風格合成樣張）',
        '',
        '由 `wp/apps/KOArcade像素擂台/design/write_ko_batch1_sheet.py` 產生，**不要手改**（改腳本再重跑）。',
        '依據：[美術需求單](KOARCADE_美術需求單.md) §1、§4、§5、§6、§9。',
        '',
        '## 0. 這批做什麼',
        '',
        '- 第 0 批四位角色已定稿（12-18，使用者全選 C）。這批用來**定風格和色票**：生回來後 Claude 拼到 1920×1080 的真盤面上'
        '（左邊站老伯、右邊站魔王），給使用者看。點頭後鎖色票，才開第 2 批（三人關鍵格）。',
        '- 這批全部是**靜止圖**，沒有逐格。獎圖小戲、待機、地磚落地等逐格之後依定稿另外開。',
        f'- 共 **{len(ITEMS)} 項**，每項交 **3 張候選**（檔名加 `-a`、`-b`、`-c`），合計 {len(ITEMS) * 3} 張。',
        '- **參考圖**（每一張都附上這 4 張）：' + '、'.join(f'`{r}`' for r in REFS) +
        '（在 `E:\\stake\\proposals\\KOArcade像素擂台\\cels\\batch0\\`）。',
        '- **畫布**：正方形 1254×1254（跟第 0 批一樣），背景圖用 1792×1024 橫式。',
        '- **底色**：透明優先（第 0 批就是交透明底）。沒辦法透明時用純綠 `#00ff00`；**不要用洋紅**，因為少女和邊光的粉紅會被一起去掉。'
        '只有血條例外（裡面有綠色填色條），要用洋紅 `#ff00ff`，而且血條不能有粉紅色。',
        '- **交原始輸出**：不修圖、不裁切、不縮放；不滿意就整張重生。檔名照每段代號存到 '
        '`E:\\stake\\proposals\\KOArcade像素擂台\\cels\\batch1\\`。',
        '',
        '## 1. 共用規則（Claude 收圖時照這個檢查）',
        '',
        '1. 色票、外框粗細、明暗階數要跟第 0 批四張 C 一致；粉、青邊光畫在深色外框**裡面**，外框外面不能有光暈。',
        '2. 獎圖縮到 70 px 寬還要認得出來：腰帶不能像皮帶扣或王冠、擂台鈴不能像鬧鐘、按鈕上的星形要清楚。',
        '3. WILD 地磚的「KO」要清楚，四邊要能無縫拼接；三種地磚的材質要一眼分得出是誰的（木頭、擂台墊、電路板）。',
        '4. 背景的主要構圖和亮點放在左右兩側，中間低細節（盤面會擋住）。',
        '5. 不要：文字（地磚的 KO 除外）、數字、商標、小星星粒子、光暈、柔邊陰影、方框特效、任何知名格鬥遊戲的元素。',
        '6. 收圖流程：去背 → 縮到下表的點網格（每塊取眾數色）→ 鎖 `design/palette_koarcade.json` 的 32 色 → 透明度二值化 → 補外框。'
        '底卡（金、深灰按鈕座、深靛）由 Claude 照美術需求單 §6-2 用程式畫，這批不生。',
        '',
        '## 2. 清單',
        '',
        '| 代號 | 項目 | 縮到（點） | 收圖後 Claude 怎麼用 |',
        '|---|---|---|---|',
    ]
    for code, title, size, use, *_ in ITEMS:
        lines.append(f'| `{code}` | {title} | {size} | {use} |')
    lines += ['', '## 3. 提示詞（每段整段貼上、不要改寫）', '']
    for i, (code, title, size, use, obj, key, g) in enumerate(ITEMS, 1):
        prompt = '\n\n'.join([STYLE, g, obj, key])
        lines += [f'### 3-{i} {title}', '', f'**`{code}-a.png`、`{code}-b.png`、`{code}-c.png`**', '',
                  '```', prompt, '```', '']
    lines += [
        '## 4. 收圖後（Claude）',
        '',
        '1. 像素化、鎖色票，檢查第 1 節六項。',
        '2. 合成 1920×1080 樣張：MG 背景、擂台盤框、5×5 盤面（H1、L1、S、三種 WILD、其他格先用 H1／L1 換色暫代）、'
        '左邊老伯、右邊魔王、上方血條。另出 1440×900、390×844 兩張檢查可見區。',
        '3. 給使用者看，點頭後依這批再抽一次色（夜空、金、血條綠這三組第 0 批沒抽），鎖定 `palette_koarcade.json`。',
        '4. 開第 2 批生圖單（三人關鍵格，含中間格單，一次開齊）。',
        '',
    ]
    OUT.write_text('\n'.join(lines), encoding='utf-8')
    print(OUT, len(ITEMS), 'items')


if __name__ == '__main__':
    main()
