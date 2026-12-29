# -*- coding: utf-8 -*-
"""催眠猴 12-09 全面優化：畫風定錨（style frame）生圖單。

Stone 12-09 選「保留兩隻角色，其餘照角色畫風重畫」。art-request-rules §2.1：先過 style frame、
Stone 點頭才開整批。這張單只畫判斷畫風要的最少件：MG 背景一張、大圖騰卡框、小圖騰一張（含圖案）、
盤框、下注列底板、讀數牌，每件 2 張候選。角色不重畫（refs/style-anchor.png 是兩隻角色＋現有圖騰＋logo）。

    /Applications/anaconda3/bin/python3 design/art-1209/style-frame/build_order.py
    /Applications/anaconda3/bin/python3 /Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/codex_imagegen.py batch \
        design/art-1209/style-frame/items.md --out-dir design/art-1209/style-frame/delivery

零件不帶字、不帶場景（字類、圖示類、空景類不要帶場景畫風段）；背景帶場景畫風段。
會被拉長的零件都寫「直邊整段均勻」，收圖後由 Claude 九宮格切。
Claude 收圖紀錄（不是給生圖端的）：
  * 去背：品紅 #ff00ff；量品紅殘邊。
  * 墨線粗細、上色層數要和角色一樣（角色是卡通平塗＋一層陰影、深褐黑均勻描線）；不能有噴槍漸層、塑膠光澤、厚塗筆觸。
  * 亮度階梯：小圖卡 < 大圖卡；卡框不能比圖騰本身搶眼。
  * 背景：盤面後面（中間 50%）與人物站的右側要安靜、往紙色退；整張不能暗；沒有人、動物、字。
  * 合成到真盤面（1:1 與 200 px）和 v31 並排，再問 Stone。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

PALETTE = ('Colours (flat): ink #1e1614, cream #f5ecd6, circus red #c81e2a, deep red #7a1820, brass gold #e2a83c, '
           'dark gold #a8702c, wood brown #6e3a20, dusty teal #3f7f7c, pale sky #d6ebee, and hypno violet #6a3c9c used only '
           'where something hypnotic is shown.')
LINE = ('Even dark brown-black #1e1614 ink outlines with one line weight everywhere, exactly like the two cartoon monkeys in '
        'reference image 1; flat cartoon colours, each with at most one flat shadow tone and one small hard-edged highlight '
        'shape, the same cel shading as those monkeys. NO gradients, NO airbrush, NO soft shading, NO glow, NO bevel or emboss '
        'effect, NO glossy plastic or metal shine, NO 3D render look, NO painterly brush strokes, NO texture noise.')
NO_TEXT = 'No lettering, no numbers, no logos, no brand marks, no signature, no watermark.'
BG = 'BACKGROUND: one perfectly uniform flat magenta #ff00ff everywhere around the object(s), no floor, no cast shadow, no gradient.'
REF = ("Reference image 1: refs/style-anchor.png (this game's two cartoon monkeys: copy their ink outlines, flat colours and "
       'one-tone cel shading exactly; do NOT copy the monkeys or anything else from it into the image).')
# 12-09 格子實際大小：桌機 1440×900 約 125 px、直式手機約 60 px（CSS）。860 px 的卡縮到 125 px ≈ 0.145 倍，
# 所以卡上的墨線、細條紋、燈泡都用畫布像素寫死，縮小後仍有 ≥1.5–2 px。
CARD_LINES = ('LINE SIZES ON THIS CANVAS (the card is shown very small in the game, so these are deliberately thick): every ink '
              'outline about 14 px thick; every pinstripe about 12 px thick; no detail thinner than 10 px anywhere.')
STRETCH = ('Its straight sides are perfectly uniform along their whole length between the corners (the game stretches them), '
           'so put no decoration in the middle of any side.')

ITEMS = []


def head(canvas):
    return f"Canvas {canvas} px (keep the generator's native size if it differs; do not stretch or crop).\n{REF}\n\n"


def part(kind, only):
    return (f'Original slot game UI art: {kind}, drawn as a 2D circus cartoon illustration. THE IMAGE CONTAINS ONLY {only}. '
            'Absolutely NO scenery, NO landscape, NO sky, NO tent, NO crowd, NO people, NO animals, NO extra objects and NO '
            f'extra illustration of any kind anywhere in the image. {LINE} {PALETTE} {NO_TEXT}')


def item(stem, canvas, body, note, n=2):
    with open(os.path.join(HERE, 'prompts', f'{stem}.txt'), 'w') as f:
        f.write(head(canvas) + body + '\n')
    ITEMS.append((stem, canvas, n, note))


item('bg-mg', '1536x1024',
     'Original slot game background: an empty travelling-circus fairground on a bright afternoon, drawn as a 2D cartoon '
     f'illustration in exactly the style of the two monkeys in reference image 1. {LINE} {PALETTE} '
     'NO people, NO animals, NO monkeys, NO characters of any kind. No lettering anywhere: every sign, banner and poster is '
     f'blank. {NO_TEXT}\n\n'
     'THE SCENE, seen straight on at eye level: packed pale sandy ground in the lower quarter; a pale warm sky with a few flat '
     'cartoon clouds; in the middle distance one big red-and-cream striped circus big top tent with a pennant on its pole, '
     'smaller striped tents beside it. Along the very top edge, two strings of small triangular bunting flags (red, cream, '
     'gold, teal) hang across the whole width. On the LEFT side (left quarter of the image): a red-and-gold ticket booth '
     'wagon with a striped awning and a blank sign board, a cluster of balloons tied to it, a lamp post; keep its bottom-left '
     'corner (the lowest 30% of the left quarter) plain ground. The MIDDLE half of the image (from 25% to 75% of the width, '
     'from the top bunting down to the ground) will be covered by the game board: keep it simple and calm, only the distant '
     'tent, sky and ground, nothing small or busy. The RIGHT quarter is where a character stands in the game: keep it calm '
     'and pale, colours knocked back toward cream, only plain ground, a low wooden fence and a faded distant tent. '
     'Bright and light overall, never dark, no night, no dusk. The game crops the top 80 px and the bottom 80 px: keep the '
     'bunting and everything important inside the band between them.',
     'MG 背景（馬戲團市集、白天；之後整批拆物件層）')

item('card-high', '1024x1024',
     part('one empty symbol card', 'THE ONE CARD DESCRIBED BELOW') + '\n\n'
     'THE CARD: one square card about 880 px wide and 880 px tall, centred, seen straight on, corner radius about 80 px, '
     'like a little circus poster panel. Its frame band is about 76 px wide: flat circus red #c81e2a with one brass gold '
     '#e2a83c pinstripe along the middle of the band, ink outlines outside and inside. On each of the four corners of the '
     'band sits one round brass marquee light bulb (about 100 px across) drawn with a flat cream centre and an ink outline. '
     'Inside the band: a flat cream #f5ecd6 field, completely EMPTY (a symbol is placed on it by the game), with one flat '
     f'slightly darker cream shadow band (about 30 px) along the inside of its top edge only, as if set in. {CARD_LINES} '
     f'{STRETCH} {BG}',
     '大圖騰卡框（空白欄位；每個大圖騰的欄位底色由 Claude 調）')

item('card-low', '1024x1024',
     part('one low-value symbol card', 'THE ONE CARD DESCRIBED BELOW') + '\n\n'
     'THE CARD: one square card about 880 px wide and 880 px tall, centred, seen straight on, corner radius about 80 px. '
     'It is plainer than a poster: its frame band is about 60 px wide, flat cream #f5ecd6 with one deep red #7a1820 '
     'pinstripe along the middle of the band, ink outlines outside and inside, no bulbs and no corner decoration. Inside the '
     'band: a flat dusty teal #3f7f7c field with one flat darker teal shadow band (about 30 px) along the inside of its top '
     'edge. In the centre of the field: one big playing-card diamond shape about 560 px tall and 420 px wide, flat cream '
     '#f5ecd6 with an ink outline and one flat pale shadow tone on its lower right half, nothing else on the field. '
     f'{CARD_LINES} {BG}',
     '小圖騰（菱形；四個小圖同框、換欄位色與花色）')

item('card-h1-redrawn', '1024x1024',
     part('one complete high-value symbol card', 'THE ONE CARD DESCRIBED BELOW') + '\n\n'
     'THE CARD: one square card about 880 px wide and 880 px tall, centred, seen straight on, corner radius about 80 px, '
     'like a little circus poster panel. Its frame band is about 76 px wide: flat circus red #c81e2a with one brass gold '
     '#e2a83c pinstripe along the middle of the band, ink outlines outside and inside; one round brass marquee light bulb '
     '(about 100 px across) on each of the four corners of the band. Inside the band a flat cream #f5ecd6 field. On the '
     'field, filling about 75% of it: one ringmaster\'s black top hat with a red hat band, seen from the front and slightly '
     'from above, drawn exactly like the top hat the left monkey wears in reference image 1 (flat black with one flat dark '
     'grey shadow tone and one small hard-edged grey highlight shape, red band with one darker red shadow tone), standing '
     f'upright on the field, nothing else on the field. {CARD_LINES} {BG}',
     '對照用：大圖騰重畫（高帽）放在卡上；和「現有圖騰＋新卡」並排給 Stone 選')

item('board-frame', '1536x1024',
     part('one empty frame for a game board', 'THE ONE FRAME DESCRIBED BELOW') + '\n\n'
     'THE FRAME: one rectangular frame, straight on, outer size about 1060 px wide and 900 px tall, centred, with a big '
     'rectangular opening in the middle exactly 6 units wide to 5 units tall (about 930 px wide and 775 px tall) that shows '
     'the flat magenta background (nothing inside the opening). The frame band is about 64 px wide all round: flat brass '
     'gold #e2a83c with one thin circus red #c81e2a pinstripe along its inner edge, ink outlines, and one flat dark gold '
     '#a8702c shadow band along the inner edge so the opening looks set back. Each of the four corners carries one round '
     'circus rosette (about 150 px across): a red-and-cream starburst disc with one small brass marquee bulb in its centre, '
     'ink outlined. The straight rails between the corner rosettes are perfectly uniform along their whole length (the game '
     f'stretches them): no bulbs, no dots, no decoration in the middle of any rail. {BG}',
     '盤框（九宮格：四角圓章；洞口 6:5）')

item('bar-console', '1536x1024',
     part('a control console strip for a bet bar', 'THE ONE STRIP DESCRIBED BELOW') + '\n\n'
     'THE STRIP: one long horizontal panel about 1440 px wide and 200 px tall, centred, seen perfectly straight on and '
     'level, with slightly rounded corners (corner radius about 36 px; NOT round pill-shaped ends). Its face is flat deep red '
     '#7a1820 with one thin brass gold #e2a83c pinstripe running all the way round about 22 px inside the edge, and one flat '
     'darker red shadow band along the inside of the bottom edge. Its outer rim is a flat brass gold band about 16 px wide '
     'with an ink outline outside and inside; ink outlines about 8 px thick and the pinstripe about 8 px thick (the strip is shown '
     'about 80 px tall). At each short end, inside the pinstripe, sits one narrow vertical band of '
     'diagonal red #c81e2a and cream #f5ecd6 stripes (about 70 px wide in total): this is the ONLY decoration. '
     'NO screws, NO bolts, NO knobs, NO bulbs, NO round objects anywhere (they would look like buttons). The long middle '
     'section between the two striped bands is plain and perfectly uniform from end to end (it is stretched in the game). '
     f'Perfectly symmetrical left to right. {BG}',
     '下注列底板（九宮格；兩端斜紋帶，不放圓物）')

item('readout-plate', '1536x1024',
     part('an empty readout plate', 'THE ONE PLATE DESCRIBED BELOW') + '\n\n'
     'THE PLATE: one horizontal rectangle about 900 px wide and 300 px tall, centred, straight on, corner radius about '
     '44 px, like a painted circus wagon name board. A flat circus red #c81e2a frame band about 40 px wide with one brass '
     'gold #e2a83c pinstripe (about 10 px thick) along its middle, ink outlines about 12 px thick outside and inside; inside '
     'the band a flat cream #f5ecd6 field, completely EMPTY (a caption and a number are added by the game), with one flat '
     f'slightly darker cream shadow band along the inside of its top edge only. {STRETCH} {BG}',
     'BALANCE／WIN／BET 讀數牌（九宮格）')

rows = ['# 催眠猴 12-09 畫風定錨（style frame）生圖單', '', '說明在 build_order.py 開頭。', '',
        '| 項目 | 提示詞 | 參考圖 | 候選 | 畫布 | 內容 |', '|---|---|---|---:|---|---|']
for stem, canvas, n, note in ITEMS:
    rows.append(f'| {stem} | prompts/{stem}.txt | refs/style-anchor.png | {n} | {canvas.replace("x", "×")} | {note} |')
with open(os.path.join(HERE, 'items.md'), 'w') as f:
    f.write('\n'.join(rows) + '\n')
print('\n'.join(rows))
