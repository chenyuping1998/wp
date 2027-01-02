"""Pixel Heist 第 2 批生圖單（12-24）：其餘全部，一次開齊。

產生 proposals/PixelHeist像素金庫/PIXELHEIST_第2批生圖單.md。改這支腳本再重跑，不要手改產出的檔案。
依據：美術需求單 §2–§7、動畫需求單 §1–§6、第 1 批樣張的檢查結果，以及 src/game/assets*.ts 裡還指到英雄小隊的項目。
中間格同一輪做：design/cels/build_heist_inputs.py（會讀這支的姿勢表）。

規則：
- 每項只生 1 張。逐格一律 2 列 × 4 欄、綠底 #00ff00；綠色物件用洋紅底。
- 先生 A 段的定稿和靜止圖，其他各段要拿它們當參考。
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PROP = ROOT / 'proposals' / 'PixelHeist像素金庫'
OUT = PROP / 'PIXELHEIST_第2批生圖單.md'
SRC = 'E:\\stake\\wp\\apps\\PixelHeist像素金庫\\design\\source\\pixel-heist'

GREEN, MAGENTA = 'pure green #00ff00', 'pure magenta #ff00ff'

PIX = ('1980s neon heist caper in 16-bit pixel art, crisp hard-edged square pixels on one strict grid, every pixel the same '
       'size, limited palette of about 32 colours, key light from the top-left, a near-black outline, 3-4 shading steps per '
       'material, no anti-aliasing, no blur, no glow, no gradients. Match the palette, outline thickness and shading of the '
       'attached reference images exactly.')
CLEAN = (' No text, no letters, no numbers, no logos, no dollar signs, no real currency, no real brands, no guns, no '
         'sparkles, no stars.')
STYLE = PIX + CLEAN


def bg_line(bg=GREEN, between=False):
    return (f'Background: one flat {bg} colour everywhere{", including between the cells" if between else ""}, no gradient and '
            f'no noise. Do not use {"green" if bg == GREEN else "pink or magenta"} anywhere in the drawing.')


def cells_text(poses):
    return ' '.join(f'Cell {i + 1}: {p}.' for i, p in enumerate(poses))


def grid_layout(n, what, extra, bg=GREEN):
    cells = f'cell 1 to cell {n}'
    empty = f' Cells {n + 1} to 8 stay completely empty background.' if n < 8 else ''
    return ('Layout: the 1792x1024 canvas is a grid of 2 rows x 4 columns of equal cells (each 448x512 pixels), read left to '
            f'right, top row first ({cells}).{empty} One {what} per cell, centred in its cell, never touching the cell edges '
            f'or another drawing, every drawing at exactly the same scale and the same fixed camera. {extra} Only the pose or '
            'state changes from cell to cell, like neighbouring frames of an animation. No frame numbers, labels, grid lines, '
            'borders, motion lines, speed lines, impact flashes, particles, ground shadows or background objects. '
            + bg_line(bg, True))


# ── 人物 ────────────────────────────────────────────────────────────────────────────────
PEOPLE = {
    'HK': dict(zh='駭客', ref='batch2/HK-ref-v2.png', loose='loose hair lock and the hoodie strings',
               who=('Character (match the attached reference exactly): an adult woman hacker, side view facing RIGHT. A pointed '
                    'purple hood, dark hair falling over her brow, square lilac glasses, a black face mask, a cropped purple '
                    'hoodie with white strings, fingerless gloves, dark cargo trousers with rolled cuffs, black and white '
                    'sneakers, and a slim purple laptop strapped to her backpack.')),
    'LS': dict(zh='開鎖高手', ref='batch1/LS-ref-v2.png', loose='stethoscope tube',
               who=('Character (match the attached reference exactly): a slim adult man, a safecracker, side view facing RIGHT. '
                    'A ribbed grey beanie, a knitted mask over nose and mouth, a blue-grey catsuit, a cyan chest strap with a '
                    'lock-pick pouch, cyan glove cuffs, cyan knee pads, cyan shoe soles, and a thick cyan stethoscope round his '
                    'neck with a big round silver chest piece.')),
    'DM': dict(zh='爆破手', ref='batch1/DM-ref-v2.png', loose='curly ponytail',
               who=('Character (match the attached reference exactly): a strong adult woman, a demolition expert, side view '
                    'facing RIGHT. An orange hard hat, clear goggles, a black face mask, a dark curly ponytail, a gold hoop '
                    'earring, a grey work jacket with rolled sleeves over an orange top, a tool belt with an orange detonator '
                    'box, orange knee pads and heavy boots with orange toe caps.')),
}
I0 = 'I0: exactly the standing pose of the reference'
S16, S15 = 'K1–K7 在 1、3、…、13；K8 在 16', 'K1–K8 在 1、3、…、15'
# (代號, 中文, 總張數, 位置, 什麼時候播, {人: 每格姿勢})
ACTS = [
    ('watch', '備戰', 12, 'K1–K5 在 1、3、5、7、9；K6 在 12', '按下轉動後，停在最後一張看盤', {
        'HK': [I0, 'reaches one hand back to the laptop', 'swings the laptop round to her front', 'opens it on her left forearm',
               'leans toward the right, eyes on the board, one hand over the keys', 'holds the lean, chin lower, focused'],
        'LS': [I0, 'lowers the stethoscope chest piece', 'rolls his fingers like a pianist', 'bends his knees a little',
               'leans his ear toward the right, one hand cupped behind it', 'holds perfectly still, listening'],
        'DM': [I0, 'pulls her goggles snug with one hand', 'cracks her knuckles in front of her chest',
               'plants her feet wider', 'leans toward the right, fists on her thighs', 'holds the lean, ready to run'],
    }),
    ('collect', '收金庫', 16, S16, 'Hold & Spin 結算。K1–K3 是預備；第 7–13 張（K4–K7）循環，每收一格播一次', {
        'HK': [I0, 'swings the laptop round to her front and opens it', 'plugs a short cable into its side, elbows out',
               'LOOP START: right hand pushed out to the right, palm open, as if grabbing something from the board',
               'closes that hand and yanks it back toward the laptop', 'slaps the enter key, laptop bouncing 1 pixel',
               'the hand already swinging out to the right again (almost the pose of cell 4)', I0],
        'LS': [I0, 'takes the chest piece in his right hand', 'steps in toward the right, ear forward',
               'LOOP START: presses the chest piece out to the right at shoulder height, arm straight',
               'the other hand turns an invisible dial beside it, wrist rolled over', 'pulls both hands back sharply, a door swung open',
               'arm already reaching out to the right again (almost the pose of cell 4)', I0],
        'DM': [I0, 'rolls her shoulders', 'shifts her weight to the back foot, front knee rising',
               'LOOP START: front knee raised high to the chest, arms up for balance',
               'kicks straight out to the right, heel first, leg fully extended at waist height', 'stamps the foot down, body leaning in',
               'front knee already rising again (almost the pose of cell 4)', I0],
    }),
    ('dynamite', '炸藥', 16, S16 + '；第 7 張（K4）出手', '炸藥格落下後。出手那張接引信燃燒', {
        'HK': [I0, 'pulls a small purple phone from her pocket', 'holds it up, thumb raised over the screen, eyes narrowed',
               'RELEASE: thumb stabs the screen, arm thrust out to the right', 'ducks, free hand pulling the hood down over her eyes',
               'crouched low, both hands on the hood', 'peeks out from under the hood', I0],
        'LS': [I0, 'takes a match from his pouch', 'strikes it on his belt, a tiny 3-pixel flame at the tip',
               'RELEASE: long lunge to the right, arm stretched low, the match touching something just out of reach',
               'spins away, tiptoeing back to the left', 'crouched, both fingers in his ears, shoulders up', 'lowers one finger, listening', I0],
        'DM': [I0, 'sets a small orange plunger box on the ground in front of her', 'grips the T-handle with both hands, pulls it all the way up, grinning eyes',
               'RELEASE: slams the T-handle straight down with her whole weight', 'holds it down, head turned away, hat tilted over her eyes',
               'braced low, ponytail blown back to the left', 'looks up and pumps one fist at chest height', I0],
    }),
    ('key', '鑰匙', 16, S16 + '；第 7 張（K4）出手', '鑰匙格收集時。出手那張接金額流進鑰匙', {
        'HK': [I0, 'opens the laptop on her left forearm', 'types very fast, shoulders hunched, fingers spread',
               'RELEASE: hits one key with a big overhead finger jab', 'the laptop held up to the right in both hands, screen toward the board',
               'arms still up, rocked back half a step', 'snaps the laptop shut', I0],
        'LS': [I0, 'draws one large cyan skeleton key from his pouch', 'holds it up beside his eye, inspecting it',
               'RELEASE: thrusts the key straight out to the right at shoulder height, arm fully extended',
               'turns it a quarter, wrist and elbow rolled over', 'turned all the way, body leaning into it', 'pulls the key back and twirls it on one finger', I0],
        'DM': [I0, 'draws a steel crowbar from behind her back', 'winds it up over her shoulder with both hands',
               'RELEASE: jabs the crowbar tip out to the right at chest height', 'leans back hard on the bar, levering, arms straight',
               'the bar comes free, she stumbles back half a step', 'rests the bar on her shoulder', I0],
    }),
    ('alarm', '警報反應', 15, S15, '警報格落下、重轉補滿 3 次', {
        'HK': [I0, 'jumps in fright, both feet off the ground, hair lock flying up', 'lands crouched, head turning left and right',
               'one hand pressed on her chest', 'pushes her glasses up with one finger', 'types something quickly on her wrist', 'gives a calm thumbs-up at chest height', I0],
        'LS': [I0, 'freezes, shoulders up to his ears, eyes wide', 'slowly turns only his head to the left',
               'slowly turns his head back to the right', 'presses one finger to his mask: hush', 'tiptoes one small step on the spot', 'relaxes his shoulders', I0],
        'DM': [I0, 'jerks upright, hard hat hopping 3 pixels off her head', 'catches the hat with both hands',
               'jams it back on', 'looks up to the right with her fists on her hips', 'shakes her head, laughing', 'waves it off with one hand', I0],
    }),
    ('win-small', '小反應', 15, S15, '小獎', {
        'HK': [I0, 'small bounce on her toes', 'spins one hoodie string round a finger', 'points a finger at the board, winking',
               'peak: small fist pump at shoulder height', 'nods to a beat', 'hands back down', I0],
        'LS': [I0, 'tilts his head, listening', 'taps the chest piece on his own heart twice', 'gives a small nod',
               'peak: tosses the chest piece up a little and catches it', 'dusts off his gloves', 'arms back down', I0],
        'DM': [I0, 'rocks back on her heels', 'slaps her thigh', 'thumbs-up toward the board at chest height',
               'peak: tips the brim of her hard hat with two fingers', 'chuckles, shoulders shaking', 'hand back down', I0],
    }),
    ('win-big', '大反應', 16, S16, '大獎', {
        'HK': [I0, 'deep crouch, both hands gathering', 'springs up, arms rising', 'peak: both arms high overhead, laptop held up in one hand like a trophy',
               'lands, laptop hugged to her chest', 'quick shoulder dance to the left', 'quick shoulder dance to the right', I0],
        'LS': [I0, 'deep crouch, arms wrapped round himself', 'uncoils upward', 'peak: standing tall on tiptoe, both arms thrown wide and high, the stethoscope swinging',
               'one full moonwalk step to the left', 'moonwalk step finished, one arm behind his back', 'deep elegant bow toward the board', I0],
        'DM': [I0, 'deep crouch, fists low', 'springs up', 'peak: jumps with both fists high overhead, hard hat lifting 4 pixels, ponytail flying',
               'lands heavily, knees bent wide', 'flexes both arms', 'roars with laughter, hands on her belly', I0],
    }),
    ('win-big-low', '低動作版大反應', 15, S15, '直式畫面上方空間不夠時', {
        'HK': [I0, 'crouches', 'rises, fists together at chest height', 'peak: both arms out wide at shoulder height, laptop in one hand',
               'shoulder dance left', 'shoulder dance right', 'arms down', I0],
        'LS': [I0, 'crouches', 'rises, palms together', 'peak: arms spread wide at shoulder height', 'twirls the chest piece at chest height',
               'half bow', 'straightens up', I0],
        'DM': [I0, 'crouches', 'rises, fists at chest height', 'peak: flexes both arms at shoulder height', 'punches her own palm',
               'laughs, belly shaking', 'arms down', I0],
    }),
    ('sigh', '失望', 15, S15, '停在 5 個金庫、差一個', {
        'HK': [I0, 'shoulders rise in a held breath', 'breath out, shoulders drop', 'pulls the hood down over her eyes',
               'bent forward, arms hanging limp', 'pushes the hood back up', 'shakes herself awake, one fist closed', I0],
        'LS': [I0, 'shoulders rise in a held breath', 'breath out, shoulders drop', 'holds the chest piece to his ear and shakes it',
               'lets it drop, head hanging', 'rubs the back of his neck', 'shrugs with both palms up', I0],
        'DM': [I0, 'shoulders rise in a held breath', 'breath out, shoulders drop', 'takes her hat off and holds it to her chest',
               'kicks the ground lightly', 'puts the hat back on', 'punches her palm, determined', I0],
    }),
    ('grand', 'GRAND 全滿慶祝', 16, S16, '20 格全滿', {
        'HK': [I0, 'freezes, mouth wide open behind the mask, hands on her cheeks', 'drops to her knees, arms limp',
               'throws her head back, both fists shaking at the sky', 'peak: leaps up, arms and legs spread like a star',
               'lands and spins, back to the viewer', 'finishes the spin, arms crossed, one eyebrow up', I0],
        'LS': [I0, 'freezes, hands on his head', 'slowly pulls the beanie down over his eyes', 'peeks out from under it',
               'peak: slides on both knees toward the right, arms thrown wide', 'still on his knees, kissing his own gloves', 'rises, brushing his knees', I0],
        'DM': [I0, 'freezes, goggles sliding down her nose', 'grabs her hard hat with both hands',
               'winds up to throw it', 'peak: throws the hat straight up, both arms high, hat 20 pixels above her head',
               'dances with elbows out, looking up', 'the hat drops back onto her head, squashing it 1 pixel', I0],
    }),
    ('flourish', '招牌小動作', 15, S15, '待機久了穿插；選角卡也用這段', {
        'HK': [I0, 'takes a lollipop from her pocket', 'twirls it between her fingers', 'taps it on her glasses', 'points it at the board like a wand',
               'flips it up in the air', 'catches it and pockets it', I0],
        'LS': [I0, 'pulls three lock picks from his pouch', 'fans them out like cards', 'rolls one across his knuckles', 'balances one on a fingertip',
               'flicks it up in the air', 'catches it in the open pouch', I0],
        'DM': [I0, 'unhooks the orange detonator box', 'tosses it from hand to hand', 'spins it on one fingertip', 'almost drops it, both hands grabbing, eyes wide',
               'hugs it to her chest in relief', 'hooks it back on the belt', I0],
    }),
]
NKEYS = {12: 6, 15: 8, 16: 8}


def person_prompt(code, poses):
    p = PEOPLE[code]
    extra = ('In every cell the feet stand on that cell\'s own ground line at 95% of the cell height unless the pose leaves the '
             'ground; standing upright the figure is 76% of the cell height, so there is free room above the head for raised arms and '
             'jumps. The figure faces RIGHT, toward the game board, and '
             'stays fully inside its own cell.')
    return (f'{STYLE}\n\n{p["who"]} Same face, same clothes, same colours and same proportions in every cell. A thin alarm-red '
            'rim light runs only along the RIGHT-hand edges, inside the near-black outline.\n\n'
            + grid_layout(len(poses), 'full-body figure', extra) + f'\n\nLet the {p["loose"]} trail one frame behind the body.\n\n'
            + cells_text(poses))


# ── A 定稿與靜止圖 ────────────────────────────────────────────────────────────────────
ICON = ('Canvas 1254x1254. Draw it as a sprite on a 42x42 pixel grid, scaled up so that every art pixel is one crisp square block '
        'of the same size. One object only, centred, filling about 88% of the canvas width or height, straight-on front view.')
TILE = ('Canvas 1254x1254. Draw it as one wide tile on a 60x44 pixel grid, scaled up so that every art pixel is one crisp square '
        'block of the same size. The tile is a rectangle 60 wide by 44 tall (15:11), centred, about 1140 screen pixels wide, '
        'straight-on front view, with empty background above and below it.')
DIAL = ('Object: a safe combination dial in the same style, size, thickness and view as the attached red round dial, with the same '
        'short plain tick marks, but a different shape and colour so it is recognised at a glance: ')


def still(body, *parts, bg=GREEN):
    return '\n\n'.join([STYLE, body, *parts, bg_line(bg)])


STILLS = [  # 代號, 中文, 點, 參考圖, 底色, 用途, 提示詞
    ('HK-ref-v2', '駭客定稿（小修）', '160×160', '`batch0/hacker-direction-v1.png`（以這張做圖片編輯）、`batch1/LS-ref-v2.png`（像素大小）', GREEN,
     '之後所有動作都附這張',
     'Edit the first attached image. Keep the same character: same face, hood, hair, mask, hoodie, gloves, trousers, sneakers, same '
     'pose, same position, facing RIGHT, same pixel-art style.\n\nChange only this. 1) Redraw her on a finer pixel grid, the same '
     'pixel size as the second attached image: the figure is 150 art pixels tall. 2) The square lilac glasses are bolder: a '
     '2-pixel-thick frame, the front lens and the far lens both complete rectangles, the eye clearly visible. 3) The purple roll on '
     'her back becomes a slim closed laptop computer: a flat rectangular slab standing upright in the backpack straps, only a '
     'quarter as thick as it is tall, with a visible hinge line and rounded corners. 4) A thin alarm-red rim light only on the '
     'right-hand edges, inside the near-black outline.\n\nNo text, no logo, no glow, no ground shadow.\n\n' + bg_line()),
    ('W-still', 'W 面罩（重畫成整格）', '60×44', '`batch1/B1-W.png`、`batch1/B1-V1.png`（整格版面）', GREEN, '取代 B1-W',
     still(TILE, 'Object: the game\'s wild tile. A bright magenta-purple (#e238fc) metal tile with a white inner border line. On its '
           'upper two thirds, one big wide robber ski mask seen straight from the front, about 46 pixels wide, cropped flat at the '
           'mouth by the plate below, like someone peeking over a wall: very dark charcoal knit, two large round friendly '
           'mischievous eye holes filled with solid bright yellow, and two dark-gloved hands gripping the edge of the plate. Funny '
           'and cute, not scary, not a skull and not an alien. The mask has a clean near-black outline against the bright tile.',
           'The bottom part of the tile is one completely plain near-black rectangular plate, 52 wide by 13 tall art pixels, with '
           'nothing drawn on it: the game writes a word there.')),
    ('H2-still', 'H2 鑽石', '42×42', '`batch1/B1-H1.png`、`batch1/B1-V3.png`', GREEN, '高獎',
     still(ICON, 'Object: one huge brilliant-cut diamond, point down, seen from the front: six or seven big flat facets in white, '
           'bright cyan and mid blue, a near-black outline. No setting, no ring, no rays.')),
    ('H3-still', 'H3 名錶', '42×42', '`batch1/B1-H1.png`、`batch1/B1-L1.png`（不能像它）', GREEN, '高獎',
     still(ICON, 'Object: a luxury gold wristwatch standing upright with its thick gold link strap curving away above and below the '
           'case, so the silhouette is tall and clearly a watch. A cream dial with two short dark hands and four plain dot markers, '
           'a gold crown on the right side. It must not look like the round safe dial in the attached image.')),
    ('H4-still', 'H4 珠寶盒', '42×42', '`batch1/B1-H1.png`', GREEN, '高獎',
     still(ICON, 'Object: an open jewellery box seen from the front: a deep red velvet box with a gold rim, the lid tilted open '
           'behind, a thick string of white pearls and one big purple gem spilling over the front edge. Three big shapes only, no '
           'tiny jewels.')),
    ('L2-still', 'L2 方形轉盤（青）', '42×42', '`batch1/B1-L1.png`', GREEN, '低獎',
     still(ICON, DIAL + 'a square steel plate with cut corners, and a big square knurled knob in bright cyan with one white pointer '
           'notch at the top.')),
    ('L3-still', 'L3 三角轉盤（綠）', '42×42', '`batch1/B1-L1.png`', MAGENTA, '低獎',
     still(ICON, DIAL + 'a rounded triangular steel plate, point up, and a big rounded triangular knob in bright green (#3aa060, '
           'light side #8ae09a) with one white pointer notch at the top. The knob stays bright green, never black.', bg=MAGENTA)),
    ('L4-still', 'L4 星形轉盤（橘）', '42×42', '`batch1/B1-L1.png`', GREEN, '低獎',
     still(ICON, DIAL + 'a steel plate with six round lobes like a flower, and a big chunky five-lobed star-shaped hand knob in '
           'warm orange with one white pointer notch at the top.')),
    ('D-spent', 'D 焦黑格', '60×44', '`batch1/B1-D.png`', GREEN, '炸藥炸完留在盤上',
     still(TILE, 'Object: the attached dynamite tile after the explosion: the same metal tile and the same border, now scorched '
           'dark grey and bent, two corner screws missing, a jagged black crater in the middle with cracked edges, three small red '
           'paper scraps of the sticks and the bent strap buckle left inside. No flames, no smoke.')),
    ('HS-slot-empty', 'Hold & Spin 空格', '60×44', '`batch1/B1-V1.png`', GREEN, '空格的底',
     still(TILE, 'Object: an empty vault slot, the hole where a vault door would sit: a thin blue-grey steel rim, and inside it a '
           'plain very dark indigo recess with a slightly lighter back wall and two small bolt holes. Very quiet and dark: it must '
           'stay in the background next to the attached vault door.')),
    ('HS-slot-lock', '鎖住的扣件', '64×48', '`batch1/B1-V1.png`', GREEN, '疊在鎖住的格子外圈',
     still('Canvas 1254x1254. Draw it on a 64x48 pixel grid, scaled up so that every art pixel is one crisp square block of the '
           'same size, the drawing about 1140 screen pixels wide, centred, straight-on front view.',
           'Object: four separate chunky steel corner clamps that lock a rectangular tile in place, one in each corner of a 64x48 '
           'rectangle, each an L-shaped bracket about 14 by 12 art pixels with one bright cyan indicator light on it. Nothing '
           'between the clamps: the whole middle and all four sides are empty background.')),
    ('HS-laser', '雷射發射器（關、開）', '16×16', '`batch1/B1-lamp.png`', GREEN, '空格的雷射掃描由程式畫',
     '\n\n'.join([STYLE, 'Canvas 1792x1024, two separate objects side by side with a wide empty gap, exactly the same size and shape, '
                  'each drawn on a 16x16 pixel grid and scaled up so every art pixel is one crisp square block of the same size.',
                  'Object: a tiny wall-mounted laser emitter seen from the front: a square steel mount with one round lens in the '
                  'middle. Left: off, dark lens. Right: on, bright red lens with one white pixel block highlight. No beam.', bg_line()])),
]

# ── C 獎圖小戲、金庫、特殊格 ──────────────────────────────────────────────────────────
STILL = 'resting, exactly the attached still'
SYM = {  # 碼: (中文, 參考圖, 物件一句, 7 格小戲)
    'H1': ('金條', 'batch1/B1-H1.png', 'the stack of three gold bars', [
        STILL, 'the stack squashes down 1 pixel, getting ready', 'the top bar hops high off the other two',
        'highest point: all three bars in the air, spread apart, the top one tilted', 'the two lower bars slam down side by side',
        'the top bar drops onto them, the whole stack squashed 2 pixels', 'rebounds 1 pixel, one bar slightly crooked']),
    'H2': ('鑽石', 'batch2/H2-still.png', 'the big diamond', [
        STILL, 'sinks 1 pixel, getting ready', 'jumps up, turned a quarter: narrower, the side facets showing',
        'highest point, seen edge-on: very narrow', 'three quarters round, wider again', 'facing front, falling, the top facet drawn in white',
        'lands on its point, tilted to one side']),
    'H3': ('名錶', 'batch2/H3-still.png', 'the gold wristwatch', [
        STILL, 'the crown pops out 2 pixels', 'the case shakes 1 pixel left, both hands pointing right', 'the case shakes 1 pixel right, both hands pointing down',
        'jumps up, both hands pointing left, the strap flapping out to both sides', 'lands squashed 1 pixel, both hands pointing up', 'the crown clicks back in']),
    'H4': ('珠寶盒', 'batch2/H4-still.png', 'the red velvet jewellery box', [
        STILL, 'the lid snaps shut, the pearls caught halfway', 'the closed box bulges and rattles', 'the lid bursts open, the purple gem jumps out 8 pixels high',
        'the pearls whip up like a rope beside the gem', 'the gem and pearls fall back', 'they land in the box, lid bouncing']),
    'L1': ('圓形轉盤', 'batch1/B1-L1.png', 'the round red safe dial', None),
    'L2': ('方形轉盤', 'batch2/L2-still.png', 'the square cyan safe dial', None),
    'L3': ('三角轉盤', 'batch2/L3-still.png', 'the triangular green safe dial', None),
    'L4': ('星形轉盤', 'batch2/L4-still.png', 'the star-knob orange safe dial', None),
    'W': ('面罩', 'batch2/W-still.png', 'the magenta wild tile with the peeking ski mask', [
        STILL, 'the mask ducks down behind the plate, only the eye tops and the gloves showing', 'fully hidden, only the gloves on the edge',
        'springs up high, whole head visible above the plate, eyes huge', 'looks to the left, one eye winking', 'looks to the right, the other eye winking',
        'settles back down, eyes happy curved slits']),
}
# 四個轉盤各演一種，低獎也不重複
L_ACT = {
    'L1': [STILL, 'the knob turned one eighth clockwise', 'the knob turned a quarter clockwise', 'the knob turned half way round, the pointer at the bottom',
           'snaps back anticlockwise, the pointer on the left', 'clicks: the knob pushed in 1 pixel, pointer at the top', 'the whole dial pops up 2 pixels'],
    'L2': [STILL, 'the square plate tilts, its left side down 2 pixels', 'tilts the other way, its right side down 2 pixels', 'the knob pops out of the plate on a short spring',
           'the knob at the end of the spring, wobbling left', 'the knob wobbling right', 'the knob snaps back in, the plate squashed 1 pixel'],
    'L3': [STILL, 'crouches: wider and 2 pixels shorter', 'jumps up, stretched tall', 'highest point, the knob turned one third round', 'the knob turned two thirds round, falling',
           'lands on its base, squashed 2 pixels', 'rebounds 1 pixel'],
    'L4': [STILL, 'the star knob winds back one tenth of a turn', 'the star knob spinning, its five lobes drawn between their rest positions', 'spinning, lobes in a third position, the plate lifted 2 pixels',
           'spinning, lobes in a fourth position, the plate lifted 3 pixels', 'slowing down, almost home', 'home, the plate drops and squashes 1 pixel'],
}


def sym_poses(code):
    return SYM[code][3] or L_ACT[code]


def sym_prompt(code):
    zh, ref, obj, _ = SYM[code]
    bg = MAGENTA if code == 'L3' else GREEN
    extra = f'Each drawing fills about {"62%" if code == "W" else "55%"} of the cell width, so there is room to jump and stretch.'
    keep = ' The bottom plate stays completely plain and never moves.' if code == 'W' else ''
    return (f'{STYLE}\n\nObject: {obj} (match the attached still exactly: same design, same size, same colours).{keep}\n\n'
            + grid_layout(7, 'drawing of the object', extra, bg) + '\n\n' + cells_text(sym_poses(code)))


VAULTS = {'V1': ('鋼門', 'the blue-grey steel vault door tile'), 'V2': ('金門', 'the gold vault door tile'),
          'V3': ('鑽石門', 'the purple and gold vault door tile with the big diamond')}
V_TURN = {'V1': 'the three-spoke handwheel', 'V2': 'the five-spoke gold handwheel', 'V3': 'the big diamond in its claw setting'}
INSIDE = {'V1': 'a small stack of plain green paper bundles', 'V2': 'a pile of gold bars', 'V3': 'a heap of gold bars and big blue diamonds'}


def v_lock(v):
    t = V_TURN[v]
    return ['the tile small and high above its place, dropping in', 'bigger, just above its place', 'slams into place, squashed 2 pixels flat',
            f'{t} starts to turn', f'{t} turned further, two thick bolts sliding out of the right-hand edge',
            'the bolts fully out, the whole tile drawn one shade lighter', 'the bolts seated, the tile jolts 1 pixel to the right',
            'at rest, exactly the attached still']


def v_open(v):
    return ['at rest, exactly the attached still', f'{V_TURN[v]} spins, the door bulges 1 pixel', 'the door opens a crack on its left hinge, warm cream light in the gap',
            f'the door half open, {INSIDE[v]} visible inside', 'the door wide open, seen nearly edge-on at the left, the full contents visible',
            'the contents jumping up out of the vault', 'the vault empty, plain dark inside, the door still open', 'the door hanging open, dark and empty, one shade darker overall (final state)']


def v_prompt(v, poses, plate):
    bg = MAGENTA if (v == 'V1' and plate == 'open') else GREEN
    return (f'{STYLE}\n\nObject: {VAULTS[v][1]} (match the attached still exactly). The plain price plate at the bottom stays completely '
            'blank in every cell.\n\n' + grid_layout(8, 'drawing of the tile', 'Each tile is about 62% of the cell width.', bg)
            + '\n\n' + cells_text(poses))


SPECIAL = [  # 代號, 中文, 參考圖, 點, 關鍵格數, 總張數, 說明, 提示詞, 姿勢
    ('D-land', 'D 炸藥：落地＋引信點燃', 'batch1/B1-D.png', '76×60', 8, 8, '8 張全畫，不補中間格', 'the dynamite tile', '62%', GREEN,
     ['the tile small and high above its place', 'bigger, just above its place', 'slams into place, squashed 2 pixels', 'rebounds 1 pixel, the sticks jumping in the strap',
      'at rest, exactly the attached still', 'the fuse tip lit: a small solid orange and yellow flame shape', 'the fuse burnt half way down', 'the flame reaching the sticks, the sticks drawn one shade lighter']),
    ('D-blast', 'D 炸藥：爆炸中心', 'batch1/B1-D.png', '96×80', 8, 16, '關鍵 8＋中間 8', 'a comic-book explosion made only of solid chunky pixel shapes', '80%', GREEN,
     ['a small bright white-yellow ball', 'the ball three times bigger with an orange rim', 'the biggest burst: a wide jagged star-shaped cloud, white core, yellow, orange and dark red layers, stretched wider than tall',
      'the core opens into a ring of round fire clouds, chunks of metal flying left and right', 'the fire clouds turning dark red and charcoal', 'dark grey smoke clouds rolling outward to both sides',
      'the smoke breaking into five smaller clouds', 'three last small grey clouds']),
    ('D-wave', 'D 炸藥：往兩側的火浪', 'batch2/D-blast.png', '64×56', 8, 8, '8 張循環，往右；左邊由程式鏡射', 'the front of a fire wave rushing to the RIGHT along a row, solid chunky pixel shapes', '75%', GREEN,
     ['a round bright yellow-white head on the right, three thick orange flame tails trailing to the left', 'the tails flick upward', 'the head bulges, one tail splits', 'the tails flick downward',
      'the head narrows and stretches', 'the tails curl up again', 'one dark red cloud peels off at the back', 'almost the shape of cell 1 again']),
    ('K-land', 'K 鑰匙：落地', 'batch1/B1-K.png', '76×60', 8, 8, '8 張全畫，不補中間格', 'the teal key tile', '62%', GREEN,
     ['the tile small and high above its place, the key standing upright', 'bigger, the key tilting', 'slams into place, squashed 2 pixels, the key lying flat', 'rebounds 1 pixel, the key hopping 3 pixels',
      'the key drops back', 'the cyan border drawn in white', 'the border back to cyan', 'at rest, exactly the attached still']),
    ('K-collect', 'K 鑰匙：吸收金額', 'batch1/B1-K.png', '76×60', 8, 16, '關鍵 8＋中間 8', 'the teal key tile', '62%', GREEN,
     ['at rest, exactly the attached still', 'the key lifts 2 pixels off the tile', 'the key turned a quarter round its own shaft: the teeth foreshortened', 'the key seen from the edge, teeth toward the viewer',
      'the teeth pointing up, the key drawn one shade lighter', 'the key swollen: 2 pixels thicker all round, almost white', 'the key back the right way up, still thicker', 'drops back onto the tile, squashed 1 pixel']),
    ('A-land', 'A 警報：落地', 'batch1/B1-A.png', '76×60', 8, 8, '8 張全畫，不補中間格', 'the red alarm beacon tile', '62%', GREEN,
     ['the tile small and high above its place', 'bigger, just above its place', 'slams into place, squashed 2 pixels', 'rebounds 1 pixel', 'the dome dark', 'the dome one shade lighter', 'the dome fully bright, the lamp inside white', 'at rest, exactly the attached still']),
    ('A-spin', 'A 警報：紅燈旋轉', 'batch1/B1-A.png', '76×60', 6, 12, '關鍵 6＋中間 6，循環', 'the red alarm beacon tile', '62%', GREEN,
     ['the light inside the dome on the left side, the right side of the dome dark red', 'the light at the front left', 'the light at the front, dome brightest', 'the light at the front right', 'the light on the right side, the left side dark red', 'the light at the back, the whole dome dark red']),
]


def special_prompt(item):
    _, _, _, _, n, _, _, obj, fill, bg, poses = item
    match = '' if obj.startswith(('a comic', 'the front')) else ' (match the attached still exactly)'
    return (f'{STYLE}\n\nObject: {obj}{match}.\n\n' + grid_layout(n, 'drawing', f'Each drawing at its largest is about {fill} of the cell width.', bg)
            + '\n\n' + cells_text(poses))


# ── D 機制件、特效 ────────────────────────────────────────────────────────────────────
def sheet8(obj, poses, fill, bg=GREEN):
    return f'{STYLE}\n\nObject: {obj}.\n\n' + grid_layout(len(poses), 'drawing', f'Each drawing at its largest is about {fill} of the cell width.', bg) + '\n\n' + cells_text(poses)


PARTS = [  # 代號, 中文, 點, 參考圖, 用途, 提示詞
    ('HS-bag', '錢袋（4 級 × 2 張）', '56×44', '`batch1/B1-H1.png`、`batch1/LS-ref-v2.png`', '盤面下方，收到的金額飛進去；越收越鼓',
     sheet8('a dark charcoal canvas duffel bag with two handles and an open zip on top, seen from the front, plain with no symbol on it',
            ['empty and flat', 'empty, squashed 2 pixels as something drops in', 'a quarter full, gold bars just visible in the opening', 'a quarter full, squashed 2 pixels',
             'nearly full, round, gold bars and gems in the opening', 'nearly full, squashed 2 pixels', 'overfull, seams stretched, gold spilling out of the top', 'overfull, squashed 2 pixels'], '70%')),
    ('HS-frame', 'Hold & Spin 盤框角（金庫內壁）', '96×96', '`batch1/B1-frame.png`', '其他三角由程式鏡射',
     '\n\n'.join([STYLE, 'Canvas 1254x1254, drawn on a 96x96 pixel grid, every art pixel one crisp square block of the same size.',
                  'Object: the TOP-LEFT corner of a game board frame with exactly the same layout, corner size and 14-pixel bar thickness as the attached '
                  'frame, but made from the inside of a vault: dark charcoal steel bars with a thin bright red line along the inner edge instead of the '
                  'gold one, one square bolt every 16 art pixels, and a corner block with a round pressure valve instead of the big bolt. The bars '
                  'run straight to the RIGHT edge and to the BOTTOM edge with the same repeating pattern. The area inside the corner is empty background.', bg_line()])),
    ('GR-door', 'GRAND：關上的大門', '320×192', '`batch1/B1-V2.png`、`batch1/B1-frame.png`', '從正中央切成左右兩扇，由程式往中間關上',
     '\n\n'.join([STYLE, 'Canvas 1792x1024, drawn on a 320x192 pixel grid, scaled up so every art pixel is one crisp square block of the same size, the door about 1660 '
                  'screen pixels wide, centred.',
                  'Object: one giant closed double vault door seen straight from the front, a rectangle 5 wide by 3 tall, split by one vertical seam exactly '
                  'in the middle. Heavy blue-grey steel with thick gold trim, big round rivets along all edges, and in the exact centre a plain round dark '
                  'recess 100 art pixels wide where a wheel will be mounted later. Left and right halves mirror each other in shape. No wheel, no text.', bg_line()])),
    ('GR-wheel', 'GRAND：大轉盤（8 個角度）', '96×96', '`batch1/B1-V2.png`', '轉盤旋緊；讀取頁的進度轉盤也用它',
     sheet8('a big gold vault handwheel with five thick spokes, a round hub and a round knob at each spoke end, seen exactly from the front',
            ['one spoke pointing straight up'] + [f'the whole wheel turned clockwise by {9 * i} degrees' for i in range(1, 8)], '82%')),
    ('fx-dust', '落地塵土', '64×32', '`batch1/B1-V1.png`', '金庫落地、盤框換景',
     sheet8('a puff of lilac-grey floor dust kicked out sideways by a heavy landing, a few chunky solid round clouds with a darker underside',
            ['a flat low puff at the ground line', 'bulging up and out to both sides', 'two round clouds rolling outward, the biggest size', 'rolling further out, thinner',
             'breaking into four smaller clouds', 'smaller clouds drifting up', 'three small clouds', 'two tiny clouds'], '75%')),
    ('fx-cash', '鈔票噴飛', '64×64', '`batch1/B1-H1.png`', '收金庫、大獎噴鈔；洋紅底',
     sheet8('a burst of plain green paper notes: blank bright green rectangles with a lighter green inner rectangle and nothing else on them, like toy money',
            ['a tight bundle popping open', 'six notes shooting up and out', 'the notes at their widest, each at a different tilt', 'the notes at the top, two seen edge-on',
             'starting to fall, curling', 'fluttering down, tilted the other way', 'four notes left, lower', 'two notes left near the bottom'], '80%', MAGENTA)),
]

# ── E 場景 ──────────────────────────────────────────────────────────────────────────────
SCENE = STYLE.replace('No text', 'Dithering is allowed only in large sky or shadow areas. No text')
WIDE = ('One full background illustration filling the whole 1792x1024 canvas (no transparency, no key colour), drawn on a 512x300 pixel grid, wide side view, '
        'no people, eye level and floor line at the same height as the attached lobby scene. ')
TALL = ('One full background illustration filling the whole 1024x1792 canvas (no transparency, no key colour), drawn on a 292x512 pixel grid, no people. Keep '
        'everything important inside the middle 82% of the width. ')
MID = 'The MIDDLE half stays a plain wall and floor with very low detail, because the game board covers it. '
STAND = ('In the lower left area, where a character in dark clothes will stand, the wall and floor are plain mid-tone lilac-grey with no objects, so a dark figure '
         'stands out clearly. ')


def obj_sheet(obj, poses, fill):
    return sheet8(obj, poses, fill)


LOBBY = '`batch1/B1-bg-mg.png`'
SCENES = [
    ('BG-mg-far', '主遊戲大廳：乾淨底圖（圖片編輯）', '512×300', LOBBY, '角色站的位置清空',
     'IMAGE EDIT of the attached bank lobby scene, keep the image size, the style and every other pixel. Remove ONLY two things and paint what was behind them: the '
     'desk lamp on the counter, and the security camera with its bracket on the wall. No new objects.'),
    ('BG-mg-port', '主遊戲大廳：直式', '292×512', LOBBY, '手機直式',
     f'{SCENE}\n\n{TALL}Subject: the same bank lobby at night as the attached landscape scene, recomposed for a tall screen. TOP quarter: the marble arch with the neon '
     'diamond shape over the entrance on the right side, brass teller bars and marble cornice on the left side. BOTTOM quarter: the marble floor with purple light spill '
     'and the foot of the counter at the left. MIDDLE half: plain dark indigo wall, very low detail. No camera and no desk lamp.'),
    ('BG-mg-obj-camera', '大廳物件：監視器轉頭', '64×56', LOBBY, '左上方來回掃視',
     obj_sheet('the wall-mounted security camera with its bracket from the attached scene, the bracket fixed in the same place in every cell',
               ['pointing to the lower right, as in the scene', 'turned a little toward the viewer', 'pointing at the viewer, round lens visible', 'turned a little to the left',
                'pointing to the lower left', 'pointing to the lower left, the lens light drawn red', 'back toward the viewer, the lens light red', 'pointing to the lower right, the lens light red'], '65%')),
    ('BG-hs-far', 'Hold & Spin：地下金庫', '512×300', LOBBY, '一般 Hold & Spin 的背景',
     f'{SCENE}\n\n{WIDE}Subject: an underground bank vault room. LEFT quarter: a wall of small steel safe-deposit boxes, a few hanging open and empty, above a low steel bench. '
     f'RIGHT quarter: a heavy steel door frame with a column of small red laser emitters on each side (no beams drawn), and a warning lamp bracket with no lamp on it. {MID}{STAND}'
     'Colours: blue-grey steel and deep indigo with a little alarm red on the right, clearly colder than the lobby.'),
    ('BG-hs-port', 'Hold & Spin：地下金庫直式', '292×512', '`batch2/BG-hs-far.png`', '手機直式',
     f'{SCENE}\n\n{TALL}Subject: the same underground vault room as the attached scene. TOP quarter: the wall of safe-deposit boxes on the left, the steel door frame with laser '
     'emitters on the right. BOTTOM quarter: the steel floor and the low bench. MIDDLE half: plain dark indigo steel wall, very low detail.'),
    ('BG-hs-obj-siren', '金庫物件：警示燈轉動', '32×32', '`batch1/B1-A.png`', '右側燈架上循環',
     obj_sheet('a small round red warning lamp on a grey base, the light inside drawn only as lighter pixels on one side of the glass, no beam',
               ['lit side facing left', 'lit side facing front left', 'lit side facing the viewer', 'lit side facing front right', 'lit side facing right', 'lit side at the back, glass dark red'], '40%')),
    ('BG-cb-far', '300×／500×：中央銀行', '512×300', '`batch2/BG-hs-far.png`、`batch1/B1-V2.png`', '大金庫、中央銀行兩個買入的背景',
     f'{SCENE}\n\n{WIDE}Subject: the gold reserve of a central bank, richer and bigger than the attached vault room. LEFT quarter: tall steel racks full of gold bars reaching the '
     'ceiling, pushed to the far left edge. RIGHT quarter: part of an enormous round gold vault door standing open, with an empty round axle hole in its middle where a gear will turn. '
     f'{MID}{STAND}Colours: warm gold and deep purple. The gold is mid-tone, darker than the gold tiles on the board.'),
    ('BG-cb-port', '中央銀行直式', '292×512', '`batch2/BG-cb-far.png`', '手機直式',
     f'{SCENE}\n\n{TALL}Subject: the same gold reserve room as the attached scene. TOP quarter: the upper edge of the enormous round gold vault door on the right, gold racks on the left. '
     'BOTTOM quarter: the polished floor with a low cart of gold bars at the left edge. MIDDLE half: plain deep purple wall, very low detail.'),
    ('BG-cb-obj-gear', '中央銀行物件：大齒輪', '96×96', '`batch2/BG-cb-far.png`', '右側金庫門上轉動',
     obj_sheet('a big gold gear wheel with twelve square teeth and a dark round hub, seen exactly from the front',
               ['one tooth pointing straight up'] + [f'the gear turned clockwise by {5 * i} degrees' for i in range(1, 6)], '80%')),
]

# ── F 介面、字標 ────────────────────────────────────────────────────────────────────────
GOLD = 'The letter faces are polished gold with a cream highlight band across the top and a darker orange-gold lower half.'


def word(text, grid, look, note=''):
    return (f'{PIX} No sparkles, no stars.\n\nA game title word mark that reads exactly "{text}" (all capital letters, spelled exactly like that, nothing else written anywhere). '
            f'Chunky bold blocky pixel letters drawn on a {grid} pixel grid and scaled up so every art pixel is one crisp square block, centred on the 1792x1024 canvas, filling about '
            f'85% of its width. {look} Every letter has a 2-pixel near-black outline and a hard 2-pixel drop shadow down-right. {note}Letters evenly spaced and clearly readable at 40 '
            'pixels tall. No extra words, no subtitle, no dollar signs.\n\n' + bg_line())


WORDS = [
    ('logo', 'PIXEL HEIST（Logo）', '200×110', '`batch1/B1-H1.png`、`batch1/B1-V2.png`',
     word('PIXEL HEIST', '200x110', GOLD + ' "PIXEL" is the smaller first line, "HEIST" the big second line.',
          'One thin straight alarm-red laser line (solid pixels, 2 pixels thick) cuts diagonally across the letters from the lower left to the upper right, and the letters are shifted '
          'by 2 pixels along that cut. A pair of dark-gloved hands grips the top edge of the word HEIST from behind, with the ski mask eyes peeking over it. ')),
    ('word-big-win', 'BIG WIN', '150×64', '`batch2/logo.png`', word('BIG WIN', '150x64', 'The letter faces are blue-grey steel with a white highlight band and a dark steel lower half.')),
    ('word-super-win', 'SUPER WIN', '150×64', '`batch2/logo.png`', word('SUPER WIN', '150x64', 'The letter faces are bright cyan with a white highlight band and a teal lower half.')),
    ('word-mega-win', 'MEGA WIN', '150×64', '`batch2/logo.png`', word('MEGA WIN', '150x64', 'The letter faces are neon purple with a pale lilac highlight band and a deep purple lower half.')),
    ('word-max-win', 'MAX WIN', '150×64', '`batch2/logo.png`', word('MAX WIN', '150x64', GOLD + ' Large square-cut blue diamonds are set in the thick strokes of the letters.')),
    ('word-grand', 'GRAND', '160×56', '`batch2/logo.png`', word('GRAND', '160x56', GOLD + ' Each letter looks like a cast metal plate with two rivets.')),
    ('word-hold-spin', 'HOLD & SPIN', '176×32', '`batch2/logo.png`', word('HOLD & SPIN', '176x32', 'The letter faces are alarm red with a pale highlight band and a dark red lower half.', 'One line, wide and short. ')),
]


def panel(grid, body, tall=False):
    c = '1024x1792' if tall else '1792x1024'
    return '\n\n'.join([STYLE, f'Canvas {c}, drawn on a {grid} pixel grid, scaled up so every art pixel is one crisp square block of the same size, centred, filling about 85% of the canvas height.',
                        'Object: ' + body, bg_line()])


def bigbg(obj):
    return (f'{SCENE}\n\nOne full background illustration filling the whole 1792x1024 canvas (no transparency, no key colour), drawn on a 512x300 pixel grid, no people, no text. Scene: {obj}. '
            'The middle 40% of the width stays darker and low in detail, because the game puts the win title and amount there. The main features, lights and colour are on the left and right sides.')


BUY = 'Canvas 1254x1254, drawn on a 72x72 pixel grid, scaled up so every art pixel is one crisp square block of the same size, centred, filling about 85% of the canvas.'
UI = [
    ('ui-result', '結算牌', '128×148', '`batch1/B1-V1.png`、`batch1/B1-frame.png`', 'Hold & Spin 結算',
     panel('128x148', 'an open steel security case standing upright, portrait shape: a blue-grey steel frame with gold corner guards and rivets, the top half one big blank near-black window '
           'with a thin cyan border, completely empty (the game writes the total there), the lower third a dense row of gold bars in black foam.', True)),
    ('ui-win-plate', '大獎金額牌', '151×108', '`batch1/B1-frame.png`', '四級大獎共用',
     panel('151x108', 'a landscape vault panel: a thick blue-grey steel frame with gold inner trim, a round bolt in each corner and a small red lamp on the left and right side. The middle 70% is one '
           'blank dark indigo window, completely empty (the game writes the amount there).')),
    ('bigwin-bg-1', '大獎背景一（BIG／SUPER）', '512×300', LOBBY, '衝出銀行',
     bigbg('a night street outside the bank seen from the open back of a van: bank columns and the neon diamond shape on the left, parked cars and purple city towers on the right, plain green paper notes blowing across the road')),
    ('bigwin-bg-2', '大獎背景二（MEGA）', '512×300', '`batch2/bigwin-bg-1.png`', '屋頂逃脫',
     bigbg('a city rooftop at night high above the street: a water tower and air vents on the left, a waiting helicopter with its nose at the right edge, a big purple moon low behind the towers, red alarm light from far below')),
    ('bigwin-bg-3', '大獎背景三（MAX）', '512×300', '`batch2/bigwin-bg-2.png`', '私人小島',
     bigbg('a private tropical island at sunrise: mountains of gold bars and open chests of blue diamonds on the left and right, two palm trees, calm sea and a pink and orange sky')),
    ('buy-heat', '買入插圖：熱門目標', '72×72', '`batch1/B1-V1.png`', '2× 啟用模式',
     '\n\n'.join([STYLE, BUY, 'Object: a folded city street map pinned flat with a red pin, a red circle drawn round one building and a small steel vault door lying on it. Three big shapes only, no writing on the map.', bg_line()])),
    ('buy-inside', '買入插圖：內應', '72×72', '`batch1/LS-ref-v2.png`', '5× 啟用模式',
     '\n\n'.join([STYLE, BUY, 'Object: a white key card on a purple neck strap, held out by one dark-gloved hand. On the card only a plain grey head-and-shoulders shape and one cyan stripe, no writing.', bg_line()])),
    ('buy-bonus', '買入插圖：搶金庫', '72×72', '`batch1/B1-V1.png`', '100×',
     '\n\n'.join([STYLE, BUY, 'Object: a round steel vault door standing slightly open, warm cream light and a few gold bars visible in the gap.', bg_line()])),
    ('buy-super', '買入插圖：大金庫', '72×72', '`batch1/B1-V2.png`', '300×',
     '\n\n'.join([STYLE, BUY, 'Object: a bigger gold vault door half open, a tall stack of gold bars and a bundle of three red dynamite sticks in front of it.', bg_line()])),
    ('buy-mega', '買入插圖：中央銀行', '72×72', '`batch1/B1-V3.png`', '500×',
     '\n\n'.join([STYLE, BUY, 'Object: a grand bank building front with four marble columns, its gold double doors burst open and gold bars and large blue diamonds pouring down the steps.', bg_line()])),
    ('load-bg', '讀取頁場景：橫式', '512×300', '`batch2/BG-cb-far.png`、`batch1/B1-V2.png`', '三位人物由程式疊上去',
     f'{SCENE}\n\nOne full poster background filling the whole 1792x1024 canvas (no transparency, no key colour), drawn on a 512x300 pixel grid, no people, no text. Scene: one giant round gold and steel vault door, closed, '
     'filling the centre and seen straight from the front, with a plain round dark recess in its middle. Three wide flat-coloured flashlight cones rise from the bottom edge and cross on the door. Dark indigo room, pipes and '
     'steel beams at the far left and right. The bottom third is a plain dark floor where three characters will stand. The top fifth stays plain and dark for the game title.'),
    ('load-port', '讀取頁場景：直式', '292×512', '`batch2/load-bg.png`', '手機直式',
     f'{SCENE}\n\n{TALL}Subject: the same giant closed vault door and three flashlight cones as the attached scene, recomposed for a tall screen: the door in the middle third, the top fifth plain and dark for the game title, '
     'the bottom third a plain dark floor where three characters will stand.'),
]


def all_items():
    """(段, 代號, 標題, 參考圖, 點, 說明, 提示詞)"""
    out = []
    for c, zh, size, ref, _bg, use, p in STILLS:
        out.append(('A', c, zh, ref, size, use, p))
    for who, d in PEOPLE.items():
        for act, zh, total, where, when, table in ACTS:
            poses = table[who]
            assert len(poses) == NKEYS[total], (who, act)
            out.append(('B', f'{who}-{act}', f'{d["zh"]}：{zh}', f'`{d["ref"]}`', '176×196', f'{when}。{len(poses)}＋{total - len(poses)}＝{total} 張；{where}', person_prompt(who, poses)))
    for c, (zh, ref, *_r) in SYM.items():
        out.append(('C', f'{c}-act', f'{c} {zh}：中獎小戲', f'`{ref}`', '76×60' if c == 'W' else '56×56', '7 張關鍵＋7 張中間＋最後回到靜止圖，共 15 張', sym_prompt(c)))
    for v, (zh, _o) in VAULTS.items():
        ref = f'`batch1/B1-{v}.png`'
        out.append(('C', f'{v}-lock', f'{v} {zh}：落地鎖住', ref, '76×60', '8 張全畫，不補中間格', v_prompt(v, v_lock(v), 'lock')))
        out.append(('C', f'{v}-open', f'{v} {zh}：結算開門', ref, '76×60', '8 張全畫，不補中間格' + ('；洋紅底' if v == 'V1' else ''), v_prompt(v, v_open(v), 'open')))
    for it in SPECIAL:
        out.append(('C', it[0], it[1], f'`{it[2]}`', it[3], it[6], special_prompt(it)))
    for c, zh, size, ref, use, p in PARTS:
        out.append(('D', c, zh, ref, size, use, p))
    for c, zh, size, ref, use, p in SCENES:
        out.append(('E', c, zh, ref, size, use, p))
    for c, zh, size, ref, p in WORDS:
        out.append(('F', c, zh, ref, size, '字要逐字拼對', p))
    for c, zh, size, ref, use, p in UI:
        out.append(('F', c, zh, ref, size, use, p))
    return out


SECTIONS = {
    'A': ('定稿與靜止圖（12-24 已收，12 張全部採用）', '其他各段都要拿這段當參考。這段不用再生。'),
    'B': ('三位人物的動作（12-25 已收，33 張全部採用）', '這段不用再生。每張 2 列 × 4 欄。全部面朝右，出手都往右，也就是朝盤面。第 1 格和最後一格是站姿，備戰除外。'),
    'C': ('獎圖、金庫、特殊格（12-25 已收，22 張全部採用）', '這段不用再生。'),
    'D': ('Hold & Spin 機制件與特效（12-25 已收，6 張全部採用）', '這段不用再生。'),
    'E': ('場景與場景物件（12-26 已收，9 張全部採用）', '這段不用再生。主要物件都放左右兩側，中間保持乾淨。先生橫式，再拿橫式當直式的參考。'),
    'F': ('字標與介面（12-26 已收，19 張全部採用）', '這段不用再生。先生 `logo`，其他字標附它當字體參考。'),
}


def main():
    items = all_items()
    codes = [i[1] for i in items]
    assert len(codes) == len(set(codes))
    L = []
    w = L.append
    count = {s: sum(1 for i in items if i[0] == s) for s in SECTIONS}
    w('# Pixel Heist 像素金庫 — 第 2 批生圖單（其餘全部）\n')
    w('2026-12-24 開單，交 Codex。由 `wp/apps/PixelHeist像素金庫/design/write_heist_batch2_sheet.py` 產生，**不要手改**（改腳本再重跑）。')
    w('依據：[美術需求單](PIXELHEIST_美術需求單.md)、[動畫需求單](PIXELHEIST_動畫需求單.md)、[規格書](SPEC.md)。中間格同一輪做：[中間格生圖單](PIXELHEIST_中間格生圖單.md)。\n')
    w('## 0. 第 1 批收圖結果\n')
    w('樣張已拼成真盤面：[主遊戲](樣張/第1批_主遊戲_LS.png)、[Hold & Spin](樣張/第1批_HoldSpin.png)、[三人並排](樣張/第1批_三人並排.png)。色票鎖在 `design/palette_heist.json`（34 色）。\n')
    w('| 項目 | 結果 |\n|---|---|')
    w('| 開鎖高手、爆破手 | 採用。比例、邊光都和駭客一致 |')
    w('| 駭客 | 小修一次。縮到遊戲大小時眼鏡斷掉，背上的筆電看起來像睡墊 |')
    w('| H1、L1、V1–V3、K、D、A、重轉燈、盤框 | 採用。V、K、D、A 高度差幾點，由程式補齊到 60×44 |')
    w('| W 面罩 | 重畫。太窄、像骷髏，也沒有留「WILD」的位置；改成跟金庫一樣的整格 |')
    w('| 大廳背景 | 採用。檯燈剛好在人物頭後面，監視器要能轉動，所以各拿掉一次 |\n')
    w('### A 段收圖結果（12-24）\n')
    w('12 張全部採用，樣張：[主遊戲](樣張/第2批A_主遊戲_HK.png)、[Hold & Spin](樣張/第2批A_HoldSpin.png)。下面幾處由切圖腳本修，原圖不用動：\n')
    w('- 色票加深綠、淺綠兩色，L3 轉盤和鈔票才有明暗。')
    w('- W 的白框線縮小後斷掉，補齊；L4 指針旁的紅點拿掉。')
    w('- 焦黑格的橘框改成燒過的暗褐，看得出已經用掉。')
    w('- 鎖扣每角縮成 11×10 點，才不會壓到「1000x」。')
    w('- 人物身上的深橘不再變成紅點。\n')
    w('### B 段收圖結果（12-25）\n')
    w('33 張全部採用，總覽：[駭客](樣張/第2批B_HK.png)、[開鎖高手](樣張/第2批B_LS.png)、[爆破手](樣張/第2批B_DM.png)。下面幾處由切圖腳本修，原圖不用動：\n')
    w('- 每張的站姿格換成定稿；腳踩地的格子上下左右對齊，動作接起來不會跳位。')
    w('- 駭客：筆電拿在手上時，背包裡那台拿掉；GRAND 面罩上的紅嘴、嘆氣時口袋上的紅點補平。')
    w('- 開鎖高手：右側邊光統一成紅色；多出來的聽診器管拿掉；GRAND 閉眼改成往上彎；大獎跳起補上離地高度。')
    w('- 爆破手：GRAND 第 4、5 格的護目鏡補回來，跟前後格一致。')
    w('- 綠幕殘留的暗綠點和衣服上的雜點清掉。')
    w('- **B 段的中間格輸入圖 12-25 重做過，請用 `inbetween/` 裡現在這一份。**\n')
    w('### C 段收圖結果（12-25）\n')
    w('22 張全部採用，總覽：[獎圖](樣張/第2批C_獎圖.png)、[金庫與特殊格](樣張/第2批C_牌.png)；放進盤面：[主遊戲](樣張/第2批C_主遊戲_HK.png)、[Hold & Spin](樣張/第2批C_HoldSpin.png)。下面幾處由切圖腳本修，原圖不用動：\n')
    w('- 金庫、W、鑰匙、炸藥、警報的長寬比和格子不同，全部拉回 60×44，價格牌的線對齊；落地的位移由程式定。')
    w('- 靜止圖改用動作圖裡的靜止格，靜止、落地、開門、待機是同一張牌，不會跳。')
    w('- V2、V3 的鎖栓最後縮回去；三種金庫開完都暗一階。')
    w('- 爆炸後面的煙太亮、像石頭，壓成炭灰。H1 落地、L3 跳起的高度各修 2 點。')
    w('- **獎圖待機（`*-idle-motion`）和 C 段中間格的輸入圖 12-25 重做過，請用 `inbetween/` 裡現在這一份。**\n')
    w('### D 段收圖結果（12-25）\n')
    w('6 張全部採用：[總覽](樣張/第2批D_總覽.png)、[Hold & Spin](樣張/第2批D_HoldSpin.png)、[GRAND 關門](樣張/第2批D_GRAND.png)。由 `design/cels/heist_parts.py` 切圖，原圖不用動：\n')
    w('- 盤框角和主遊戲的框同厚度、同鉚釘位置，換景時直接對換。')
    w('- 大門切成左右兩扇，蓋滿整個盤面；鋼板色斑清成三階；轉盤孔挖大，輪輻間不露碎金點。')
    w('- 轉盤 8 格的圓心、大小統一，角度校到每格 9 度，可以一直轉。')
    w('- 塵土的黑外框改灰，後半逐格變暗散掉，不像石頭。鈔票補回三階綠，錢袋的粉紅寶石改成珠寶盒的紫。\n')
    w('### E、F 段收圖結果（12-26）\n')
    w('28 張全部採用：[主遊戲](樣張/第2批EF_主遊戲.png)、[Hold & Spin](樣張/第2批EF_HoldSpin.png)、[中央銀行](樣張/第2批EF_中央銀行.png)、[直式](樣張/第2批EF_直式.png)、[讀取頁](樣張/第2批EF_讀取頁.png)、[結算](樣張/第2批EF_結算.png)、大獎（[BIG](樣張/第2批EF_大獎_big.png)、[MEGA](樣張/第2批EF_大獎_mega.png)、[MAX](樣張/第2批EF_大獎_max.png)）、[購買圖示與場景物件](樣張/第2批EF_購買圖示與場景物件.png)。由 `design/cels/heist_scenes.py` 切圖，原圖不用動：\n')
    w('- 三個場景縮成色票後都偏同一種紫，照明暗重新分階：大廳靛紫、地下金庫冷鋼藍、中央銀行深紫配金。')
    w('- Logo 的雷射線劃過 HEIST，像把字劃掉，已拿掉；雷射改由程式掃過。')
    w('- 地下金庫的場景要往下挪 12 點，警示燈才不會被 16:9 裁掉。')
    w('- 結算牌實際是 128×204 點（單上寫 128×148），大獎金額牌是 208×108 點。寫字的範圍記在 `design/source/pixel-heist/cut/ui/rects.json`。')
    w('- 讀取頁的金庫門和 Logo 同是金色，疊字前場景要壓暗約一半。\n')
    w('### 中間格、眨眼、待機收圖結果（12-26）\n')
    w('326 張全部採用。動作預覽：[駭客](樣張/第2批動作_駭客.gif)、[開鎖手](樣張/第2批動作_開鎖手.gif)、[爆破手](樣張/第2批動作_爆破手.gif)、[獎圖](樣張/第2批動作_獎圖.gif)、[機關](樣張/第2批動作_機關.gif)；同名的 `第2批中間格_*.png` 是逐格總表。由 `design/cels/heist_inbetween.py` 對位切圖，道具連戲的修補在 `design/cels/heist_seq_fix.py`：\n')
    w('- 生圖常把整格往旁邊挪 3–8 點，已用腳底和關鍵格對回來。')
    w('- 爆破手落空：有一格頭上和手上各一頂安全帽，踢腿時又整頂不見。改成摘帽、捧著、拎在手上踢腿、戴回去，這段變 16 格。')
    w('- 爆破手炸藥：起爆箱在地上前後滑 16 點，已釘住。駭客大贏：收起筆電後背包補回紫色機身。\n')
    w('## 1. 數量\n')
    w('| 段 | 內容 | 張數 |\n|---|---|---|')
    for s, (t, _) in SECTIONS.items():
        w(f'| {s} | {t} | {count[s]} |')
    w(f'| | **合計** | **{len(items)}** |\n')
    w('另外有中間格、眨眼和獎圖待機的編輯圖，列在中間格生圖單。\n')
    w('## 2. 交件方式\n')
    w(f'- 存到 `{SRC}\\batch2\\`，檔名照每項代號，例如 `HK-watch.png`。參考圖的路徑也從 `{SRC}\\` 算起。')
    w('- 每項只生 1 張。不滿意就整張重生，覆蓋同一個檔名。交原始輸出：不去背、不裁切、不縮放、不修圖。')
    w('- 底色照提示詞：預設純綠 `#00ff00`。`L3-still`、`L3-act`、`V1-open`、`fx-cash` 裡有綠色東西，用洋紅 `#ff00ff`。背景類畫滿。')
    w('- **順序**：A–F 段 101 張、中間格 309 張、眨眼／待機 17 張 12-26 全部收齊，這批結束。')
    w('- **中間格同一輪做完**：每交一張就跑下面這行，會切好關鍵格、做好中間格的輸入圖和提示詞。\n')
    w('```powershell\npython "E:\\stake\\wp\\apps\\PixelHeist像素金庫\\design\\cels\\build_heist_inputs.py"\n```\n')
    w('## 3. 共用規則（Claude 收圖時照這個檢查）\n')
    w('1. 人物每格都是同一張臉、同一套衣服、同一個比例，頭頂留空，舉手和跳起不能碰到格子邊。鬆的部位（駭客的瀏海和帽繩、開鎖高手的聽診器、爆破手的馬尾）比身體晚一格。')
    w('2. 紅色邊光只在右邊，獎圖和介面沒有邊光。')
    w('3. 獎圖和特殊格縮到 70 px 還認得出來。四個轉盤只看輪廓也分得開。')
    w('4. 金額牌、窗格全部留白，程式要在上面寫字。')
    w('5. 不要：文字（字標除外）、錢幣符號、真實鈔票或品牌、槍、星星粒子、光暈、速度線、地面陰影。')
    w('6. 字標逐字核對，拼錯、多字、少字就重生。\n')
    w('## 4. 不在這批的（由程式或 Claude 做）\n')
    w('- 人物待機：定稿站姿由程式抬 1–2 點做呼吸，只補眨眼。前兩款讓生圖畫呼吸，整個人都會被重畫。')
    w('- 人物動作的畫布是 176×196 點（站姿 150 點、腳底在第 186 列），頭頂多留 36 點給舉手和跳起。美術需求單原本寫的 160×160 會把手切掉。')
    w('- 選角卡：用待機和招牌小動作，不另外畫立繪。')
    w('- GRAND 全滿：原本規劃 24 張整盤圖，縮到每點不到 2 px 會糊。改成大門、轉盤分開畫，關門和旋緊由程式做。')
    w('- 雷射光、霓虹招牌閃爍、探照燈、引信沿盤面燃燒、金額數字、Ways 中獎的路徑：程式。')
    w('- 獎圖底卡、下注列、選單、按鈕圖示：程式照色票畫成 80 年代銀行櫃台風。')
    w('- 金庫 V 沒有做中獎小戲，因為它不參與 Ways。改成結算時真的打開門（`V1-open` 到 `V3-open`），這是比原需求單多出的 3 張。')
    w('- 封面和遊戲圖磚：等人物、Logo 定稿後照 `game-cover-art` 另外開。\n')
    w('## 5. 先照預設做的\n')
    w('- 固定獎只有 GRAND，沒有 Mini／Minor／Major。要加的話，再補三塊獎牌和三個字標。')
    w('- 三種 Hold & Spin 共用「HOLD & SPIN」字標；各模式的名稱用遊戲字型寫，改名不必重畫。')
    w('- 轉輪效果和特效風格只影響程式，不影響這張單。\n')
    n = 0
    for s, (t, note) in SECTIONS.items():
        n += 1
        w(f'---\n\n## {s}. {t}（{count[s]} 張）\n')
        if note:
            w(note + '\n')
        for i, (_, code, zh, ref, size, use, prompt) in enumerate([x for x in items if x[0] == s], 1):
            w(f'### {s}-{i} {zh}\n')
            w(f'**`{code}.png`**　{size} 點　參考圖：{ref}\n')
            w(use + '\n')
            w('```text\n' + prompt + '\n```\n')
    OUT.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print(OUT, count, len(items), 'images')


if __name__ == '__main__':
    main()
