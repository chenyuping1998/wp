"""Mecha Squad 第 2 批：角色說明與每個動作的姿勢表。write_mecha_batch2_sheet.py 和 cels/build_mecha_inputs.py 都讀這裡。"""

I0 = 'exactly the standing pose of the reference'
REST = 'at rest, exactly the attached still'

# ── 駕駛員：四分之三側面、朝左 ─────────────────────────────────────────────────────
PILOTS = {
    'P1': dict(zh='突擊手', ref='batch0/P1-direction.png', loose='hem of her jacket and her big collar',
               who='a powerfully built woman in her forties with short dark curly hair, brown skin and a confident half smile, a thick enamel-red flight jacket with a flared hem, '
                   'ivory trousers, steel knee pads, heavy brown boots and oversized ivory work gloves'),
    'P2': dict(zh='偵察手', ref='batch0/P2-direction.png', loose='two tails of his teal scarf',
               who='a tall lean adult man in his late twenties with tousled black hair, brown skin and a sly look, big round goggles pushed up on the forehead, a long teal scarf with two '
                   'loose tails behind his back, a short ivory jacket, a brown belt with two pouches, slim grey trousers, steel knee pads and ivory boots and gloves'),
    'P3': dict(zh='老技師', ref='batch0/P3-direction.png', loose='beard, the apron hem and the tool tube on his back',
               who='a short stocky man in his sixties with a bald head, white side hair, bushy eyebrows and a big square white beard, an amber work apron over a grey-green shirt with '
                   'rolled sleeves, a brown tube of tools on his back, brown trousers, heavy boots, and one oversized steel wrench in the hand nearer the left edge'),
}
# (代號, 中文, 總張數, 什麼時候播, {人: 每格姿勢})
PILOT_ACTS = [
    ('watch', '盯盤', 12, '按下轉動後；停在最後一張看盤', {
        'P1': [I0, 'rolls her shoulders back', 'pulls one glove tight with the other hand', 'plants the front foot forward', 'leans in, both fists on her hips', 'holds the lean, chin up, eyes on the board'],
        'P2': [I0, 'one hand goes up to the goggles', 'pulls the goggles down over his eyes', 'leans forward from the waist', 'one hand on his knee, the other shading the goggles', 'holds the crouch, looking at the board'],
        'P3': [I0, 'rests the head of the wrench on the ground', 'folds both hands on top of the wrench handle', 'strokes his beard with one hand', 'leans on the wrench, one eyebrow up', 'holds the lean, looking at the board'],
    }),
    ('command', '下令出擊', 16, '機甲開始走；第 7 張（K4）出手', {
        'P1': [I0, 'draws one fist far back behind her hip', 'slams the fist into her open palm in front of her chest', 'RELEASE: throws a full punch straight out to the LEFT at shoulder height, front knee bent, mouth open shouting',
               'the arm still out, jacket hem swinging past her', 'pulls the arm back, fist beside her chin', 'drops both arms, one firm nod', I0],
        'P2': [I0, 'twists away to the right, one hand at his temple', 'on one foot, two fingers together beside his brow', 'RELEASE: flicks two fingers straight out to the LEFT at shoulder height, leaning far over the front foot',
               'holds the point, both scarf tails whipping past him to the left', 'spins the two fingers back', 'hand in his belt, sly grin', I0],
        'P3': [I0, 'lifts the wrench high with both hands, elbows bent, inside the cell', 'the wrench at its highest beside his head, knees bent', 'RELEASE: slams the wrench head down on the ground in front of his left foot, mouth open shouting under the beard',
               'bounces up from the blow, beard flying up', 'levels the wrench to the LEFT at chest height, pointing with it', 'lowers the wrench to his side', I0],
    }),
    ('upgrade', '機甲變大的喊招', 16, '機甲變大、合體、升倍率；第 9 張（K5）最大', {
        'P1': [I0, 'eyes widen, leaning back', 'crouches, both fists crossed in front of her chest', 'starts to rise, arms opening', 'peak: stands tall, both bent arms flexed at head height, fists clenched, shouting', 'holds it, shoulders shaking with effort', 'lowers the arms, breathing out', I0],
        'P2': [I0, 'eyes widen, leaning back', 'crouches, both hands low', 'pushes up, arms coming round', 'peak: one arm stretched high, two fingers up, on tiptoe, scarf streaming', 'holds it, turning his head to the board', 'lands on his heels, hand through his hair', I0],
        'P3': [I0, 'eyebrows jump up', 'crouches, hugging the wrench', 'rises, the wrench swinging up', 'peak: wrench held up across the top of his head in both hands like a champion bar, beard spread, roaring', 'shakes the wrench twice', 'rests the wrench on his shoulder', I0],
    }),
    ('win-small', '小反應', 15, '小獎', {
        'P1': [I0, 'one eyebrow up', 'small nod', 'lifts one fist to waist height', 'peak: short elbow-tight fist pump', 'opens the hand and shakes it loose', 'wipes her nose with her thumb', I0],
        'P2': [I0, 'glances down to the left', 'snaps his fingers', 'flips one scarf tail over his shoulder', 'peak: points both index fingers at the board at waist height', 'winks', 'shrugs, grinning', I0],
        'P3': [I0, 'leans forward, squinting', 'chuckles, belly shaking', 'taps the wrench into his open palm', 'peak: thumb up at chest height, eyes shut with a big smile', 'taps the wrench once more', 'pats his belly', I0],
    }),
    ('win-big', '大反應', 16, '大獎；第 9 張（K5）最大', {
        'P1': [I0, 'mouth falls open', 'deep crouch, both fists gathered low', 'springs up, one arm rising', 'peak: jumps, one fist punched straight up, both knees bent, feet off the ground', 'lands in a wide stance, both fists pumped at chest height', 'laughs, head back, hands on hips', I0],
        'P2': [I0, 'mouth falls open', 'deep crouch, arms wrapped round himself', 'springs up, spinning, seen from behind', 'peak: star jump, arms and legs spread wide, scarf a big loop behind him', 'slides in on one knee, arms spread', 'back on his feet, goggles pushed up, big grin', I0],
        'P3': [I0, 'beard drops as his mouth falls open', 'crouches, slapping his knee', 'swings the wrench round himself', 'peak: on one leg, wrench held high in one hand, the other arm out, apron flying', 'stamps a little dance, other leg up', 'leans on the wrench, out of breath, laughing', I0],
    }),
    ('win-big-low', '低動作版大反應', 15, '直式上方空間不夠時；手不舉過頭', {
        'P1': [I0, 'eyes open wide', 'both fists pulled in at her waist', 'rocks back on her heels', 'peak: both fists shaking in front of her chest, shouting, knees bent', 'punches low to the left', 'hands on hips, laughing', I0],
        'P2': [I0, 'eyes open wide', 'hands on his head', 'bends forward laughing', 'peak: both arms spread wide at shoulder height, scarf swinging', 'sways to the left, arms out', 'sways to the right, arms out', I0],
        'P3': [I0, 'eyes open wide', 'slaps his knee', 'holds his belly', 'peak: belly laugh, head back, wrench under his arm', 'shoulders shaking', 'wipes one eye with his sleeve', I0],
    }),
    ('sigh', '失望', 15, '期待落空', {
        'P1': [I0, 'shoulders rise in a held breath', 'breath out, shoulders drop', 'rubs the back of her neck', 'head hanging, both arms limp', 'looks up with one eye', 'punches her palm lightly, ready again', I0],
        'P2': [I0, 'shoulders rise in a held breath', 'breath out, knees soft', 'pulls the scarf up over his nose', 'slumped forward, arms dangling', 'pulls the scarf down', 'shakes himself, a small grin', I0],
        'P3': [I0, 'shoulders rise in a held breath', 'long breath out, beard blown outward', 'hand flat over his eyes', 'sags on the wrench, head down', 'looks up under his eyebrows', 'straightens with a hand on his back', I0],
    }),
    ('flourish', '招牌小動作', 15, '待機久了穿插；選角卡也用這段', {
        'P1': [I0, 'takes her left glove by the cuff', 'pulls the glove tight', 'cracks her knuckles at chest height', 'rolls one shoulder in a full circle', 'two quick shadow punches, first one', 'second punch with the other hand', I0],
        'P2': [I0, 'takes the goggles off his forehead', 'breathes on the lenses', 'wipes them with the end of the scarf', 'holds them up at eye level and looks through', 'spins them on one finger', 'pushes them back onto his forehead', I0],
        'P3': [I0, 'looks at the wrench closely', 'polishes it with his apron', 'flips it into the air, one half turn, at chest height', 'the wrench a full turn round, hands open below it', 'catches it', 'spins it once in his hand, proud', I0],
    }),
]

# ── 機甲：四分之三正面、朝右 ─────────────────────────────────────────────────────────
MECHS = {
    'R': dict(zh='犀牛', small='batch0/M1-small.png', mid='batch0/M1-direction.png', loose='two ears', pilot='P1',
              who='the friendly enamel-red rhinoceros robot with ivory belly and fists, steel joints, one big ivory horn and a round glass window in the chest'),
    'F': dict(zh='隼', small='batch0/M2-small.png', mid='batch2/ref_M2-mid.png', loose='two wing panels', pilot='P2',
              who='the friendly teal falcon robot with an ivory face, an amber hooked beak, two ivory-edged wing panels behind the shoulders, ivory fists, three-toed feet and a round glass window in the chest'),
    'T': dict(zh='陸龜', small='batch0/M3-small.png', mid='batch0/M3-direction-v2.png', loose='hatch ring on top of the shell', pilot='P3',
              who='the friendly amber tortoise robot with a big dome shell, an ivory hatch ring on top, an ivory face in an ivory collar, ivory fists and a round glass window in the chest'),
}
WALK = {
    'R': ['contact: the front leg planted, the back leg stretched behind, the body tilted 6 degrees forward', 'heavy squash: all the weight on the front foot, body 3 art pixels lower, fists swinging down', 'passing: the back foot lifted beside the planted leg, body upright',
          'contact on the other leg, body tilted 6 degrees the other way', 'heavy squash on the other foot, body 3 art pixels lower', 'passing: the first foot lifted beside the planted leg'],
    'F': ['contact on tiptoe, the other leg high behind, wings half open', 'light bounce down, knees bent, wings folded', 'springs up, both feet just off the ground, wings open', 'contact on the other tiptoe, wings half open', 'light bounce down, wings folded', 'springs up again, wings open'],
    'T': ['contact: a short step, the front foot planted, the shell leaning back', 'the body rolls forward over the foot, the shell leaning forward', 'passing: the back foot sliding beside the planted one, shell level', 'contact with the other foot, the shell leaning back', 'the body rolls forward again, shell leaning forward', 'passing, shell level'],
}
HOP = {
    'R': [REST, 'deep crouch, fists pulled up to the chest', 'shoots straight up, legs trailing, both fists pointing down, body stretched 4 pixels taller', 'floats at the top, knees tucked up', 'lands, squashed 5 pixels lower, arms spread', REST],
    'F': [REST, 'deep crouch, wings swept back', 'shoots straight up, wings open wide and pointing down, legs straight', 'floats at the top, wings spread flat, toes hanging', 'lands on bent knees, wings folding', REST],
    'T': [REST, 'pulls head, arms and feet halfway into the shell', 'shoots straight up as a round shell, only hands and feet showing', 'floats at the top, head popping out again', 'lands, squashed 5 pixels lower, shell wobbling', REST],
}
ABSORB = {
    'R': [REST, 'lowers its head, horn pointing forward, one foot scraping the ground', 'charges half a step, horn low', 'tosses the horn up', 'leans back, both hands cupped under the chest window', 'presses both fists against the chest window, eyes shut, body squashed 3 pixels',
          'swells: chest and shoulders 3 pixels wider, eyes wide open', REST],
    'F': [REST, 'tilts its head, eyes big, wings half open', 'pecks forward with the beak, wings raised', 'snaps both wing panels together in front of the chest like two hands', 'holds the wings closed over the chest window', 'the wings open slowly, eyes shut, body squashed 3 pixels',
          'swells: chest feathers 3 pixels wider, wings thrown wide, eyes wide open', REST],
    'T': [REST, 'looks up, mouth open', 'the hatch ring on top of the shell flips open like a lid', 'crouches, hatch open wide, both hands up beside it', 'the hatch claps shut, the whole body squashed 5 pixels', 'rubs its belly with both hands, eyes shut',
          'swells: shell 3 pixels wider, eyes wide open', REST],
}
LAND = {
    'R': ['falling feet first, body stretched 4 pixels taller, ears up, arms up', 'touches down, squashed 8 pixels lower, arms splayed', 'springs up 4 pixels, ears late', 'stamps one foot, leaning on it', 'bumps its fists together in front of the chest', REST],
    'F': ['falling feet first, wings straight up, body stretched 4 pixels taller', 'touches down on both feet, wings slapping down, squashed 7 pixels lower', 'springs up 5 pixels, wings open', 'lands on one foot, hopping', 'folds the wings with a proud chest', REST],
    'T': ['falling as a closed shell, no head or hands showing', 'the shell hits the ground, squashed 6 pixels lower', 'the shell bounces 4 pixels up, feet coming out', 'feet down, hands out', 'the head pops out of the collar, blinking', REST],
}
WIN = {
    'R': [REST, 'crouches, fists low', 'throws both fists up beside its head', 'stamps the left foot, body leaning left', 'stamps the right foot, body leaning right', 'beats its chest with one fist', 'beats its chest with the other fist', REST],
    'F': [REST, 'crouches, wings back', 'leaps up 6 pixels, wings wide', 'spins in the air, seen from behind', 'lands on one foot, one wing up', 'switches feet, the other wing up', 'bows with one wing across the chest', REST],
    'T': [REST, 'ducks halfway into the shell', 'pops out, both hands up', 'rocks far to the left on one foot, shell tilted', 'rocks far to the right on the other foot', 'spins round once, showing the back of the shell', 'sits down with a bounce, hands up', REST],
}
GROW = {  # 1×1 → 2×2：畫布用大台
    'R': ['exactly the SMALL robot of the second attached drawing, standing on the same ground line', 'the small robot crouches low, trembling, steam valves on the shoulders popped open', 'the shoulders slide outward with a gap of steel rods, arms twice as long', 'the legs shoot out longer, the body lifted high, the head still small',
          'the chest plates slide apart, a large chest window turning into place', 'too big: everything stretched 5 pixels taller than the big robot, arms thrown up, horn pointing at the sky', 'drops into a deep crouch, squashed 8 pixels, fists on the ground', 'exactly the BIG robot of the first attached drawing, at rest'],
    'F': ['exactly the SMALL robot of the second attached drawing, standing on the same ground line', 'the small robot crouches low, wings wrapped round itself', 'the legs shoot out long, the body lifted high', 'the wing panels unfold into three sections each', 'the chest slides open and a large chest window turns into place, the neck rising',
          'too big: on tiptoe, wings straight up, stretched 5 pixels taller than the big robot', 'drops into a deep crouch, squashed 8 pixels, wings low', 'exactly the BIG robot of the first attached drawing, at rest'],
    'T': ['exactly the SMALL robot of the second attached drawing, standing on the same ground line', 'the small robot pulls in completely: only a trembling shell', 'the shell plates slide apart, steel rods between them, the shell twice as wide', 'two thick legs push out and lift the shell high', 'long arms swing out, a large chest window turns into place',
          'too big: the head shoots up on its neck, stretched 5 pixels taller than the big robot, arms up', 'drops into a deep crouch, squashed 8 pixels', 'exactly the BIG robot of the first attached drawing, at rest'],
}
TITAN_WHO = ('the giant combined robot: a red rhino chest and two huge ivory fists, a small teal falcon head with an amber beak, two wing panels behind the shoulders, a round amber shell on the back, heavy amber feet, a short ivory horn '
             'on the chest and a big round glass window')
TITAN = [  # (動作, 中文, 總張數, 什麼時候播, 姿勢)
    ('walk', '走路循環', 12, '踏步；第 1 和第 7 張落腳', ['contact: the left foot planted forward, body tilted 4 degrees, right fist forward', 'heavy squash: body 5 art pixels lower, shoulders dropping, wings late', 'passing: the right foot lifted beside the left leg, body upright', 'contact: the right foot planted forward, body tilted the other way, left fist forward',
             'heavy squash on the right foot, body 5 art pixels lower', 'passing: the left foot lifted beside the right leg']),
    ('hop', '噴射跳', 12, '往上下移動', [REST, 'deep crouch, fists on the ground', 'rises straight up, legs together, both fists pointing down, wings straight down', 'floats at the top, wings spread flat, knees bent', 'lands, squashed 9 pixels lower, fists on the ground', REST]),
    ('absorb', '吸核心', 16, '第 11 張（K6）核心進胸口', [REST, 'leans forward, one open hand reaching out to the RIGHT', 'the hand closes', 'lifts the closed fist in front of its chest', 'opens the other hand beside it, looking down at the window', 'presses both fists against the chest window, head bowed', 'swells: chest and shoulders 5 pixels wider, wings thrown wide, head up', REST]),
    ('land', '空降登場', 12, '最終型態開場', ['falling feet first, wings straight up, body stretched 6 pixels taller', 'touches down, squashed 12 pixels lower, both fists on the ground, wings low', 'pushes up, one knee still on the ground', 'rises, wings opening', 'bumps its two fists together in front of the chest', REST]),
    ('win', '中獎', 16, '線經過泰坦；第 9 張（K5）最大', [REST, 'crouches, both fists low', 'rises, arms swinging up', 'both arms bent, flexed at head height', 'peak: both fists punched up, wings wide open, head back, body stretched 6 pixels taller', 'slams both fists down in front of it, squashed 6 pixels', 'straightens, one fist on its chest', REST]),
    ('power', '倍率提升', 16, '充滿 2 顆升一級；第 9 張（K5）最大', [REST, 'pulls both elbows back, head bowed', 'trembling, shoulders raised, wings folded tight', 'the shoulder plates and wing roots lift 5 pixels, steel gaps showing', 'peak: chest thrown out, all plates open, wings straight up, beak wide open', 'plates still open, arms spread, leaning back', 'the plates snap shut, body squashed 5 pixels', REST]),
    ('merge', '三台合體', 24, '2×2 → 3×3；前面接各自的噴射跳，第 1 張由白閃遮住', [
        'only the red barrel-shaped body with the chest window floats in the middle; the two red arms with ivory fists float far out left and right; the two amber feet float below; no head, no wings, no shell yet', 'all the same parts closer together, turning slightly toward the body',
        'the left arm locks onto the left shoulder, the body jolted 3 pixels to the right; the right arm still apart', 'the right arm locks on, the body jolted 3 pixels to the left, both fists closed', 'the two amber feet snap onto the short legs, the body jolted 3 pixels up',
        'the body standing on its own feet, headless, sinking 4 pixels', 'the amber shell comes in behind the left shoulder, half visible, not yet attached', 'the shell locked on the back, the body pushed 3 pixels forward, the two folded wing panels standing straight up just above the shoulders',
        'the wing panels lock on and open, no head yet, ivory collar empty', 'the teal head drops onto the collar, eyes shut, the body squashed 5 pixels', 'too big: eyes open, both fists thrown up, wings wide, stretched 6 pixels taller', REST]),
]

# ── 獎圖 ─────────────────────────────────────────────────────────────────────────
GONE = 'nothing: a completely empty cell'
# 碼: (中文, 參考圖, 物件一句, 7 格中獎小戲, 8 格停輪落地, 12 格待機)
R = 'unchanged, the resting image'
SYM = {
    'H1': ('王牌頭盔', 'batch1/S1-H1.png', 'the ivory pilot helmet with the amber stripe, teal visor and brown strap',
           [REST, 'dips 3 pixels, squashed, the visor shaking', 'the visor snaps up to the top of the shell, showing a dark empty inside, the helmet stretched 3 pixels', 'the helmet hops 6 pixels up, tilted 12 degrees back, two short solid ivory steam puffs leaving the inside to the right', 'at the top, tilted 12 degrees forward, visor still open',
            'lands, squashed 4 pixels, the visor slamming halfway down', 'the visor shut, bouncing 2 pixels, strap swinging'],
           ['falling, stretched 3 pixels taller, strap trailing up', 'touches down, squashed 5 pixels', 'the visor bounces open a third', 'the helmet hops 2 pixels, visor still a little open', 'the visor claps shut', 'rocks 4 degrees to the left', 'rocks 2 degrees to the right', REST],
           [R, 'the visor 1 art pixel up', 'the visor 2 pixels up', 'the visor 3 pixels up', 'the visor shut again', 'the helmet 1 pixel lower', 'the strap 1 pixel to the left', 'the strap 2 pixels to the left', 'the strap hanging straight', 'the strap 2 pixels to the right', 'the strap 1 pixel to the right', R]),
    'H2': ('電漿鑽頭', 'batch2/H2-still.png', 'the red hand drill with the big steel cone bit',
           [REST, 'pulls back 4 pixels to the left, the cone grooves turned a little', 'the grooves turned half round, the whole drill shaking 2 pixels up', 'thrusts 7 pixels to the right, cone stretched', 'stuck: cone tip bent down 2 pixels, body shaking 2 pixels lower', 'yanked back 5 pixels to the left, tilted 10 degrees up', 'settles, grooves slowing, 2 pixels low'],
           ['falling, stretched 3 pixels taller', 'touches down, squashed 4 pixels', 'the cone grooves turned a quarter', 'the grooves turned half', 'the grooves turned three quarters, drill 2 pixels up', 'the grooves a full turn', 'tilted 3 degrees', REST],
           [R, 'the cone grooves moved 1 art pixel', 'moved 2 pixels', 'moved 3 pixels', 'moved 4 pixels', 'one full groove further', 'the drill 1 pixel lower', 'the drill 1 pixel up', 'the trigger pressed 1 pixel', 'the cone grooves moved 2 pixels', 'the trigger released', R]),
    'H3': ('火箭拳套', 'batch2/H3-still.png', 'the amber rocket glove with the closed fist',
           [REST, 'the fingers open wide, the glove 3 pixels lower', 'the fist clenches hard, the cuff squashed 4 pixels', 'the fist shoots 10 pixels up out of the cuff, a dark gap between them', 'the fist at the top, turned over, the cuff alone below', 'the fist drops back into the cuff, squashed 4 pixels', 'the thumb pops up, 2 pixels taller'],
           ['falling, stretched 3 pixels taller, fingers loose', 'touches down, squashed 5 pixels, fingers open', 'the little finger closes', 'two fingers closed', 'three fingers closed', 'all fingers closed, the fist 2 pixels up', 'the thumb closes over', REST],
           [R, 'the first finger 1 art pixel open', 'the first finger 2 pixels open, the second 1 pixel', 'the second finger 2 pixels open, the third 1 pixel', 'the third finger 2 pixels open', 'all closed', 'the fist 1 pixel lower in the cuff', 'the fist 1 pixel up', 'the fist 2 pixels up', 'the fist 1 pixel up', 'the thumb 1 pixel up', R]),
    'H4': ('搖桿遙控器', 'batch2/H4-still.png', 'the teal remote control with the ball joystick and the antenna',
           [REST, 'crouches 3 pixels, the antenna pulled in to one segment', 'the joystick thrown far left, the box tilted 8 degrees', 'the joystick thrown far right, the box tilted the other way, the antenna two segments', 'hops 5 pixels up, the antenna shot out to full length', 'the antenna bent like a fishing rod to the right, joystick spinning forward', 'lands, squashed 3 pixels, the antenna back to two segments'],
           ['falling, stretched 3 pixels, antenna bent up', 'touches down, squashed 4 pixels, antenna bent down left', 'the antenna bent 4 pixels right', 'the joystick wobbling left', 'the joystick wobbling right, antenna 3 pixels left', 'antenna 2 pixels right', 'antenna 1 pixel left', REST],
           [R, 'the joystick 1 art pixel left', 'the joystick 2 pixels left', 'the joystick in the middle', 'the joystick 1 pixel right', 'the joystick 2 pixels right', 'the joystick in the middle', 'the antenna tip 1 pixel left', 'the antenna tip 2 pixels left', 'the antenna straight', 'the antenna tip 1 pixel right', R]),
    'H5': ('長嘴油壺', 'batch2/H5-still.png', 'the sage green oil can with the long spout',
           [REST, 'the round belly squeezed in 3 pixels', 'the belly swollen 4 pixels, spout shaking', 'hiccup: hops 5 pixels, one fat dark brown oil drop leaving the spout', 'tilted back 15 degrees, the drop at its highest just above the spout', 'leans forward and catches the drop in the spout tip', 'gulps: belly 3 pixels wider, settling'],
           ['falling, stretched 3 pixels taller', 'touches down, squashed 5 pixels, spout bent down', 'the spout springs up 3 pixels', 'the spout nods down 2 pixels', 'tilted 5 degrees left', 'tilted 3 degrees right', 'the handle 1 pixel late', REST],
           [R, 'the belly 1 art pixel wider', 'the belly 2 pixels wider', 'the belly 1 pixel wider', 'the belly back', 'a dark oil drop 1 pixel at the spout tip', 'the drop 2 pixels', 'the drop 3 pixels long', 'the spout sucks the drop back to 1 pixel', 'no drop, the spout 1 pixel up', 'the spout back', R]),
    'L1': ('齒輪', 'batch2/L1-still.png', 'the thick plain steel gear',
           [REST, 'rolled 6 pixels to the left, turned two teeth', 'teetering at the left, tilted on one tooth', 'rolling back through the middle, turned four teeth', 'rolled 6 pixels to the right, hopping 3 pixels', 'rolling back to the middle, turned two teeth', 'rocks to a stop, half a tooth off'],
           ['falling, stretched 2 pixels taller', 'touches down, squashed 3 pixels', 'turned half a tooth', 'turned one tooth', 'turned one and a half teeth', 'turned two teeth', 'turned back a quarter tooth', REST],
           [R, 'turned 3 degrees clockwise', 'turned 6 degrees', 'turned 9 degrees', 'turned 12 degrees', 'turned 9 degrees', 'turned 6 degrees', 'turned 3 degrees', 'level, 1 art pixel lower', '1 pixel up', 'turned 2 degrees the other way', R]),
    'L2': ('彈簧', 'batch1/S1-L2.png', 'the steel coil spring with a cap at each end',
           [REST, 'pressed flat, coils touching, 14 pixels tall', 'shoots up 10 pixels off the ground, coils pulled long', 'in the air, tilted 90 degrees, lying on its side', 'in the air, upside down', 'lands, pressed to half its height', 'bounces 4 pixels taller than normal'],
           ['falling, coils pulled 5 pixels longer', 'lands, pressed to half height', 'bounces up, 5 pixels longer', 'pressed 4 pixels', '3 pixels longer', 'pressed 2 pixels', '1 pixel longer', REST],
           [R, 'pressed 1 art pixel', 'pressed 2 pixels', 'pressed 3 pixels', 'pressed 2 pixels', 'normal height', '1 pixel longer', '2 pixels longer', '1 pixel longer', 'normal, the top cap 1 pixel left', 'the top cap 1 pixel right', R]),
    'L3': ('扳手', 'batch2/L3-still.png', 'the open-ended steel wrench',
           [REST, 'dips 4 pixels, jaw down', 'thrown up, turned 90 degrees', 'turned 180 degrees, at its highest', 'turned 270 degrees, falling', 'lands on its end, jaw up, squashed 3 pixels', 'tips back toward its place, 8 degrees past'],
           ['falling, stretched 2 pixels', 'the end hits the ground, 10 degrees too steep', 'swings 10 degrees the other way', 'swings back 7 degrees', '5 degrees the other way', '3 degrees back', '1 degree off', REST],
           [R, 'turned 2 degrees left', 'turned 4 degrees left', 'turned 2 degrees left', 'level', 'turned 2 degrees right', 'turned 4 degrees right', 'turned 2 degrees right', 'the jaw 1 art pixel wider', 'the jaw 2 pixels wider', 'the jaw 1 pixel wider', R]),
    'L4': ('U 形磁鐵', 'batch2/L4-still.png', 'the dull red horseshoe magnet with two steel ends',
           [REST, 'shakes, tilted 5 degrees left, both legs 2 pixels apart', 'shakes, tilted 5 degrees right', 'leans forward 4 pixels, one big steel bolt floating at the lower right, away from it', 'the bolt half way, the magnet stretched toward it', 'clack: the bolt stuck across both ends, the magnet knocked back 4 pixels', 'shakes the bolt off, the bolt falling just below the ends'],
           ['falling, legs 2 pixels longer', 'touches down, legs spread 3 pixels', 'the legs snap together 2 pixels', 'the legs 2 pixels apart', 'the legs 1 pixel together', 'tilted 3 degrees', 'tilted 1 degree', REST],
           [R, 'the legs 1 art pixel apart', 'the legs 2 pixels apart', 'the legs 1 pixel apart', 'the legs back', 'shaken 1 pixel left', 'shaken 1 pixel right', 'shaken 1 pixel left', 'still, 1 pixel lower', '1 pixel up', '1 pixel lower', R]),
    'S': ('出擊按鈕', 'batch1/S1-S.png', 'the launch button box with the clear flip-up cover',
          [REST, 'the cover flips fully open, the box 2 pixels lower', 'the red button swells 3 pixels up, lighter red', 'the button slammed down flat into its ring, the box squashed 5 pixels', 'the box hops 5 pixels, the button popping up, the warning stripes shifted half a stripe', 'the cover claps shut, the box squashed 2 pixels', 'the cover springs open to its resting angle, 2 pixels too far'],
          ['falling, cover flung open, stretched 3 pixels', 'touches down, squashed 4 pixels, the cover clapped shut', 'the cover springs wide open', 'the cover 10 degrees past its place', 'the cover 6 degrees short', 'the cover 3 degrees past', 'the button 1 pixel lower', REST],
          [R, 'the cover 1 art pixel higher', 'the cover 2 pixels higher', 'the cover 1 pixel higher', 'the cover back', 'the button 1 pixel lower', 'the button 2 pixels lower', 'the button 1 pixel lower', 'the button back', 'the button 1 pixel higher, lighter red', 'the button 2 pixels higher, lighter red', R]),
    'CORE': ('能量核心', 'batch1/S1-CORE.png', 'the glass capsule with the magenta energy ball, the tilted steel ring and two steel caps',
             [REST, 'the ring turned 30 degrees, the ball 2 pixels bigger', 'the ring upright, the two caps pulled 3 pixels apart, the glass open in the middle', 'the ball lifts 6 pixels out through the gap, stretched tall, the ring fallen flat around the capsule', 'the ball far above the capsule near the top of the cell, drawn out into a long drop shape', 'only the empty capsule left, glass clear and dark, caps clapped together, squashed 3 pixels',
              'the empty capsule tipping to the left, the ring lying loose on the right'],
             ['falling, stretched 3 pixels, the ball floating high inside the glass', 'touches down, squashed 4 pixels, the ball at the bottom of the glass', 'the ring turned 30 degrees, the ball bouncing up', 'the ring turned 60 degrees', 'the ring turned 90 degrees, a thin line', 'the ring turned 120 degrees', 'the ring turned 150 degrees, slowing', REST],
             [R, 'the ring tilted 4 degrees further, the ball 1 art pixel up', 'the ring 8 degrees further, the ball 2 pixels up', 'the ring 12 degrees further, the ball 1 pixel up', 'the ring 8 degrees further', 'the ring 4 degrees further, the ball 1 pixel down', 'the ring in place, the ball 2 pixels down', 'the ball 1 pixel down', 'the ball back, 1 pixel wider', 'the ball 2 pixels wider',
              'the ball 1 pixel wider', R]),
    'W': ('機甲腳印', 'batch1/S1-W-v2.png', 'the steel floor plate with the red robot footprint',
          [REST, 'the whole plate pressed in: rim 2 pixels thinner, footprint darker red', 'the plate springs up, 2 pixels bigger on every side, footprint pale orange-red', 'tilted 3 degrees to the left, the four bolts raised 2 pixels', 'tilted 3 degrees to the right, the bolts raised 2 pixels', 'slams flat, the bolts driven in, the dent lines longer', 'the footprint bright, the plate 1 pixel smaller'],
          ['a plain clean steel plate with four bolts, no footprint', 'the plate bent down 3 pixels in the middle, a dark shallow hollow', 'the hollow deep, four toe and heel shapes pressed in, dark steel, no red yet', 'the four dent lines burst outward, long', 'the plate springs back flat, 2 pixels too high, the footprint filled with dark red', 'the footprint bright orange-red', 'the footprint red, the dent lines shorter', REST],
          [R, 'the footprint edge 1 art pixel brighter', 'the heel pad lighter red', 'the heel pad lighter, the first toe lighter', 'the second toe lighter, the heel back', 'the third toe lighter, the first back', 'all pads back', 'the top left bolt 1 pixel higher', 'the top right bolt 1 pixel higher, the left one back', 'the bottom right bolt 1 pixel higher', 'the bottom left bolt 1 pixel higher', R]),
}
MECH_IDLE = {
    'R': [R, 'head and chest 1 art pixel lower', 'head and chest 2 pixels lower, fists 1 pixel lower', 'eyes half shut', 'eyes shut', 'eyes open, body back up 1 pixel', 'body at its place, left ear 1 pixel up', 'left ear 2 pixels up, right ear 1 pixel up', 'ears back', 'the horn tipped 1 pixel up', 'both fists closing, 1 pixel up', R],
    'F': [R, 'body 1 art pixel lower, wings 1 pixel wider', 'body 2 pixels lower, wings 2 pixels wider', 'body 1 pixel lower, wings 1 pixel wider', 'body back, head turned 1 pixel to the right', 'head 2 pixels to the right, eyes half shut', 'eyes shut', 'eyes open, head back', 'the beak 1 pixel open', 'the beak shut, wings 1 pixel higher', 'wings 2 pixels higher', R],
    'T': [R, 'head 1 art pixel lower in the collar', 'head 2 pixels lower', 'head 3 pixels lower, eyes half shut', 'eyes shut', 'eyes half open, head 2 pixels lower', 'eyes open, head 1 pixel lower', 'head back up, hatch ring 1 pixel up', 'hatch ring 2 pixels up', 'hatch ring 1 pixel up', 'fists 1 pixel up', R],
    'TI': [R, 'chest and shoulders 1 art pixel lower', 'chest and shoulders 2 pixels lower, wings 1 pixel wider', 'shoulders 3 pixels lower, wings 2 pixels wider', 'shoulders 2 pixels lower, eyes half shut', 'eyes shut, shoulders 1 pixel lower', 'eyes open, body back', 'head turned 1 pixel to the right', 'head 2 pixels to the right', 'head back, left fist 2 pixels up', 'right fist 2 pixels up, left fist back', R],
}
NKEYS = {8: 8, 12: 6, 15: 8, 16: 8, 24: 12}
for _a in PILOT_ACTS:
    assert all(len(v) == NKEYS[_a[2]] for v in _a[4].values()), _a[0]
for _d in (WALK, HOP, LAND):
    assert all(len(v) == 6 for v in _d.values())
for _d in (ABSORB, WIN, GROW):
    assert all(len(v) == 8 for v in _d.values())
for _t in TITAN:
    assert len(_t[4]) == NKEYS[_t[2]], _t[0]
for _k, _s in SYM.items():
    assert (len(_s[3]), len(_s[4]), len(_s[5])) == (7, 8, 12), _k
assert all(len(v) == 12 for v in MECH_IDLE.values())
