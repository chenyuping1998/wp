"""Brick Hogs 第 2 批：角色說明與每個動作的姿勢表。write_batch2_sheet.py 和 cels/build_pig_inputs.py 都讀這裡。"""

I0 = 'exactly the standing pose of the reference'
REST = 'at rest, exactly the attached still'

# ── 小豬：四分之三側面、朝右（盤面在右邊）──────────────────────────────────────────
PIGS = {
    'P1': dict(zh='懶豬', ref='batch-00/P1-dozy.png', loose='brim of his straw hat and the straw in his mouth',
               who='a plump lazy adult pig with half-closed eyes and a relaxed smirk, a wide-brim straw hat, blue dungarees with one mustard patch, bare arms, one straw in his mouth and brown boots'),
    'P2': dict(zh='文青豬', ref='batch-00/P2-quill.png', loose='hem of his jumper and his ears',
               who='a tall slim bookish adult pig with a soft blue beret, round glasses, a leaf-green jumper, one pencil tucked behind his ear and brown boots'),
    'P3': dict(zh='工頭豬', ref='batch-00/P3-mason.png', loose='ends of his red neckerchief and the hem of his apron',
               who='a short stocky adult foreman pig with a confident grin, a boat-shaped hat folded from blank newsprint, a red neckerchief, a cream shirt with rolled sleeves, a canvas apron, brown boots and one small trowel in his hand'),
}
DOOR = 'a loose round-topped wooden door'
PIG_ACTS = [
    ('watch', '盯盤', 12, '按下轉動後；停在最後一張', {
        'P1': [I0, 'opens one eye wider', 'pushes the hat brim up with one thumb', 'leans his weight onto the front foot', 'leans in to the right, one hand on his hip', 'holds the lean, chin up, eyes on the board'],
        'P2': [I0, 'pushes his glasses up with one finger', 'folds his hands behind his back', 'stretches his neck forward', 'bends forward from the waist, one hand shading the glasses', 'holds the bend, eyes on the board'],
        'P3': [I0, 'rolls his shoulders back', 'taps the trowel in his open palm', 'plants the front foot forward', 'leans in, free fist on his hip, trowel resting on his shoulder', 'holds the lean, chin up, eyes on the board'],
    }),
    ('command', '蓋房子', 16, '房子立起來之前；第 7 張（K4）出手', {
        'P1': [I0, 'a huge yawn, one arm stretching up and back', 'the arm at its farthest back, body twisted away to the left, belly out', 'RELEASE: lazily swings the arm round and flicks the open hand straight out to the RIGHT at shoulder height, hat tipping forward',
               'the arm still out, body swaying past it', 'the arm drops, heavy and loose', 'scratches his belly with the same hand', I0],
        'P2': [I0, 'takes the pencil from behind his ear', 'draws the pencil far back over his shoulder, on tiptoe, one eye shut', 'RELEASE: one long bold stroke, arm and pencil stretched straight out to the RIGHT at shoulder height, front knee bent',
               'holds the stretch, jumper hem swinging past him', 'dots the air with a small jab of the pencil', 'puts the pencil back behind his ear', I0],
        'P3': [I0, 'scoops low with the trowel beside his knee', 'winds up, trowel held high behind his head, one foot off the ground', 'RELEASE: slaps the flat of the trowel straight out to the RIGHT at chest height, mouth open, front knee deep',
               'the trowel still out, neckerchief flying past him', 'smooths an invisible wall with one upward wipe', 'flips the trowel back to his side, one firm nod', I0],
    }),
    ('upgrade', '嘲笑狼', 16, '房子撐住；第 9 張（K5）最大', {
        'P1': [I0, 'eyes open, surprised', 'snorts, a grin spreading', 'lets himself fall back', 'peak: lies on his back on the ground line, hands behind his head, legs crossed, one boot bouncing in the air', 'the same, other leg on top, hat over one eye', 'rolls up onto one knee', I0],
        'P2': [I0, 'eyes wide behind the glasses', 'pushes the glasses up, chin high', 'lifts one finger beside his face', 'peak: leans back with his chest out, one arm stretched to the RIGHT, wagging one finger', 'the finger wagged to the other side, tongue out', 'folds both arms, eyes shut, smug', I0],
        'P3': [I0, 'eyebrows jump up', 'a deep breath, chest growing', 'both fists go to his hips', 'peak: belly pushed far out to the RIGHT, fists on hips, head thrown back laughing', 'slaps his own belly with the free hand', 'points at the board with the trowel, one eyebrow up', I0],
    }),
    ('win-small', '小反應', 15, '小獎', {
        'P1': [I0, 'one eyelid lifts', 'the straw flips up in his mouth', 'lifts one hand to waist height', 'peak: a lazy thumb up at chest height, big smirk', 'tips the hat brim with two fingers', 'shrugs one shoulder', I0],
        'P2': [I0, 'glances up over his glasses', 'small nod', 'brings both hands together', 'peak: claps twice politely at chest height, eyes shut, smiling', 'hands apart again', 'straightens his beret', I0],
        'P3': [I0, 'one eyebrow up', 'small nod', 'lifts his free fist to waist height', 'peak: short elbow-tight fist pump', 'twirls the trowel once in his hand', 'wipes his snout with his thumb', I0],
    }),
    ('win-big', '大反應', 16, '大獎；第 9 張（K5）最大', {
        'P1': [I0, 'mouth falls open, the straw hanging from his lip', 'deep crouch, both hands on his hat', 'springs up, pulling the hat off', 'peak: jumps with his belly out, hat held straight up in one hand, the other arm wide, both feet off the ground', 'lands on both feet, whole body squashed', 'puts the hat back on, laughing', I0],
        'P2': [I0, 'mouth falls open, glasses slipping', 'deep crouch, arms wrapped round himself', 'springs up, arms opening', 'peak: star jump, arms and legs spread wide, beret lifted just off his head', 'lands on one foot, arms wide for balance', 'pushes the glasses up, big grin', I0],
        'P3': [I0, 'mouth falls open', 'deep crouch, trowel low', 'springs up, one arm rising', 'peak: jumps, trowel punched straight up, both knees bent, apron flying', 'lands in a wide stance, both fists pumped at chest height', 'laughs, head back, hands on his hips', I0],
    }),
    ('win-big-low', '低動作版大反應', 15, '直式上方空間不夠時；手不舉過頭', {
        'P1': [I0, 'eyes open wide', 'holds his belly with both hands', 'rocks back on his heels', 'peak: belly laugh, both arms hugging his belly, knees bent', 'belly swung to the left', 'belly swung to the right', I0],
        'P2': [I0, 'eyes open wide', 'both hands on his cheeks', 'bends forward laughing', 'peak: both arms spread wide at shoulder height, one knee up', 'sways to the left, arms out', 'sways to the right, arms out', I0],
        'P3': [I0, 'eyes open wide', 'both fists pulled in at his waist', 'rocks back on his heels', 'peak: both fists shaking in front of his chest, shouting, knees bent', 'punches low to the right', 'hands on his hips, laughing', I0],
    }),
    ('sigh', '房子全倒', 15, '狼把房子全吹倒；抱門板躲起來', {
        'P1': [I0, 'leans far back, blown to the left, holding his hat down', f'pulls {DOOR} in front of his belly with both arms', 'crouched behind the door, only hat and eyes showing over the top', 'peeks round the right edge of the door', 'sags against the door, eyes shut', 'lets the door drop behind him, shrugging', I0],
        'P2': [I0, 'leans far back, blown to the left, holding his beret', f'hugs {DOOR} tight with both arms', 'knees knocking behind the door, glasses crooked', 'lifts his glasses and peeks over the top of the door', 'a long breath out, forehead against the door', 'puts the door away behind him, straightening his jumper', I0],
        'P3': [I0, 'leans far back, blown to the left, hat pressed down with one hand', f'grabs {DOOR} and holds it up like a shield', 'braced behind the door, one shoulder against it', 'peeks over the top with one angry eye', 'head hanging, chin on the top of the door', 'puts the door away behind him, rolling up one sleeve', I0],
    }),
    ('flourish', '招牌小動作', 15, '待機久了穿插；選角卡也用這段', {
        'P1': [I0, 'his head nods down slowly', 'asleep standing, hat over his eyes', 'tips far over to the right, still asleep', 'jolts awake, eyes wide, arms out', 'looks left and right', 'pretends nothing happened, hands in his pockets', I0],
        'P2': [I0, 'takes the pencil from behind his ear', 'licks the tip of the pencil', 'holds the pencil up at arm\'s length, one eye shut, measuring', 'draws a small loop in the air', 'rubs his chin with the other hand, pleased', 'puts the pencil back behind his ear', I0],
        'P3': [I0, 'looks closely at the trowel', 'polishes it with his apron', 'flips it into the air, one half turn, at chest height', 'the trowel a full turn round, hands open below it', 'catches it', 'points it to the right, proud', I0],
    }),
]
BLINK = PIGS

# ── 大野狼：四分之三側面、朝左 ─────────────────────────────────────────────────────
WOLF_WHO = ('a lanky big bad wolf with deep indigo-blue shaggy fur, a pale blue chest and belly, a long muzzle with one fang, patched ragged brown shorts, bare pale-blue feet and a bushy tail held away from his body, '
            'scheming but ragged and funny, never scary')
WOLF_ACTS = [   # (代號, 中文, 總張數, 用途, 姿勢)
    ('inhale', '吸氣', 14, '胸口一路鼓大，最後兩張停住', [
        I0, 'plants both feet wide, arms out, mouth opening', 'head tips back, chest as big as a melon', 'chest twice as big, shoulders lifted, cheeks filling', 'chest and belly one big round ball, elbows pushed outward, heels lifting',
        'the ball even bigger, cheeks bulging, ears pinned back, on tiptoe', 'peak, as in the second attached drawing but on tiptoe: chest like a balloon, eyes squeezed, tail straight out behind']),
    ('blow', '吹氣', 16, '第 7 張（K4）出氣，接著收回', [
        'the peak of the breath: chest like a balloon, cheeks full, on tiptoe, exactly the second attached drawing', 'leans back a little more, lips closing into a tight ring', 'starts to tip forward to the LEFT, still full',
        'RELEASE: whole upper body thrust out to the LEFT, neck stretched, lips in a big round O, arms thrown back, tail whipped straight out behind', 'the same lean, chest half empty, one foot lifting behind him', 'chest flat, lips still in an O, eyes watering',
        'stumbles half upright, arms hanging, tongue out', I0]),
    ('huffed', '沒吹倒，喘', 16, '房子撐住', [
        I0, 'eyes wide, jaw dropping', 'folds over, hands on his knees, tongue out', 'back arched up high, a deep wheeze in', 'sinks down again, cheeks flushed red', 'back arched up once more, one hand on his chest', 'still bent over, glares to the LEFT from under his eyebrows, one fist shaking', I0]),
    ('laugh', '大笑', 16, '房子全倒', [
        I0, 'a grin spreads, showing his teeth', 'both hands go to his belly', 'leans back, mouth wide open laughing', 'peak: bent far back, holding his belly, one foot kicking up', 'folds forward, slapping his knee', 'stands tall, chest out, pointing at himself with one thumb', I0]),
    ('howl', '嚎叫', 18, 'WOLF MOON 開場', [
        I0, 'looks up over his shoulder', 'crouches low, ears flat, tail tucked', 'rises, chest swelling, muzzle turning upward', 'peak: stands at full height, muzzle pointing straight up, lips in a round O, both arms spread back, tail high', 'the same howl, fur on his neck standing up, body trembling one pixel to the side',
        'lowers the muzzle, eyes half open, a sly smile', I0]),
]
WOLF_IDLE = ['unchanged', 'tail tip swings 2 pixels to the right', 'tail 3 pixels to the right, body 1 pixel lower', 'tail 2 pixels higher, near ear turns back', 'near ear back, eyes narrow', 'eyes half shut, head 1 pixel to the left',
             'eyes half shut, fingers of the front hand curl', 'fingers open again, tail 2 pixels lower', 'tail swings 2 pixels to the left', 'near ear flicks forward, body 1 pixel higher', 'eyes open, tail 1 pixel to the left', 'almost unchanged, tail 1 pixel to the right']

# ── 房子 ────────────────────────────────────────────────────────────────────────
HOUSES = {
    'B1': dict(zh='草屋', ref='batch-00/B1-straw-house.png', who='a squat round straw house with straw tips poking outwards and a round wooden door, on a small flat patch of grass'),
    'B2': dict(zh='木屋', ref='batch-02/ref_B2.png', who='a little brown wooden plank house with a steep triangular roof, crooked boards and a round-topped door, on a small flat patch of grass'),
    'B3': dict(zh='磚屋', ref='batch-02/ref_B3.png', who='a solid little red brick house with a low blue roof, two small windows and a round-topped wooden door, on a small flat patch of grass'),
}
BUILD = ['only the flat patch of grass, with the wall lying on it as a folded flat sheet of card', 'the front wall swings up, leaning back halfway', 'the walls stand, the roof lies folded flat on top of them',
         'the roof unfolds, one side up, the other still down', 'overshoot: everything stretched 3 art pixels too tall, roof floating 2 pixels above the walls, door open', REST]
SHAKE = {
    'B1': [REST, 'the straw tips bend to the LEFT, walls still', 'the whole house leans 2 pixels to the LEFT, roof tuft bent', 'leans 3 pixels to the LEFT, straw tips flat', 'swings back upright, tips still bent', 'leans 1 pixel to the RIGHT, tips flicking right', 'upright, tips settling', REST],
    'B2': [REST, 'the boards on the right side lift off at one end', 'the roof lifts 1 pixel, the wall boards tilt to the LEFT', 'leans 2 pixels to the LEFT, one board sticking out, door rattling open a crack', 'boards slap back flat', 'the roof tilts the other way, another board sticks out', 'boards flat, door shut, roof 1 pixel high', REST],
    'B3': [REST, 'the roof shifts 1 pixel to the LEFT, walls completely still', 'the door rattles open a crack', 'the roof 1 pixel up, one brick pushed out 1 pixel', 'the brick back in, door shut', 'the roof shifts 1 pixel to the RIGHT', 'the roof back in place', REST],
}
FALL = {
    'B1': [REST, 'leans hard to the LEFT, all straw tips streaming left', 'the roof tears off in one clump, lifted and tilted', 'the roof clump breaks in three bundles, the walls bulge open', 'the walls fall apart in loose bundles lying to the LEFT, the door falling', 'only a low heap of straw and the door lying flat', 'empty: only the flat patch of grass'],
    'B2': [REST, 'leans hard to the LEFT, boards bending', 'the two roof halves jump apart', 'the roof halves slide down on both sides, the front boards fan open like a hand of cards', 'the boards topple to the LEFT, the door falling', 'a low crossed pile of boards, the door flat on top', 'empty: only the flat patch of grass'],
}
WIN = {
    'B1': [REST, 'squashes 3 pixels down, straw tips spread', 'stretches tall, the straw roof hops 4 pixels up like a hat', 'the roof at its highest, tilted, the door wide open with warm yellow light inside', 'the roof drops, turning the other way', 'lands askew, the whole house squashed 2 pixels', 'straightens, the door closing'],
    'B2': [REST, 'squashes 3 pixels down, boards spread', 'the door bursts open with warm yellow light inside, the roof hops 4 pixels up', 'the two roof halves flap open like wings', 'the halves clap shut, still in the air', 'the roof lands, boards bounce out 1 pixel', 'the door closing'],
    'B3': [REST, 'squashes 2 pixels down', 'the roof hops 5 pixels up in one solid piece, both windows lit yellow', 'the roof at its highest, tilted left, the door wide open with warm yellow light', 'the roof at the same height, tilted right', 'the roof slams down, walls squashed 2 pixels', 'the windows go dark, the door closing'],
}
CHIMNEY = ['the brick house at rest without a chimney, exactly the first attached still', 'the roof bulges up 2 pixels on the right side', 'the top of a red brick chimney pokes through the roof', 'the chimney shoots up 4 pixels too high, the house stretched',
           'the chimney drops too low, the house squashed 2 pixels', 'at rest with one finished chimney on the right side of the roof, exactly the second attached still']

# ── 獎圖：碼 → (中文, 靜止圖, 說明, 小戲 7, 落地 8, 待機 12) ───────────────────────────
SYM = {
    'H1': ('滾湯大鍋', 'batch-01/S1-H1.png', 'a fat round iron cauldron on three stubby legs, full of orange soup, with two ring handles, an open round lid leaning at the back and a long wooden ladle',
           [REST, 'squashed 3 pixels, the lid clapped down half shut', 'the lid jumps high above the pot, the soup swells up into one big dome', 'the lid turned upside down at its highest, the ladle swung to the left, two fat bubbles on the soup', 'the ladle swept round to the right, a thick wave of soup at the left rim', 'the lid lands on edge at the back, the pot squashed', 'the pot rocks onto its right leg, the lid settling'],
           [REST, 'squashed 4 pixels on landing, soup flat', 'stretched, the lid 3 pixels up', 'tilted left on two legs, soup leaning', 'upright, the ladle swung right', 'tilted right on two legs', 'upright, the lid 1 pixel up', REST],
           ['unchanged', 'the ladle 1 pixel to the left', 'the ladle 2 pixels to the left, one bubble rising', 'a bigger bubble', 'the bubble pops into a flat ring, the ladle 2 pixels left', 'the lid lifts 1 pixel', 'the lid lifts 2 pixels, the ladle back to the middle', 'the ladle 1 pixel to the right', 'the lid down 1 pixel, the ladle 2 pixels right', 'a second bubble on the other side', 'that bubble pops', 'almost unchanged, the ladle 1 pixel right']),
    'H2': ('風向雞', 'batch-02/H2-still.png', 'a plump golden metal rooster with a red comb and tail standing on a horizontal steel arrow that points right, on a short pole with a round base',
           [REST, 'twists 2 pixels back, tail low', 'the rooster and arrow turned edge-on toward the viewer, very narrow', 'turned fully round, facing LEFT, wings half open', 'edge-on again, wings wide open', 'facing LEFT, chest out, beak wide open, wings up', 'swings past the front, slowing down, wings folding'],
           [REST, 'squashed 3 pixels onto the pole', 'bounces 3 pixels above the pole, wings out', 'lands, the arrow tilted down at the right', 'the arrow tilted up at the right', 'tail feathers flick up', 'the arrow level, comb wobbling', REST],
           ['unchanged', 'the head 1 pixel forward', 'the head 2 pixels forward', 'the arrow tip 1 pixel down', 'the eye half shut', 'the eye shut', 'the eye open, head back', 'tail feathers 1 pixel up', 'tail feathers 2 pixels up', 'the arrow tip 1 pixel up', 'tail feathers down', 'almost unchanged, comb 1 pixel back']),
    'H3': ('皮風箱', 'batch-02/H3-still.png', 'a fireplace bellows lying on its side, two wooden boards with handles at the left, a fat red pleated leather bag between them and a steel nozzle pointing right',
           [REST, 'the boards pulled apart, the bag stretched tall', 'the boards as wide open as they go, the pleats flat and tight, nozzle up', 'RELEASE: clapped completely shut, the whole bellows thrown 4 pixels to the left', 'bounced into the air, half open', 'clapped shut once more, tilted', 'lands, one quarter open'],
           [REST, 'clapped shut on landing', 'springs wide open', 'half shut, tilted left', 'a little open, tilted right', 'almost at rest, the nozzle 2 pixels down', 'the nozzle 1 pixel up', REST],
           ['unchanged', 'the bag 1 pixel taller', 'the bag 2 pixels taller', 'the bag 3 pixels taller, the handles further apart', 'holds', 'the nozzle 1 pixel up', 'the bag 2 pixels taller', 'the bag 1 pixel taller', 'the bag 1 pixel flatter than at rest', 'the bag 2 pixels flatter, the nozzle 1 pixel down', 'the bag 1 pixel flatter', 'almost unchanged, the nozzle level']),
    'H4': ('燈籠', 'batch-02/H4-still.png', 'a square barn lantern with a red metal roof and base, four posts, one glass door at the front, a fat yellow flame inside and a big round carrying handle',
           [REST, 'swings to the left, the handle leaning right', 'swings high to the right, the flame bending left', 'hangs in the air, the handle thrown straight up, the glass door wide open', 'the flame three times as big, filling the whole lantern', 'drops and lands, the door swinging shut, the flame small', 'tilts to the left on one edge, the flame growing back'],
           [REST, 'squashed 3 pixels, the handle down', 'stretched, the handle up', 'tilted left on one edge, the flame leaning right', 'tilted right, the flame leaning left', 'upright, the door open a crack', 'the door shut, the handle falling to the side', REST],
           ['unchanged', 'the flame 1 pixel taller', 'the flame 2 pixels taller, tip left', 'the flame tip right', 'the flame shorter and fatter', 'the handle 1 pixel to the left', 'the handle 2 pixels to the left, flame tall', 'the flame tip left', 'the handle back to the middle', 'the handle 1 pixel to the right, flame short', 'the flame growing', 'almost unchanged, flame tip right']),
    'H5': ('水果籃', 'batch-02/H5-still.png', 'a round woven basket with three big apples on top, two red ones and a green one in the middle',
           [REST, 'squashed 3 pixels, the apples pressed together', 'the left red apple flies up, the basket tilted', 'the green apple at its highest, the left one falling', 'all three apples in the air in an arc above the empty basket', 'the basket tilted right, catching two apples', 'the last apple lands on top, the basket squashed'],
           [REST, 'squashed on landing, apples flat together', 'all three apples hop 4 pixels up', 'the apples fall, turned a little', 'the basket tilted left', 'the basket tilted right, the green apple 1 pixel up', 'the basket upright, the apples settling', REST],
           ['unchanged', 'the green apple 1 pixel up', 'the green apple 2 pixels up, its leaf bent', 'the green apple down', 'the left apple 1 pixel to the left', 'the left apple back', 'the right apple 1 pixel up', 'the right apple 2 pixels up', 'the right apple down', 'the basket 1 pixel wider', 'the leaf flicks', 'almost unchanged, leaf 1 pixel down']),
    'L1': ('橡果', 'batch-01/S1-L1.png', 'a plump golden-brown acorn with a dark scaly cap and a short stem',
           [REST, 'squashed 3 pixels, the cap pressed down', 'the cap pops 4 pixels off the nut', 'the cap high above, turned upside down', 'the cap the right way up again, tilted, the nut leaning left', 'the cap drops back on, crooked', 'the whole acorn leaning right, the cap straight'],
           [REST, 'squashed on landing', 'stretched, the cap 2 pixels up', 'nods to the left', 'nods to the right', 'nods 1 pixel to the left', 'upright, the cap 1 pixel up', REST],
           ['unchanged', 'leans 1 pixel left', 'leans 2 pixels left', 'holds the lean, the cap 1 pixel up', 'the cap down', 'leans 1 pixel left', 'upright', 'leans 1 pixel right', 'leans 2 pixels right', 'holds the lean, the cap 1 pixel up', 'the cap down, leans 1 pixel right', 'almost unchanged, the stem 1 pixel left']),
    'L2': ('蕪菁', 'batch-02/L2-still.png', 'a fat white and dusty-pink turnip with three broad green leaves standing up from the top',
           [REST, 'squashed 3 pixels, the leaves spread flat', 'the leaves twist together into a point', 'the leaves spread like a propeller, seen from the side, the turnip 4 pixels up', 'the propeller turned the other way, the turnip at its highest', 'drops point first, the leaves streaming up', 'lands squashed, the leaves falling open'],
           [REST, 'squashed on landing, leaves up', 'stretched, leaves thrown left', 'the leaves thrown right', 'leans left, the leaves back', 'leans right', 'upright, the middle leaf bent', REST],
           ['unchanged', 'the left leaf 1 pixel down', 'the left leaf 2 pixels down', 'the left leaf back, the middle one bends right', 'the middle leaf 2 pixels right', 'the middle leaf back', 'the right leaf 1 pixel down', 'the right leaf 2 pixels down', 'the right leaf back', 'the turnip 1 pixel wider', 'the middle leaf 1 pixel left', 'almost unchanged, the tip 1 pixel down']),
    'L3': ('蘑菇', 'batch-02/L3-still.png', 'a fat mushroom with a wide dusty-blue cap with three big pale dots and a thick cream stem',
           [REST, 'pressed completely flat, the cap a wide disc on the ground', 'shoots up, the stem long and thin, the cap narrow and closed', 'at its highest off the ground, the cap closed like an umbrella', 'the cap snaps wide open, twice as wide as the stem is tall', 'floats down, tilted left, the cap wide', 'lands, the cap wobbling to the right'],
           [REST, 'pressed flat on landing', 'stretched tall', 'the cap tilted left', 'the cap tilted right', 'the cap 2 pixels wider', 'the cap 1 pixel tilted left', REST],
           ['unchanged', 'the cap 1 pixel down', 'the cap 2 pixels down and wider', 'holds', 'the cap 1 pixel down', 'the cap back', 'the cap 1 pixel tilted left', 'the cap 2 pixels tilted left', 'the cap level', 'the cap 1 pixel tilted right', 'the cap 2 pixels tilted right', 'almost unchanged, the cap 1 pixel right']),
    'L4': ('幸運草', 'batch-02/L4-still.png', 'a four-leaf clover with four fat heart-shaped green leaves round one small centre and a short curved stem',
           [REST, 'all four leaves fold up into a tight bud', 'the top leaf snaps open', 'two leaves open, the stem stretched', 'all four open and turned one eighth like a pinwheel, off the ground', 'turned another quarter, the leaves swept back', 'lands, the leaves spread wide, the stem bent'],
           [REST, 'squashed on landing, leaves pressed down', 'leaves thrown up', 'turned a little to the left', 'turned a little to the right', 'the top leaf bent', 'the leaves 1 pixel wide', REST],
           ['unchanged', 'the left leaf 1 pixel down', 'the left leaf 2 pixels down', 'the left leaf back, the top leaf 1 pixel left', 'the top leaf 2 pixels left', 'the top leaf back', 'the right leaf 1 pixel down', 'the right leaf 2 pixels down', 'the right leaf back', 'the stem bends 1 pixel right', 'the stem bends 2 pixels right', 'almost unchanged, the stem 1 pixel right']),
    'S': ('立體書', 'batch-01/S1-S.png', 'an open pop-up storybook with thick dark red covers, cream pages and a little paper house with a red roof standing up from the middle fold',
          [REST, 'the paper house folds down flat into the pages', 'the covers close to a V', 'shut tight, seen as a thick red book standing on its spine, 3 pixels off the ground', 'bursts open flat, pages flying up at both sides, no house yet', 'the paper house springs up 4 pixels too tall', 'the house squashed 2 pixels, its door open, the covers bouncing'],
          [REST, 'slaps down flat, the house folded halfway', 'the covers bounce up at both ends', 'the house springs up 3 pixels too tall', 'the left page flaps up', 'the right page flaps up', 'the house leans 1 pixel to the left', REST],
          ['unchanged', 'the right page corner lifts 1 pixel', 'the right page corner lifts 3 pixels', 'the right page corner lifts 4 pixels and curls', 'the corner falls back 2 pixels', 'the page flat', 'the house 1 pixel taller', 'the house 2 pixels taller, its door open a crack', 'the house 1 pixel taller, door shut', 'the left page corner lifts 1 pixel', 'the left page corner lifts 2 pixels', 'almost unchanged, the left corner 1 pixel up']),
}
# 播放格數 → 關鍵格位置（動畫需求單 §8）
KEYPOS = {12: [0, 2, 4, 6, 8, 11], 14: [0, 2, 4, 6, 8, 10, 13], 15: [0, 2, 4, 6, 8, 10, 12, 14], 16: [0, 2, 4, 6, 8, 10, 12, 15], 18: [0, 2, 4, 7, 10, 13, 15, 17]}
