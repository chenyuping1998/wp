"""Writes Hero Squad's generation sheets (every prompt assembled in full):

  proposals/HeroSquad英雄小隊/HEROSQUAD_角色逐格生圖單.md   heroes: side figure, board mini, bust, pick card
  proposals/HeroSquad英雄小隊/HEROSQUAD_獎圖場景介面生圖單.md  symbols, mechanics, backgrounds, UI

Edit the tables here and re-run; do not hand-edit the generated files.
Frame counts follow the 12-11 rule (逐格一律用最多張數): only key drawings are generated,
Claude adds one in-between between every pair afterwards.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / 'proposals/HeroSquad英雄小隊'
REF = 'wp/apps/HeroSquad英雄小隊/design/source/hero-squad'

STYLE = ('16-bit console RPG pixel art sprite, chunky readable pixels on one consistent grid (each art pixel about '
         '5x5 image pixels), hard pixel edges, no anti-aliasing, no gradients, no blur, no glow, a one-pixel dark '
         'navy-black outline around the figure, flat cel shading with 3 tones per material, light from the top-left, '
         'limited palette exactly like the reference image. Adult character, warm and charming. No blood, no text, no logo.')


def layout(n, bg, ground=92, height=64, what='full-body figure'):
    return (f'Layout: imagine the canvas divided into {n} equal vertical columns, one {what} per column, centred in '
            'its column, figures never touching each other and never crossing the canvas edge. Every figure at exactly '
            'the same scale, the same fixed camera. '
            + (f'All feet stand on one shared ground line at {ground}% of the image height. Standing upright the figure '
               f'is about {height}% of the image height, leaving empty space above the head. ' if what == 'full-body figure' else '')
            + 'Only the pose changes between columns, like neighbouring frames of an animation. No frame numbers, labels, '
            'borders, divider lines, motion lines, speed lines, sword trails, magic effects, fire, particles, ground '
            f'shadows or background objects. The background is one flat pure {bg} colour everywhere.')


HEROES = {
    'knight': dict(
        zh='騎士', code='K', bg='magenta #ff00ff', ref=f'{REF}/knight-outfit-concept-v1.png',
        who=('Character (match the reference image exactly): an adult knight in three-quarter view, facing LEFT. Polished '
             'silver steel plate armour with rounded pauldrons and brass rivets, a short teal half-cape over the back, an '
             'open-faced silver helmet with a short teal plume, warm skin, a thick brown moustache, a confident grin. Brown '
             'leather belt with a brass buckle, silver greaves and boots. In the hand nearer the viewer\'s left a straight '
             'sword with a brass crossguard; on the other arm a pointed heater shield, teal face with an ivory four-point '
             'star and a brass rim. Same face, same armour, same colours in every column.'),
        second='cape and plume',
    ),
    'mage': dict(
        zh='法師', code='M', bg='pure green #00ff00', ref=f'{REF}/mage-idle-concept-v1.png',
        who=('Character (match the reference image exactly): an adult mage in three-quarter view, facing LEFT. Dark brown '
             'skin, short white hair, a gold hoop earring, a calm confident smirk. A deep plum hooded robe with brass trim '
             'falling to the ankles, a slate-blue shoulder mantle, a brown belt with two small pouches. In the hand nearer '
             'the viewer\'s left a wooden staff a little taller than him, topped by a brass two-prong crown holding a '
             'faceted amber crystal. Same face, same robe, same colours in every column.'),
        second='robe hem and mantle',
    ),
    'archer': dict(
        zh='弓手', code='A', bg='magenta #ff00ff', ref=f'{REF}/archer-idle-concept-v1.png',
        who=('Character (match the reference image exactly): an adult elf archer in three-quarter view, facing LEFT. '
             'Pointed ears, short copper hair, light stubble, a quick sly smile. A moss-green hood and short cape, an '
             'ochre-yellow scarf, a brown leather vest with bracers, dark trousers and soft boots. A recurve short bow held '
             'in the hand nearer the viewer\'s left, a quiver of fletched arrows on the back. Same face, same clothes, same '
             'colours in every column.'),
        second='scarf ends, cape and arrow fletchings',
    ),
}

# Shared moves: the pose text uses {sec} for the hero's secondary-motion parts.
IDLE = ['standing pose = the reference image (I0)',
        'breathing in: chest and shoulders 1 art pixel higher, {sec} start to lift',
        'top of the breath: chest 2 pixels higher than I0, {sec} lifted furthest',
        'breathing out: back to I0 height, {sec} still settling down',
        'bottom of the breath: shoulders 1 pixel lower than I0, {sec} hanging closest to the body',
        'blink: exactly like column 1, only the eyes closed (one dark line)']

SIDE = {
    'watch': ('備戰（開轉時探身看盤）', {
        'knight': ['I0', 'weight shifts to the front foot, shield starts to rise', 'shield up to chest height, sword lowered beside the hip',
                   'leans toward the left, peering over the shield rim', 'deepest lean, eyes wide on the board', 'holds the lean, plume settles (final pose, held)'],
        'mage': ['I0', 'lifts the staff off the ground with both hands', 'staff held diagonally across the chest, crystal forward',
                 'leans toward the left, peering past the crystal', 'deepest lean, one eyebrow raised', 'holds the lean, robe hem settles (final pose, held)'],
        'archer': ['I0', 'right hand moves back toward the quiver', 'fingers touch an arrow\'s fletching, bow lowered',
                   'crouches slightly, looking hard toward the left', 'deepest crouch, ears perked up', 'holds the crouch, scarf settles (final pose, held)'],
    }),
    'win_small': ('小反應（小獎）', {
        'knight': ['I0', 'small anticipation: knees bend, sword hand pulls back', 'free hand clenches into a fist at hip height',
                   'fist pumps up to chest height, mouth opens in a grin', 'peak: fist at shoulder height, nodding head down', 'head back up, proud grin',
                   'fist lowers to the belt', 'I0'],
        'mage': ['I0', 'staff tilts forward, wrist turns', 'staff spun a quarter turn, crystal at the left',
                 'staff spun a half turn, crystal on top, smirk widens', 'peak: staff flat above the hand, eyes closed smugly', 'staff a three-quarter turn, coming down',
                 'staff planted back on the ground', 'I0'],
        'archer': ['I0', 'bow hand lowers, free hand rises', 'free hand at chest, fingers curling',
                   'thumbs-up at shoulder height, wink starts', 'peak: thumbs-up forward, full wink, grin', 'thumbs-up held, eye reopens',
                   'hand drops to the side', 'I0'],
    }),
    'win_big': ('大反應（大獎、特色中獎）', {
        'knight': ['I0', 'deep crouch, sword and shield pulled in, cape tight', 'springs up, sword arm swinging upward',
                   'sword raised straight up, shield out to the side, mouth wide open shouting', 'peak: up on his toes, sword high, cape flaring out, plume back',
                   'sword waved to the left, still shouting', 'sword waved back up, laughing', 'lands back into I0, cape still settling'],
        'mage': ['I0', 'leans back, staff pulled low behind him', 'swings the staff up in a wide arc, robe swirling',
                 'staff thrust straight up with one hand, free hand open wide, laughing', 'peak: up on his toes, staff high, robe and mantle flaring',
                 'staff tilted left, head thrown back laughing', 'staff coming down, satisfied grin', 'staff planted, back to I0, robe settling'],
        'archer': ['I0', 'crouches, nocks an arrow, bow pointed at the ground', 'rises, bow sweeping upward',
                   'bow pointed straight up, string fully drawn', 'peak: string released, bow arm high, other arm flung back, shouting (no arrow drawn in the air)',
                   'little hop, scarf flying', 'lands, fist pump with the free hand', 'I0, scarf settling'],
    }),
    'sigh': ('失望（期待落空）', {
        'knight': ['I0', 'shoulders rise in a held breath', 'breath out, shoulders drop below I0', 'head hangs, sword tip touches the ground',
                   'head shakes to one side', 'head shakes to the other side', 'small shrug, wry smile', 'I0'],
        'mage': ['I0', 'eyebrows raise, staff leaned on', 'breath out, shoulders drop', 'hand pinches the bridge of the nose',
                 'head tilts, eyes closed', 'hand drops, small headshake', 'shrug, faint smirk returns', 'I0'],
        'archer': ['I0', 'ears droop, shoulders rise', 'breath out, shoulders drop', 'hand rubs the back of the head',
                   'looks away to the side', 'shrugs with both palms up', 'quick grin, ready again', 'I0'],
    }),
    'skill': ('招式：蓄力→出手→收勢', {
        'knight': ['I0', 'anticipation: steps back, sword drawn back behind the shoulder', 'charge: crouches low, sword held high behind the head with both hands',
                   'charge peak: body coiled, cape whipped back, gritted teeth (held long)', 'RELEASE: lunges left, sword swung down and forward at full extension, mouth open shouting',
                   'follow-through: sword low past the front knee, cape catching up', 'recover: rises, sword back at the side, shield up', 'I0'],
        'mage': ['I0', 'anticipation: staff swings back, free hand drawn back', 'charge: staff raised overhead in both hands, crystal pointing up',
                 'charge peak: leaning back, robe flaring, eyes narrowed (held long)', 'RELEASE: staff thrust forward to the left at full arm\'s length, free hand open behind',
                 'follow-through: staff tip dips down, body still forward', 'recover: steps back, staff upright', 'I0'],
        'archer': ['I0', 'anticipation: draws an arrow from the quiver', 'charge: nocks it, bow raised at a steep upward angle',
                   'charge peak: string drawn to the ear, bow visibly bent, eye narrowed (held long)', 'RELEASE: string snapped forward, empty hand flung back, bow arm straight up-left',
                   'follow-through: bow arm still high, scarf whipping', 'recover: lowers the bow, glances at the board', 'I0'],
    }),
    'win_big_low': ('低動作版大反應（上方空間不夠）', {
        'knight': ['I0', 'crouch, sword and shield pulled in', 'rises, sword thrust forward at chest height', 'peak: sword forward, shield out, shouting',
                   'sword swings left at shoulder height', 'sword swings back, laughing', 'lowers the sword', 'I0'],
        'mage': ['I0', 'leans back, staff low', 'staff swung forward at chest height', 'peak: staff forward, free hand open, laughing',
                 'staff tilts left at shoulder height', 'staff tilts back', 'staff planted', 'I0'],
        'archer': ['I0', 'crouch, bow low', 'rises, bow forward at chest height', 'peak: both arms out to the sides, bow in one hand, shouting',
                   'little sideways hop, scarf flying', 'lands, fist pump at chest height', 'arms down', 'I0'],
    }),
}

MINI = {
    'board_idle': ('盤面小英雄 待機（循環）', IDLE),
    'board_walk': ('盤面小英雄 往左走（循環）', ['contact: front foot (left) down, back foot behind', 'down: weight on the front foot, body lowest',
                                         'passing: back foot passes under the body', 'up: body highest, back foot lifted',
                                         'contact: the other foot in front', 'passing: the first foot passes under the body']),
    'board_levelup': ('盤面小英雄 升級歡呼', {
        'knight': ['I0', 'crouch', 'jumps, sword rising', 'sword straight up, shouting', 'peak: highest point of the jump, cape out', 'coming down', 'lands, knees bent', 'I0'],
        'mage': ['I0', 'crouch', 'jumps, staff rising', 'staff straight up, laughing', 'peak: highest point of the jump, robe out', 'coming down', 'lands, knees bent', 'I0'],
        'archer': ['I0', 'crouch', 'jumps, bow rising', 'bow straight up, shouting', 'peak: highest point, scarf out', 'coming down', 'lands, knees bent', 'I0'],
    }),
}

BUST = {
    'bust_call': ('技能橫幅胸像 喊招', {
        'knight': ['neutral bust, sword on the shoulder', 'inhale, leans back, eyes narrow', 'shout starts: mouth open, sword lifting',
                   'shout peak: mouth wide, sword pointed up toward the top edge, plume flaring', 'still shouting, sword held, slight forward lean', 'settles to a proud grin, sword back on the shoulder'],
        'mage': ['neutral bust, staff upright beside the face', 'inhale, chin up, eyes narrow', 'incantation starts: mouth open, staff tilting forward',
                 'peak: mouth wide, staff crystal thrust toward the left edge, hood pushed back by the motion', 'still calling out, staff held forward', 'settles to a smirk, staff upright'],
        'archer': ['neutral bust, bow held across the chest', 'inhale, ears perk up', 'call starts: mouth open, bow lifting',
                   'peak: mouth wide, bow raised high toward the top edge, scarf flying', 'still calling, bow held high', 'settles to a sly grin, bow across the chest'],
    }),
    'bust_idle': ('技能橫幅胸像 待機＋眨眼', ['neutral bust, eyes open', 'same, eyelids half closed', 'same, eyes closed (one dark line)']),
}


def poses(entry, hero):
    data = entry[1]
    return data[hero] if isinstance(data, dict) else data


def fill(pose, hero):
    return pose.replace('{sec}', HEROES[hero]['second'])


def character_sheets():
    lines = ['# Hero Squad 英雄小隊 — 角色逐格生圖單',
             '',
             '由 `wp/apps/HeroSquad英雄小隊/design/write_herosquad_art_sheets.py` 產生，**不要手改**（改腳本再重跑）。',
             '依據：[美術需求單](HEROSQUAD_美術需求單.md) §2、[動畫需求單](HEROSQUAD_動畫需求單.md) §2–§3。',
             '每張圖的提示詞都是完整全文，**整段貼上、不要改寫**。切格、對位、像素化、補中間格、出圖集、接進遊戲由 Claude 做（`wp/.claude/skills/frame-animation`）。',
             '',
             '## 0. 交件方式',
             '',
             '- **先後**：第 0 批三人全身定稿 12-11 已點頭（方向稿 v1 即定稿），可以開生。建議每人先生 待機 → 招式 → 胸像喊招，回來看過再生其他動作。',
             '- **參考圖**（每一張都附上）：騎士 `knight-outfit-concept-v1.png`、法師 `mage-idle-concept-v1.png`、弓手 `archer-idle-concept-v1.png`（都在 `' + REF + '/`）。同一個動作的第二張圖起，把前一張生出來的結果也附上。',
             '- **畫布**：1792×1024 橫式。',
             '- **底色**：騎士、弓手用純洋紅 `#ff00ff`；**法師用純綠 `#00ff00`**（法師長袍是梅紫，洋紅底去背會吃掉袍子）。',
             '- **檔名**：照每張的代號存（例如 `K-skill-a.png`），放進 `E:\\stake\\proposals\\HeroSquad英雄小隊\\cels\\<批次>\\`。',
             '- **交原始輸出**：不去背、不裁切、不縮放、不修圖；不滿意整張重生。每項 3 張候選。',
             '- 每張生完先目視：同一張臉同一套衣服、腳踩同一條線、人跟人沒黏在一起。',
             '',
             '## 1. 共用規則（Claude 收圖時照這個檢查）',
             '',
             '1. 只有姿勢在變；每兩欄之間是小而平均的一步。',
             '2. 腳永遠踩在地面線上（畫面高 92%）。跳起、位移、震動、白閃、光效、火、箭在空中飛、劍氣都由程式加，**不要畫**。',
             '3. 每個動作的第一欄與最後一欄＝待機第 0 張（I0），循環動作除外。',
             '4. Claude 收圖：去背 → 縮到美術格（側邊 112×160、小英雄 56×56、胸像 160×96，每塊取眾數色）→ 鎖 32 色 → 透明度二值化 → 補 1 點墨線 → 不動部位貼回第 1 張的點。輪廓差超過約 5% 對不上，要重生。',
             '5. **這份只生關鍵格**。中間格之後由 Claude 用「左右是關鍵格、中間留空」的圖片編輯另外發單（`frame_anim.py pairs`），每兩張關鍵之間一張，全部補滿。',
             '6. 不要：血、武器砍到人、文字、格號、框線、速度線、刀光、魔法光、粒子、地面陰影、背景物件。',
             '',
             '## 2. 數量總表',
             '',
             '| 動作 | 畫布 | 關鍵格（這份生） | 中間格（之後補） | 總張數 |',
             '|---|---|---|---|---|']
    rows = []
    for key, entry in list(SIDE.items()):
        n = len(poses(entry, 'knight'))
        rows.append((entry[0], '112×160', n))
    rows.insert(0, ('待機呼吸＋眨眼（循環）', '112×160', 6))
    for key, entry in MINI.items():
        rows.append((entry[0], '56×56', len(poses(entry, 'knight'))))
    for key, entry in BUST.items():
        rows.append((entry[0], '160×96', len(poses(entry, 'knight'))))
    rows.append(('選角卡立繪（＋呼吸擺動、眨眼、接招式轉場，見中間格生圖單）', '120×168', 1))
    total_k = total = 0
    for name, canvas, k in rows:
        loop = '循環' in name
        # same split as 美術需求單 §2-2: loops, watch, busts, big reaction and skill get one per key
        full = loop or name.startswith(('備戰', '技能橫幅胸像', '大反應', '招式'))
        # the pick card: 1 key, then 6 sway + 2 blink edits (14-drawing idle with the breathing) + 2 in-betweens
        # into the rest pose (the skill starts there): 13 drawings beyond the key
        mid = 13 if name.startswith('選角卡立繪') else 0 if k == 1 else (k if full else k - 1)
        total_k += k
        total += k + mid
        lines.append(f'| {name} | {canvas} | {k} | {mid} | {k + mid} |')
    lines += [f'| **每位合計** | | **{total_k}** | **{total - total_k}** | **{total}** |', '',
              f'三位共 {total * 3} 張；這份要生的關鍵格 {total_k * 3} 張（{len(rows) * 3} 張生圖）。', '',
              '## 3. 共用提示詞段落', '', '**畫風段**', '', '```', STYLE, '```', '']
    for hero, h in HEROES.items():
        lines += [f'**人物段：{h["zh"]}**', '', '```', h['who'], '```', '']
    lines += ['---', '']

    section = 4
    for hero, h in HEROES.items():
        lines += [f'## {section}. {h["zh"]}（代號 {h["code"]}，底色 {h["bg"]}）', '']
        sub = 1
        moves = [('idle', ('待機呼吸＋眨眼（循環）', IDLE), 'full')]
        moves += [(k, v, 'full') for k, v in SIDE.items()]
        moves += [(k, v, 'mini') for k, v in MINI.items()]
        moves += [(k, v, 'bust') for k, v in BUST.items()]
        for key, entry, kind in moves:
            ps = [fill(p, hero) for p in poses(entry, hero)]
            ps = ['standing pose = the reference image (I0)' if p == 'I0' else p for p in ps]
            code = f'{h["code"]}-{key.replace("_", "-")}-a.png'
            lines += [f'### {section}-{sub} {entry[0]}（{len(ps)} 欄）', '', '| 欄 | 姿勢 |', '|---|---|']
            lines += [f'| {i + 1} | {p} |' for i, p in enumerate(ps)]
            if kind == 'full':
                lay = layout(len(ps), h['bg'])
                extra = ''
            elif kind == 'mini':
                lay = layout(len(ps), h['bg'], ground=80, height=50)
                extra = (' This is the tiny board version of the same character: redraw it as a small game sprite with a '
                         'slightly bigger head (about 2.5 heads tall) and simplified details, still clearly the same person.')
            else:
                lay = layout(len(ps), h['bg'], what='waist-up bust')
                extra = (' Each column shows the same character from the waist up, facing LEFT, filling about 85% of the '
                         'column height; the hands and weapon may reach the column edge on the shout poses.')
            columns = ' '.join(f'Column {i + 1}: {p}.' for i, p in enumerate(ps))
            prompt = f'{STYLE}\n\n{lay}\n\n{h["who"]}{extra}\n\n{columns}'
            lines += ['', f'**`{code}`**', '', '```', prompt, '```', '']
            sub += 1
        pick = (f'{STYLE}\n\nOne single full-body figure centred on the canvas, feet on a ground line at 92% of the image '
                f'height, the figure the SAME SIZE as in the reference image (head to feet about 70% of the image height, '
                'the same pixel size as the reference). The whole figure, weapon included, fits inside a box about 0.75 x its '
                'height wide, so nothing reaches the canvas edge. The background is one flat pure ' + h['bg'] + ' colour everywhere. '
                'No text, no effects, no shadow, no ground line.\n\n' + h['who'] + '\n\nPose: a heroic pick-me pose for a character '
                'select card, standing still and steady (it is the resting frame of a breathing loop, so a calm held pose, '
                'not mid-action): ' + {'knight': 'sword planted point-down in front, both hands on the pommel, shield on the back, chin up, confident grin.',
                            'mage': 'staff held upright beside him, planted on the ground, free hand on the hip, hood back, knowing smirk.',
                            'archer': 'bow resting on the shoulder, one arrow held between two fingers of the other hand, weight on one leg, sly smile.'}[hero])
        lines += [f'### {section}-{sub} 選角卡立繪（1 張）', '',
                  '選角卡上英雄的靜止姿勢。挑好存成 `cels\\batch<N>\\' + h['code'] + '-pick-a.png` 後跑中間格腳本，'
                  '會產生 `' + h['code'] + '-pick-sway`（布料擺動 6 欄）、`' + h['code'] + '-pick-blink`（眨眼 3 欄）、`'
                  + h['code'] + '-pick-ready`（立繪→站姿 2 張中間格）三張編輯輸入，同一輪畫完（見中間格生圖單 §1 第 9 點）。', '',
                  f'**`{h["code"]}-pick-a.png`**', '', '```', pick, '```', '', '---', '']
        section += 1
    lines += [f'## {section}. 收圖後 Claude 做的事', '',
              '1. 切格與對位：`frame_anim.py cut`（底色依英雄）→ 以 I0 對腳底與身高。',
              '2. 像素化與鎖色：縮到美術格、鎖 `design/palette_master.json` 32 色、補墨線、不動部位貼回。',
              '3. 中間格：每個動作的每一對關鍵格發一張 pairs 補圖單，全部補滿（12-11 規則）。',
              '4. 接縫檢查：頭尾＝I0、頭頂高度差 ≤ 1 點、最大動作那張的手與肩肘與道具不破圖（AGENTS 規定）。',
              '5. 出圖集：每位英雄一張 atlas，停格表照動畫需求單 §3。', '']
    (OUT / 'HEROSQUAD_角色逐格生圖單.md').write_text('\n'.join(lines), encoding='utf-8')
    return total, total_k


# ── symbols, mechanics, backgrounds, UI ─────────────────────────────────────

OSTYLE = ('16-bit console RPG pixel art game icon, chunky readable pixels on one consistent grid, hard pixel edges, no '
          'anti-aliasing, no gradients, no blur, no glow, a one-pixel dark navy-black outline, 3-4 shading steps, light from '
          'the top-left, limited palette of about 32 colours: silver steel, teal, plum, slate blue, moss green, ochre, '
          'brass gold, leather brown, warm orange, ivory. No text, no numbers, no logo.')

SYMBOLS = [
    # code, zh, object, act keys (7, drawings 2..14 of 15), idle keys (6)
    ('H1', '金王冠', 'a gold crown with three red and teal gems resting on a red velvet cushion',
     ['crown resting (still image)', 'crown lifts a little off the cushion', 'crown high above the cushion, tilted', 'crown turned a quarter, gems catching light (drawn as lighter pixels)',
      'crown turned half, highest point', 'crown dropping back, tilted the other way', 'crown back on the cushion, cushion squashed slightly'],
     ['resting', 'left gem lighter', 'middle gem lighter', 'right gem lighter', 'all gems normal, gold band lighter on the left', 'gold band lighter on the right']),
    ('H2', '龍蛋', 'a large teal dragon egg with darker scale pattern, sitting in a small straw nest',
     ['egg still', 'egg tilts left', 'a thin crack appears across the top', 'crack widens, a small yellow dragon eye looks out', 'eye blinks (closed)',
      'eye open again, crack starting to close', 'crack sealed, egg rocks back upright'],
     ['egg still', 'egg leans left 1 pixel', 'egg upright', 'egg leans right 1 pixel', 'egg upright, one scale lighter', 'egg still']),
    ('H3', '水晶球', 'a clear crystal ball on a three-legged brass stand, soft lilac mist inside',
     ['ball with calm mist', 'mist starts to swirl', 'mist swirls faster in a spiral', 'a tiny orange flame shape forms in the middle', 'flame at its biggest (still small, inside the ball)',
      'flame breaking into mist', 'mist calm again'],
     ['mist position 1', 'mist rotated a little', 'mist rotated more', 'mist rotated more', 'mist rotated more', 'mist almost back to position 1']),
    ('H4', '藏寶圖', 'a rolled parchment treasure map tied with a red ribbon',
     ['rolled map', 'ribbon slips off, map starts to unroll', 'map half open showing a dotted path', 'map fully open, a red X mark at the end of the path',
      'map open, the X mark drawn brighter', 'map rolling back up', 'map rolled and tied again'],
     ['rolled map', 'ribbon end lifts', 'ribbon end higher', 'ribbon end down', 'paper corner curls up', 'paper corner flat']),
    ('H5', '冒險者提燈', 'a brass adventurer\'s lantern with a small glass door and a warm flame inside',
     ['lantern closed, small flame', 'glass door opens a crack', 'door open, flame taller', 'flame tallest, licking up to the top', 'flame leaning left',
      'flame shrinking, door closing', 'door closed, small flame'],
     ['flame shape 1', 'flame leans left', 'flame taller', 'flame leans right', 'flame shorter', 'flame shape 1 again']),
    ('L1', '火符文石', 'a round red rune stone with a carved flame rune', None, None),
    ('L2', '冰符文石', 'a square icy blue rune stone with a carved snowflake rune', None, None),
    ('L3', '葉符文石', 'a diamond-shaped green rune stone with a carved leaf rune', None, None),
    ('L4', '雷符文石', 'a shield-shaped yellow rune stone with a carved lightning rune', None, None),
    ('S', '傳送門石', 'a small standing stone arch carved with runes, a swirling blue light orb in the middle',
     ['arch with small orb', 'first rune on the left lights up (lighter pixels)', 'runes up the left side lit', 'runes over the top lit, orb grows',
      'orb at its biggest, all runes lit', 'runes dimming, orb shrinking', 'arch with small orb'],
     ['orb swirl 1', 'orb swirl rotated', 'rotated more', 'rotated more', 'rotated more', 'almost back to swirl 1']),
]
RUNE_ACT = ['stone still', 'rune carving starts to light from the bottom', 'rune half lit', 'rune fully lit, stone lifts 1 pixel', 'rune brightest, stone highest',
            'rune dimming, stone lowering', 'stone still, rune dark']
RUNE_IDLE = ['stone still', 'one stroke of the rune lighter', 'rune lighter', 'rune normal', 'stone tilts 1 pixel', 'stone still']

CREST_SHORT = ('brass rim with four rivets, deep teal field, a silver sword point-down crossed with a wooden recurve bow and a curled wooden staff, no face, '
               'exactly as in the attached team-crest-ref.png')
HERO_BADGE = {
    'knight': 'a round shield badge with a teal rim, inside it the head of a moustached knight in an open silver helmet with a teal plume',
    'mage': 'a round shield badge with a plum rim, inside it the head of a dark-skinned white-haired mage with a gold earring and a plum hood',
    'archer': 'a round shield badge with a moss-green rim, inside it the head of a copper-haired elf archer with a moss hood and ochre scarf',
    'team': 'a round shield badge with a brass rim and four brass rivets, a deep teal field, a silver sword point-down in the centre with a brass crossguard, crossed behind it a wooden recurve bow and a wooden staff with a curled top (exactly the team crest in the attached team-crest-ref.png); it has NO face, no eyes, no mouth',
}
BADGE_LAND = ['badge seen edge-on (very thin)', 'badge turned a quarter toward the viewer', 'badge almost facing front', 'badge facing front, the face blinks (team crest: plain)',
              'the face shouts with mouth open (team crest: plain)', 'rim drawn lighter, face grinning', 'badge at rest, normal']
BADGE_WIN = ['badge at rest', 'face starts to grin', 'face laughing, eyes closed', 'face laughing harder, badge tilted left', 'peak: biggest laugh, badge tilted right',
             'laugh fading', 'badge at rest']
# 12-11: the team crest has no face; reusing the head badges' columns made the generator draw smiley shields
TEAM_LAND = ['badge seen edge-on (very thin)', 'badge turned a quarter toward the viewer', 'badge almost facing front',
             'badge facing front, at rest', 'the sword, bow and staff drawn one shade lighter', 'the rim and rivets drawn one shade lighter',
             'badge at rest, normal']
TEAM_WIN = ['badge at rest', 'badge tilted slightly left', 'badge 1 pixel bigger, the sword drawn lighter', 'badge tilted slightly right, bow and staff lighter',
            'peak: badge 2 pixels bigger and level, rim, rivets, sword, bow and staff all one shade lighter', 'badge 1 pixel bigger, colours back to normal', 'badge at rest']
BADGE_IDLE = ['face neutral', 'eyelids half', 'eyes closed', 'eyelids half', 'face neutral, slight smile', 'face neutral']


def sheet(code, keys, subject, extra=''):
    columns = ' '.join(f'Column {i + 1}: {p}.' for i, p in enumerate(keys))
    lay = (f'Layout: imagine the canvas divided into {len(keys)} equal vertical columns, the same object once per column, centred, '
           'all at the same size and the same fixed camera, only the state changes between columns like neighbouring '
           'animation frames. Each object fills about 75% of its column width. No labels, numbers, borders, divider lines, '
           'sparkles, glow halos or shadows. The background is one flat pure magenta #ff00ff colour everywhere.')
    return f'**`{code}`**\n\n```\n{OSTYLE}\n\n{lay}\n\nObject: {subject}.{extra}\n\n{columns}\n```\n'


def single(code, subject, framing):
    return (f'**`{code}`**\n\n```\n{OSTYLE}\n\n{framing}\n\nSubject: {subject}.\n```\n')


SCENES = [
    ('mg', 'MG 森林營地（黃昏）', 'a forest camp at dusk',
     'On the LEFT third: a canvas adventurer tent, a stone fire ring with logs (no fire drawn), a wooden crate and a weapon rack. '
     'On the RIGHT third: tall pines with a small wooden signpost, far behind them a hilltop castle silhouette against a warm sky. '
     'The MIDDLE third is calm: a dim forest floor and a dirt path fading into dark trees, low detail.',
     [('flag_a', 'a small teal pennant flag on a pole, 4 states blowing in the wind'),
      ('flag_b', 'a small plum pennant flag on a pole, 4 states blowing in the wind'),
      ('tent_flap', 'the tent\'s front flap alone, 4 states swaying'),
      ('lantern', 'a brass lantern hanging from a short branch, 4 states swinging'),
      ('campfire_base', 'the stone fire ring with crossed logs alone (the flames come from the effect library)')]),
    ('fg', 'FG 水晶洞（DEEP DUNGEON）', 'an underground crystal cave',
     'On the LEFT third: huge blue-violet crystal clusters growing from the rock and a wooden boardwalk going down. '
     'On the RIGHT third: more crystals over an underground river with a small wooden bridge post. '
     'The MIDDLE third is calm: dark cave rock and still water, low detail.',
     [('crystal_a', 'one large crystal cluster alone, 4 states with the light band moving up the facets'),
      ('drip', 'a water drop falling from a stalactite, 6 states from forming to splash'),
      ('lamp', 'a hanging oil lamp on a chain, 4 states swinging')]),
    ('sfg', 'SFG 龍巢（BOSS LAIR）', 'a sleeping dragon\'s lair',
     'On the LEFT third: a mountain of gold coins and a toppled chest. On the RIGHT third: the curled tail and folded wing of a huge '
     'sleeping red dragon (only tail and wing visible, no head), glowing lava cracks in the rock floor. '
     'The MIDDLE third is calm: dark stone floor and shadow, low detail.',
     [('tail', 'the dragon\'s tail tip alone, 6 states doing one slow flick and back'),
      ('lava_bubble', 'a lava bubble in a crack, 4 states from rising to popping'),
      ('coin_slide', 'three gold coins sliding down a coin pile, 4 states')]),
]


def other_sheets():
    L = ['# Hero Squad 英雄小隊 — 獎圖、機制件、場景、介面生圖單', '',
         '由 `wp/apps/HeroSquad英雄小隊/design/write_herosquad_art_sheets.py` 產生，**不要手改**。依據：[美術需求單](HEROSQUAD_美術需求單.md) §3–§8。',
         '每段提示詞整段貼上、不要改寫；每項交 3 張候選、原始輸出不修不裁。底色一律純洋紅 `#ff00ff`（背景圖除外）。', '',
         '## 0. 交件與張數', '',
         '- 獎圖：招牌小戲 15 張；**這份生 7 張關鍵格**（放在第 1、3、5、7、9、11、13 張），中間格 7 張之後由 Claude 補，第 15 張＝第 1 張靜止圖（對照表見動畫需求單 §3-0）。',
         '- 獎圖待機循環 12 張：**12-11 起各 `-idle-a` 段落都不用生**，改成中間格生圖單的 `<代號>-idle-motion`（在遊戲靜止圖上一次畫 12 張有動作的待機）。下面的 `-idle-a` 段落只留作動作說明。',
         '- 檔名照每段代號存到 `E:\\stake\\proposals\\HeroSquad英雄小隊\\cels\\<批次>\\`。',
         '- 收圖後 Claude 縮到 42×42 點（WIDE/BIG 小戲畫布另計）、鎖 32 色、補墨線、補中間格。', '',
         '## 1. 獎圖', '']
    n = 1
    for code, zh, obj, act, idle in SYMBOLS:
        L += [f'### 1-{n} {code} {zh}', '']
        if act is None:
            L += [sheet(f'{code}-act-a.png', RUNE_ACT, obj, ' Low-value symbol: keep it simple and readable.'),
                  sheet(f'{code}-idle-a.png', RUNE_IDLE, obj)]
        else:
            L += [sheet(f'{code}-act-a.png', act, obj), sheet(f'{code}-idle-a.png', idle, obj)]
        n += 1
    L += [f'### 1-{n} HERO 徽章（4 版共用一個符號 ID）', '']
    for who, desc in HERO_BADGE.items():
        tag = {'knight': 'K', 'mage': 'M', 'archer': 'A', 'team': 'T'}[who]
        if who == 'team':
            L += ['隊徽三張翻面（`HERO-T2*-flip`）與隊徽落地、中獎都附上 `wp/apps/HeroSquad英雄小隊/design/source/hero-squad/team-crest-ref.png`（12-11 定稿：騎士翻面第 1 張的隊徽），隊徽一律照它畫。', '',
                  sheet('HERO-T-land-a.png', TEAM_LAND, desc), sheet('HERO-T-win-a.png', TEAM_WIN, desc)]
            continue
        L += [sheet(f'HERO-{tag}-land-a.png', BADGE_LAND, desc), sheet(f'HERO-{tag}-win-a.png', BADGE_WIN, desc)]
        if who != 'team':
            L += [sheet(f'HERO-{tag}-idle-a.png', BADGE_IDLE, desc),
                  sheet(f'HERO-T2{tag}-flip-a.png', ['team crest facing front', 'badge turning, crest narrowing', 'badge edge-on (very thin)',
                                                     'badge turning back, the new face just visible', 'face almost front', 'face front, at rest'],
                        f'a round shield badge that flips from the team crest ({CREST_SHORT}) to {desc}')]
    L += ['', '## 2. 機制件', '',
          sheet('W-knight-land-a.png', ['tile seen from above, small and high (dropping in)', 'tile bigger, lower', 'tile touching down', 'tile squashed 1 pixel', 'tile settling', 'tile flat',
                                        'rivets drawn lighter', 'tile at rest'],
                'a square silver-teal steel floor plate with rivets at the corners, seamless on all four sides', ' The tile is 64 by 42 art pixels in the game; draw it as a wide rectangle.'),
          sheet('W-mage-land-a.png', ['tile small and high', 'tile bigger, lower', 'tile touching down', 'tile squashed 1 pixel', 'tile settling', 'tile flat', 'rune grooves drawn lighter', 'tile at rest'],
                'a square plum rune floor tile with carved glowing seams, seamless on all four sides', ' Wide rectangle.'),
          sheet('W-archer-land-a.png', ['turf small and high', 'turf bigger, lower', 'turf touching down', 'turf squashed 1 pixel', 'grass blades spring up', 'grass settles', 'two leaves land on it', 'turf at rest'],
                'a square patch of moss-green turf with a few fallen leaves, seamless on all four sides', ' Wide rectangle.'),
          single('plate-a.png', 'three shield-shaped multiplier plates side by side: bronze, silver, gold, each blank in the middle (the number is added by code), with a 2-pixel plain rim',
                 'Three objects in a row, same scale, flat pure magenta #ff00ff background.'),
          sheet('star-a.png', ['small dark star', 'star starts to light', 'star half lit', 'star bright', 'star brightest, 1 pixel bigger', 'star settles', 'star lit', 'star lit at rest'],
                'a tiny five-point level star (8 by 8 art pixels)'),
          sheet('banner-a.png', ['rolled banner, a thin vertical roll', 'unrolling a quarter', 'unrolling half', 'three quarters open', 'fully open', 'tassels swing out', 'tassels swing back', 'at rest'],
                'a long horizontal cloth banner with tassels on both ends, plain cloth in the middle (busts and text are added by code)', ' Each column is one wide banner state; draw it horizontally across the column.'),
          '', '投射物（火球、箭、劍氣）**先從 pixelfx 挑後改色**（`wp/library/pixelfx`），挑不到才另外發單。', '',
          '## 3. 場景背景', '',
          '每個場景交兩種：**乾淨遠景**（會動的物件不畫在上面，被擋住的地方畫完）＋**物件分層**（每個會動的物件一張狀態表，洋紅底）。主要構圖放左右兩側，中間低細節（盤面會擋）。物件由 Claude 切下、縮到點網格、對位到遠景上（交件格式見美術需求單 §5-3），生圖端不用對位。', '']
    for key, zh, place, comp, objs in SCENES:
        for orient, size in (('land', 'a wide 16:9 landscape canvas'), ('port', 'a tall 9:19 portrait canvas')):
            framing = (f'One full background illustration on {size}, side view like a 16-bit RPG battle backdrop, no characters, '
                       'no text. ' + (comp if orient == 'land' else comp.replace('LEFT third', 'TOP quarter').replace('RIGHT third', 'BOTTOM quarter').replace('MIDDLE third', 'MIDDLE half'))
                       + ' Dithering is allowed only on large sky and rock gradients.')
            L += [single(f'BG-{key}-{orient}-far.png', place, framing)]
        for obj, desc in objs:
            states = int(desc.split(' states')[0].split(', ')[-1]) if ' states' in desc else 1
            keys = [f'state {i + 1}' for i in range(states)]
            L += [sheet(f'BG-{key}-obj-{obj}.png', keys, desc)]
    L += ['', '## 4. 盤框、底卡', '',
          single('frame-parts-a.png', 'adventurers\' guild board frame parts: four wooden corner pieces with brass corner caps (each corner carved with a tiny emblem: sword, staff, bow, crossed crest), '
                 'one straight wooden edge segment that can tile, and a guild signboard bracket for the top centre',
                 'Parts laid out separately with space between them on a flat pure magenta #ff00ff background, same scale.'),
          single('cards-a.png', 'ten flat symbol background cards in a grid: gold, teal, plum, ochre, brown, dark grey wood, deep blue, and three hero cards (teal, plum, moss green); each with a 1-pixel highlight on top and 2-pixel shade at the bottom',
                 'Ten wide rectangular cards in a grid, same size, flat pure magenta #ff00ff background.'),
          '', '## 5. 介面', '',
          single('ui-bar-a.png', 'a bet bar kit in guild style: a long wooden bar plate with brass trim and leather inlay, an amount plate, a small tag plate, a big round spin button plate (normal and lit), a small round button disc (normal and lit), a buy plate (normal and lit)',
                 'Parts laid out separately, same scale, flat pure magenta #ff00ff background. Leave every plate blank (text and icons are added by code).'),
          single('ui-icons-a.png', 'a grid of 20 small UI icons in brass-on-dark-wood style: auto spin, minus, plus, fullscreen, history, home, info, menu, close, pay table, replay, settings, sound on, sound off, turbo, turbo double, crossed sword-staff-bow crest, portal stone, dragon head',
                 'A 5 by 4 grid, every icon the same size, flat pure magenta #ff00ff background.'),
          single('ui-panels-a.png', 'a nine-slice wooden panel with brass corners, a parchment scroll panel for rules, a quest notice board (free spins counter), a quest scroll (free spins intro), a treasure chest with three small hero silhouettes (free spins total), a big-win title plate',
                 'Parts laid out separately, flat pure magenta #ff00ff background, all blank (text added by code).'),
          single('ui-pick-card-a.png', 'a character select card frame: wooden frame with brass corners and three small gems (teal, plum, moss green) on the top edge, plus a second version with a bright highlighted edge',
                 'Two frames side by side, flat pure magenta #ff00ff background, empty inside.'),
          '', '## 6. 字標', '',
          single('wordmarks-a.png', 'pixel-art word marks, one per row, chunky brass letters with a dark ink outline: "HERO SQUAD" (with a crossed sword, staff and bow behind it), "WILD", "HERO STRIKE", "DASH STRIKE", "FIREBALL", "ARROW RAIN", "DEEP DUNGEON", "BOSS LAIR", "FREE SPINS", "BIG WIN", "SUPER WIN", "MEGA WIN", "MAX WIN"',
                 'Word marks stacked in rows with space between them, flat pure magenta #ff00ff background. Spell every word exactly as given. This is the only sheet with text.'),
          '', '## 7. 讀取頁、封面', '',
          '- 讀取頁海報：用三人選角卡立繪＋MG 遠景合成（Claude 做），不另外生圖。',
          '- 封面照 `game-cover-art` 技能另開，用定稿人物與背景合成。', '']
    (OUT / 'HEROSQUAD_獎圖場景介面生圖單.md').write_text('\n'.join(L), encoding='utf-8')


if __name__ == '__main__':
    total, keys = character_sheets()
    other_sheets()
    print(f'per hero {total} drawings ({keys} keys)')
