"""12-13 錄影回饋 → proposals/HeroSquad英雄小隊/HEROSQUAD_第三輪動作生圖單.md (re-run; do not hand edit the .md).

Prompt paragraphs (style, layout, character) are copied out of HEROSQUAD_角色逐格生圖單.md so the new keys
match the first two rounds word for word."""
import pathlib, re

PROP = pathlib.Path('E:/stake/proposals/HeroSquad英雄小隊')
SRC = (PROP / 'HEROSQUAD_角色逐格生圖單.md').read_text(encoding='utf-8')
STYLE = re.search(r'\*\*畫風段\*\*\n\n```\n(.+?)\n```', SRC, re.S).group(1)
CHAR = {k: re.search(rf'\*\*人物段：{n}\*\*\n\n```\n(.+?)\n```', SRC, re.S).group(1)
        for k, n in (('K', '騎士'), ('M', '法師'), ('A', '弓手'))}
BG = {'K': 'magenta #ff00ff', 'M': 'pure green #00ff00', 'A': 'magenta #ff00ff'}


def layout(cols, p):
    return (f'Layout: imagine the canvas divided into {cols} equal vertical columns, one full-body figure per column, '
            'centred in its column, figures never touching each other and never crossing the canvas edge. Every figure '
            'at exactly the same scale, the same fixed camera. All feet stand on one shared ground line at 92% of the '
            'image height. Standing upright the figure is about 64% of the image height, leaving empty space above the '
            'head. Only the pose changes between columns, like neighbouring frames of an animation. No frame numbers, '
            'labels, borders, divider lines, motion lines, speed lines, sword trails, magic effects, fire, particles, '
            f'ground shadows or background objects. The background is one flat pure {BG[p]} colour everywhere.')


GRIP = {
    'K': 'The sword never leaves his right hand and the shield never leaves his left forearm in any column.',
    'M': 'The staff never leaves the hand in any column.',
    'A': 'The bow never leaves his hand in any column.',
}

ACTS = []  # (section title, code, p, cols, total, rows, note)

ACTS.append(('騎士小獎重畫（劍盾不離手）', 'K-win-small-b', 'K', 8, 15, [
    'standing pose = the reference image (I0)',
    'anticipation: knees bend a little, sword arm draws back low, shield tucks in to the chest',
    'sword swings up in front of the body, blade pointing up, shield still held at the chest',
    'salute: sword hilt raised in front of the face, blade straight up, grinning',
    'peak: sword thrust up above the helmet, shield lifted beside the chest, mouth open in a cheer',
    'sword comes down to point forward at shoulder height, proud grin',
    'sword lowers in an arc toward the ground, shield settles back on the arm',
    'standing pose = the reference image (I0)',
], '取代現行 K-win-small-a 第 6–11 張（空手握拳、劍浮在原處）。參照奪寶騎士：小獎劍盾都握著，盾牌貼在胸前。'))

FLOURISH = {
    'K': [
        'standing pose = the reference image (I0)',
        'glances down at the sword, wrist turns the blade flat',
        'flips the sword up so the blade lies across the open palm, admiring it',
        'tosses the sword a hand-span up, catching it by the hilt',
        'rests the blade on his right shoulder, chin up, smug grin',
        'taps the blade twice on the shoulder, eyebrows raised',
        'brings the sword down in front of the body, point toward the ground',
        'standing pose = the reference image (I0)',
    ],
    'M': [
        'standing pose = the reference image (I0)',
        'raises the staff a little, eyes on the crystal',
        'spins the staff half a turn in the hand, the crystal swinging forward',
        'catches it, crystal now in front of the face, blows on it gently',
        'polishes the crystal with the robe sleeve, smirking',
        'holds the staff up to inspect it, one eyebrow raised',
        'plants the staff butt back on the ground with a small tap',
        'standing pose = the reference image (I0)',
    ],
    'A': [
        'standing pose = the reference image (I0)',
        'free hand reaches back over the shoulder to the quiver',
        'pulls one arrow halfway out of the quiver',
        'brings the arrow in front of the face, checking the fletching with one eye shut',
        'twirls the arrow once between the fingers, sly smile',
        'flicks the fletching with a finger, nods',
        'slides the arrow back into the quiver over the shoulder',
        'standing pose = the reference image (I0)',
    ],
}
for p, n in (('K', '騎士'), ('M', '法師'), ('A', '弓手')):
    ACTS.append((f'{n} 招牌小動作（待機每兩輪插一次）', f'{p}-flourish-a', p, 8, 15, FLOURISH[p],
                 '參照奪寶騎士 CAST_FLOURISH（待機兩輪一次）。武器本身不變形、不發光。'))

KNEEL = {
    'K': 'sword point resting on the ground beside him, shield arm across the knee',
    'M': 'the staff held upright beside him, its butt on the ground',
    'A': 'the bow resting across the raised knee',
}
for p, n in (('K', '騎士'), ('M', '法師'), ('A', '弓手')):
    ACTS.append((f'{n} 失望跪地', f'{p}-sigh-kneel-a', p, 8, 15, [
        'standing pose = the reference image (I0)',
        'leans forward toward the reels, hopeful, eyes wide',
        'freezes, mouth open, eyebrows up (the miss)',
        'shoulders drop, head tilts back, a groan',
        'sags, knees start to bend',
        f'drops to one knee, {KNEEL[p]}',
        'on one knee, head hanging, free hand over the eyes',
        'on one knee, head comes up, a rueful shrug',
    ], '參照奪寶騎士 teaseLost 失望 15 張；最後一欄停在單膝跪地，接下一節站起。'))
    ACTS.append((f'{n} 站起', f'{p}-standup-a', p, 6, 12, [
        f'on one knee, head up, a rueful shrug (= the last column of {p}-sigh-kneel-a)',
        'pushes up off the bent knee with the free hand',
        'half standing, brushing off the knee',
        'standing, rolls the shoulders, a determined look',
        'settles the weapon back into the resting grip',
        'standing pose = the reference image (I0)',
    ], '參照奪寶騎士失望後站起 12 張。第 1 欄＝上一節最後一欄。'))


def prompt(code, p, cols, rows):
    colstr = ' '.join(f'Column {i + 1}: {r}.' for i, r in enumerate(rows))
    return '\n\n'.join([STYLE, layout(cols, p), CHAR[p] + ' ' + GRIP[p], colstr])


out = ['# Hero Squad 英雄小隊 — 第三輪動作生圖單（12-13 錄影回饋）', '',
       '由 `wp/apps/HeroSquad英雄小隊/design/write_herosquad_round3_sheet.py` 產生，**不要手改**（改腳本再重跑）。',
       '交件方式、參考圖、畫布、底色、檔名規則都和 [角色逐格生圖單](HEROSQUAD_角色逐格生圖單.md) §0 相同；'
       '中間格做法和 [中間格生圖單](HEROSQUAD_中間格生圖單.md) §1、§2 相同（關鍵格交了跑腳本，同一輪補完中間格）。', '',
       '## 0. 為什麼開這張單',
       '',
       '使用者 12-13 錄影回饋：',
       '1. 三個人物呼吸時都破圖：**已用程式修好，不用生圖**。待機改成用靜止圖做（吸氣時腰以上抬 1 點），重疊的盾、羽飾、袍擺、圍巾都不見了（`design/cels/fix_idle_breath.py`）。',
       '2. 騎士得分時手放開劍盾：現行 `K-win-small-a` 第 6–11 張是空手握拳，劍還浮在原地。**暫時**改播低動作大反應的指劍段（沒有蹲下），新圖到了再換回。要重畫的是本單 §2。',
       '3. 動作多樣性照奪寶騎士：奪寶騎士比我們多了「待機招牌小動作 15」與「失望跪地 15＋站起 12」（落地壓扁、腳底灰塵、地面影子已用程式補上）。本單 §3。',
       '4. 人物背後的木樁：§4（背景修改）。', '',
       '## 1. 數量總表', '',
       '| 節 | 代號 | 欄（關鍵格） | 遊戲張數 |', '|---|---|---|---|']
for i, (t, code, p, cols, total, rows, note) in enumerate(ACTS):
    out.append(f'| {t} | `{code}` | {cols} | {total} |')
keys = sum(a[3] for a in ACTS)
total = sum(a[4] for a in ACTS)
out += ['', f'合計 {len(ACTS)} 張生圖（關鍵格 {keys} 格），補完中間格後遊戲用 {total} 張。'
        '每項 3 張候選；法師一律用綠底。', '',
        '收圖後：存進 `cels\\batch5\\<代號>.png`，跑 '
        '`python E:\\stake\\wp\\apps\\HeroSquad英雄小隊\\design\\cels\\build_hero_inbetween_inputs.py <代號> ...` 出中間格輸入，'
        '同一輪把中間格補完再一起交。', '']
sec = 2
for t, code, p, cols, total_, rows, note in ACTS:
    out += [f'## {sec}. {t}（{cols} 欄 → {total_} 張）' if code.startswith('K-win') else f'### {t}（{cols} 欄 → {total_} 張）', '',
            note, '', '| 欄 | 姿勢 |', '|---|---|']
    out += [f'| {i + 1} | {r} |' for i, r in enumerate(rows)]
    out += ['', f'**`{code}.png`**', '', '```', prompt(code, p, cols, rows), '```', '']
    if code.startswith('K-win'):
        sec += 1
        out += [f'## {sec}. 招牌小動作與失望跪地＋站起（三人）', '']

out += ['## 4. 人物背後的木樁（背景）', '',
        '**問題**：側邊英雄站的位置（盤面右側那一帶的中間）剛好是背景 `scene/mg/base.png` 的路標木樁'
        '（約在圖寬 83%、木樁底約在圖高 75%）。桌機上木樁從英雄兩腳之間露出來，看起來像站在木棍上。',
        '',
        '**兩個方案**', '',
        '| | 做法 | 好處 | 壞處 |', '|---|---|---|---|',
        '| A 移動人物 | 程式把英雄往左或右推 | 不用生圖 | 英雄是置中在「盤框右緣到螢幕右緣」那一段，螢幕比例一變位置就變（16:9、21:9、4:3 各不同），總會有某個比例又擋到木樁；往右推會貼到螢幕邊、往左推會壓到盤框 |',
        '| B 改背景（建議） | 把木樁從英雄站的地方拿掉，移到盤面**左側**可見區 | 任何螢幕比例都不會再撞；左側本來就比較空，路標正好補一個場景特徵 | 要一張背景修圖 |',
        '',
        '**建議 B**。照「背景物件與動態放盤面兩側」的規則：英雄站的右側地面只留低矮的草、石頭，不放直立物件。',
        '',
        '**修圖做法（圖片編輯，不重生）**',
        '',
        '1. 輸入圖：`wp/apps/HeroSquad英雄小隊/static/assets/sprites/heroSquad/scene/mg/base.png`（512×288 像素圖，先用最近鄰放大 4 倍到 2048×1152 再編輯）。',
        '2. 提示詞（整段貼上）：',
        '',
        '```',
        'Edit this 16-bit pixel art forest background. Remove the wooden signpost (the post with two arrow boards) '
        'standing on the grass in the right part of the image, and fill the space it leaves with the same grass, '
        'low bushes and mossy rocks that are around it, so the ground there is low and open (nothing taller than the '
        'rocks). Then put the same wooden signpost, same size and same style, on the grass in the LEFT part of the image, '
        'at about 15% of the image width, standing on the ground line, in front of the trees. Keep everything else '
        'exactly as it is: the castle, sky, sunset, trees, rocks, path and colours, pixel for pixel. Same chunky pixel '
        'grid, hard pixel edges, no anti-aliasing, no blur, no new objects, no text.',
        '```',
        '',
        '3. 存成 `cels\\bg\\base-signpost-a.png`（不要裁、不要縮）。Claude 收圖後縮回 512×288、鎖原圖色票、只取改過的兩塊貼回原圖（其他像素保持原樣），再重 build。',
        '4. 直式 `base_portrait.png` 英雄站在盤面下方中間，不在木樁上，**不用改**（如果要左右一致，可以同提示詞另交一張 `base-portrait-signpost-a.png`）。',
        '']
(PROP / 'HEROSQUAD_第三輪動作生圖單.md').write_text('\n'.join(out), encoding='utf-8')
print(len(ACTS), keys, total)
