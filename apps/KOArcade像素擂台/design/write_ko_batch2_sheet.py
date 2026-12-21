"""KO Arcade 第 2 批生圖單：三位格鬥家的關鍵格（12-18）。

產生 proposals/KOArcade像素擂台/KOARCADE_第2批生圖單.md。改這支腳本再重跑，不要手改產出的檔案。
依據：美術需求單 §2-2（動作與張數）、動畫需求單 §5-0（關鍵格落在第幾張）與 §5-1（停格）。

規則（12-18 使用者）：
- 每項只生一張，不出 a/b/c 候選。
- 一張圖排成 2 列 × 4 欄，同一個動作的關鍵格放在同一張生圖裡（比例、臉、衣服比較一致）。
- 底色一律純綠 #00ff00（摔角少女穿粉色、三人都有粉色邊光，洋紅底去背會吃掉）。
- 中間格同一輪做：生完關鍵格就跑 design/cels/build_ko_inbetween_inputs.py（見 KOARCADE_中間格生圖單.md）。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PROP = ROOT / 'proposals' / 'KOArcade像素擂台'
OUT = PROP / 'KOARCADE_第2批生圖單.md'

STYLE = ('1990s arcade fighting game 16-bit pixel art sprite, crisp hard-edged square pixels on one strict grid, every '
         'pixel the same size, limited palette of about 32 colours, key light from the top-left with pink and cyan neon '
         'rim light drawn INSIDE a dark purple-black outline (never a glow outside the outline), 3-4 shading steps per '
         'material, no anti-aliasing, no blur, no glow, no gradients. Match the attached reference sprite exactly: same '
         'face, same body proportions, same costume, same colours, same outline thickness. Adult character. No blood, '
         'no text, no logo.')

BG = 'pure green #00ff00'


def layout(n, what='full-body figure', ground=True, fill=80):
    cells = 'cell 1 to cell {}'.format(n) if n > 1 else 'cell 1'
    empty = f' Cells {n + 1} to 8 stay completely empty background.' if n < 8 else ''
    return (
        'Layout: the 1792x1024 canvas is a grid of 2 rows x 4 columns of equal cells (each 448x512 pixels), read left to '
        f'right, top row first ({cells}).{empty} One {what} per cell, centred in its cell, never touching the cell edges '
        'or another figure. Every figure at exactly the same scale and the same fixed side camera. '
        + (f'In every cell the feet stand on that cell\'s own ground line at 94% of the cell height; standing upright the '
           f'figure is {fill}% of the cell height. The fighter faces RIGHT (toward the game board). ' if ground else '')
        + 'Only the pose changes from cell to cell, like neighbouring frames of an animation. No frame numbers, labels, '
          'grid lines, borders, motion lines, speed lines, impact flashes, fire, smoke, lasers, particles, ground shadows '
          f'or background objects. The background is one flat {BG} colour everywhere, including between the cells.')


FIGHTERS = {
    'master': dict(
        zh='醉拳老伯', code='MA', ref='cels/batch0/drunken-master-c.png',
        who=('Character (match the reference sprite exactly): an adult drunken-boxing kung fu master, side view facing '
             'RIGHT. Bald head, big bushy white eyebrows, a long flowing white beard and moustache, a very muscular old '
             'body, an orange sleeveless kung fu vest with dark frog buttons and an orange sash, very wide dark grey baggy '
             'trousers gathered at the shins, bare feet, an orange calabash gourd hanging from the sash on a tasselled '
             'cord. Both hands are clenched fists unless the pose says otherwise. Same face, same clothes, same colours '
             'in every cell.'),
        sec='beard, gourd and its cord',
    ),
    'wrestler': dict(
        zh='摔角少女', code='WR', ref='cels/batch0/wrestler-c.png',
        who=('Character (match the reference sprite exactly): an adult woman pro wrestler, side view facing RIGHT. Dark '
             'plum twin tails, a pink wrestling mask pushed up onto her forehead, a confident grin, a muscular build, a '
             'hot pink and plum wrestling leotard, a short pale-lilac cape from the shoulders, pink wrist wraps, plum '
             'knee-high wrestling boots with pink cuffs. Both hands are clenched fists unless the pose says otherwise. '
             'Same face, same costume, same colours in every cell.'),
        sec='twin tails and cape',
    ),
    'robot': dict(
        zh='拳擊機器人', code='RB', ref='cels/batch0/boxing-robot-c.png',
        who=('Character (match the reference sprite exactly): a retired boxing sparring robot, side view facing RIGHT. '
             'A boxy grey head that is a screen showing a simple cyan line face, a thin antenna with a small ball on top, '
             'a teal metal chest and shoulders with a round red indicator light in the middle of the chest, grey '
             'segmented joints, huge grey boxing-glove fists, teal shins and grey feet. Same build, same colours in every '
             'cell; the screen face may change expression.'),
        sec='antenna',
    ),
}

# 每個動作：(中文名, 關鍵格數, 動畫需求單 §5-0 的位置, {格鬥家: [每格姿勢]})
I0 = 'I0: the guard stance of the reference sprite'
ACTS = [
    ('watch', '備戰（開轉時壓低重心看盤）', 6, 'K1–K6 在 1、3、5、7、9、11（第 12 張是中間格）', {
        'master': [I0, 'sways back on his heels, one hand drifting to the gourd', 'takes a quick sip from the gourd, eyes on the right',
                   'lowers the gourd, leans to the right into a loose wobbly guard', 'deepest lean, squinting hard toward the right, beard swaying forward',
                   'holds the lean, beard and gourd settle (final pose, held)'],
        'wrestler': [I0, 'rolls her shoulders, twin tails swing back', 'slaps her fists together in front of her chest',
                     'drops into a low grappler stance leaning to the right, hands open and ready', 'deepest crouch, eyes locked to the right, cape draped forward',
                     'holds the crouch, twin tails settle (final pose, held)'],
        'robot': [I0, 'screen face switches to a focused look, antenna twitches back', 'raises both gloves to a high guard in front of the screen',
                  'leans to the right, chest light a brighter red (colour only, no glow)', 'deepest lean, screen eyes narrowed to lines',
                  'holds the lean, antenna settles (final pose, held)'],
    }),
    ('jab', '刺拳（FG 每條中獎線一下，出手在第 6 張）', 8, 'K1–K3 在 1、3、5；K4（出手）在 6；K5 在 8；K6 在 11；K7 在 13；K8 在 16', {
        'master': [I0, 'tucks his chin, front fist pulls back loosely, wobbling', 'stumbles one small step forward toward the right',
                   'RELEASE: front arm fully extended straight to the right at shoulder height, fist closed, body tipping forward',
                   'holds the extension, beard and gourd still swinging forward', 'fist pulls back halfway, a sly drunken grin',
                   'back in the loose guard, one heel lifted', 'I0'],
        'wrestler': [I0, 'shoulders turn, front hand pulls back to her ear', 'steps in toward the right, rear foot pushing',
                     'RELEASE: front arm fully extended straight to the right at shoulder height, fist closed, shouting',
                     'holds the extension, twin tails and cape catching up', 'fist pulls back halfway, grinning', 'back in guard', 'I0'],
        'robot': [I0, 'front glove pulls back, elbow piston compresses', 'steps in toward the right, screen face determined',
                  'RELEASE: front arm fully extended straight to the right at shoulder height, glove closed',
                  'holds the extension, antenna still leaning back', 'glove pulls back halfway', 'back in high guard', 'I0'],
    }),
    ('super-col', '必殺：直欄（出手在第 8 張）', 8, 'K1–K4 在 1、3、5、7；K5（出手）在 8；K6 在 10；K7 在 13；K8 在 16', {
        'master': [I0, 'takes a long swig from the gourd, head tipped back', 'drops the gourd to his sash, crouches low, one knee rising',
                   'charge peak: front knee raised as high as his chest, arms wide for balance, body coiled (held long)',
                   'RELEASE: axe kick: the raised leg chops straight down and forward to the right, heel leading, mouth open shouting',
                   'follow-through: kicking foot planted far forward to the right, deep lunge, beard and gourd flying forward',
                   'recover: pulls back to standing, wobbling', 'I0'],
        'wrestler': [I0, 'reaches both open hands up and forward to the right', 'grips something tall and heavy above her head with both hands, knees bending',
                     'charge peak: leans far back, arms high overhead, back arched, cape flaring (held long)',
                     'RELEASE: slams both arms down and forward to the right in one big chop, body folding forward, shouting',
                     'follow-through: crouched low, both fists near the ground on her right, twin tails whipping forward',
                     'recover: stands, dusts her hands', 'I0'],
        'robot': [I0, 'crouches, rear glove drops below the hip', 'charge: crouches lower, rear glove cocked by the knee, screen eyes narrowed',
                  'charge peak: deepest crouch, whole body coiled, antenna bent back (held long)',
                  'RELEASE: rocket uppercut: rear arm fully extended diagonally up and to the right at 45 degrees, glove closed, body rising onto the toes',
                  'follow-through: still extended up-right, front foot lifting, antenna whipping', 'recover: lands back into guard', 'I0'],
    }),
    ('super-row', '必殺：橫列（出手在第 8 張）', 8, 'K1–K4 在 1、3、5、7；K5（出手）在 8；K6 在 10；K7 在 13；K8 在 16', {
        'master': [I0, 'unhooks the gourd from his sash by its cord', 'swings the gourd back behind him on its cord, turning his hips away from the right',
                   'charge peak: hips fully wound back, gourd at the end of the cord behind him (held long)',
                   'RELEASE: horizontal sweep: spins forward, the gourd swung on its cord straight out to the right at chest height, cord pulled tight',
                   'follow-through: body turned past the right, gourd swinging on beyond, beard flying', 'recover: catches the gourd and hooks it back on the sash', 'I0'],
        'wrestler': [I0, 'front arm swings out wide to the right, palm open', 'runs one step toward the right, arm out straight to the side',
                     'charge peak: low running lean, arm held out stiff at shoulder height (held long)',
                     'RELEASE: clothesline: arm sweeping straight across to the right at shoulder height, body twisting into it, shouting',
                     'follow-through: arm past the front, body twisted, cape whipping', 'recover: plants her feet, arm back to guard', 'I0'],
        'robot': [I0, 'front glove pulls far back, elbow piston compressed', 'charge: steps back, screen face fierce, chest light bright',
                  'charge peak: body leaning back, front glove beside the screen head (held long)',
                  'RELEASE: telescoping straight punch: front arm thrust straight out to the right at shoulder height as far as it can reach, glove closed',
                  'follow-through: arm still extended, body leaning into it, antenna whipping back', 'recover: arm retracts to guard', 'I0'],
    }),
    ('finisher', 'KO 收尾（出手在第 8 張，第 9 張打穿停最久）', 8, 'K1–K4 在 1、3、5、7；K5（出手）在 8；K6 在 9；K7 在 12；K8 在 16', {
        'master': [I0, 'raises the gourd and takes a huge swig', 'cheeks puffed out full, eyes watering', 'charge peak: leans back, chest full, cheeks bulging (held long)',
                   'RELEASE: leans far forward and blows hard toward the right, mouth wide open (the fire is added by the game, do not draw it)',
                   'extension: still blowing, deepest forward lean, beard blown back', 'wipes his mouth with the back of his hand, grinning', 'I0'],
        'wrestler': [I0, 'starts to spin: back turns toward the viewer, cape swinging', 'mid spin: facing away, arms wide',
                     'charge peak: spun all the way round, front arm cocked back, crouching (held long)',
                     'RELEASE: spinning lariat: front arm smashes straight out to the right at shoulder height, body fully committed, shouting',
                     'extension: arm still out, leaning far into it, twin tails and cape flung forward', 'flexes both arms, proud grin', 'I0'],
        'robot': [I0, 'a chest hatch slides open around the red light', 'plants both feet wide, gloves braced at the hips',
                  'charge peak: leans back, chest pushed out toward the right, chest light at its brightest red (held long)',
                  'RELEASE: chest aimed straight to the right, whole body braced (the laser is added by the game, do not draw it)',
                  'extension: still braced, slight recoil, antenna bent back', 'chest hatch closes, screen face winks', 'I0'],
    }),
    ('win-small', '小反應（小獎）', 8, 'K1–K8 在 1、3、…、15', {
        'master': [I0, 'loosens up, swaying', 'lifts the gourd in a toast to the right', 'tips it back for a sip',
                   'peak: lowers it, a happy hiccup, cheeks rosy', 'chuckles, belly shaking', 'hooks the gourd back on', 'I0'],
        'wrestler': [I0, 'small hop in place', 'pumps one fist at chest height', 'peak: fist up at shoulder height, winking, grinning',
                     'holds the fist, twin tails bouncing', 'points to the right with a grin', 'lowers the hand', 'I0'],
        'robot': [I0, 'screen face switches to a smile', 'one glove gives a thumbs-up at chest height', 'peak: thumbs-up at shoulder height, screen face winks',
                  'antenna ball bobbing', 'lowers the glove', 'screen back to the neutral face', 'I0'],
    }),
    ('win-big', '大反應（大獎、打倒魔王）', 8, 'K1–K7 在 1、3、…、13；K8 在 16', {
        'master': [I0, 'deep drunken crouch', 'springs up, both arms rising', 'peak: both fists high overhead, gourd flying up on its cord, laughing with his mouth wide open',
                   'wobbly one-leg stance, arms still up', 'lifts the gourd overhead and drinks', 'lowers it with a big satisfied grin', 'I0'],
        'wrestler': [I0, 'crouches, gathering power', 'stands tall, arms rising to the sides', 'peak: double bicep flex, shouting, cape flared out',
                     'turns her head to the right, still flexing', 'points to the sky with one hand', 'lowers the arm, big grin', 'I0'],
        'robot': [I0, 'crouches, screen flickers to stars', 'springs up, both gloves rising', 'peak: both gloves high overhead, screen showing a big grin, chest light bright',
                  'pumps the gloves in turn', 'spins the antenna ball', 'lowers the gloves', 'I0'],
    }),
    ('sigh', '失望（出現 2 個 S 但期待落空）', 8, 'K1–K8 在 1、3、…、15', {
        'master': [I0, 'shoulders rise in a held breath', 'breath out, shoulders drop', 'shakes the gourd, it sounds empty',
                   'peers into the gourd with one eye', 'sighs, head hanging', 'shrugs and smiles again', 'I0'],
        'wrestler': [I0, 'shoulders rise', 'breath out, shoulders drop', 'hands on her hips, pouting',
                     'kicks the ground lightly', 'tightens her wrist wrap', 'ready again, determined', 'I0'],
        'robot': [I0, 'screen face goes flat', 'shoulders sag with a hiss', 'screen shows a sad face, antenna droops',
                  'taps the side of the screen head with one glove', 'screen flickers back to neutral', 'raises the guard again', 'I0'],
    }),
    ('win-big-low', '低動作版大反應（直式上方空間不夠）', 8, 'K1–K8 在 1、3、…、15', {
        'master': [I0, 'deep crouch', 'rises, both fists forward at chest height', 'peak: arms wide at shoulder height, laughing',
                   'sways to the right', 'sways back', 'drinks from the gourd held at chest height', 'I0'],
        'wrestler': [I0, 'crouches', 'rises, fists forward at chest height', 'peak: front double bicep at shoulder height, shouting',
                     'twists to the right', 'twists back', 'arms down', 'I0'],
        'robot': [I0, 'crouches', 'rises, gloves forward at chest height', 'peak: gloves out wide at shoulder height, screen grin',
                  'leans to the right', 'leans back', 'lowers the gloves', 'I0'],
    }),
]

BUST = ('cutin', 'cut-in 胸像喊招', 6, 'K1–K5 在 1、3、5、7、9；K6 在 12', [
    'bust shot (head, shoulders and upper chest) facing RIGHT, calm, eyes narrowing',
    'inhales, chin lifts, eyes fierce',
    'mouth starts to open, brows knitted',
    'shouting the move name, mouth wide open',
    'peak: shouting hardest, head thrust forward to the right',
    'holds the shout, hair and beard or antenna flung back',
])

PICK = 'full-body hero pose for the character select card: three-quarter view facing RIGHT, the fighter\'s proudest stance, same scale as the guard stance'


def figure_block(f, rows, n, extra=''):
    lines = '\n'.join(f'| {i + 1} | {pose} |' for i, pose in enumerate(rows))
    cells = ' '.join(f'Cell {i + 1}: {pose}.' for i, pose in enumerate(rows))
    prompt = f'{STYLE}\n\n{f["who"]}\n\n{layout(n)}\n\nThe {f["sec"]} lag one frame behind the body.{extra}\n\n{cells}'
    return lines, prompt


def main():
    md = []
    w = md.append
    w('# KO Arcade 像素擂台 — 第 2 批生圖單（三位格鬥家關鍵格）\n')
    w('由 `wp/apps/KOArcade像素擂台/design/write_ko_batch2_sheet.py` 產生，**不要手改**（改腳本再重跑）。')
    w('依據：[美術需求單](KOARCADE_美術需求單.md) §2-2、[動畫需求單](KOARCADE_動畫需求單.md) §5-0、§5-1。\n')
    w('## 0. 交件方式\n')
    w('- **每項只生 1 張**（12-18 使用者：不出 a/b/c 候選）。不滿意就整張重生，覆蓋同一個檔名。')
    w('- **畫布** 1792×1024，**2 列 × 4 欄**等大格子（每格 448×512）。8 個關鍵格放在同一張；6 格的動作，第 7、8 格留空。')
    w('- **底色一律純綠 `#00ff00`**：摔角少女穿粉色，三人都有粉色邊光，用洋紅底去背會被吃掉。')
    w('- **參考圖**（每張都附）：該角色第 0 批定稿 `cels/batch0/<角色>-c.png`。同一角色的第二張起，把前一張生出來的結果也附上。')
    w('- **檔名**照每項代號，例如 `MA-jab.png`，放進 `E:\\stake\\proposals\\KOArcade像素擂台\\cels\\batch2\\`。')
    w('- **交原始輸出**：不去背、不裁切、不縮放、不修圖。')
    w('- **建議順序**（遊戲最常播的先做）：備戰 → 必殺直欄 → 必殺橫列 → 刺拳 → cut-in，再做其他。')
    w('- **中間格同一輪做完**：每生好一張就跑 `python E:\\stake\\wp\\apps\\KOArcade像素擂台\\design\\cels\\build_ko_inbetween_inputs.py <代號>`，再照 [中間格生圖單](KOARCADE_中間格生圖單.md) 補。待機不生關鍵格，直接用第 0 批定稿做布料與眨眼（中間格單 §3）。\n')
    w('## 1. 共用規則（Claude 收圖時照這個檢查）\n')
    w('1. 每格都是同一張臉、同一套衣服、同一個比例；站姿佔格子高 80%，腳踩在格子 94% 的地面線上。')
    w('2. 全部**面朝右**（站在盤面左邊，看向盤面和對手）。必殺、刺拳、KO 收尾的出手格，拳、腳或道具都伸向**右邊**，不能往上或往鏡頭打（機器人上勾拳是往右上 45°）。')
    w('3. 每個動作的第 1 格與最後一格＝待機站姿（I0），備戰除外（停在最後一格）。')
    w('4. 次級動作：老伯的鬍子和葫蘆、少女的馬尾和披風、機器人的天線，都要比身體晚一格才跟上。')
    w('5. 不要畫：火、雷射、衝擊光、速度線、拳影、粒子、地面陰影、文字、格線。這些都由程式加。')
    w('6. Claude 收圖：去背 → 縮到 160×160 點（腳底 y=150）→ 鎖 `design/palette_koarcade.json` 32 色 → 透明度二值化 → 不動的部位貼回第 1 格的點。輪廓差超過約 5% 對不上的，單張重生。')
    w('7. 醉拳老伯的背心、葫蘆一律是橘色（12-18 使用者），不要畫成紅色。\n')
    w('## 2. 數量\n')
    w('| 動作 | 畫布（點） | 關鍵格（這份生） | 中間格 | 總張數 | 關鍵格位置（動畫需求單 §5-0） |')
    w('|---|---|---|---|---|---|')
    w('| 待機（循環） | 160×160 | 0（用第 0 批定稿） | 編輯布料 6＋眨眼 | 12 | 見中間格單 §3 |')
    totals = {6: 12, 8: 16}
    for code, zh, n, where, _ in ACTS:
        total = 16 if code in ('jab', 'super-col', 'super-row', 'finisher', 'win-big') else (12 if n == 6 else 15)
        w(f'| {zh} | 160×160 | {n} | {total - n} | {total} | {where} |')
    w(f'| {BUST[1]} | 200×96 | 6 | 6 | 12 | {BUST[3]} |')
    w('| 選角卡立繪 | 160×160 | 1 | 0 | 1 | — |')
    w('| 摔角少女：盤面奔跑（循環） | 56×56 | 6 | 6 | 12 | 單數張 |')
    w('| 拳擊機器人：伸縮拳零件 | 32×32 | 3 | 0 | 3 | 不補 |')
    w('\n每位 11 張生圖（9 個動作＋cut-in＋選角卡），三位 33 張，再加少女奔跑、機器人零件各 1 張，**共 35 張生圖**。\n')
    sec = 3
    for name, f in FIGHTERS.items():
        w(f'---\n\n## {sec}. {f["zh"]}（代號 {f["code"]}）\n')
        w(f'參考圖：`{f["ref"]}`\n')
        for i, (code, zh, n, where, poses) in enumerate(ACTS, 1):
            lines, prompt = figure_block(f, poses[name], n)
            w(f'### {sec}-{i} {zh}（{n} 格）\n')
            w('| 格 | 姿勢 |\n|---|---|\n' + lines + '\n')
            w(f'**`{f["code"]}-{code}.png`**\n')
            w('```\n' + prompt + '\n```\n')
        # bust
        i = len(ACTS) + 1
        cells = ' '.join(f'Cell {k + 1}: {pose}.' for k, pose in enumerate(BUST[4]))
        bust_layout = layout(6, what='bust (head, shoulders and upper chest), the same crop and size in every cell', ground=False)
        prompt = (f'{STYLE}\n\n{f["who"]}\n\n{bust_layout} The bust fills about 70% of the cell width; the bottom of the chest '
                  f'is cut straight at the cell\'s 90% line. The {f["sec"]} lag one frame behind the head. Do not draw a '
                  f'background band, speed lines or the move name: the game adds them.\n\n{cells}')
        w(f'### {sec}-{i} {BUST[1]}（6 格，畫布 200×96）\n')
        w('| 格 | 姿勢 |\n|---|---|\n' + '\n'.join(f'| {k + 1} | {p} |' for k, p in enumerate(BUST[4])) + '\n')
        w(f'**`{f["code"]}-cutin.png`**\n')
        w('```\n' + prompt + '\n```\n')
        i += 1
        prompt = (f'{STYLE}\n\n{f["who"]}\n\nLayout: one full-body figure centred on the 1792x1024 canvas, feet on a ground '
                  f'line at 92% of the image height, the figure about 80% of the image height. {PICK}. The background is '
                  f'one flat {BG} colour everywhere. No text, no frame, no ground shadow.')
        w(f'### {sec}-{i} 選角卡立繪（1 格）\n')
        w(f'**`{f["code"]}-pick.png`**\n')
        w('```\n' + prompt + '\n```\n')
        sec += 1
    # extras
    f = FIGHTERS['wrestler']
    run = ['contact: front foot (right) down, back foot behind', 'down: weight on the front foot, body lowest',
           'passing: back foot passes under the body', 'up: body highest, back foot lifted, twin tails up',
           'contact: the other foot in front', 'passing: the first foot passes under the body']
    cells = ' '.join(f'Cell {k + 1}: {p}.' for k, p in enumerate(run))
    prompt = (f'{STYLE}\n\n{f["who"]}\n\n{layout(6, fill=70)} A side-view running cycle toward the RIGHT, arms pumping, '
              'leaning forward; drawn simply and boldly because it is shown small on the game board (56x56 art pixels). '
              f'The twin tails and cape lag one frame behind.\n\n{cells}')
    w(f'---\n\n## {sec}. 摔角少女：盤面奔跑（6 格，畫布 56×56）\n')
    w('橫列必殺時，她本人跑過盤面那一列。\n')
    w('| 格 | 姿勢 |\n|---|---|\n' + '\n'.join(f'| {k + 1} | {p} |' for k, p in enumerate(run)) + '\n')
    w('**`WR-run.png`**\n')
    w('```\n' + prompt + '\n```\n')
    sec += 1
    f = FIGHTERS['robot']
    prompt = (f'{STYLE}\n\nParts of the boxing robot (match the reference sprite\'s glove and arm colours exactly), side view '
              'facing RIGHT, laid out as three separate objects in the left three cells of a 2 rows x 4 columns grid of '
              'equal cells (each 448x512 pixels), each object centred in its cell at the same scale as the robot\'s '
              'own glove in the reference: cell 1 the big grey boxing glove alone, closed fist, with a short teal cuff at '
              'its back end; cell 2 one short straight telescoping arm tube segment, a grey metal cylinder seen from the '
              'side, flat at both ends, exactly as tall as the cuff so many can be lined up end to end; cell 3 the round '
              'grey elbow joint the tubes come out of. All other cells stay empty. The background is one flat '
              f'{BG} colour everywhere. No text, no labels.')
    w(f'## {sec}. 拳擊機器人：伸縮拳零件（3 件，畫布 32×32）\n')
    w('橫列必殺的伸縮直拳由程式把管子一節一節排出去。\n')
    w('**`RB-parts.png`**\n')
    w('```\n' + prompt + '\n```\n')
    OUT.write_text('\n'.join(md) + '\n', encoding='utf-8')
    print(OUT, sum(1 for line in md if line.startswith('**`')), '張生圖')


if __name__ == '__main__':
    main()
