"""Writes Mine Rail's generation sheets (every prompt assembled in full):

  proposals/MineRail礦車矮人/MINERAIL_角色逐格生圖單.md      the dwarf (the game's only character)
  proposals/MineRail礦車矮人/MINERAIL_獎圖場景介面生圖單.md   cart, rails, symbols, mechanics, backgrounds, UI

Edit the tables here and re-run; do not hand-edit the generated files.
Frame counts follow the 12-11 rule (逐格一律用最多張數): only key drawings are generated here,
in-betweens are drawn in the same round by image edit (one between every pair of keys), see each sheet §0.
Based on Hero Squad's write_herosquad_art_sheets.py (12-11).

    python design/write_minerail_art_sheets.py
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / 'proposals/MineRail礦車矮人'
REF = 'wp/apps/MineRail礦車矮人/design/source/mine-rail/batch0'
CELS = 'E:\\stake\\proposals\\MineRail礦車矮人\\cels'

STYLE = ('16-bit console pixel art sprite of a cosy dwarven mine, chunky readable pixels on one consistent grid (each art '
         'pixel about 5x5 image pixels), hard pixel edges, no anti-aliasing, no gradients, no blur, no glow, a one-pixel dark '
         'brown-black outline around the figure, flat shading with 3 tones per material, warm amber light from the top-left, '
         'limited palette exactly like the reference image. Adult character, warm and charming. No blood, no text, no logo.')

DWARF = ('Character (match the reference image dwarf-v1-left.png exactly, it is the approved design): an adult dwarf miner in '
         'three-quarter view, facing LEFT. Very stout, about 2.6 heads tall, broad round belly, short thick arms, short legs, '
         'big brown boots. A huge rust-orange beard braided into two thick braids tied with brass rings, bushy orange eyebrows, '
         'a big round nose, a cheerful grin. A dented brass miner\'s helmet with a round headlamp on the front (lamp unlit, no '
         'beam). A deep blue work overall with shoulder straps over a cream shirt with rolled sleeves, a short brown leather '
         'apron, a wide belt with a brass buckle and a row of red dynamite sticks on the hip. A short iron pickaxe carried on '
         'his back, its head showing behind one shoulder. Same face, same clothes, same colours in every column. The light '
         'comes from the TOP-LEFT.')
SEC = 'beard braids and apron'


def layout(n, ground=92, height=58, what='full-body figure'):
    return (f'Layout: imagine the canvas divided into {n} equal vertical columns, one {what} per column, centred in its '
            'column, figures never touching each other and never crossing the canvas edge. Every figure at exactly the same '
            'scale, the same fixed camera. '
            + (f'All feet stand on one shared ground line at {ground}% of the image height. Standing upright the figure is about '
               f'{height}% of the image height, leaving empty space above the head. ' if what == 'full-body figure' else '')
            + 'Only the pose changes between columns, like neighbouring frames of an animation. No frame numbers, labels, '
            'borders, divider lines, motion lines, speed lines, sparks, smoke, fire, explosions, particles, ground shadows or '
            'background objects. The background is one flat pure magenta #ff00ff colour everywhere.')


IDLE = ['standing pose = the reference image (I0), thumb hooked in the belt, other fist on the hip',
        'breathing in: belly and shoulders 1 art pixel higher, {sec} start to lift',
        'top of the breath: chest 2 pixels higher than I0, {sec} lifted furthest',
        'breathing out: back to I0 height, {sec} still settling down',
        'bottom of the breath: shoulders 1 pixel lower than I0, {sec} hanging closest to the body',
        'blink: exactly like column 1, only the eyes closed (one dark line)']

# key, (zh, canvas, kind, poses). kind: 'full' side figure, 'duel' whole-reel figure. Counts = 美術需求單 §2-2.
MOVES = [
    ('idle', ('待機呼吸＋眨眼（循環）', '112×160', 'full', IDLE)),
    ('watch', ('備戰（開轉時扶頭燈探身看盤）', '112×160', 'full', [
        'I0', 'weight shifts to the front foot, one hand rises toward the helmet',
        'hand touches the helmet brim, adjusting the headlamp', 'leans toward the left, peering hard, eyebrows raised',
        'deepest lean, eyes wide on the board, mouth a small o', 'holds the lean, beard braids settle (final pose, held)'])),
    ('win_small', ('小反應（小獎）', '112×160', 'full', [
        'I0', 'small anticipation: knees bend, both hands move to the belly', 'both palms on the round belly, grin widens',
        'pats the belly, head tilting back, mouth open laughing', 'peak: head thrown back, eyes squeezed shut, big laugh, beard braids bounce up',
        'laughing, head coming forward, belly patted again', 'laugh fades into a proud grin, hands sliding back to the hips', 'I0'])),
    ('win_big', ('大反應（大獎、特色中獎）', '112×160', 'full', [
        'I0', 'deep crouch, reaching back over the shoulder for the pickaxe handle', 'pulls the pickaxe off his back, springing up',
        'pickaxe raised straight up in both hands, mouth wide open shouting', 'peak: up on his toes, pickaxe high, beard braids flung out to both sides, apron flaring',
        'pickaxe swung down to the left, still shouting', 'pickaxe tip taps the ground, laughing', 'pickaxe back on his back, settling into I0, braids still swinging'])),
    ('win_big_low', ('低動作版大反應（上方空間不夠）', '112×160', 'full', [
        'I0', 'crouch, hands pulled in to the chest', 'rises, both fists punched forward at chest height',
        'peak: fists out to both sides at shoulder height (never above the head), shouting', 'little sideways hop, beard braids flying',
        'lands, one fist pump at chest height, laughing', 'arms lowering', 'I0'])),
    ('sigh', ('失望（期待落空）', '112×160', 'full', [
        'I0', 'shoulders rise in a held breath, eyes on the board', 'breath out, shoulders drop below I0, beard droops',
        'takes the helmet off with one hand', 'scratches his head with the other hand, helmet held at the hip', 'puts the helmet back on, small headshake',
        'shrug, wry grin', 'I0'])),
    ('launch', ('發車：拉汽笛拉桿、朝盤面揮手', '112×160', 'full', [
        'I0', 'turns slightly to the left, raising one hand to grab a lever above head height (the lever is not drawn, only the gripping fist)',
        'fist closed high, body stretched up, other arm out for balance', 'anticipation: knees bent, weight going down, cheeks puffed',
        'PULL: yanks the fist down hard to chest height, whole body dropping, mouth open shouting, beard braids flung up',
        'follow-through: other hand waves big toward the left, grinning', 'waving again, smaller', 'hand back to the hip, settling into I0'])),
    ('duel_wait', ('炸藥對決：摀耳等爆（循環）', '112×112', 'duel', [
        'crouched low, both hands pressed over his ears under the helmet, eyes squeezed shut, beard bunched up',
        'same, peeking with one eye open toward the left', 'same, both eyes shut tighter, shoulders up to the helmet',
        'same, peeking with the other eye toward the right'])),
    ('duel_light', ('炸藥對決：蹲下點兩根引線、往後跳開', '112×112', 'duel', [
        'standing, a lit match held up in one hand (only a tiny match, no flame drawn), grinning',
        'crouches, reaching the match toward a fuse on the ground at the left (the fuse is not drawn)',
        'crouched, match at the left ground level, tongue out in concentration',
        'turns, reaching the match to the right ground level', 'lit both: flicks the match away, eyes wide in sudden realisation',
        'jumps backward, arms flung up, beard braids flying forward', 'lands in a crouch, hands rising toward his ears',
        'crouched low, both hands over his ears (the same pose as the wait loop column 1)'])),
    ('duel_soot', ('炸藥對決：被燻一臉灰、咳一下、大笑', '112×112', 'duel', [
        'crouched with hands over ears (the wait pose)', 'stands up slowly, hands lowering, blinking',
        'face and beard blackened with soot, beard puffed out frizzy, helmet knocked crooked, white eyes blinking',
        'coughs: bent forward, one fist at the mouth, cheeks puffed', 'straightens, still sooty, a slow grin spreading',
        'peak: head back, huge laugh, sooty face, frizzy beard bouncing', 'laughing, fixes the crooked helmet with one hand',
        'sooty but proud: thumb up to the left, big grin'])),
]


# where the keys sit in the game strip (動畫需求單 §3-0) and how many in-betweens each pair of keys gets
POS = {
    'loop12': '12 張：K1–K6 在第 1、3、5、7、9、11 張，中間格在 2、4、…、12（第 12 張接回第 1 張）',
    'watch': '12 張：K1–K5 在 1、3、5、7、9；K6 在 12；中間格 2、4、6、8、10、11（最後兩張緩入）',
    'plain15': '15 張：K1–K8 在 1、3、…、15；中間格 2、4、…、14',
    'big16': '16 張：K1–K7 在 1、3、…、13；K8 在 16；中間格 2、4、…、12、14、15（落地前兩張緩入）',
    'cut16': '16 張：K1–K4 在 1、3、5、7；K5（拉到底）在 8；K6 在 10；K7 在 13；K8 在 16；中間格 2、4、6、9、11、12、14、15（K4→K5 直接切、不補）',
    'loop8': '8 張：K1–K4 在 1、3、5、7；中間格 2、4、6、8（循環）',
    'act15': '15 張：K1–K7 在 1、3、…、13；中間格 2、4、…、14；第 15 張＝第 1 張',
}
MOVE_PLAN = {'idle': 'loop12', 'watch': 'watch', 'win_small': 'plain15', 'win_big': 'big16', 'win_big_low': 'plain15', 'sigh': 'plain15',
             'launch': 'cut16', 'duel_wait': 'loop8', 'duel_light': 'plain15', 'duel_soot': 'plain15'}
MOVE_USE = {'idle': '平常站在盤面右側呼吸眨眼，一直循環', 'watch': '按下旋轉時播，停在最後一張看盤，停輪後回待機',
            'win_small': '一般中獎', 'win_big': '大獎、特色中獎（橫式）', 'win_big_low': '大獎、特色中獎（直式或上方空間不夠時）',
            'sigh': '期待落空（兩個礦坑入口或礦車預兆沒中）', 'launch': '礦車出現時拉汽笛發車（動畫需求單 §2）',
            'duel_wait': '炸藥對決等爆炸時循環', 'duel_light': '炸藥對決開場：點兩根引線、跳開', 'duel_soot': '炸藥對決爆炸後：一臉灰、咳嗽、大笑'}


def pair_plan(plan, k):
    """[(a, b, n_inbetweens)], 1-based key numbers; b == 1 closes a loop."""
    if plan in ('loop12', 'loop8'):
        return [(i, i % k + 1, 1) for i in range(1, k + 1)]
    if plan == 'act15':
        return [(i, i + 1, 1) for i in range(1, k)] + [(k, 1, 1)]
    if plan == 'cut16':
        return [(1, 2, 1), (2, 3, 1), (3, 4, 1), (4, 5, 0), (5, 6, 1), (6, 7, 2), (7, 8, 2)]
    out = [(i, i + 1, 1) for i in range(1, k)]
    if plan in ('watch', 'big16'):
        out[-1] = (k - 1, k, 2)
    return out


def fill(pose):
    if pose == 'I0':
        return 'standing pose = the reference image (I0)'
    return pose.replace('{sec}', SEC)


def mids(name, k):
    """In-betweens per move, the same split as 美術需求單 §2-2 / 動畫需求單 §3-0."""
    if k == 1:
        return 0
    full = '循環' in name or name.startswith(('備戰', '大反應', '發車'))
    return k if full else k - 1


def character_sheet():
    L = ['# Mine Rail 礦車矮人 — 角色逐格生圖單（矮人礦工）', '',
         '由 `wp/apps/MineRail礦車矮人/design/write_minerail_art_sheets.py` 產生，**不要手改**（改腳本再重跑）。',
         '依據：[美術需求單](MINERAIL_美術需求單.md) §2、[動畫需求單](MINERAIL_動畫需求單.md) §2–§4。全款只有這一個人物（12-12）。',
         '每張圖的提示詞都是完整全文，**整段貼上、不要改寫**。切格、對位、像素化、補中間格、出圖集、接進遊戲由 Claude 做（`wp/.claude/skills/frame-animation`）。', '',
         '## 0. 交件方式', '',
         f'- **參考圖**（每一張都附上）：`{REF}/dwarf-v1-left.png`（12-13 起＝定稿 dwarf-v1 原圖，朝左；先前的鏡射版朝右是錯的）。同一個動作的第二張候選起，把前一張生出來的結果也附上。',
         '- **朝向**：矮人站在盤面右側、面朝左看盤；礦車裡的矮人跟著車往右跑、面朝右。12-13 前產出的 `D-poster-a/b/c` 照錯的鏡射參考畫成朝右，不用。',
         '- **畫布**：1792×1024 橫式。**底色**：純洋紅 `#ff00ff`（矮人身上沒有紫色和粉色）。',
         f'- **檔名**：照每張的代號存（例如 `D-launch-a.png`），放進 `{CELS}\\<批次>\\`。',
         '- **交原始輸出**：不去背、不裁切、不縮放、不修圖；不滿意整張重生。每項 3 張候選。',
         '- 每張生完先目視：同一張臉、同一套衣服、腳踩同一條線、人跟人沒黏在一起。',
         '- **關鍵格和中間格同一輪做完**（12-11「需求一次開齊」）：每個動作的關鍵格挑好，Claude 當場跑 `frame_anim.py pairs` 產生「左右是關鍵格、中間留空」的編輯輸入，生圖端接著用圖片編輯把中間格全部補完，再一起交。每一對的提示詞已寫好，見 [中間格生圖單](MINERAIL_中間格生圖單.md)。', '',
         '## 1. 共用規則（Claude 收圖時照這個檢查）', '',
         '1. 只有姿勢在變；每兩欄之間是小而平均的一步。',
         '2. 腳永遠踩在地面線上（畫面高 92%，對決 88%）。跳起的位移、震動、白閃、火花、煙、爆炸、汽笛、拉桿、引線都由程式或特效庫加，**不要畫**。',
         '3. 每個動作的第一欄與最後一欄＝待機第 0 張（I0），循環動作和對決除外。',
         '4. Claude 收圖：去背 → 縮到美術格（側邊 112×160、對決 112×112，每塊取眾數色）→ 鎖 32 色 → 透明度二值化 → 補 1 點墨線 → 不動部位貼回第 1 張的點。輪廓差超過約 5% 對不上，要重生。',
         '5. 不要：血、酒、文字、格號、框線、速度線、粒子、地面陰影、背景物件。', '',
         '## 2. 數量總表', '',
         '| 動作 | 畫布 | 關鍵格（這份生） | 中間格（同一輪補） | 總張數 |', '|---|---|---|---|---|']
    tk = tm = 0
    for key, (name, canvas, kind, poses) in MOVES:
        k = len(poses)
        m = mids(name, k)
        tk += k
        tm += m
        L.append(f'| {name} | {canvas} | {k} | {m} | {k + m} |')
    L.append('| 讀取頁與選單立繪 | 112×160 | 1 | 0 | 1 |')
    tk += 1
    L += [f'| **合計** | | **{tk}** | **{tm}** | **{tk + tm}** |', '',
          f'要生的圖：{len(MOVES) + 1} 張（每張 3 張候選）。', '',
          '## 3. 共用提示詞段落', '', '**畫風段**', '', '```', STYLE, '```', '', '**人物段**', '', '```', DWARF, '```', '', '---', '',
          '## 4. 動作', '']
    for i, (key, (name, canvas, kind, poses)) in enumerate(MOVES, 1):
        ps = [fill(p) for p in poses]
        code = f'D-{key.replace("_", "-")}-a.png'
        plan = MOVE_PLAN[key]
        nm = sum(n for *_, n in pair_plan(plan, len(ps)))
        dk = f'D-{key.replace("_", "-")}'
        L += [f'### 4-{i} {name}（{len(ps)} 欄，畫布 {canvas}）', '']
        if dk in PICKS:
            L += [f'✅ 12-14 已定 `cels/{PICKS[dk]}`（中間格已交）。下面提示詞留作重生用。', '']
        L += ['| 項目 | 內容 |', '|---|---|',
              f'| 用途 | {MOVE_USE[key]} |', f'| 遊戲尺寸 | {canvas} 點（{"盤面右側" if kind == "full" else "對決時整條輪帶的特寫"}） |',
              f'| 張數 | 關鍵 {len(ps)}（這張）＋中間格 {nm}＝{len(ps) + nm}；{POS[plan]} |',
              f'| 附圖 | `{REF}/dwarf-v1-left.png`；動作的第二張候選起再附前一張結果；`D-idle` 選定後每張都附它（站姿基準） |',
              f'| 畫布 | 1792×1024 橫式，{len(ps)} 欄，洋紅底 |',
              f'| 存檔 | `{CELS}\\batch3\\D-{key.replace("_", "-")}-a.png`（候選 `-b`、`-c`） |',
              '| 收圖檢查 | 同一張臉、同一套衣服、腳踩同一條線；第 1 欄與最後一欄＝I0（循環與對決除外）；最大動作那欄的手、肩肘、鋤柄、鬍子辮子不破圖 |',
              '', '| 欄 | 姿勢 |', '|---|---|']
        L += [f'| {j + 1} | {p} |' for j, p in enumerate(ps)]
        if kind == 'full':
            lay = layout(len(ps))
            extra = ''
        else:
            lay = layout(len(ps), ground=88, height=70)
            extra = (' This is the whole-reel close-up used in the dynamite feature: the same character drawn a little bigger, '
                     'still full body, crouching poses allowed.')
        columns = ' '.join(f'Column {j + 1}: {p}.' for j, p in enumerate(ps))
        L += ['', f'**`{code}`**', '', '```', f'{STYLE}\n\n{lay}\n\n{DWARF}{extra}\n\n{columns}', '```', '']
    pick = (f'{STYLE}\n\nOne single full-body figure centred on the canvas, feet on a ground line at 92% of the image height, '
            'the figure the SAME SIZE as in the reference image. The whole figure, pickaxe included, fits inside a box about '
            '0.9 x its height wide, so nothing reaches the canvas edge. The background is one flat pure magenta #ff00ff colour '
            f'everywhere. No text, no effects, no shadow, no ground line.\n\n{DWARF}\n\nPose: a proud poster pose, standing still '
            'and steady: the pickaxe planted head-down in front of him, both hands resting on the end of the handle, chin up, '
            'big confident grin, beard braids hanging straight.')
    L += [f'### 4-{len(MOVES) + 1} 讀取頁與選單立繪（1 張）', '', f'✅ 12-13 已定 `cels/{PICKS["D-poster"]}`（朝左那張）。下面提示詞留作重生用。', '', '**`D-poster-a.png`**', '', '```', pick, '```', '', '---', '',
          '## 5. 收圖後 Claude 做的事', '',
          '1. 切格與對位：`frame_anim.py cut`（洋紅底）→ 以 I0 對腳底與身高（錨點 `base_mid`）。',
          '2. 像素化與鎖色：縮到美術格、鎖 `design/palette_master.json` 32 色、補墨線、不動部位貼回。',
          '3. 中間格：同一輪每一對關鍵格產生一張 pairs 編輯輸入，全部補滿（12-11 規則），位置照動畫需求單 §3-0。',
          '4. 接縫檢查：頭尾＝I0、頭頂高度差 ≤ 1 點、最大動作那張的手、肩肘、鋤柄、鬍子辮子不破圖（AGENTS 規定）。',
          '5. 出圖集：一個動作一張圖集（不要一張一檔），停格表照動畫需求單 §3。', '']
    (OUT / 'MINERAIL_角色逐格生圖單.md').write_text('\n'.join(L), encoding='utf-8')
    return tk, tm


# ── cart, rails, symbols, mechanics, backgrounds, UI ─────────────────────────

OSTYLE = ('16-bit console pixel art game sprite of a cosy dwarven mine, chunky readable pixels on one consistent grid, hard '
          'pixel edges, no anti-aliasing, no gradients, no blur, no glow, a one-pixel dark brown-black outline, 3-4 shading '
          'steps, warm amber light from the top-left, limited palette of about 32 colours: rust-brown rock, timber brown, iron '
          'grey, lamp amber, gold, dwarf blue, beard orange, moss green, gem cyan, lava red-orange, cream, steel blue, teal, enamel white, '
          'dynamite red, emerald green, maroon purple. No text, no numbers, no logo.')

CART = ('the approved mine cart (match the attached cart-v1.png exactly): a riveted iron tub with a thick wooden rim and wooden '
        'side planks bound by dark iron bands, four small spoked iron wheels, heaped with gold, copper, iron ore and one cyan gem; '
        'the dwarf miner from dwarf-v1-left.png rides at the front (screen right), only head, shoulders and hands above the rim, '
        'brass helmet with an unlit headlamp, rust-orange beard braids. The cart moves toward screen RIGHT')

RIGID = ' The cart, its wheels and its short rail rotate together as ONE rigid piece around the rear wheel: the short rail under the wheels tilts by the same angle as the cart body in every column, all four wheels stay on that tilted rail, and the wooden box is never bent or twisted.'

CART_MOVES = [
    # code, zh, keys, total drawings, extra
    ('flat', '平路行駛（循環）', ['wheels position 1, ore resting', 'wheels turned 1/12, ore jiggles up 1 pixel', 'wheels turned 2/12, dwarf bobs down 1 pixel',
                            'wheels turned 3/12, ore resting', 'wheels turned 4/12, ore jiggles, beard braids flick back', 'wheels turned 5/12, dwarf bobs up'], 12,
     ' The cart is perfectly level on a short straight rail.'),
    ('up', '上坡行駛（循環）', ['cart tilted nose-up about 25 degrees, wheels position 1', 'wheels turned, dwarf leaning forward hard', 'wheels turned, ore sliding back 1 pixel',
                          'wheels turned, dwarf gritting teeth', 'wheels turned, ore settles', 'wheels turned, dwarf leaning forward'], 12,
     ' The whole cart and its short rail are tilted nose-UP about 25 degrees (front higher than back); same size as the level cart.'),
    ('down', '下坡行駛（循環）', ['cart tilted nose-down about 25 degrees, wheels position 1', 'wheels turned, ore bouncing up 2 pixels', 'wheels turned, beard braids flying back',
                            'wheels turned, dwarf grinning wide, holding the rim', 'wheels turned, ore landing', 'wheels turned, braids flying'], 12,
     ' The whole cart and its short rail are tilted nose-DOWN about 25 degrees (front lower than back); same size as the level cart.'),
    ('flat2up', '平→上坡轉換', ['level', 'tilted 8 degrees nose-up', 'tilted 16 degrees nose-up', 'tilted 25 degrees nose-up'], 4, RIGID),
    ('flat2down', '平→下坡轉換', ['level', 'tilted 8 degrees nose-down (front lower)', 'tilted 16 degrees nose-down (front lower)', 'tilted 25 degrees nose-down (front lower), the same pose and angle as the first column of the attached CART-down-b.png'], 4, RIGID),
    ('start', '起步', ['cart at rest, dwarf crouched inside, only the helmet showing', 'dwarf pops up gripping the rim, cart rocks back', 'cart rocks back further, wheels locked',
                    'cart lurches forward, ore jumps', 'cart leaning forward, dwarf shouting', 'cart rolling, ore landing', 'cart rolling faster, beard braids back',
                    'cart at cruising speed, level, dwarf grinning'], 16, ' Sparks and dust are added by code; do not draw them.'),
    ('exit', '出框（回頭比讚）', ['cart at cruising speed', 'dwarf turns his head back toward the viewer', 'dwarf raises a thumb up', 'thumb up, big grin, wink',
                                'thumb up held', 'dwarf turns forward again', 'cart level, braids streaming back', 'cart level, ready to leave'], 8,
     ' The cart stays in place in its column; moving out of the frame is done by code.'),
]

RAILS = ('mine rail track parts for a tile-based slot game, drawn from the side like a 16-bit platformer track: two iron rails '
         '(drawn as one thick rail line seen from the side) resting on dark wooden sleepers over a bed of gravel. FOLLOW THE ATTACHED '
         'rail-guide.png EXACTLY: it shows eight boxes on magenta; paint one part inside each box, filling the box completely edge to '
         'edge (the dark brown box becomes the tile, keep its exact size and position), and put the rail exactly on the grey line of '
         'that box (same start point, same end point, same angle). Top row, left to right: (1) level rail from the middle of the left '
         'edge to the centre; (2) rail climbing from the bottom-left corner to the centre; (3) rail dropping from the top-left corner '
         'to the centre; (4) start: a wooden buffer stop with a brass bumper on the brown block, the rail starting right of it; '
         '(5) level rail from the centre to the middle of the right edge; (6) rail climbing from the centre to the top-right corner; '
         '(7) rail dropping from the centre to the bottom-right corner. Bottom row: one wide tile, the WILD base, level rail across its '
         'middle. TILE BACKGROUND: every tile is a plain warm GLOWING AMBER-GOLD ground (lamp-lit gravel, light orange-yellow, clearly '
         'brighter and more yellow than rust-brown rock), flat and even across the whole box with only small gravel dots, so tiles '
         'join seamlessly side by side and look the same in every part. No lanterns, no crystals, no moss, no rocks, no cave wall, no '
         'timber posts in the tiles. Sleepers are evenly spaced every 8 art pixels along the rail and turn with the slope. Keep the '
         'same rail thickness and colours in every part')

SYMBOLS = [
    # code, zh, object, act keys (7 = drawings 1,3,..,13 of 15)
    ('H1', '大金塊', 'a big shiny gold nugget with one cyan gem set in it',
     ['nugget resting (still image)', 'nugget hops up a little', 'nugget high, tilted', 'nugget turned a quarter, gem drawn lighter',
      'nugget turned half, highest point, gold dust puff below (drawn as 3-4 gold pixels)', 'nugget dropping, tilted the other way', 'nugget back down, squashed 1 pixel']),
    ('H2', '頭燈安全帽', 'a dented brass miner\'s helmet with a round headlamp on the front',
     ['helmet resting, lamp unlit', 'lamp glass drawn lighter', 'lamp lit: glass bright amber', 'a short pixel beam band reaching left from the lamp',
      'beam band at its longest, helmet tipped slightly', 'beam band shrinking', 'lamp unlit, helmet resting']),
    ('H3', '手搖鑽', 'a hand-cranked drill with a bold simple shape: a big STEEL-BLUE painted iron gear box (cobalt blue body, light sky-blue top facets, dark navy shadows), a short crank handle on top and a thick shiny silver drill bit pointing down; the dominant colour is BLUE. NO orange, NO brown, NO brass or gold as a main colour, so it can never be mistaken for the orange and brown symbols (copper ore, mine entrance, mine cart, helmet)',
     ['drill still', 'crank turned a quarter', 'crank turned half, bit turned', 'crank turned three quarters, bit blurred into a stepped spiral',
      'crank full turn, bit tip drawn bright with 3 spark pixels', 'crank slowing', 'drill still']),
    ('H4', '金絲雀鳥籠', 'a round-topped birdcage made of thick TEAL-GREEN painted iron bars (dark teal shadows, light turquoise highlights) with a teal base, a bright lemon-yellow canary on a perch inside; the dominant colour is TEAL. NO orange, NO brown, NO brass or gold as a main colour, so it can never be mistaken for the orange and brown symbols (copper ore, mine entrance, mine cart, helmet) and different from the gold nugget and the emerald-green vein rock',
     ['canary on the perch', 'canary crouches', 'canary hops up, wings half open', 'canary at the top of the hop, wings fully open',
      'canary beak open singing, wings flapping', 'canary dropping back', 'canary on the perch, head tilted']),
    ('H5', '礦工水壺', 'a round miner\'s water flask in CREAM-WHITE enamel (white body, pale cream shading, light blue-grey shadows) with a deep red screw cap and a thin dark red shoulder strap; the dominant colour is WHITE. NO orange, NO brown, NO brass or gold as a main colour, so it can never be mistaken for the orange and brown symbols (copper ore, mine entrance, mine cart, helmet) and different from the pale grey silver ore (smooth round flask shape, not a rock)',
     ['flask still, cork in', 'flask bulges 1 pixel', 'cork lifts', 'cork popped high above the flask, a small cream puff of steam (pixels) at the neck',
      'cork at its highest', 'cork falling back', 'cork back in, flask still']),
    ('L1', '銅礦', 'a raw copper ore chunk, orange with green patina streaks, rounded lumpy shape', None),
    # 12-13: the first L2 (orange-brown with grey spots) read as L1 copper on the board; redone with its own hue and silhouette
    ('L2', '鐵礦', 'a raw iron ore chunk with a BLOCKY CUBIC silhouette (straight edges and square corners, clearly different from the round lumpy '
     'copper ore): deep dark MAROON-PURPLE stone body with big flat metallic STEEL-BLUE facets on the top and front faces; NO orange, NO green, '
     'no yellow anywhere, so it can never be mistaken for the orange copper ore (L1), the gold nugget (H1), the pale silver ore (L3) or the black coal (L4)', None),
    ('L3', '銀礦', 'a raw silver ore chunk, pale grey stone with white-blue crystal veins, diamond-like shape', None),
    ('L4', '煤塊', 'a glossy black coal lump with sharp pointed corners and a few lighter facets', None),
    ('S', '礦坑入口', 'a mine entrance: two timber posts and a beam framing a dark tunnel, a small lantern hanging from the beam, warm light deep inside',
     ['entrance, small light deep inside', 'light comes closer', 'light halfway out', 'light filling the tunnel mouth',
      'light at the mouth, timber frame jolts 1 pixel', 'light falling back inside', 'entrance, small light deep inside']),
    ('CAR', '礦車（落地）', 'a small mine cart heaped with ore, a dwarf\'s brass helmet and headlamp peeking over the front rim',
     ['cart landing high', 'cart touching down, wheels squashed', 'cart bounces up 1 pixel', 'helmet pops up higher, beard visible',
      'headlamp glass drawn bright', 'helmet sinks back', 'cart at rest']),
    ('VS', '炸藥捆（落地）', 'a bundle of five big bright RED dynamite sticks (scarlet red, pink-red highlights, crimson shadows) tied with a black band, a short white fuse curling up, sitting on a small low dark-grey iron base plate (no wooden crate); the dominant colour is RED, filling most of the icon. NO orange, NO brown, NO brass or gold as a main colour, so it can never be mistaken for the orange and brown symbols (copper ore, mine entrance, mine cart, helmet)',
     ['bundle landing high', 'bundle touching down, squashed 1 pixel', 'bundle settles', 'fuse end uncoils',
      'fuse tip shows 2 bright orange pixels', 'fuse tip back to dark', 'bundle at rest']),
    # 12-13: the first KILL (orange rock, gold crack) had the same hue as L1 copper; check_symbol_colors.py showed almost every
    # symbol sits at hue 0-30 deg, so KILL takes GREEN, a hue no other symbol uses
    ('KILL', '金礦脈（落地）', 'a big ROUND boulder of deep EMERALD-GREEN stone (dark green body, lighter mint-green top facets), split down the middle '
     'by one wide jagged lightning-shaped crack full of bright shining GOLD; the dominant colour is GREEN. NO orange, NO red, NO brown, NO grey and '
     'NO black stone anywhere, so it can never be mistaken for the orange copper ore (L1), the gold nugget (H1), the maroon iron ore (L2), the pale '
     'silver ore (L3), the black coal (L4) or the brown symbols',
     ['rock landing', 'rock touching down', 'crack glows at the bottom (lighter gold pixels)', 'gold glow climbs the crack',
      'whole crack bright gold', 'glow dimming', 'rock at rest, crack gold']),
]
ORE_ACT = ['ore still', 'a thin crack appears', 'crack widens, inside drawn lighter', 'crack brightest, ore lifts 1 pixel',
           'ore highest', 'crack closing, ore lowering', 'ore still']

# 12-12 batch 1 picks (cels/batch1): the style anchors for everything that follows
PICKS = {'H1': 'batch1/H1-still-c.png', 'L1': 'batch1/L1-still-c.png', 'BG-mg': 'batch1/BG-mg-land-far-b.png', 'cards': 'batch1/cards-d.png', 'frame': 'batch1/frame-parts-c.png',
         # 12-13 batch 2/4/5 picks
         'H2': 'batch4/H2-still-b.png', 'L2': 'batch4/L2-still-d.png', 'H3': 'batch4/H3-still-d.png', 'H4': 'batch4/H4-still-e.png', 'H5': 'batch4/H5-still-e.png', 'KILL': 'batch4/KILL-still-f.png', 'VS': 'batch4/VS-still-d.png',
         'L3': 'batch4/L3-still-a.png', 'L4': 'batch4/L4-still-b.png', 'S': 'batch4/S-still-c.png',
         'CAR': 'batch4/CAR-still-a.png', 'CART-flat': 'batch2/CART-flat-b.png', 'CART-up': 'batch2/CART-up-a.png', 'CART-down': 'batch2/CART-down-b.png',
         'CART-flat2up': 'batch2/CART-flat2up-a.png', 'CART-flat2down': 'batch2/CART-flat2down-d.png', 'CART-start': 'batch2/CART-start-b.png', 'CART-exit': 'batch2/CART-exit-c.png', 'RAIL-pave': 'batch2/RAIL-pave-a.png',
         'H2-act': 'batch6/H2-act-b.png', 'H2-idle-motion': 'idle-motion/H2-idle-motion-a.png',
         'H3-act': 'batch6/H3-act-c.png', 'H3-idle-motion': 'idle-motion/H3-idle-motion-a.png',
         'H4-act': 'batch6/H4-act-c.png', 'H4-idle-motion': 'idle-motion/H4-idle-motion-a.png',
         'H5-act': 'batch6/H5-act-c.png', 'H5-idle-motion': 'idle-motion/H5-idle-motion-a.png',
         'L2-act': 'batch6/L2-act-a.png', 'L2-idle-motion': 'idle-motion/L2-idle-motion-a.png',
         'L3-act': 'batch6/L3-act-b.png', 'L3-idle-motion': 'idle-motion/L3-idle-motion-a.png',
         'L4-act': 'batch6/L4-act-a.png', 'L4-idle-motion': 'idle-motion/L4-idle-motion-a.png',
         'S-act': 'batch6/S-act-b.png', 'S-idle-motion': 'idle-motion/S-idle-motion-a.png',
         'CAR-act': 'batch6/CAR-act-b.png', 'CAR-idle-motion': 'idle-motion/CAR-idle-motion-a.png',
         'VS-act': 'batch6/VS-act-a.png', 'VS-idle-motion': 'idle-motion/VS-idle-motion-a.png',
         'KILL-act': 'batch6/KILL-act-b.png', 'KILL-idle-motion': 'idle-motion/KILL-idle-motion-a.png',
         'D-idle': 'batch3/D-idle-a.png', 'D-watch': 'batch3/D-watch-c.png', 'D-win-small': 'batch3/D-win-small-d.png', 'D-win-big': 'batch3/D-win-big-d.png', 'D-win-big-low': 'batch3/D-win-big-low-d.png', 'D-sigh': 'batch3/D-sigh-d.png', 'D-launch': 'batch3/D-launch-d.png', 'D-duel-wait': 'batch3/D-duel-wait-a.png', 'D-duel-light': 'batch3/D-duel-light-d.png', 'D-duel-soot': 'batch3/D-duel-soot-d.png', 
         'SMELTER': 'batch6/SMELTER-b.png', 'HOPPER': 'batch6/HOPPER-a.png', 'DYNAMITE': 'batch6/DYNAMITE-c.png',
         'BG-mg-obj-cage': 'batch4/BG-mg-obj-cage-b.png', 'BG-mg-obj-lamp': 'batch4/BG-mg-obj-lamp-b.png', 'BG-mg-obj-chute_ore': 'batch4/BG-mg-obj-chute_ore-e.png', 'BG-mg-obj-far_cart': 'batch4/BG-mg-obj-far_cart-b.png', 'BG-mg-obj-drip': 'batch4/BG-mg-obj-drip-e.png', 'BG-fg-obj-steam': 'batch4/BG-fg-obj-steam-c.png', 'BG-fg-obj-lava_bubble': 'batch4/BG-fg-obj-lava_bubble-b.png', 'BG-fg-obj-gauge': 'batch4/BG-fg-obj-gauge-c.png', 'BG-sfg-obj-crystal': 'batch4/BG-sfg-obj-crystal-b.png', 'BG-sfg-obj-bat': 'batch4/BG-sfg-obj-bat-b.png', 
         'H1-act': 'batch6/H1-act-b.png', 'L1-act': 'batch6/L1-act-a.png',
         'H1-idle-motion': 'idle-motion/H1-idle-motion-a.png', 'L1-idle-motion': 'idle-motion/L1-idle-motion-a.png', 'D-poster': 'batch3/D-poster-d.png', 'plate': 'batch4/plate-c.png',
         'RAIL': 'batch2/RAIL-parts-c2.png', 'BG-mg-port': 'batch4/BG-mg-port-far-e.png', 'BG-fg-land': 'batch4/BG-fg-land-far-c.png',
         'BG-fg-port': 'batch4/BG-fg-port-far-c.png', 'BG-sfg-land': 'batch4/BG-sfg-land-far-b.png', 'BG-sfg-port': 'batch4/BG-sfg-port-far-c.png',
         'ui-panels': 'batch5/ui-panels-a.png', 'wordmarks': 'batch5/wordmarks-c.png'}
STYLE_REFS = '`cels/batch1/H1-still-c.png`、`cels/batch1/L1-still-c.png`（12-12 選定的畫風基準）'

# idle-motion: 12 cells drawn on the game still (2 rows x 6), real motion of 1-3 art pixels, never only a colour change
IDLE_MOTION = {
    'H1': ['unchanged, the resting icon', 'the nugget sinks 1 art pixel, squashed 1 pixel wider', 'the nugget hops 1 pixel up, back to its shape',
           'the nugget 2 pixels up, tilted slightly left', 'the nugget 3 pixels up and level (top of the hop), the gem one shade lighter',
           'the nugget 2 pixels up, tilted slightly right', 'falling, 1 pixel up', 'lands, squashed 1 pixel wider', 'rebounds 1 pixel up',
           'resting, the gem\'s top facet one shade lighter', 'resting, one tiny cream highlight pixel on the top lump', 'the resting icon again'],
    'H2': ['unchanged, the resting icon', 'the helmet rocks 1 pixel to the left', 'rocks 2 pixels left, the lamp glass one shade lighter',
           'swinging back, upright', 'rocks 2 pixels right', 'rocks 1 pixel right', 'upright, the lamp glass lit amber', 'lamp glass brightest, helmet hops 1 pixel up',
           'lands, squashed 1 pixel', 'lamp glass dimming', 'lamp glass back to normal', 'the resting icon again'],
    'H3': ['unchanged, the resting icon', 'the crank handle turned 1/8', 'the crank turned 1/4, the bit turned', 'the crank turned 3/8',
           'the crank turned 1/2, the whole drill shakes 1 pixel left', 'the crank turned 5/8, shakes 1 pixel right', 'the crank turned 3/4',
           'the crank turned 7/8, the bit tip one shade lighter', 'the crank back at the start, the drill hops 1 pixel', 'lands', 'the bit tip back to normal', 'the resting icon again'],
    'H4': ['unchanged, the resting icon', 'the canary turns its head left', 'the canary crouches 1 pixel', 'the canary hops 2 pixels up inside the cage, wings half open',
           'lands on the perch, the perch dips 1 pixel', 'the cage swings 1 pixel left on its ring', 'the cage swings 1 pixel right', 'the canary turns its head right, beak open (singing)',
           'beak closed', 'the canary fluffs up 1 pixel rounder', 'back to normal size', 'the resting icon again'],
    'H5': ['unchanged, the resting icon', 'the flask leans 1 pixel left', 'leans 2 pixels left, the strap swings right', 'swinging back upright',
           'leans 2 pixels right, the strap swings left', 'leans 1 pixel right', 'upright, the cork lifts 1 pixel', 'the cork 2 pixels up, the flask bulges 1 pixel wider',
           'the cork drops back in, flask squashed 1 pixel', 'back to shape', 'the strap settles', 'the resting icon again'],
    'ORE': ['unchanged, the resting icon', 'the ore sinks 1 pixel, squashed 1 pixel wider', 'back to shape', 'the ore hops 1 pixel up',
            'the ore 2 pixels up, tilted slightly left', 'falling, level', 'lands, squashed 1 pixel', 'back to shape', 'the vein or facet on the left one shade lighter',
            'the light moves to the middle of the vein', 'the light moves to the right end and fades', 'the resting icon again'],
    'S': ['unchanged, the resting icon', 'the lantern on the beam swings 1 pixel left', 'swings 2 pixels left', 'swings back to centre',
          'swings 2 pixels right', 'swings 1 pixel right', 'centre, the light deep in the tunnel one step closer (bigger by 1 pixel)', 'the light 2 pixels bigger',
          'the light back to its resting size', 'a small dust bit falls 2 pixels from the beam', 'the dust bit falls 4 pixels and disappears', 'the resting icon again'],
    'CAR': ['unchanged, the resting icon', 'the cart rolls 1 pixel right, wheels turned', 'rolls back to centre, wheels turned back', 'rolls 1 pixel left',
            'back to centre', 'the helmet pops up 1 pixel over the rim', 'the helmet up 2 pixels, eyes showing', 'the headlamp glass lit amber', 'the helmet sinks 1 pixel',
            'the helmet back down, lamp glass normal', 'one ore chunk on the heap wobbles 1 pixel', 'the resting icon again'],
    'VS': ['unchanged, the resting icon', 'the fuse end lifts 1 pixel', 'the fuse end curls up 2 pixels', 'the fuse tip one shade orange', 'the fuse tip 2 bright orange pixels',
           'the bundle shudders 1 pixel left', 'shudders 1 pixel right', 'the fuse tip back to dark', 'the fuse end lowers', 'the bundle hops 1 pixel', 'lands, squashed 1 pixel', 'the resting icon again'],
    'KILL': ['unchanged, the resting icon', 'the bottom of the gold crack one shade lighter', 'the light climbs to the middle of the crack', 'the light at the top of the crack',
             'the whole crack one shade lighter, the rock 1 pixel up', 'the rock 1 pixel up and tilted left', 'level, falling', 'lands, squashed 1 pixel',
             'crack back to normal', 'a pebble chips off the side and falls 2 pixels', 'the pebble gone', 'the resting icon again'],
}
STILL_FRAMING = ('One single game symbol icon centred on a square canvas, filling about 70% of it, the same size, angle, pixel grid, outline, '
                 'shading and palette as the attached H1-still-c.png and L1-still-c.png (the approved style). Flat pure magenta #ff00ff background everywhere. '
                 'READABILITY FIRST: the icon is shown at only 42 x 42 art pixels on a slot board next to 12 other icons, so it needs one bold, simple '
                 'silhouette, big clear shapes, strong light-dark contrast and one dominant colour that no other symbol uses; no fine detail, no thin '
                 'lines, no clutter. It must be recognisable at a glance from its outline and colour alone.')


def idle_motion_prompt(code):
    cells = ' '.join(f'Cell {i + 1}: {t}.' for i, t in enumerate(IDLE_MOTION[code if code in IDLE_MOTION else 'ORE']))
    if f'{code}-idle-motion' in PICKS:
        return f'- 待機編輯：✅ 12-13 已交 `cels/{PICKS[code + "-idle-motion"]}`。\n'
    return (f'**`{code}-idle-motion`**（輸入圖 `cels/idle-motion/{code}-idle-motion-input.png`，Claude 由選定靜止圖做好）\n\n```\nIMAGE EDIT of the attached input sheet.\n\n{OSTYLE}\n\n'
            'The sheet is a grid of 2 rows x 6 cells on a flat magenta background, read left to right, top row first. Every cell shows the same finished game icon, '
            'the resting frame of a short looping idle animation, with empty room around it for the motion. Keep the pixel grid and the palette. '
            'Redraw each cell as one frame of the idle, like neighbouring frames of a hand-drawn pixel animation: the object MOVES as described, by whole art pixels. '
            'The object stays the same design in every cell (same parts, size, outline, colours, only lighter where a cell says so); parts a cell does not mention stay exactly as in the input.\n'
            f'{cells}\nNo new parts, no sparkles, stars, glow halos, rays, motion lines or trails, no text, borders or shadows. Nothing leaves its cell.\n```\n')


SMELTER_KEYS = ['furnace closed, dim glow at the door seam', 'door handle turns', 'door swings open a crack, orange light',
                'door open, fire roaring inside (drawn as stepped flame shapes)', 'molten gold starts pouring from a spout at the bottom',
                'gold stream at its fullest, ingot mould filling', 'stream thinning, door swinging closed', 'furnace closed, a fresh gold ingot in front']
SMELTER_OBJ = 'a squat stone smelting furnace with an iron door and a spout (96 by 96 art pixels)'

SCENES = [
    ('mg', 'MG 礦坑主坑道', 'a busy dwarven mine main tunnel',
     'On the LEFT third: a timber elevator headframe with a hanging iron chain and an elevator cage, a row of oil lamps on the wall. '
     'On the RIGHT third: an ore chute coming down from above into a side track with a parked ore cart. Deep behind, the tunnel '
     'curves away with warm light. The MIDDLE third is calm: plain rust-brown rock wall and timber supports, low detail.',
     [('cage', 'the elevator cage alone, 4 states (top, going down, bottom, going up)', 4),
      ('lamp', 'one oil lamp hanging from a hook, 4 states swinging', 4),
      ('chute_ore', 'one ore chunk rolling down a chute, 6 states', 6),
      ('far_cart', 'a tiny distant ore cart on a far track, 4 states rolling', 4),
      ('drip', 'a water drop falling from a timber beam, 6 states from forming to splash', 6)]),
    ('fg', 'FG 岩漿深層（LAVA DEPTHS）', 'a deep mine level by a lava fall',
     'On the LEFT third: a lava fall pouring down the rock into a glowing pool. On the RIGHT third: a stone bridge with riveted '
     'steam pipes and a pressure gauge. The MIDDLE third is calm: dark red-brown rock, low detail.',
     [('steam', 'a steam jet from a pipe valve, 6 states from puff to fade', 6),
      ('lava_bubble', 'a lava bubble in the pool, 4 states from rising to popping', 4),
      ('gauge', 'a round pressure gauge, 4 states with the needle twitching', 4)]),
    ('sfg', 'SFG 寶石洞（GEM CAVERN）', 'a sparkling underground gem cavern',
     'On the LEFT third and the RIGHT third: big clusters of cyan gem crystals growing from the rock, an underground lake '
     'reflecting them. The MIDDLE third is calm: dark cave rock and still water, low detail.',
     [('crystal', 'one large cyan crystal cluster, 4 states with a lighter band moving up the facets', 4),
      ('bat', 'a small cute glowing cave bat, 4 states flapping', 4)]),
]


REG = []  # (section, code, status) for the progress table
SAVE_DIR = {'CART': 'batch2', 'RAIL': 'batch2', 'BG': 'batch4', 'plate': 'batch6', 'HOPPER': 'batch6', 'SMELTER': 'batch6',
            'DYNAMITE': 'batch6', 'frame': 'batch5', 'cards': 'batch5', 'ui': 'batch5', 'wordmarks': 'batch5'}
SYM_CODES = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'S', 'CAR', 'VS', 'KILL']
SYM_USE = {'CAR': '礦車落地時播（落地後接礦車起步）', 'VS': '炸藥捆落地時播（觸發炸藥對決）', 'KILL': '金礦脈落地時播（SFG 額外轉用）', 'S': '礦坑入口落地與觸發免費遊戲時播'}


def pick_of(code):
    for k in (code, code.split('-')[0]):
        if k in PICKS:
            return PICKS[k]
    return None


def meta(code, ncols=None):
    """The Chinese delivery block in front of every prompt: what it is for, size, attachments, canvas, where to save, checks."""
    stem = code.replace('.png', '')
    head = stem.split('-')[0]
    style = '`cels/batch1/H1-still-c.png`、`cels/batch1/L1-still-c.png`（畫風基準）'
    rows = []
    if head == 'CART':
        rows = [('用途', '礦車沿軌道往右跑的動畫（動畫需求單 §2）；72×56 點，跟著軌道格移動'),
                ('附圖', f'`{REF}/cart-v1.png`、`{REF}/dwarf-v1-left.png`' + ('、已選定的 `CART-flat`（同一台車同一個矮人）' if 'flat-' not in stem else '')),
                ('畫布', f'1792×1024 橫式，{ncols} 欄'), ('收圖檢查', '每欄車身同大小、輪子壓同一條基準線、矮人臉跟定稿一樣、車上礦石不變形；傾斜版後輪留在基準線')]
    elif head == 'RAIL':
        rows = [('用途', '鐵軌 WILD 格（半格零件拼出平、上、下、起點九種接法）' if 'parts' in stem else '軌道鋪下時那一格的 8 張動畫'),
                ('附圖', '`design/source/mine-rail/rail-guide.png`（對位底圖）' + ('、選定的 `cels/batch2/RAIL-parts-c2.png`' if 'pave' in stem else '')),
                ('畫布', '2080×780（照底圖）' if 'parts' in stem else f'1792×1024 橫式，{ncols} 欄'),
                ('收圖檢查', '軌道頭尾落在底圖灰線上；Claude 拼一條蛇形路線檢查不斷線；底色亮琥珀、跟銅礦和金塊分得開')]
    elif head in SYM_CODES:
        still = pick_of(head)
        if stem.endswith('still-a'):
            rows = [('用途', '盤面上的靜止獎圖（也是小戲第 1 張、待機的底圖）'), ('遊戲尺寸', '42×42 點'),
                    ('附圖', style), ('畫布', '1254×1254 正方'),
                    ('收圖檢查', '縮到 42 點、灰階並排認得出；跑 `design/check_symbol_colors.py` 主色相不跟別張撞')]
        else:
            rows = [('用途', SYM_USE.get(head, '中獎時播的招牌小戲') + '，15 張＝關鍵 7（這張）＋中間 7＋第 15 張回到靜止圖'),
                    ('遊戲尺寸', '42×42 點，動作可在格內上下 4 點'),
                    ('附圖', f'`cels/{still}`（自己的靜止圖）、' + style if still else f'選定的 `{head}-still`、' + style),
                    ('畫布', f'1792×1024 橫式，{ncols} 欄'),
                    ('收圖檢查', '第 1 欄跟靜止圖逐點相同；每欄大小、外框、主色不變；縮 42 點每欄都認得出')]
    elif head == 'BG':
        obj = '-obj-' in stem
        far = PICKS.get('BG-' + stem.split('-')[1] + '-land')
        rows = [('用途', '背景會動的物件，切下來疊在遠景上（只放盤面左右兩側）' if obj else '遊戲背景遠景（盤面擋住中間，主構圖在兩側）'),
                ('附圖', ('對應場景已選定的遠景 `cels/' + (far or PICKS['BG-mg']) + '`') if obj else f'`cels/{PICKS["BG-mg"]}`（畫風、點大小、光向基準）'),
                ('畫布', f'1792×1024 橫式，{ncols} 欄' if obj else ('16:9 橫式（約 1672×941）' if 'land' in stem else '9:19 直式（約 910×1728，不要生成橫的）')),
                ('收圖檢查', '物件跟遠景同點大小同光向，每欄同位置只換狀態' if obj else '中間低細節、兩側有主構圖和亮點；直式上下各一塊主構圖')]
    elif head in ('plate', 'HOPPER', 'SMELTER', 'DYNAMITE'):
        use = {'plate': '礦車倍數牌（銅、銀、金三級）', 'HOPPER': '免費遊戲礦石收集斗（10 格）', 'SMELTER': '熔爐開爐倒金（16 張：關鍵 8＋中間 8）',
               'DYNAMITE': '炸藥對決的單根炸藥（點燃、啞火）'}[head]
        rows = [('用途', use), ('附圖', style + '、`cels/' + PICKS['frame'] + '`（木、鐵材質）'),
                ('畫布', f'1792×1024 橫式，{ncols} 欄' if ncols else '1792×1024 橫式'), ('收圖檢查', '同一物件每欄同大小；空白牌面留給程式寫數字')]
    elif head in ('frame', 'cards', 'ui', 'wordmarks'):
        rows = [('用途', {'frame': '盤框零件', 'cards': '獎圖底卡', 'ui': '介面面板', 'wordmarks': '字標'}[head]),
                ('附圖', '`cels/' + PICKS['frame'] + '`、' + style), ('畫布', '1792×1024 橫式'),
                ('收圖檢查', '拼字逐字對（字標）；面板空白；材質跟盤框一致')]
    if not rows:
        return ''
    folder = 'idle-motion' if 'idle-motion' in stem else SAVE_DIR.get(head, 'batch6')
    base = stem[:-2] if stem.endswith('-a') else stem
    done = ((stem.endswith('still-a') and pick_of(head)) or (head == 'RAIL' and 'parts' in stem and 'RAIL' in PICKS)
            or base in PICKS)
    rows += [('存檔', f'`{CELS}\\{folder}\\{stem}.png`（多張候選存 `-b`、`-c`…，不要蓋掉舊檔）'), ('候選', '3 張'),
             ('狀態', '✅ 已定' if done else '待生')]
    REG.append((head, stem, bool(done)))
    return '| 項目 | 內容 |\n|---|---|\n' + '\n'.join(f'| {a} | {b} |' for a, b in rows) + '\n\n'


def sheet(code, keys, subject, extra=''):
    columns = ' '.join(f'Column {i + 1}: {p}.' for i, p in enumerate(keys))
    lay = (f'Layout: imagine the canvas divided into {len(keys)} equal vertical columns, the same object once per column, centred, '
           'all at the same size and the same fixed camera, only the state changes between columns like neighbouring '
           'animation frames. Each object fills about 75% of its column width. No labels, numbers, borders, divider lines, '
           'sparkles, glow halos or shadows. The background is one flat pure magenta #ff00ff colour everywhere.')
    return f'**`{code}`**\n\n{meta(code, len(keys))}```\n{OSTYLE}\n\n{lay}\n\nObject: {subject}.{extra}\n\n{columns}\n```\n'


def single(code, subject, framing):
    return f'**`{code}`**\n\n{meta(code)}```\n{OSTYLE}\n\n{framing}\n\nSubject: {subject}.\n```\n'


def other_sheet():
    L = ['# Mine Rail 礦車矮人 — 礦車、軌道、獎圖、場景、介面生圖單', '',
         '由 `wp/apps/MineRail礦車矮人/design/write_minerail_art_sheets.py` 產生，**不要手改**。依據：[美術需求單](MINERAIL_美術需求單.md) §3–§8、[動畫需求單](MINERAIL_動畫需求單.md)。',
         '每段提示詞整段貼上、不要改寫；每項交 3 張候選、原始輸出不修不裁。底色一律純洋紅 `#ff00ff`（背景圖除外）。', '',
         '## 0. 交件與張數', '',
         f'- 礦車相關每張都附 `{REF}/cart-v1.png` 和 `{REF}/dwarf-v1-left.png`。',
         '- 獎圖招牌小戲 15 張：**這份生 7 張關鍵格**（第 1、3、…、13 張），中間格 7 張同一輪用圖片編輯補，第 15 張＝第 1 張靜止圖（動畫需求單 §3-0）。',
         '- 獎圖待機 12 張**不在這份生**：靜止圖定稿後，Claude 發 `<代號>-idle-motion` 編輯單，在遊戲靜止圖上一次畫 12 張（記憶「獎圖待機要有動作」）。',
         '- 礦車三種角度的循環 6 關鍵＋6 中間、起步 8＋8，中間格同一輪補；轉換、出框、軌道鋪下不補中間格。',
         f'- 檔名照每段代號存到 `{CELS}\\<批次>\\`。',
         '- 收圖後 Claude 縮到點網格（獎圖 42×42、礦車 72×56、軌道半格 32×42）、鎖 32 色、補墨線、補中間格、出圖集。', '',
         '## 1. 礦車 ⭐（第 2 批，主特色先做）', '']
    for i, (code, zh, keys, total, extra) in enumerate(CART_MOVES, 1):
        L += [f'### 1-{i} {zh}（關鍵 {len(keys)}，遊戲裡共 {total} 張）', '']
        if f'CART-{code}' in PICKS:
            L += [f'- ✅ 12-13 已定 `cels/{PICKS["CART-" + code]}`。下面提示詞留作重生用。', '']
            if code in ('flat2up', 'flat2down'):
                L += ['- 量過的傾角：上坡、下坡循環都是 12°；轉換四格是 0°／7～8°／12～14°／19～20°。**遊戲只播第 1～3 格再接循環**（12° 剛好接上），第 4 格不用，免得接循環時往回彈。到軌道格的實際斜度（約 33°）由程式整張旋轉補足。', '']
        elif code == 'flat2down':
            L += ['- ❌ 12-13 第一輪 a/b/c 都不能用：腳下短軌一直是平的，只有車身歪掉，看起來像車子被折彎。**重生**，附 `cels/batch2/CART-down-b.png` 和 `cels/batch2/CART-flat2up-a.png`（照它的做法：車、輪、短軌一起轉）。', '']
        L += [
              sheet(f'CART-{code}-a.png', keys, CART, ' The cart is 72 by 56 art pixels in the game; keep every column\'s wheels on one shared baseline (for the tilted '
                    'versions, the rear wheel stays on the baseline).' + extra)]
    L += ['## 2. 鐵軌 WILD', '',
          '**附圖**：`wp/apps/MineRail礦車矮人/design/source/mine-rail/rail-guide.png`（對位底圖，`design/make_rail_guide.py` 產生）＋第 1 批軌道 `cels/batch1/RAIL-parts-c.png`（只參考質感）。12-12 第 1 批三張都有問題（軌高在 60% 接不起來、每格畫吊燈、零件大小不一、底色太暗跟銅礦撞色），改成照底圖重生。', '',
          f'- ✅ 12-13 已定 `cels/{PICKS["RAIL"]}`（蛇形路線拼過、接得起來）。下面提示詞留作重生用。', '',
          single('RAIL-parts-b2.png', RAILS, 'Canvas 2080 by 780, the same size and layout as the attached rail-guide.png; outside the eight boxes the background stays flat pure magenta #ff00ff.'),
          f'- 鋪軌：✅ 12-13 已定 `cels/{PICKS["RAIL-pave"]}`（軌高、地面色最接近 c2 的 WILD 底）。', '',
          sheet('RAIL-pave-a.png', ['rail part dark and dim, sleepers grey', 'sleepers drop into place, gravel puff (a few pixels)', 'rails drawn one shade lighter',
                                    'sleepers bounce up 1 pixel', 'rails bright amber-lit', 'gravel settles', 'rails brightest, one highlight pixel running along',
                                    'rail at rest, lit'],
                'one level rail tile (rail on dark sleepers over a glowing amber-gold gravel ground, the rail across the exact middle, 64 by 42 art pixels, matching the WILD base of RAIL-parts-b2), lighting up as it is laid', ' Wide rectangle in each column.'),
          '- 左右半格拼起來的九種組合＋三種起點，由 Claude 收圖後自動拼圖檢查不斷線（美術需求單 §11-3）。',
          '- 「WILD」字標在 §6 字標表裡一起生。', '',
          '## 3. 獎圖', '']
    L += ['**辨識度第一**（12-13 使用者要求）：獎圖在盤面上只有 42×42 點、旁邊有 12 種別的圖，每張都要一眼認出——輪廓簡單有力、大色塊、明暗對比強、主色不跟其他獎圖撞（金塊＝金黃、銅礦＝橘＋綠鏽、鐵礦＝暗紫紅＋鋼藍方塊、銀礦＝淡灰白＋藍紋、煤＝黑、金礦脈＝翠綠＋金縫、手搖鑽＝鋼藍、鳥籠＝青綠鐵籠＋黃鳥、水壺＝奶白琺瑯＋紅蓋、炸藥捆＝大紅）。收圖後跑 `design/check_symbol_colors.py` 量主色相，兩張主色相一樣又輪廓相近就要重生；不要細線和雜碎細節。Claude 收圖會縮到 42 點、灰階、排在一起檢查，認不出就重生。', '',
          '每張獎圖三步，同一輪做完：**靜止圖**（H1、L1 已定）→ **招牌小戲 7 關鍵**（附自己的靜止圖）→ Claude 切好靜止圖後出 **待機 12 格編輯單**＋小戲中間格輸入，一起畫完。',
          f'所有獎圖都附 {STYLE_REFS}。低獎是礦石，要亮、好認，不能像糖果或麵包。', '']
    for n, (code, zh, obj, act) in enumerate(SYMBOLS, 1):
        L += [f'### 3-{n} {code} {zh}', '']
        if code in PICKS:
            L += [f'- 靜止圖：✅ 已定 `cels/{PICKS[code]}`。', '']
        else:
            L += [single(f'{code}-still-a.png', obj + ', resting, the finished game icon', STILL_FRAMING)]
        ref = f'cels/{PICKS[code]}' if code in PICKS else f'cels/<批次>/{code}-still（選定那張）'
        L += [f'小戲附 `{ref}`，第 1 欄要跟它一模一樣。', '']
        keys = ORE_ACT if act is None else act
        if f'{code}-act' in PICKS:
            L += [f'- 招牌小戲：✅ 12-13 已定 `cels/{PICKS[code + "-act"]}`（中間格已交）。下面提示詞留作重生用。', '']
        L += [sheet(f'{code}-act-a.png', keys, obj, ' Column 1 is exactly the attached still image of this symbol; the other columns keep its design, size and outline.'
                    + (' Low-value symbol: keep it simple, bright and readable.' if act is None else ''))]
        L += [idle_motion_prompt(code)]
    L += ['## 4. 機制件', '', f'- 倍數牌：✅ 12-13 已定 `cels/{PICKS["plate"]}`（銅、銀、金）。', '',
          single('plate-a.png', 'three ore multiplier plates side by side: a copper ore plate, a silver ore plate, a gold ore plate, each a rough chunk with a flat blank face in the middle (the number is added by code), with a 2-pixel plain rim',
                 'Three objects in a row, same scale, flat pure magenta #ff00ff background.'),
          sheet('HOPPER-a.png', ['empty slot in an iron cart bed', 'an ore chunk drops into the slot', 'the chunk lands, slot drawn lighter', 'slot full, at rest'],
                'one slot of a 10-slot ore hopper (a long iron cart bed with riveted dividers)', ' Also draw, on its own under the columns, the whole empty 10-slot hopper bar once (160 by 32 art pixels).'),
          sheet('SMELTER-a.png', SMELTER_KEYS,
                'a squat stone smelting furnace with an iron door and a spout (96 by 96 art pixels)'),
          sheet('DYNAMITE-a.png', ['one red dynamite stick standing upright, fuse dark', 'fuse tip lit (2 bright pixels)', 'fuse burning a third down', 'fuse burning halfway down',
                                   'DUD: fuse goes out with a tiny grey puff (pixels)', 'DUD: stick tips over, sad'],
                'one tall red dynamite stick with a long fuse, a small blank multiplier plate tied to it with string', ' The explosion of the live stick comes from the effect library; do not draw it.'),
          '', '爆炸、塵土、碎石、火花**先從 pixelfx 挑**（`wp/library/pixelfx`，塵土碎石系列，不要火球型，跟奪寶騎士、英雄小隊錯開），挑不到才另外發單。', '',
          '## 5. 場景背景', '',
          f'MG 遠景 ✅ 12-12 已定 `cels/{PICKS["BG-mg"]}`（還要補直式與物件分層）；FG、SFG 遠景都附這張，畫風、點大小、光向、構圖分量照它，只換場景。', '',
          '每個場景交兩種：**乾淨遠景**（會動的物件不畫在上面，被擋住的地方畫完）＋**物件分層**（每個會動的物件一張狀態表，洋紅底）。主要構圖放左右兩側，中間低細節（盤面會擋）。4:3 視窗只看得到底圖 x 約 64–136，左側至少一件動態落在這一段。物件由 Claude 切下、縮到點網格、對位到遠景上。', '']
    for key, zh, place, comp, objs in SCENES:
        L += [f'### {zh}', '']
        for orient, size in (('land', 'a wide 16:9 landscape canvas'), ('port', 'a tall 9:19 portrait canvas')):
            c = comp if orient == 'land' else comp.replace('LEFT third', 'TOP quarter').replace('RIGHT third', 'BOTTOM quarter').replace('MIDDLE third', 'MIDDLE half')
            framing = (f'One full background illustration on {size}, side view like a 16-bit game backdrop, no characters, no text. {c} '
                       'Dithering is allowed only on large rock and glow gradients.')
            if key == 'mg' and orient == 'land':
                L += ['- `BG-mg-land-far`：✅ 已定（batch1 的 b）。', '']
                continue
            pk = f'BG-{key}-{orient}'
            if pk in PICKS:
                L += [f'- `BG-{key}-{orient}-far`：✅ 12-13 已定 `cels/{PICKS[pk]}`。', '']
                continue
            L += [single(f'BG-{key}-{orient}-far.png', place, framing + ' Match the attached BG-mg-land-far-b.png exactly in pixel size, palette and lighting.')]
        for obj, desc, n in objs:
            L += [sheet(f'BG-{key}-obj-{obj}.png', [f'state {i + 1}' for i in range(n)], desc)]
    L += ['## 6. 盤框、底卡、介面、字標', '',
          f'- 盤框零件：✅ 12-12 已定 `cels/{PICKS["frame"]}`（logo 掛在中間吊燈之間）。',
          f'- 底卡：✅ 12-12 已定 `cels/{PICKS["cards"]}`（七色，暗坑道色給 S／特殊獎圖）。',
          '- 下注列：第三版 MummyBar，由程式畫（深色浮動面板、白色旋轉鈕、黃色買入方塊），**不生圖**；買入圖示＝礦車剪影，寫在 `src/game/buyIcon.ts`（程式畫，64px 檢查）。工具列圖示沿用 BarIcon。', '',
          f'- 面板：✅ 12-13 已定 `cels/{PICKS["ui-panels"]}`；字標：✅ 12-13 已定 `cels/{PICKS["wordmarks"]}`（下面兩段留作重生用）。', '',
          single('ui-panels-a.png', 'a nine-slice timber panel with iron corners, a rules panel made of a parchment sheet nailed to a plank, a tunnel notice board (free spins counter), an elevator cage carrying a blank sign (free spins intro), a heaped ore cart with a blank plate (free spins total), a big-win title plate',
                 'Parts laid out separately, flat pure magenta #ff00ff background, all blank (text added by code). Use the timber, iron and amber of the attached frame-parts-c.png.'),
          single('wordmarks-a.png', 'pixel-art word marks, one per row, chunky riveted-iron letters with an amber outline: "MINE RAIL" (with a mine cart and a pickaxe), "WILD", "RAIL RUSH", "DYNAMITE DUEL", "SMELTER", "LAVA DEPTHS", "GEM CAVERN", "FREE SPINS", "BIG WIN", "SUPER WIN", "MEGA WIN", "MAX WIN"',
                 'Word marks stacked in rows with space between them, flat pure magenta #ff00ff background. Spell every word exactly as given. This is the only sheet with text.'),
          '', '## 7. 讀取頁、封面', '',
          '- 讀取頁海報：用矮人立繪 `D-poster`＋礦車＋MG 遠景合成（Claude 做），不另外生圖。',
          '- 開場三格說明卡：用定稿素材合成（礦車鋪軌、炸藥爆破、熔爐）。',
          '- 封面照 `game-cover-art` 技能另開，用定稿人物與背景合成。', '']
    todo = [c for _, c, d in REG if not d]
    L += ['## 8. 進度總表', '', f'這份共 {len(REG)} 項，已定 {len(REG) - len(todo)} 項，待生 {len(todo)} 項。另有 13 張獎圖待機編輯（`cels/idle-motion/`，輸入圖都已做好；已交 {sum(1 for c in SYM_CODES if c + "-idle-motion" in PICKS)} 張）和中間格（見 [中間格生圖單](MINERAIL_中間格生圖單.md)）。', '',
          '| 區 | 待生 | 已定 |', '|---|---|---|']
    groups = {}
    for h, c, d in REG:
        g = 'CART' if h == 'CART' else 'RAIL' if h == 'RAIL' else '獎圖' if h in SYM_CODES else '背景' if h == 'BG' else '機制件' if h in ('plate', 'HOPPER', 'SMELTER', 'DYNAMITE') else '介面'
        groups.setdefault(g, ([], []))[1 if d else 0].append(c)
    for g, (t, d) in groups.items():
        L.append(f'| {g} | {"、".join(f"`{x}`" for x in t) or "—"} | {len(d)} 項 |')
    L += ['', '**建議順序**：礦車 `CART-flat`（鎖色票要用）→ 其他礦車 → 13 張獎圖小戲＋待機編輯 → 機制件 → 背景物件分層 → 熔爐。', '']
    (OUT / 'MINERAIL_獎圖場景介面生圖單.md').write_text('\n'.join(L), encoding='utf-8')
    count = (len(CART_MOVES) + 2 + 2 * len(SYMBOLS) - len([c for c in PICKS if c in dict((x[0], 1) for x in SYMBOLS)]) + 4 + sum(2 + len(o) for *_, o in SCENES) - 1 + 2)
    count_edit = len(SYMBOLS)
    print(f'idle-motion edits: {count_edit}')
    return count


if __name__ == '__main__':
    tk, tm = character_sheet()
    n = other_sheet()
    print(f'dwarf: {tk} keys + {tm} in-betweens = {tk + tm} drawings, {len(MOVES) + 1} generations')
    print(f'cart/rails/symbols/scenes/ui: {n} generations')
