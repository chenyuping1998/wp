"""Zombie Siege 第 2 批生圖單（12-27）：其餘全部，一次開齊。

產生 proposals/ZombieSiege殭屍圍城/ZOMBIESIEGE_第2批生圖單.md。改這支腳本再重跑，不要手改產出的檔案。
依據：美術需求單 §2–§8、動畫需求單 §2–§8、第 1 批樣張檢查、使用者 12-27 的選擇
（B 級片漫畫爆破、轉輪第一版、曳光彈連線、模式名稱照草案）。
中間格同一輪做：design/cels/build_zombie_inputs.py（讀這支的姿勢表）。

規則：每項只生 1 張。逐格一律 2 列 × 4 欄。殭屍、W 等綠色物件用洋紅底，其他用綠底。
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PROP = ROOT / 'proposals' / 'ZombieSiege殭屍圍城'
OUT = PROP / 'ZOMBIESIEGE_第2批生圖單.md'
SRC = HERE / 'source' / 'zombie-siege'

GREEN, MAGENTA = 'pure green #00ff00', 'pure magenta #ff00ff'
PIX = ('1980s B-movie zombie comedy in 16-bit pixel art, crisp hard-edged square pixels on one strict grid, every pixel the same size, limited '
       'palette of about 32 colours, key light from the top-left, a dark purple-black outline, 3-4 shading steps per material, no anti-aliasing, no '
       'blur, no glow, no gradients. Match the palette, outline thickness and shading of the attached reference images exactly. Original design, funny '
       'and harmless.')
CLEAN = (' No blood, no gore, no wounds, no text, no letters, no numbers, no logos, no brand marks, no three-stripe patterns, no sparkles, no stars '
         'in the air.')
STYLE = PIX + CLEAN


def bg_line(bg=GREEN, between=False):
    rule = 'Do not use green anywhere in the drawing.' if bg == GREEN else 'Do not use that magenta anywhere in the drawing; tongues are coral red.'
    return f'Background: one flat {bg} colour everywhere{", including between the cells" if between else ""}, no gradient and no noise. {rule}'


def cells_text(poses):
    return ' '.join(f'Cell {i + 1}: {p}.' for i, p in enumerate(poses))


def grid_layout(n, what, extra, bg=GREEN):
    empty = f' Cells {n + 1} to 8 stay completely empty background.' if n < 8 else ''
    return ('Layout: the 1792x1024 canvas is a grid of 2 rows x 4 columns of equal cells (each 448x512 pixels), read left to right, top row first '
            f'(cell 1 to cell {n}).{empty} One {what} per cell, centred in its cell, never touching the cell edges or another drawing, every drawing at '
            f'exactly the same scale and the same fixed camera. {extra} Only the pose or state changes from cell to cell, like neighbouring frames of an '
            'animation. No frame numbers, labels, grid lines, borders, motion lines, speed lines, impact flashes, muzzle flashes, bullets, particles, '
            'ground shadows or background objects. ' + bg_line(bg, True))


# ── B 倖存者 ──────────────────────────────────────────────────────────────────────
PEOPLE = {
    'SH': dict(zh='警長', ref='batch1/SH-ref-v2.png', loose='hat brim and the ends of the moustache',
               who=('Character (match the attached reference exactly): a stocky retired sheriff in his sixties, side view facing RIGHT. A wide tan cowboy '
                    'hat, white hair, a huge white walrus moustache, heavy half-closed eyes, a brown vest with a gold star over a cream shirt with rolled '
                    'sleeves, blue jeans, a big gold buckle, brown boots, one oversized toy-like revolver.')),
    'CH': dict(zh='啦啦隊長', ref='batch1/CH-ref-v2.png', loose='ponytail and the pom-pom',
               who=('Character (match the attached reference exactly): an athletic adult woman of about thirty, a cheer captain, side view facing RIGHT. A '
                    'long dark brown ponytail with a pink band, a confident grin, a pink and white zipped jacket, dark grey leggings, plain white trainers '
                    'with pink soles, a pink pom-pom at her belt, a fat white confetti cannon with one pink stripe.')),
    'CR': dict(zh='外送員', ref='batch1/CR-ref-v2.png', loose='shoulder straps and the delivery box on his back',
               who=('Character (match the attached reference exactly): a lanky adult man in his late twenties, a nervous food courier, side view facing '
                    'RIGHT. A round yellow scooter helmet with the visor up, wide eyes, light stubble, a yellow jacket with one white sleeve band, blue-grey '
                    'trousers, grey knee pads, plain grey and white shoes, fingerless gloves, a big square yellow delivery box on his back, one plain flat '
                    'pizza box.')),
}
I0 = 'exactly the standing pose of the reference'
S16, S15 = 'K1–K7 在 1、3、…、13；K8 在 16', 'K1–K8 在 1、3、…、15'
REL = '；第 7 張（K4）出手'
# (代號, 中文, 總張數, 位置, 什麼時候播, {人: 每格姿勢})
ACTS = [
    ('watch', '備戰', 12, 'K1–K5 在 1、3、5、7、9；K6 在 12', '按下轉動後，停在最後一張看盤', {
        'SH': [I0, 'lowers the revolver to his hip', 'pushes the hat brim up with the barrel', 'narrows his eyes, chin forward', 'shifts his weight to the front foot, revolver held low in front',
               'holds the lean, revolver level at his belt, watching the board'],
        'CH': [I0, 'bounces once, cannon hugged close', 'tosses the ponytail back', 'plants the front foot forward', 'lifts the cannon to her shoulder', 'holds the lean, cannon on the shoulder, eyes on the board'],
        'CR': [I0, 'pulls the pizza box in against his chest', 'tightens a shoulder strap', 'peeks right over the top of the box', 'bends his knees, box held in both hands', 'holds the crouch, only his eyes above the box'],
    }),
    ('shoot', '射擊', 16, S16 + REL, '第 1 輪有倖存者時，對那一列開槍。出手那張接彈道', {
        'SH': [I0, 'swings the revolver down past his hip', 'raises it to eye level, elbow bent, one eye closed', 'RELEASE: arm straight out to the RIGHT at shoulder height, barrel level, hammer down',
               'recoil: forearm kicked up, shoulders pushed back, hat hopping 3 pixels', 'arm level again for a second shot, teeth clenched under the moustache', 'blows across the tip of the barrel, eyebrow up', I0],
        'CH': [I0, 'swings the cannon back to her left hip', 'steps forward, cannon coming round', 'RELEASE: cannon thrust out to the RIGHT at waist height, both arms straight, mouth open shouting',
               'recoil: pushed back onto her back foot, ponytail flying forward', 'catches her balance, cannon mouth pointing up', 'spins the cannon round in one hand, laughing', I0],
        'CR': [I0, 'draws the pizza box back across his body like a frisbee', 'wound up, body twisted to the left, front foot lifted', 'RELEASE: arm flung out to the RIGHT at chest height, fingers open, the hand EMPTY',
               'follow-through: arm across his body, stumbling one step forward, hand empty', 'shades his eyes with one hand, looking right', 'pulls a new pizza box from the box on his back', I0],
    }),
    ('reshoot', '再射升級', 16, S16 + REL, 'FG 同一列再射、已黏住的 W 加一倍', {
        'SH': [I0, 'holsters the revolver', 'pulls a short fat toy-like pump shotgun with an orange stock from behind his back', 'RELEASE: shotgun at the shoulder, levelled to the RIGHT, both hands on it, knees bent',
               'big recoil: leaning far back, the front boot off the ground', 'pumps the handle, one hand sliding back', 'rests the shotgun on his shoulder', 'exactly the standing pose of the reference, revolver in hand, no shotgun'],
        'CH': [I0, 'hooks the cannon onto her belt', 'lifts a big white and pink megaphone to her mouth, deep breath, cheeks full', 'RELEASE: leans far out to the RIGHT, shouting through the megaphone with all her strength',
               'still shouting, one fist pumping down', 'lowers the megaphone, out of breath', 'twirls the megaphone on one finger', 'exactly the standing pose of the reference, confetti cannon in both hands, no megaphone'],
        'CR': [I0, 'tucks the pizza box under his arm', 'heaves a big round scooter headlamp out of the box on his back, both arms round it', 'RELEASE: holds the headlamp out to the RIGHT in both hands, its yellow glass lit, his face turned away, eyes shut',
               'still holding it out, peeking with one eye', 'the headlamp dark again, sagging in his arms', 'stuffs it back into the box on his back', I0],
    }),
    ('dawn', '天亮', 16, S16, 'FG 第 10 轉射擊之後，全部倍數翻倍', {
        'SH': [I0, 'raises his free hand to shade his eyes, looking up to the right', 'takes his hat off slowly, white hair ruffled', 'holds the hat against his chest, eyes shut, small smile', 'peak: throws the arm with the hat high overhead',
               'arm still high, waving the hat', 'puts the hat back on, tilting it down', I0],
        'CH': [I0, 'looks up to the right, mouth open', 'grabs the pom-pom from her belt', 'winds up low, knees bent', 'peak: arms thrown high in a V, pom-pom in one hand, the cannon in the other', 'on tiptoe, arms still up, ponytail swinging',
               'arms down, pom-pom back on the belt', I0],
        'CR': [I0, 'looks up to the right, eyes huge', 'drops his shoulders in relief, knees soft', 'pushes the helmet back off his brow', 'peak: both arms high, pizza box held up like a trophy, crying with joy',
               'squeezes a small red bicycle horn in one raised hand', 'wipes his eyes on his sleeve', I0],
    }),
    ('win-small', '小反應', 15, S15, '小獎', {
        'SH': [I0, 'one eyebrow lifts', 'nods slowly once', 'twirls the revolver on one finger', 'peak: the revolver a full turn round, tiny smile under the moustache', 'catches the grip', 'touches the hat brim with two fingers', I0],
        'CH': [I0, 'little hop', 'fist pulled in at her waist', 'high knee lift', 'peak: punches one fist up at head height', 'winks toward the board', 'foot down, cannon back in both hands', I0],
        'CR': [I0, 'blinks, looks at the board', 'points at himself: me?', 'grins with relief', 'peak: small fist pump, elbow tight', 'nearly drops the box, catches it', 'breathes out', I0],
    }),
    ('win-big', '大反應', 16, S16, '大獎', {
        'SH': [I0, 'freezes, both eyes wide open for once', 'crouches, slapping his knee', 'rises, revolver swinging up', 'peak: revolver pointed straight up, the other arm waving the hat high', 'stamps a little boot dance, left heel out',
               'boot dance, right heel out', I0],
        'CH': [I0, 'deep crouch, arms gathered', 'springs up', 'peak: star jump, both feet off the ground, arms and legs spread wide', 'lands in a lunge, one arm straight up', 'spins, ponytail wrapping round her', 'hand on hip, chin up, big grin', I0],
        'CR': [I0, 'mouth falls open, box slipping', 'throws the pizza box up into the air', 'peak: jumps with both fists high, the box spinning 15 pixels above him', 'lands on one foot, arms windmilling', 'catches the box flat on his helmet',
               'balances it there, arms spread, proud', I0],
    }),
    ('win-big-low', '低動作版大反應', 15, S15, '直式畫面上方空間不夠時', {
        'SH': [I0, 'eyes open wide', 'slaps his knee', 'peak: belly laugh, head back, hands on his belt', 'shoulders shaking', 'wipes one eye', 'pats the gold star', I0],
        'CH': [I0, 'crouches', 'rises, fists at chest height', 'peak: both arms out wide at shoulder height, pom-pom in one hand', 'shimmies to the left', 'shimmies to the right', 'arms down', I0],
        'CR': [I0, 'mouth falls open', 'hugs the pizza box', 'peak: runs on the spot, knees high at waist level', 'runs on the spot, other knee', 'hands on his knees, laughing', 'straightens up', I0],
    }),
    ('sigh', '失望', 15, S15, '期待落空、線被殭屍擋住', {
        'SH': [I0, 'shoulders rise in a held breath', 'long breath out, moustache fluttering', 'pulls the hat down over his eyes', 'head hanging, revolver limp at his side', 'pushes the hat back up with one finger', 'rolls his shoulders, stares right', I0],
        'CH': [I0, 'shoulders rise in a held breath', 'breath out, shoulders drop', 'cannon lowered to the ground, leaning on it', 'puffs a strand of hair out of her face', 'shakes her head', 'slaps her own cheeks, determined', I0],
        'CR': [I0, 'shoulders rise in a held breath', 'breath out, whole body sags', 'the helmet visor drops shut over his eyes', 'stands with arms hanging, visor shut', 'pushes the visor up', 'gulps and nods to himself', I0],
    }),
    ('flourish', '招牌小動作', 15, S15, '待機久了穿插；選角卡也用這段', {
        'SH': [I0, 'takes a toothpick from the vest pocket', 'puts it in the corner of his mouth', 'polishes the gold star with his sleeve', 'admires the star', 'chews the toothpick, looking right', 'flicks the toothpick away', I0],
        'CH': [I0, 'takes the pom-pom from her belt', 'shakes it at chest height', 'tosses it up to head height', 'spins on one foot under it', 'catches it behind her back', 'hooks it back on the belt', I0],
        'CR': [I0, 'opens the lid of the pizza box a little', 'sniffs, eyes closed, happy', 'looks left and right', 'takes one slice of pizza', 'bites it, cheeks full', 'shuts the box guiltily, mouth full', I0],
    }),
]
NKEYS = {12: 6, 15: 8, 16: 8}


def person_prompt(code, poses):
    p = PEOPLE[code]
    extra = ('In every cell the feet stand on that cell\'s own ground line at 95% of the cell height unless the pose leaves the ground; standing upright the '
             'figure is 70% of the cell height, so there is free room above the head for raised arms and jumps. The figure faces RIGHT, toward the game '
             'board, and stays fully inside its own cell, props included.')
    return (f'{STYLE}\n\n{p["who"]} Same face, same clothes, same colours and same proportions in every cell. A thin dawn-orange (#ffb060) rim light runs '
            'only along the RIGHT-hand edges, inside the dark outline.\n\n' + grid_layout(len(poses), 'full-body figure', extra)
            + f'\n\nLet the {p["loose"]} trail one frame behind the body.\n\n' + cells_text(poses))


# ── A 靜止圖 ──────────────────────────────────────────────────────────────────────
ICON = ('Canvas 1254x1254. Draw it as a sprite on a 42x42 pixel grid, scaled up so that every art pixel is one crisp square block of the same size (about '
        '25 screen pixels). One object only, no person, centred, filling about 88% of the canvas width or height.')
TILE = ('Canvas 1254x1254. Draw it on a 60x44 pixel grid, scaled up so that every art pixel is one crisp square block of the same size (about 19 screen '
        'pixels). The drawing area is a rectangle 60 wide by 44 tall (15:11), about 1140 screen pixels wide, centred, with empty background above and below it.')
BUST = ('Shown from the chest up only: the flat cut lies exactly on the bottom edge of the drawing area and the hair or hat touches its top edge. The head is '
        'very big, about 60% of the drawing height. Few, large shapes: it is shown only 70 screen pixels wide in the game. The arms stay inside the drawing '
        'area. A thin dawn-orange rim light on the right-hand edges, inside the dark outline.')
LOW = 'Calmer and less saturated than the high symbols, the same finish as the attached soda can.'
ZEYE = 'Each eye is one big plain white circle about 7 art pixels wide with a 2 pixel dark pupil, nothing drawn over it.'


def still(body, *parts, bg=GREEN):
    return '\n\n'.join([STYLE, body, *parts, bg_line(bg)])


ZREF = {'ZO': 'batch1/ZO-ref-v2.png', 'ZC': 'batch0/ZC-direction.png', 'ZJ': 'batch1/ZJ-ref-v2.png'}
STILLS = [  # 代號, 中文, 點, 參考圖, 底色, 用途, 提示詞
    ('H1-still', 'H1 霰彈槍（第 1 批缺的）', '42×42', '`batch1/B1-L1.png`、`batch1/SH-ref-v2.png`', GREEN, '最高獎',
     still(ICON, 'Object: one chunky cartoon toy pump-action blaster, lying diagonally from the bottom left to the top right, short and fat: a bright orange-brown '
           'wooden stock and pump handle, a thick blue-grey barrel with a wide round mouth, one gold band. Simple toy shapes, no realistic detail, no smoke.')),
    ('W-still', 'W 被射倒的殭屍（重畫）', '60×44', '`batch1/B1-W.png`、`batch1/ZO-ref-v2.png`', MAGENTA, '取代 B1-W；全盤最亮的一格',
     still(TILE, 'Object: the game\'s wild tile, straight-on front view, filling the whole drawing area. A BRIGHT lime green (#a6d24a) panel with a thin cream inner '
           'border line and a dark outline; no dark green panel. In front of it one very big knocked-out zombie face seen from the front, 34 art pixels wide, cut off at '
           'the chin by the plate below: darker moss green skin so it stands out from the panel, messy brown hair with one tuft, both eyes big white circles with one bold '
           'dark X in each, the coral red tongue hanging out sideways over the plate, two square teeth. No glasses. Behind the head one bold round golden (#ffd23a) target ring '
           '40 pixels wide and 3 pixels thick with four short bars; the head overlaps the ring.',
           'The bottom 13 art pixels of the tile are one completely plain dark purple-black plate, 52 wide, with nothing drawn on it: the game writes there.')),
    ('S-still', 'S 信號彈（重畫）', '42×42', '`batch1/B1-S.png`（不要像它）、`batch1/B1-L1.png`', GREEN, '取代 B1-S',
     still(ICON, 'Object: a rescue signal rocket bursting upward, drawn as one bold emblem: a short fat red rocket flare with a cream nose cone and two small red fins '
           'points straight up, and behind its upper half stands one big flat round burst with twelve blunt triangular rays in orange with a pale yellow centre. A short '
           'chunky cream smoke puff at the bottom. It must read as a signal rocket at 70 pixels wide, not as a torch, a flashlight, a candle or dynamite.')),
    ('ZO-still', 'Z 殭屍上班族（盤面重畫）', '60×44', '`batch1/ZO-ref-v2.png`、`batch1/B1-Z.png`（構圖）', MAGENTA, '取代 B1-Z',
     still(TILE, 'Object: the attached office zombie, side view facing LEFT, both green hands reaching out to the LEFT. Brown hair with one tall tuft, orange lanyard, teal '
           'vest, cream sleeves. The glasses are pushed up onto the hair as two simple dark squares. ' + ZEYE, BUST, bg=MAGENTA)),
    ('ZC-still', 'Z 殭屍店員（盤面用）', '60×44', '`batch0/ZC-direction.png`、`batch2/ZO-still.png`（比例）', MAGENTA, '第二種造型',
     still(TILE, 'Object: the attached supermarket clerk zombie, side view facing LEFT, both green hands reaching out to the LEFT. Grey curly hair, orange sun visor, orange '
           'apron straps over a cream shirt. No basket. ' + ZEYE, BUST, bg=MAGENTA)),
    ('ZJ-still', 'Z 殭屍慢跑者（盤面用）', '60×44', '`batch1/ZJ-ref-v2.png`、`batch2/ZO-still.png`（比例）', MAGENTA, '第三種造型',
     still(TILE, 'Object: the attached jogger zombie, side view facing LEFT, both green hands reaching out to the LEFT. Ginger hair, one plain blue headband, orange '
           'headphones round the neck, cream jacket with plain blue shoulders. ' + ZEYE, BUST, bg=MAGENTA)),
    ('CH-still', 'SV 啦啦隊長（盤面用）', '60×44', '`batch1/CH-ref-v2.png`、`batch1/B1-SV.png`（構圖、比例）', GREEN, '第 1 輪的倖存者',
     still(TILE, 'Object: the attached cheer captain, side view facing RIGHT, the white and pink confetti cannon held in front of her chest pointing RIGHT, the ponytail '
           'swinging out to the left.', BUST)),
    ('CR-still', 'SV 外送員（盤面用）', '60×44', '`batch1/CR-ref-v2.png`、`batch1/B1-SV.png`（構圖、比例）', GREEN, '第 1 輪的倖存者',
     still(TILE, 'Object: the attached courier, side view facing RIGHT, one flat pizza box held up in front of his chest toward the RIGHT, the top of the yellow delivery '
           'box visible behind his shoulder.', BUST)),
    ('H2-still', 'H2 急救箱', '42×42', '`batch1/B1-L1.png`、`batch1/B1-SV.png`', GREEN, '高獎',
     still(ICON, 'Object: one chubby white first-aid case with rounded corners, a dark grey handle on top, two gold latches, and one big plain red HEART in the middle of the '
           'front. No cross of any kind. Seen from the front, slightly from above.')),
    ('H3-still', 'H3 罐頭糧食', '42×42', '`batch1/B1-L1.png`（不能像汽水罐）', GREEN, '高獎',
     still(ICON, 'Object: a pyramid of three short wide food tins, two below and one on top, with thick steel rims: the lower two have plain orange and plain teal paper bands, the '
           'top one a plain gold band and a half-open curled lid. Wide flat tins, clearly not drink cans.')),
    ('H4-still', 'H4 對講機', '42×42', '`batch1/B1-L1.png`', GREEN, '高獎',
     still(ICON, 'Object: one thick rugged walkie-talkie standing upright, slightly tilted: a mustard yellow (#cd7f03) body with dark grey corners, a short fat black antenna, a '
           'round speaker grille of a few big holes, one small red lamp and one knob on top.')),
    ('L2-still', 'L2 麥片盒', '42×42', '`batch1/B1-L1.png`', GREEN, '低獎',
     still(ICON, 'Object: one tall rectangular cereal box, dull red with a plain cream panel showing one simple bowl shape, the top flap torn open, two loose cereal rings at '
           'its foot. ' + LOW)),
    ('L3-still', 'L3 電池', '42×42', '`batch1/B1-L1.png`', GREEN, '低獎',
     still(ICON, 'Object: two short fat batteries side by side, tilted, each half copper-brown and half dark grey with a small steel cap. No plus or minus signs. ' + LOW)),
    ('L4-still', 'L4 膠帶', '42×42', '`batch1/B1-L1.png`', GREEN, '低獎',
     still(ICON, 'Object: one thick roll of silver-grey duct tape seen at an angle, a big round dark hole through the middle, one short strip peeling off at the lower right. '
           + LOW)),
]

# ── C 盤面逐格 ────────────────────────────────────────────────────────────────────
REST = 'at rest, exactly the attached still'
SV_ACT = {
    'SH': [REST, 'pulls the revolver back to his cheek, one eye closed', 'RELEASE: arm pushed out to the RIGHT, revolver level, mouth tight', 'recoil: revolver kicked up, hat hopping 3 pixels', 'second shot, revolver level again',
           'recoil again, smaller', 'blows across the barrel'],
    'CH': [REST, 'cannon pulled back against her shoulder, cheeks puffed', 'RELEASE: cannon thrust out to the RIGHT, shouting', 'recoil: pushed back 3 pixels, ponytail flying forward', 'cannon mouth pointing up', 'laughing, head back', 'cannon coming down'],
    'CR': [REST, 'the pizza box drawn back past his shoulder', 'RELEASE: arm flung out to the RIGHT, hand open and EMPTY', 'leaning forward after the throw, hand empty', 'peeks right with one hand over his eyes', 'reaches back over his shoulder', 'brings a new pizza box round'],
}
ZOMBIES = {
    'ZO': dict(zh='上班族', what='the office zombie with brown tufted hair, orange lanyard and teal vest', hat='the square glasses'),
    'ZC': dict(zh='店員', what='the clerk zombie with grey curls, orange visor and orange apron', hat='the orange sun visor'),
    'ZJ': dict(zh='慢跑者', what='the jogger zombie with ginger hair, plain blue headband and orange headphones', hat='the blue headband'),
}
BLOCK = {
    'ZO': [REST, 'turns his head toward the viewer', 'raises one flat green palm: stop', 'both palms raised', 'peak: arms folded across his chest, chin up, smug', 'shakes his head to the left', 'shakes his head to the right', REST],
    'ZC': [REST, 'turns her head toward the viewer', 'puts one hand behind her ear: what?', 'wags one green finger', 'peak: both hands on her hips, eyes narrowed', 'wags the finger the other way', 'sticks out her tongue', REST],
    'ZJ': [REST, 'turns his head toward the viewer', 'puts the headphones over his ears', 'nods to the music, eyes shut', 'peak: both arms out in a lazy shrug', 'nods the other way', 'pulls the headphones down again', REST],
}


def z_land(_z):
    return ['falling, body stretched 3 pixels taller, arms and hair up', 'still falling, legs and body stretched, eyes wide', 'touches down on the bottom edge, squashed 6 pixels lower, arms splayed', 'bounces up 3 pixels, hair late',
            'down again, squashed 2 pixels', 'sways to the left, one arm dangling', 'sways to the right, both arms coming up', REST]


def z_hit(z):
    hat = ZOMBIES[z]['hat']
    return [REST, 'startled, both eyes popping 3 pixels bigger, hands flung up', f'head snapped back to the RIGHT, {hat} flying off up to the right', f'body bent far back to the RIGHT, arms trailing left, {hat} at the top right of the cell',
            'both eyes now a bold dark X, tongue out, still leaning back', 'swings forward again like a spring, limp', 'wobbles upright, tongue swinging', 'slumped with the head in the middle facing the viewer, X eyes, tongue out, tiny smile']


SYM = {  # 碼: (中文, 參考圖, 物件一句, 7 格小戲)
    'H1': ('霰彈槍：上膛', 'batch2/H1-still.png', 'the toy pump blaster', [REST, 'dips 3 pixels, the pump handle slides back 5 pixels', 'the pump handle slams forward, the whole thing jumping 4 pixels up', 'tilted up 15 degrees, barrel high',
           'kicks back 4 pixels to the lower left', 'pump handle back and forward once more, level', 'settles 1 pixel below its place']),
    'H2': ('急救箱：彈開', 'batch2/H2-still.png', 'the white first-aid case with the red heart', [REST, 'squashes 4 pixels, both latches flipped open', 'the lid springs open, rolls of white bandage jumping out', 'bandage uncoiling high above, the case stretched tall',
           'the bandage falls back, one end hanging over the edge', 'the lid slams shut, the case squashed 3 pixels', 'the heart 3 pixels bigger, one beat']),
    'H3': ('罐頭：疊高', 'batch2/H3-still.png', 'the three food tins', [REST, 'all tins sink 2 pixels', 'the three tins hop up into one tall wobbly tower', 'the tower leans to the left', 'the tower leans to the right', 'the tower drops back into the pyramid, top tin still in the air',
           'the top tin lands, the lower two pushed 1 pixel apart']),
    'H4': ('對講機：呼叫', 'batch2/H4-still.png', 'the yellow walkie-talkie', [REST, 'crouches 3 pixels, the antenna pulled in', 'the antenna shoots out to double length, the red lamp bright', 'shaking, tilted 8 degrees to the left', 'shaking, tilted 8 degrees to the right',
           'hops 5 pixels up, lamp dark', 'lands, the antenna half in, lamp bright']),
    'L1': ('汽水：噴發', 'batch1/B1-L1.png', 'the dented blue soda can', [REST, 'shaken, tilted 10 degrees to the left', 'shaken, tilted 10 degrees to the right', 'bulging 2 pixels wider, the tab lifted', 'a chunky cream foam fountain bursts 10 pixels out of the top, the can squashed',
           'the foam falls over both sides of the lid', 'a last small foam drop, the can back in shape']),
    'L2': ('麥片盒：倒出', 'batch2/L2-still.png', 'the red cereal box', [REST, 'leans back 8 degrees', 'jumps 4 pixels, tipping over to the right', 'tilted 60 degrees to the right, cereal rings pouring from the top', 'shakes out the last rings', 'swings back upright, the flap waving', 'lands, squashed 2 pixels']),
    'L3': ('電池：通電', 'batch2/L3-still.png', 'the two copper batteries', [REST, 'the two batteries pull 3 pixels apart', 'they snap together, both jumping 3 pixels', 'one short thick yellow zigzag bolt joins the two steel caps', 'the bolt drawn the other way round, both batteries stiff and tall',
           'the bolt gone, both leaning on each other', 'settling, 1 pixel apart']),
    'L4': ('膠帶：滾動', 'batch2/L4-still.png', 'the roll of grey duct tape', [REST, 'rolls 4 pixels to the left, the loose strip dragged', 'rolls 6 pixels to the right, the strip pulled out long', 'the strip snaps out straight to the right, taut', 'the roll spins, the strip winding back in', 'hops 3 pixels, strip short again',
           'lands, squashed 2 pixels']),
    'S': ('信號彈：升空', 'batch2/S-still.png', 'the red signal rocket with the round orange burst', [REST, 'the rocket sinks 4 pixels, the burst shrunk to half', 'the burst gone, the rocket shaking, a big smoke puff at the bottom', 'the rocket shoots 6 pixels up, stretched, smoke below',
          'the burst pops open 3 pixels bigger than at rest, pale yellow all over', 'the burst turned by half a ray, orange again', 'the burst back to its size, the rocket 1 pixel high']),
}
W_STICK = [REST, 'the golden ring shrunk to 30 pixels, tight round the face, cheeks squeezed', 'the ring slammed back out, 2 pixels bigger than at rest, the whole tile squashed 2 pixels', 'one strip of silver-grey tape laid diagonally over the top left corner of the tile',
           'a second strip over the top right corner', 'strips over both lower corners, clear of the plain plate', 'all four strips pressed flat, the tile 1 pixel smaller', 'final state: the tile at its normal size with the four corner strips']


def board_prompt(ref_what, poses, wide, bg, face=''):
    extra = (f'At rest the drawing is {wide} of the cell width and sits in the middle of the cell, so there is free room on every side for the moves. {face}The attached '
             'still shows the exact design: same parts, same colours, same proportions in every cell.')
    return f'{STYLE}\n\nObject: {ref_what}, exactly as in the attached still.\n\n' + grid_layout(len(poses), 'drawing', extra, bg) + '\n\n' + cells_text(poses)


# (代號, 中文, 參考圖, 點, 底色, 總張數, 說明, 物件, 姿勢, 靜止格)
BOARD = []
for _c, _p in SV_ACT.items():
    BOARD.append((f'SV{_c}-act', f'SV {PEOPLE[_c]["zh"]}：盤面射擊', 'batch1/B1-SV.png' if _c == 'SH' else f'batch2/{_c}-still.png', '84×68', GREEN, 15, '7 張關鍵＋7 張中間＋最後回到靜止圖；第 5 張（K3）出手',
                  f'the board portrait of the {dict(SH="sheriff", CH="cheer captain", CR="courier")[_c]}, cut off flat at the chest', _p, 1))
for _z, _d in ZOMBIES.items():
    _n = f'{_d["what"]}, cut off flat at the chest'
    BOARD.append((f'{_z}-land', f'Z {_d["zh"]}：落地', f'batch2/{_z}-still.png', '84×68', MAGENTA, 15, f'8 張關鍵＋7 張中間；{S15}', _n, z_land(_z), 8))
    BOARD.append((f'{_z}-hit', f'Z {_d["zh"]}：被射中', f'batch2/{_z}-still.png', '84×68', MAGENTA, 16, f'8 張關鍵＋8 張中間；最後一張接 W；{S16}', _n, z_hit(_z), 1))
    BOARD.append((f'{_z}-block', f'Z {_d["zh"]}：擋線', f'batch2/{_z}-still.png', '84×68', MAGENTA, 15, f'8 張關鍵＋7 張中間；{S15}', _n, BLOCK[_z], 1))
for _c, (_zh, _ref, _o, _p) in SYM.items():
    BOARD.append((f'{_c}-act', f'{_c} {_zh}', _ref, '64×64', GREEN, 15, '7 張關鍵＋7 張中間＋最後回到靜止圖', _o, _p, 1))
BOARD.append(('W-stick', 'W 黏住：準星釘下、貼膠帶', 'batch2/W-still.png', '84×68', MAGENTA, 8, '8 張全畫，不補中間格', 'the bright lime wild tile with the knocked-out zombie face', W_STICK, 1))


# ── D 彈道、載具 ──────────────────────────────────────────────────────────────────
def sheet8(obj, poses, wide, bg=GREEN):
    return (f'{STYLE}\n\nObject: {obj}.\n\n' + grid_layout(len(poses), 'drawing', f'The drawing at its largest is {wide} of the cell width.', bg) + '\n\n' + cells_text(poses))


PARTS = [  # 代號, 中文, 點, 參考圖, 用途, 提示詞
    ('proj-pizza', '外送員彈道：披薩盒旋轉', '32×24', '`batch1/CR-ref-v2.png`', '沿那一列飛過；8 張循環',
     sheet8('one flat closed square cardboard pizza box, flying flat like a frisbee, seen slightly from above', ['one corner pointing at the viewer'] + [f'turned clockwise by {i * 11} degrees' for i in range(1, 8)], '60%')),
    ('proj-confetti', '啦啦隊長彈道：紙花彈', '32×32', '`batch1/CH-ref-v2.png`', '飛行 4 張循環，命中散開 4 張',
     sheet8('a round ball packed from pink, white and yellow paper strips', ['the ball, two strips trailing to the left', 'the ball turned a quarter, strips trailing to the left', 'turned a half', 'turned three quarters', 'bursting: the ball 1.5 times bigger, strips loosening',
            'burst open: about twelve big flat paper strips flying outward in a ring', 'the strips further out and turning, the centre empty', 'six strips left, drooping'], '70%')),
    ('veh-heli', '援軍直升機', '176×80', '`batch1/B1-bg-mg.png`、`batch1/SH-ref-v2.png`', 'SFG 開場從右側飛過、投下 W；旋翼 4 張循環',
     sheet8('one chubby toy-like rescue helicopter, side view facing LEFT, blue-grey body with one wide plain orange band, a big round window, an open side door, landing skids, no markings', ['main rotor blade seen full length', 'rotor blade at two thirds of its length',
            'rotor blade very short, almost end-on', 'rotor blade at two thirds, the other end nearer'], '88%')),
    ('veh-tank', '反攻坦克', '160×96', '`batch2/veh-heli.png`', 'MFG 開場從右側開進來；履帶 4 張循環，再加急停、開砲、後座、回位',
     sheet8('one short fat cartoon tank, side view facing LEFT, blue-grey steel with one wide plain orange band, a round turret, a very short wide barrel plugged with a tan plunger, no markings', ['driving, tracks position 1', 'driving, tracks position 2',
            'driving, tracks position 3', 'driving, tracks position 4', 'braking hard, nose dipped 4 pixels', 'barrel shortened 4 pixels, body rocked back', 'body rocked forward', 'standing still, level'], '88%')),
]

# ── E 場景 ────────────────────────────────────────────────────────────────────────
SCENE = STYLE.replace('No blood', 'Dithering is allowed only in the sky. No blood')
TALL = ('One full background illustration filling the whole 1024x1792 canvas (no transparency, no key colour), drawn on a 292x512 pixel grid, no people and no zombies. Keep '
        'everything important inside the middle 82% of the width. MIDDLE half: plain sky with very low detail, because the game board covers it. ')
EDIT = 'IMAGE EDIT of the attached scene: keep the image size, the drawing style, the camera, the horizon and the position of every object that is not mentioned. '
MG = '`batch1/B1-bg-mg.png`'
SCENES = [
    ('BG-mg-far', '主遊戲屋頂：乾淨底圖（圖片編輯）', '512×300', MG, '人物站的位置清空；會動的東西拿掉',
     EDIT + 'Remove these and paint what is behind them: the shopping trolleys and cardboard boxes on the left, the pink and grey neon trolley shape inside the sign frame (leave the '
     'empty steel frame with its cross bars), the hanging bed sheet (leave the two posts and the washing line). In place of the trolleys only the low parapet and the plain '
     'concrete roof. No new objects.'),
    ('BG-mg-port', '主遊戲屋頂：直式', '292×512', '`batch2/BG-mg-far.png`', '手機直式',
     f'{SCENE}\n\n{TALL}Subject: the same supermarket roof at dusk as the attached scene, recomposed for a tall screen. TOP quarter: the wooden water tower on the left, the empty '
     'sign frame on the right, purple sky. BOTTOM quarter: the parapet, the city skyline with thin smoke, the lilac-grey concrete roof.'),
    ('BG-mg-obj-neon', '屋頂物件：霓虹推車招牌', '120×88', MG, '程式切換亮燈，做出接觸不良',
     sheet8('only the large neon shopping trolley sign from the attached scene, made of thick tubes, without the steel frame', ['all tubes off, grey', 'left half lit pink, right half grey, as in the scene', 'only the handle and one wheel lit pink', 'all tubes lit pink'], '88%')),
    ('BG-mg-obj-sheet', '屋頂物件：床單飄動', '80×72', MG, '右下角，8 張循環',
     sheet8('only the pale cream bed sheet from the attached scene with its two wooden pegs, the pegs fixed in the same place in every cell', ['hanging straight', 'the lower edge pushed 3 pixels to the left', 'billowing to the left, a big fold in the middle', 'the fold travelling to the left edge',
            'falling back', 'the lower edge 3 pixels to the right', 'a small fold on the right', 'almost straight'], '80%')),
    ('BG-mg-obj-walkers', '遠景物件：殭屍剪影慢走', '40×32', '`batch0/ZC-direction.png`、`batch1/ZO-ref-v2.png`', '在左右兩側的遠方屋頂，8 張循環',
     sheet8('one small shuffling zombie as a flat single-colour dark purple silhouette, side view facing LEFT, both arms reaching forward, no inner detail', ['left foot forward', 'weight moving onto it', 'back foot dragging', 'back foot passing', 'right foot forward', 'weight moving onto it',
            'back foot dragging', 'back foot passing'], '45%')),
    ('BG-fg-far', 'FG 深夜（圖片編輯）', '512×300', '`batch2/BG-mg-far.png`', '死守到天亮的背景',
     EDIT + 'Change only the time of day to deep night: a dark blue-violet sky with a few single-pixel pale dots and a big low pale moon behind the sign frame on the right, a cool moonlight '
     'edge on the water tower and the parapet, warm orange light from small fires far away behind the skyline on both sides. Keep clear mid-tones and visible detail, no large black areas.'),
    ('BG-fg-port', 'FG 深夜：直式（圖片編輯）', '292×512', '`batch2/BG-mg-port.png`、`batch2/BG-fg-far.png`（配色）', '手機直式',
     EDIT + 'The first image is the one to edit. Change only the time of day to deep night with exactly the colours, moon and moonlight of the second image.'),
    ('BG-dawn-far', '天亮（圖片編輯）', '512×300', '`batch2/BG-mg-far.png`', 'FG 第 10 轉，由程式從深夜淡入',
     EDIT + 'Change only the time of day to sunrise: a big half sun just above the skyline at the right, bands of pale yellow, orange and soft pink sky, long warm light on the water tower, the '
     'parapet and the roof, no smoke. Bright, hopeful and warm.'),
    ('BG-dawn-port', '天亮：直式（圖片編輯）', '292×512', '`batch2/BG-mg-port.png`、`batch2/BG-dawn-far.png`（配色）', '手機直式',
     EDIT + 'The first image is the one to edit. Change only the time of day to sunrise with exactly the colours, sun and light of the second image.'),
    ('BG-fg-obj-flare', 'FG 物件：照明彈緩降', '32×48', '`batch2/S-still.png`', '左右兩側偶爾落下，6 張循環',
     sheet8('one small burning red flare hanging from a little cream parachute', ['swung 4 pixels to the left', 'swinging back', 'in the middle, flame taller', 'swung 4 pixels to the right', 'swinging back', 'in the middle, flame shorter'], '40%')),
    ('BG-fg-obj-climb', 'FG 物件：殭屍爬上屋簷又掉下去', '64×56', '`batch0/ZC-direction.png`', '右側屋簷，偶發一次；洋紅底',
     sheet8('the attached clerk zombie climbing up from behind a wall; everything below the straight flat line across the middle of the cell is hidden and stays empty background', ['two green hands gripping the line', 'the orange visor and eyes appear above it',
            'head and shoulders above it, grinning', 'one elbow over the line', 'waving at the viewer', 'slipping, eyes wide', 'only the two hands left, fingers sliding', 'one hand left, waving goodbye'], '60%', MAGENTA)),
    ('BG-sfg-far', '援軍／反攻（圖片編輯）', '512×300', '`batch2/BG-fg-far.png`、`batch2/veh-heli.png`', '300×、500× 的背景',
     EDIT + 'The first image is the one to edit; the second shows the vehicle colours. Add on the far LEFT, beside the water tower, a tall steel searchlight stand with a big round lamp, lamp glass pale '
     'yellow, no beam drawn. Add on the far RIGHT, in front of the sign frame, a wall of sandbags and the front half of a blue-grey army truck with two round headlamps, no markings. '
     'Replace the moon with a warm orange fire glow behind the skyline. The middle half and the lower left area stay empty.'),
    ('BG-sfg-port', '援軍／反攻：直式', '292×512', '`batch2/BG-fg-port.png`、`batch2/BG-sfg-far.png`', '手機直式',
     f'{SCENE}\n\n{TALL}Subject: the same night roof with the same searchlight stand, sandbags and army truck as the second attached image, composed like the first attached image. TOP quarter: water tower '
     'and searchlight on the left, sign frame on the right. BOTTOM quarter: sandbags and the truck front on the right, plain roof on the left.'),
]


# ── F 字標與介面 ──────────────────────────────────────────────────────────────────
def word(text, grid, look, note=''):
    return (f'{PIX} No sparkles.\n\nA game title word mark that reads exactly "{text}" (all capital letters, spelled exactly like that, nothing else written anywhere). Chunky bold '
            f'stencil letters like spray paint on a shop sign, drawn on a {grid} pixel grid and scaled up so every art pixel is one crisp square block, centred on the 1792x1024 canvas, '
            f'filling about 85% of its width. {look} Every letter has a 2-pixel dark purple-black outline and a hard 2-pixel drop shadow down-right. {note}Letters evenly spaced and '
            'clearly readable at 40 pixels tall. Any drips are short, square and never red. No extra words, no subtitle.\n\n' + bg_line(MAGENTA))


def panel(grid, body, tall=False, bg=GREEN):
    return '\n\n'.join([STYLE, f'Canvas {"1024x1792" if tall else "1792x1024"}, drawn on a {grid} pixel grid, scaled up so every art pixel is one crisp square block of the same size, '
                        'centred, filling about 85% of the canvas height.', 'Object: ' + body, bg_line(bg)])


def bigbg(obj):
    return (f'{SCENE}\n\nOne full background illustration filling the whole 1792x1024 canvas (no transparency, no key colour), drawn on a 512x300 pixel grid. Scene: {obj}. The middle 40% of the '
            'width stays calmer and low in detail, because the game puts the win title and amount there. The main features, lights and colour are on the left and right sides. Not a dark picture.')


BUY = 'Canvas 1254x1254, drawn on a 72x72 pixel grid, scaled up so every art pixel is one crisp square block of the same size, centred, filling about 85% of the canvas.'


def buy(obj, bg=GREEN):
    return '\n\n'.join([STYLE, BUY, 'Object: ' + obj, bg_line(bg)])


ORANGE = 'The letter faces are dawn orange with a pale yellow highlight band and a darker orange lower half.'
WORDS = [
    ('logo', 'ZOMBIE SIEGE（Logo）', '200×110', '`batch2/ZO-still.png`、`batch1/B1-frame.png`',
     word('ZOMBIE SIEGE', '200x110', 'The letter faces are bright zombie green (#a6d24a) with a pale lime highlight band and a moss green lower half. "ZOMBIE" is the big first line, "SIEGE" the second line, slightly smaller, in cream.',
          'Two green zombie hands grip the top edge of the word ZOMBIE from behind and one goofy green face with a brown tuft peeks over it between them. ')),
    ('word-big-win', 'BIG WIN', '150×64', '`batch2/logo.png`', word('BIG WIN', '150x64', 'The letter faces are cream with a white highlight band and a tan lower half.')),
    ('word-super-win', 'SUPER WIN', '150×64', '`batch2/logo.png`', word('SUPER WIN', '150x64', 'The letter faces are zombie green with a pale lime highlight band and a moss green lower half.')),
    ('word-mega-win', 'MEGA WIN', '150×64', '`batch2/logo.png`', word('MEGA WIN', '150x64', ORANGE)),
    ('word-max-win', 'MAX WIN', '150×64', '`batch2/logo.png`', word('MAX WIN', '150x64', 'The letter faces are gold with a cream highlight band and a deep orange lower half, a small half sun rising behind the word.')),
    ('word-hold-till-dawn', 'HOLD TILL DAWN', '176×64', '`batch2/logo.png`', word('HOLD TILL DAWN', '176x64', ORANGE + ' "HOLD TILL" is the first line, "DAWN" the bigger second line.')),
    ('word-backup-arrives', 'BACKUP ARRIVES', '176×64', '`batch2/logo.png`', word('BACKUP ARRIVES', '176x64', 'The letter faces are pale steel with a white highlight band and a blue-grey lower half. Two lines.')),
    ('word-all-out-assault', 'ALL-OUT ASSAULT', '176×64', '`batch2/logo.png`', word('ALL-OUT ASSAULT', '176x64', 'The letter faces are signal red with a pale orange highlight band and a dark red lower half. Two lines, with the hyphen in ALL-OUT. No drips.')),
]
UI = [
    ('ui-spins', 'FG 轉數牌', '64×72', '`batch1/B1-frame.png`', '剩餘轉數；數字由程式寫',
     panel('64x72', 'a small supermarket price sign on a steel shelf bracket, portrait: a tan cardboard board held by crossed tape at the top corners, its middle 75% one plain dark purple window, completely empty.', True)),
    ('ui-result', 'FG 結算牌', '128×148', '`batch1/B1-frame.png`、`batch2/ui-spins.png`', '結算總額由程式寫',
     panel('128x148', 'a tall sheet of torn cardboard nailed to two wooden planks, portrait, silver tape on the corners, a string of three warm yellow bulbs along the top. The upper two thirds hold one big plain dark purple window, completely empty.', True)),
    ('ui-win-plate', '大獎金額牌', '208×108', '`batch1/B1-frame.png`', '四級大獎共用；金額由程式寫',
     panel('208x108', 'a wide landscape sign built from a blue-grey shelf rail frame with tape-wrapped wooden corners and one round lamp on the left and right side. The middle 70% is one plain dark purple window, completely empty.')),
    ('bigwin-bg-1', '大獎背景一（BIG／SUPER）', '512×300', MG, '屋頂慶祝',
     bigbg('the supermarket roof at night during a victory party: strings of warm bulbs on both sides, a grill and folding chairs on the left, a stack of cardboard boxes and a radio on the right, no people')),
    ('bigwin-bg-2', '大獎背景二（MEGA）', '512×300', '`batch2/bigwin-bg-1.png`', '街道突圍',
     bigbg('a wide city street at first light seen from the back of a moving pickup truck: shop fronts and parked cars on the left and right, a crowd of tiny goofy green zombies far behind falling over each other')),
    ('bigwin-bg-3', '大獎背景三（MAX）', '512×300', '`batch2/BG-dawn-far.png`', '天亮重建',
     bigbg('a giant golden sunrise over the saved city: an enormous half sun behind the skyline, green hills and a bridge on the left, tall buildings hung with plain orange and cream bunting on the right')),
    ('buy-alarm', '插圖：RED ALERT', '72×72', '`batch1/B1-SV.png`', '2× 激活', buy('one big round red alarm lamp on a steel base, its glass bright, mounted on a tan cardboard panel with yellow and dark hazard tape along the bottom.')),
    ('buy-rescue', '插圖：RESCUE SQUAD', '72×72', '`batch1/SH-ref-v2.png`、`batch1/CH-ref-v2.png`、`batch1/CR-ref-v2.png`', '5× 激活',
     buy('the three attached survivors squeezed together, heads and shoulders only, all facing RIGHT: the sheriff in front, the cheer captain behind him, the courier peeking over them. Big simple faces.')),
    ('buy-bonus', '插圖：HOLD TILL DAWN', '72×72', '`batch2/BG-fg-far.png`', '100×', buy('a small round picture badge with a thick blue-grey steel rim: inside, a flat roof with the wooden water tower under a big pale moon, and four small green zombie hands reaching up from the bottom rim.', MAGENTA)),
    ('buy-super', '插圖：BACKUP ARRIVES', '72×72', '`batch2/veh-heli.png`', '300×', buy('the attached rescue helicopter seen from the front left, chubby, with a wooden supply crate hanging under it on a rope.')),
    ('buy-mega', '插圖：ALL-OUT ASSAULT', '72×72', '`batch2/veh-tank.png`', '500×', buy('the attached cartoon tank bursting through a brick wall toward the viewer, five or six big brick blocks around it.')),
    ('load-bg', '讀取頁場景：橫式', '512×300', '`batch2/BG-dawn-far.png`、`batch2/ZO-still.png`、`batch2/ZC-still.png`、`batch2/ZJ-still.png`', '三位倖存者由程式疊上去',
     f'{SCENE}\n\nOne full poster background filling the whole 1792x1024 canvas (no transparency, no key colour), drawn on a 512x300 pixel grid. Scene: seen from below, a flat supermarket roof edge runs '
     'straight across at 62% of the canvas height, empty, where three characters will stand. Behind it a huge orange half sun with wide flat rays and the dark city skyline. Below the roof edge a dense crowd '
     'of goofy green zombies, only heads and raised hands, like the three attached ones. The top fifth stays plain orange-purple sky for the game title. Nobody stands on the roof.'),
    ('load-port', '讀取頁場景：直式', '292×512', '`batch2/load-bg.png`', '手機直式',
     f'{SCENE}\n\nOne full poster background filling the whole 1024x1792 canvas (no transparency, no key colour), drawn on a 292x512 pixel grid. The same scene as the attached image, recomposed for a tall '
     'screen: the top quarter plain sky for the title, the big sun in the middle, the empty roof edge at 66% of the height, the zombie crowd below it. Nobody stands on the roof.'),
]


def all_items():
    """(段, 代號, 標題, 參考圖, 點, 說明, 提示詞)"""
    out = [('A', c, zh, ref, size, use, p) for c, zh, size, ref, _bg, use, p in STILLS]
    for who, d in PEOPLE.items():
        for act, zh, total, where, when, table in ACTS:
            poses = table[who]
            assert len(poses) == NKEYS[total], (who, act)
            out.append(('B', f'{who}-{act}', f'{d["zh"]}：{zh}', f'`{d["ref"]}`', '184×196', f'{when}。{len(poses)}＋{total - len(poses)}＝{total} 張；{where}', person_prompt(who, poses)))
    for c, zh, ref, size, bg, total, note, what, poses, _r in BOARD:
        face = 'It faces RIGHT. ' if c.startswith('SV') else 'It faces LEFT. ' if c[:2] in ZOMBIES else ''
        out.append(('C', c, zh, f'`{ref}`', size, note, board_prompt(what, poses, '56%' if size == '84×68' else '50%', bg, face)))
    out += [('D', c, zh, ref, size, use, p) for c, zh, size, ref, use, p in PARTS]
    out += [('E', c, zh, ref, size, use, p) for c, zh, size, ref, use, p in SCENES]
    out += [('F', c, zh, ref, size, '字要逐字拼對；洋紅底', p) for c, zh, size, ref, p in WORDS]
    out += [('F', c, zh, ref, size, use, p) for c, zh, size, ref, use, p in UI]
    assert len({i[1] for i in out}) == len(out)
    return out


SECTIONS = {
    'A': ('靜止圖', '其他各段都要拿這段當參考，**最先生**。先生 `ZO-still`，再生另外兩隻殭屍。'),
    'B': ('三位倖存者的動作', '每張 2 列 × 4 欄，全部面朝右，出手都往右，也就是朝盤面。第 1 格和最後一格是站姿，備戰除外。槍口火花和彈道由程式疊，圖裡不要畫。'),
    'C': ('盤面逐格：倖存者、殭屍、獎圖、W', '每張 2 列 × 4 欄。要等 A 段對應的靜止圖好了才生。'),
    'D': ('彈道與載具', '警長的子彈、霰彈、擴音器音波、大燈光柱都由程式做，不在這裡。'),
    'E': ('場景與場景物件', '主要物件都放左右兩側，中間保持乾淨。照順序生：後面的要拿前面的當底圖。'),
    'F': ('字標與介面', '先生 `logo`，其他字標附它當字體參考。'),
}


def main():
    items = all_items()
    L = []
    w = L.append
    n = {k: sum(i[0] == k for i in items) for k in SECTIONS}
    w('# Zombie Siege 殭屍圍城 — 第 2 批生圖單（其餘全部）\n')
    w('2026-12-27 開單，交 Codex。由 `wp/apps/ZombieSiege殭屍圍城/design/write_zombie_batch2_sheet.py` 產生，**不要手改**（改腳本再重跑）。')
    w('依據：[美術需求單](ZOMBIESIEGE_美術需求單.md)、[動畫需求單](ZOMBIESIEGE_動畫需求單.md)、[規格書](SPEC.md)。中間格同一輪做：[中間格生圖單](ZOMBIESIEGE_中間格生圖單.md)。\n')
    w('## 0. 第 1 批收圖結果（使用者 12-27 已確認畫風和配色）\n')
    w('| 項目 | 結果 |\n|---|---|')
    w('| 五位人物修改、警長（盤面用）、汽水罐、燈泡、盤框 | 採用 |')
    w('| 屋頂背景 | 採用。人物背後的推車拿掉，會動的物件另外分層（E 段） |')
    w('| W | 重畫：臉太小、底板太暗，要是全盤最亮的一格 |')
    w('| 信號彈 | 重畫：像火把或手電筒 |')
    w('| 殭屍上班族（盤面用） | 重畫：眼鏡縮小後和眼睛糊在一起 |')
    w('| 霰彈槍 | 第 1 批沒收到，這批補 |\n')
    w('## 1. 數量\n')
    w('| 段 | 內容 | 張數 |\n|---|---|---|')
    for k, (t, _) in SECTIONS.items():
        w(f'| {k} | {t} | {n[k]} |')
    w(f'| | **合計** | **{len(items)}** |\n')
    w('另外有中間格、眨眼和獎圖待機的編輯圖，列在中間格生圖單。\n')
    w('## 2. 交件方式\n')
    w(f'- 存到 `{SRC}\\batch2\\`，檔名照代號，例如 `SH-shoot.png`。附圖路徑從 `{SRC}\\` 算起。')
    w('- 每項只生 1 張。不滿意就整張重生，覆蓋同一個檔名。交原始輸出：不去背、不裁切、不縮放、不修圖。')
    w('- 底色照提示詞：預設純綠 `#00ff00`；殭屍、W、字標和少數含綠色的圖用純洋紅 `#ff00ff`；背景類畫滿。')
    w('- **順序**：A → B、C、D → E → F。`buy-*`、`load-*` 要等 D、E 段。')
    w('- **有一張生不出來或被擋下，先跳過、繼續做別張**，最後列出缺哪幾張，不要漏報。')
    w('- **中間格同一輪做完**：每交一張就跑下面這行，會切好關鍵格、做好中間格的輸入圖和提示詞。\n')
    w('```powershell\n& "E:\\stake\\math-sdk\\env\\Scripts\\python.exe" "' + str(HERE / 'cels' / 'build_zombie_inputs.py') + '"\n```\n')
    w('## 3. 共用規則（Claude 收圖時照這個檢查）\n')
    w('1. 人物每格都是同一張臉、同一套衣服、同一個比例；舉手、跳起和道具不能碰到格子邊。帽沿、馬尾、背帶比身體晚一格。')
    w('2. 倖存者朝右，殭屍朝左；橙色邊光只在右邊；獎圖和介面沒有邊光。')
    w('3. 盤面圖縮到 70 px 還認得出來。')
    w('4. W 的下緣、各種牌面的窗格全部留白，程式要在上面寫字。')
    w('5. 不要：血、傷口、三條平行線、品牌感的標記、星星粒子、光暈、速度線、地面陰影、文字（字標除外）。')
    w('6. 字標逐字核對，拼錯、多字、少字就重生。\n')
    w('## 4. 由程式或 Claude 做，不在這批\n')
    w('- 倖存者待機的呼吸：定稿站姿由程式抬 1–2 點，只補眨眼。')
    w('- 選角卡：用待機和招牌小動作，不另外畫立繪。開場三格卡：用遊戲裡的圖組成。')
    w('- 漫畫爆炸雲、槍口火花、綠黏液、煙塵、曳光彈連線：從 pixelfx 像素特效庫改，換成本款色票。')
    w('- W 準星的粉、黃兩色，倍率徽章的底牌、數字和翻面：程式。')
    w('- 獎圖底卡、第五版下注列、買入選單外框、探照燈光柱、天色漸變：程式。')
    w('- 封面和遊戲圖磚：等 Logo 定稿後照 `game-cover-art` 另外開。\n')
    w('---\n')
    for k, (t, note) in SECTIONS.items():
        w(f'## {k}. {t}（{n[k]} 張）\n')
        w(note + '\n')
        for i, (_, code, zh, ref, size, use, p) in enumerate([x for x in items if x[0] == k], 1):
            w(f'### {k}-{i} {zh}\n')
            w(f'**`{code}.png`**　{size} 點　參考圖：{ref}\n')
            w(use + '\n')
            w('```text\n' + p + '\n```\n')
    (SRC / 'batch2').mkdir(parents=True, exist_ok=True)
    OUT.write_text('\n'.join(L), encoding='utf-8')
    print(OUT, len(items), n)


if __name__ == '__main__':
    main()
