"""KO Arcade 第 4 批生圖單：Logo 燈箱、字標、FG 介面、大獎、選角游標、特效（12-19）。

產生 proposals/KOArcade像素擂台/KOARCADE_第4批生圖單.md。改這支腳本再重跑，不要手改產出的檔案。
依據：美術需求單 §6-4（介面）、§7、§8（字）；第 3 批單 §2 移過來的字標與 Logo 燈箱。

範圍：遊戲裡還在用英雄小隊美術、而且程式畫不好的東西（掃 src/game/assets*.ts 實際被引用的 heroSquad 檔）：
  大獎字標 bbTitle*、必殺字標 hsWordDashStrike/Fireball/ArrowRain/HeroSquad、FG 牌 hsQuestScroll/hsTotalCard、
  大獎金額牌 hsWinPlate、必殺橫幅 hsBanner、選角寶石 hsPickGems（改 1P 游標）、塵土 hsfx_dust、升級 hsfx_levelup。
不在這批：盤框（第 1 批 B1-frame-c 的角柱＋繩段由腳本拼）、讀取頁與封面（定稿合成）、選角卡立繪（第 2 批圖集）、
  下注列與選單（build_ko_ui.py 程式畫）、FG 標題 SURVIVAL 三款（build_ko_words.py 已做）、ROUND 後面的數字（點陣字）。

規則（12-18 使用者）：每項只生一張；不合規格的單張重生。字標先生 Logo，其他字標都附 Logo 當字體參考。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PROP = ROOT / 'proposals' / 'KOArcade像素擂台'
OUT = PROP / 'KOARCADE_第4批生圖單.md'

PIX = ('1990s arcade fighting game 16-bit pixel art, crisp hard-edged square pixels on one strict grid, every pixel the '
       'same size, limited palette of about 32 colours, key light from the top-left with pink and cyan neon rim light '
       'drawn INSIDE a dark purple-black outline (never a glow outside the outline), 3-4 shading steps per material, no '
       'anti-aliasing, no blur, no glow, no gradients. Match the palette, outline thickness and shading of the attached '
       'reference sprites exactly.')
NO_TEXT = ' No text, no letters, no numbers, no logo.'
GREEN = 'pure green #00ff00'
MAGENTA = 'pure magenta #ff00ff'


def letters(word, grid, look, note=''):
    """字標：字一定要拼對，唯一的字"""
    return (f'{PIX}\n\nA game title word mark that reads exactly "{word}" (all capital letters, spelled exactly like '
            f'that, nothing else written anywhere). Chunky bold blocky pixel letters drawn on a {grid} pixel grid and '
            'scaled up so every art pixel is one crisp square block, centred on the 1792x1024 canvas, filling about 85% '
            f'of its width. {look} Every letter has a 2-pixel dark purple-black outline and a hard 2-pixel drop shadow '
            f'down-right. {note}Letters evenly spaced, each one clearly readable at 40 pixels tall. No extra words, no '
            'subtitle, no sparkles, no stars, no glow, no motion lines. Background: one flat '
            f'{GREEN} colour everywhere.')


GOLD = ('The letter faces are bright gold with a cream highlight band across the top and a darker orange-gold lower half, '
        'like a polished arcade marquee.')
WORDS = [  # (檔名, 字, 格子, 配色, 備註, 取代)
    ('word-big-win', 'BIG WIN', '150x64', GOLD + ' A cyan inner rim line on every letter.', '', 'bbTitleBig'),
    ('word-super-win', 'SUPER WIN', '150x64', 'The letter faces are hot pink with a light pink highlight band across '
     'the top and a deep plum lower half.', '', 'bbTitleSuper'),
    ('word-mega-win', 'MEGA WIN', '150x64', 'The letter faces are electric cyan with a white highlight band across '
     'the top and a teal lower half.', '', 'bbTitleMega'),
    ('word-max-win', 'MAX WIN', '150x64', GOLD + ' Each letter is split by a thin diagonal band of hot pink, cyan and '
     'white, like a championship belt plate.', '', 'bbTitleMax'),
    ('word-drunken-sweep', 'DRUNKEN SWEEP', '168x28', 'The letter faces are bright orange with a cream highlight band and '
     'a dark red-orange lower half.', 'The word mark is wide and short (one line). ', 'hsWordDashStrike（老伯必殺）'),
    ('word-clothesline-crash', 'CLOTHESLINE CRASH', '176x28', 'The letter faces are hot pink with a white highlight '
     'band and a plum lower half.', 'The word mark is wide and short (one line). ', 'hsWordArrowRain（少女必殺）'),
    ('word-rocket-uppercut', 'ROCKET UPPERCUT', '172x28', 'The letter faces are electric cyan with a white highlight '
     'band and a teal lower half.', 'The word mark is wide and short (one line). ', 'hsWordFireball（機器人必殺）'),
    ('word-triple-ko', 'TRIPLE KO', '160x60', GOLD, 'Two lines: "TRIPLE" small on top, "KO" twice as tall below it. ',
     'hsWordHeroSquad（三人合擊）'),
    ('word-ko', 'KO!', '96x64', 'The letter faces are blood-orange red with a cream highlight band and a dark red lower '
     'half, the exclamation mark gold.', 'The letters lean forward slightly as if punched in. ', '（新）打倒對手'),
    ('word-perfect', 'PERFECT!', '150x40', GOLD, '', '（新）打倒魔王'),
    ('word-challenger', 'CHALLENGER!', '170x36', 'The letter faces are hot pink with a white highlight band and a plum '
     'lower half.', '', '（新）挑戰者登場'),
    ('word-vs', 'VS', '72x56', GOLD + ' The V is outlined in cyan, the S in hot pink.', 'The two letters overlap a '
     'little. ', '（新）對手進場'),
    ('word-round', 'ROUND', '110x32', 'The letter faces are white with a light grey lower half and a cyan inner rim '
     'line.', 'Leave empty space to the right of the word (the game writes the round number there). ', '（新）回合'),
    ('word-fight', 'FIGHT!', '120x44', 'The letter faces are bright yellow-gold with a white highlight band and an '
     'orange lower half.', 'The letters lean forward slightly. ', '（新）開打'),
]

LOGO = (f'{PIX}\n\nThe game logo: a glowing arcade light box sign that reads exactly "KO ARCADE" (all capital letters, '
        'spelled exactly like that, nothing else written anywhere), with one red boxing glove punching out from behind '
        'the right end of the box. "KO" is big on the first line, "ARCADE" smaller on the second line. Chunky bold '
        'blocky pixel letters: "KO" blood-orange red with a cream highlight band, "ARCADE" bright gold; every letter has '
        'a 2-pixel dark purple-black outline. The light box is a dark plum metal frame with a row of small round bulbs '
        'along its edge (lit bulbs drawn as cream pixels, every other bulb unlit dark gold) and hot pink and cyan neon '
        'tube lines inside the frame. Drawn on a 200x110 pixel grid scaled up so every art pixel is one crisp square '
        'block, centred on the 1792x1024 canvas, filling about 85% of its width. No glow outside the outline, no '
        f'sparkles, no stars, no subtitle. Background: one flat {GREEN} colour everywhere.')

PANEL = ('Drawn on a {grid} pixel grid scaled up so every art pixel is one crisp square block, centred on the canvas, '
         'filling about 85% of its height. ')
FG_UI = [  # (檔名, 中文, 取代, 畫布, 內容)
    ('fg-spins-counter', '剩餘轉數牌（街機計分板）', 'hsQuestScroll（92×115）', '1024x1792',
     PANEL.format(grid='92x115') + 'Object: an arcade scoreboard sign, portrait shape. A dark plum metal frame with '
     'rivets in the corners and a row of small round bulbs along the top edge (every other bulb lit cream). The upper '
     'third holds a small red boxing glove emblem in the middle. The lower 60% is one big blank black inset window with '
     'a thin cyan neon tube around it, completely empty inside (the game writes the number there).'),
    ('fg-result-plate', '結算牌（冠軍腰帶＋兩個剪影）', 'hsTotalCard（128×148）', '1024x1792',
     PANEL.format(grid='128x148') + 'Object: a fight-result board, portrait shape. A dark plum panel with a 3-pixel gold '
     'border and rivets. The top half is one big blank black inset window with a thin hot pink neon tube around it, '
     'completely empty inside (the game writes the total there). Across the bottom third lies a big gold championship '
     'belt with a round red gem plate, and behind the belt two solid black fighter head-and-shoulder silhouettes face '
     'each other (one flat shape each, no inner detail).'),
    ('big-win-plate', '大獎金額牌', 'hsWinPlate（151×108）', '1792x1024',
     PANEL.format(grid='151x108') + 'Object: an arcade marquee panel, landscape shape. A thick dark plum metal frame with '
     'a row of small round bulbs all the way round it (every other bulb lit cream), hot pink neon tube on the top edge '
     'and cyan on the bottom edge. The middle 70% is one blank dark navy window, completely empty (the game writes '
     'the amount there).'),
]
BANNER = (f'{PIX}{NO_TEXT}\n\nObject: a long thin arcade marquee strip (186x71 pixels in the game) that lights up for a '
          'special move: a dark plum metal frame with rivets, a blank dark navy middle band (the game writes the move '
          'name there) and two rows of small round bulbs along its top and bottom edges.\n\nLayout: the 1792x1024 '
          'canvas is a grid of 4 rows x 2 columns of equal wide cells (each 896x256 pixels), read left to right, top '
          'row first (cell 1 to cell 8). One drawing of the strip per cell, centred, about 85% of the cell width, every '
          'drawing at exactly the same size and position. Only the lights change. Cell 1: every bulb dark, the middle '
          'band dark. Cell 2: the two bulbs at the left end lit cream. Cell 3: the left quarter of the bulbs lit. '
          'Cell 4: the left half lit, a hot pink neon line appears along the top of the middle band. Cell 5: three '
          'quarters lit. Cell 6: every bulb lit, a cyan neon line appears along the bottom of the middle band. Cell 7: '
          'every bulb lit, the frame and both neon lines drawn one shade lighter (the flash). Cell 8: every bulb lit, '
          f'normal colours (the steady state). Background: one flat {GREEN} colour everywhere, including between the '
          'cells.')

BIG_BG = [  # (檔名, 中文, 內容)
    ('bigwin-bg-1', '大獎背景一（BIG／SUPER）', 'an empty boxing ring at night seen from ringside, the ring ropes '
     'red, white and blue, one strong cone of spotlight from the top falling on the empty ring centre, dark crowd '
     'silhouettes in the stands on both sides'),
    ('bigwin-bg-2', '大獎背景二（MEGA）', 'a packed underground arena going wild, rows of cheering crowd silhouettes with '
     'raised fists on both sides, paper confetti strips (hot pink, cyan, gold) falling, two crossed spotlights from the '
     'top corners, an empty dark area in the middle'),
    ('bigwin-bg-3', '大獎背景三（MAX）', 'a grand golden championship arena: a gold-trimmed ring with a giant gold '
     'championship belt banner hanging high above it, gold and red stage curtains on both sides, rows of lit bulbs '
     'along the balconies, gold confetti strips falling, an empty dark area in the middle'),
]
CURSOR = (f'{PIX}\n\nObject: a fighting-game character-select cursor: a thick hot pink square bracket frame (only the four '
          'corners drawn, like [ ] corners) with a small pointed tag hanging from the top-left corner that reads exactly '
          '"1P" in chunky white pixel letters with a dark outline (the only text). Drawn on a 64x72 pixel grid scaled up '
          'so every art pixel is one crisp square block, centred on the 1254x1254 canvas, filling about 80% of it. The '
          f'middle of the frame is empty background. Background: one flat {GREEN} colour everywhere.')
FX = [  # (檔名, 中文, 取代, 格子, 內容, 8 格)
    ('fx-dust', '落地塵土', 'hsfx_dust（W 地磚落地）', '48x32',
     'a puff of grey-purple floor dust kicked up sideways by a heavy landing, drawn as a few chunky solid round dust '
     'clouds with a darker underside (no particles, no sparkles)',
     ['a flat low puff just starting at the ground line', 'the puff bulges up and out to both sides',
      'two round clouds rolling outward, the biggest size', 'the clouds rolling further out, starting to thin',
      'the clouds lifting and breaking into four smaller clouds', 'smaller, lighter clouds drifting up',
      'only three small faint clouds left', 'two tiny clouds about to vanish']),
    ('fx-ko-burst', 'KO 爆擊', 'hsfx_levelup（KO／升倍率）', '64x64',
     'a big comic-book punch impact burst made of solid shapes: a jagged cream-and-gold star-shaped impact cloud with '
     'chunky orange debris chunks and hot pink paper-strip bits flying out (no glow, no thin rays, no small sparkles)',
     ['a small jagged cream impact shape, very bright', 'the impact shape twice as big, gold rim',
      'the biggest: a wide jagged burst, debris chunks flying out', 'the burst opening into a ring of chunky cloud '
      'pieces, debris further out', 'the cloud pieces breaking apart, pink paper bits tumbling',
      'scattered smaller cloud pieces and paper bits, darker colours', 'a few last pieces drifting',
      'two tiny pieces about to vanish']),
]


def fx_prompt(item):
    _, _, _, grid, obj, poses = item
    return (f'{PIX}{NO_TEXT}\n\nEffect: {obj}. In the game it is {grid} pixels; keep the shapes chunky.\n\nLayout: the '
            '1792x1024 canvas is a grid of 2 rows x 4 columns of equal cells (each 448x512 pixels), read left to right, '
            'top row first (cell 1 to cell 8). One drawing per cell, centred, never touching the cell edges, every '
            'drawing at the same scale, like neighbouring frames of an animation. '
            + ' '.join(f'Cell {i + 1}: {p}.' for i, p in enumerate(poses))
            + f' Background: one flat {GREEN} colour everywhere, including between the cells.')


def bg_prompt(obj):
    return (f'{PIX}{NO_TEXT} Dithering is allowed only in large sky or shadow areas.\n\nOne full background illustration '
            'filling the whole 1792x1024 canvas (no transparency, no key colour), drawn on a 512x300 pixel grid, side '
            f'view like a 16-bit fighting game stage, no people in front, no text. Scene: {obj}. The middle 40% of the '
            'width stays darker and low in detail (the game puts the big win title and amount there); the main '
            'features, lights and colour are on the left and right sides. Dark night palette with strong pink, cyan '
            'and gold accents so gold lettering stays readable in front of it.')


def main():
    L = []
    w = L.append
    total = 1 + len(WORDS) + len(FG_UI) + 1 + len(BIG_BG) + 1 + len(FX)
    w('# KO Arcade 像素擂台 — 第 4 批生圖單（Logo、字標、FG 介面、大獎、選角游標、特效）\n')
    w('> 由 `wp/apps/KOArcade像素擂台/design/write_ko_batch4_sheet.py` 產生（改腳本重跑，不要手改）。')
    w('> 依據：[美術需求單](KOARCADE_美術需求單.md) §6-4、§7、§8；第 3 批單移過來的字標與 Logo 燈箱。\n')
    w('## 0. 這批做什麼\n')
    w('遊戲裡還在用**英雄小隊美術**、而且程式畫不好的東西，這批全部換成 KO 自己的（兩款同時上架，重複素材會被審查挑）：'
      '大獎字標、必殺字標、FG 轉數牌和結算牌、大獎金額牌、必殺橫幅、選角寶石、塵土和升級特效。另外補需求單 §8 的對戰字標和 Logo 燈箱。\n')
    w('**不在這批**（Claude 用腳本或現有定稿做）：盤框（第 1 批 `B1-frame-c` 角柱＋繩段拼）、讀取頁與封面（定稿合成）、'
      '選角卡立繪（第 2 批圖集）、下注列與選單（`build_ko_ui.py`）、FG 標題 SURVIVAL 三款（`build_ko_words.py` 已做）、'
      'ROUND 後面的數字（點陣字）、挑戰者頭帶（換色腳本）。\n')
    w('## 1. 規則\n')
    w('1. **每項只生一張**，存在 `E:\\stake\\proposals\\KOArcade像素擂台\\cels\\batch4\\<檔名>.png`。')
    w('2. **先生 Logo**（`logo.png`），確認字體好看再生字標；**每張字標都附 `logo.png` 當字體參考**，'
      '其他項目附第 1 批 `cels/batch1/B1-H1-c.png`（像素風格與外框粗細）。')
    w('3. **字一定要拼對**：Claude 收圖會逐字核對，拼錯、多字、少字的單張重生。字標都是英文，16 語都不翻。')
    w('4. 綠底 `#00ff00` 一張一個物件；大獎背景是整張滿版，不去背。')
    w('5. 不要畫：小星星、光暈、外發光、細光芒、硬邊光環、粒子（使用者不喜歡）；特效一律用實心塊狀。')
    w('6. 這批沒有逐格角色動作，**不用補中間格**；跑馬燈與兩張特效的 8 格就是遊戲裡的 8 張（特效是程式快播，'
      '跑馬燈是依序點燈）。字標的彈出、閃爍、震動都由程式做。\n')
    w('## 2. 數量\n')
    w('| 類別 | 項目 | 張數 | 取代遊戲裡的 |\n|---|---|---|---|')
    w('| Logo 燈箱 | KO ARCADE＋紅拳套 | 1 | 暫代字標 |')
    w(f'| 字標 | 大獎四級、三個必殺、三人合擊、KO!、PERFECT!、CHALLENGER!、VS、ROUND、FIGHT! | {len(WORDS)} | 英雄小隊字標 |')
    w(f'| FG 介面 | 剩餘轉數牌、結算牌、大獎金額牌 | {len(FG_UI)} | 英雄小隊卷軸／卡片 |')
    w('| 必殺跑馬燈 | 8 格點燈 | 1 | 英雄小隊捲軸橫幅 |')
    w(f'| 大獎背景 | BIG／SUPER、MEGA、MAX | {len(BIG_BG)} | （新） |')
    w('| 選角游標 | 1P | 1 | 英雄小隊寶石 |')
    w(f'| 特效 | 落地塵土、KO 爆擊（各 8 格） | {len(FX)} | 英雄小隊 pixelfx |')
    w(f'\n**共 {total} 張生圖。**\n')

    w('---\n\n## 3. Logo 燈箱（先生）\n')
    w('參考圖：`cels/batch1/B1-H1-c.png`、`cels/batch0/lineup_c.png`。\n')
    w('**`logo.png`**\n')
    w('```\n' + LOGO + '\n```\n')

    w('---\n\n## 4. 字標（附 `logo.png`）\n')
    for i, (name, word, grid, look, note, repl) in enumerate(WORDS, 1):
        w(f'### 4-{i} {word}（{grid} 點；取代 {repl}）\n')
        w(f'**`{name}.png`**\n')
        w('```\n' + letters(word, grid, look, note) + '\n```\n')

    w('---\n\n## 5. FG 介面（附 `B1-H1-c.png`）\n')
    for i, (name, zh, repl, canvas, body) in enumerate(FG_UI, 1):
        w(f'### 5-{i} {zh}（取代 {repl}）\n')
        w(f'**`{name}.png`**（畫布 {canvas}）\n')
        w('```\n' + f'{PIX}{NO_TEXT}\n\n{body} Background: one flat {GREEN} colour everywhere.' + '\n```\n')
    w(f'### 5-{len(FG_UI) + 1} 必殺跑馬燈（8 格點燈；取代 hsBanner）\n')
    w('**`banner.png`**\n')
    w('```\n' + BANNER + '\n```\n')

    w('---\n\n## 6. 大獎背景（滿版，不去背；附第 3 批 `cels/batch3/BG-fg-far.png` 對色）\n')
    for i, (name, zh, obj) in enumerate(BIG_BG, 1):
        w(f'### 6-{i} {zh}\n\n**`{name}.png`**\n')
        w('```\n' + bg_prompt(obj) + '\n```\n')

    w('---\n\n## 7. 選角游標\n')
    w('**`cursor-1p.png`**（閃爍由程式做）\n')
    w('```\n' + CURSOR + '\n```\n')

    w('---\n\n## 8. 特效（各 8 格，附 `B1-H1-c.png`）\n')
    for i, item in enumerate(FX, 1):
        name, zh, repl, grid, _, poses = item
        w(f'### 8-{i} {zh}（{grid} 點；取代 {repl}）\n')
        w('| 格 | 狀態 |\n|---|---|\n' + '\n'.join(f'| {k + 1} | {p} |' for k, p in enumerate(poses)) + '\n')
        w(f'**`{name}.png`**\n')
        w('```\n' + fx_prompt(item) + '\n```\n')

    OUT.write_text('\n'.join(L) + '\n', encoding='utf-8')
    return total


if __name__ == '__main__':
    n = main()
    import re
    text = OUT.read_text(encoding='utf-8')
    files = re.findall(r'^\*\*`([\w-]+\.png)`\*\*', text, re.M)
    assert len(files) == n == len(set(files)), (len(files), n)
    print(OUT, n, '張')
