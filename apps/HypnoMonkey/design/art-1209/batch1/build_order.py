# -*- coding: utf-8 -*-
"""催眠猴 12-09 整批重畫（style frame 已過：Stone 選照這個方向、背景 A、大圖騰沿用現有圖＋新卡）。

清單照 ../INVENTORY.md（從 src/game/assets.ts 清點）。角色不重畫；大圖騰 H1–H5、Scatter 不重畫；
商店圖、開場卡上的角色由 Claude 用角色母圖合成（生圖端不畫角色）。

    /Applications/anaconda3/bin/python3 design/art-1209/batch1/build_order.py
    /Applications/anaconda3/bin/python3 /Users/stone/stake-engine/wp/.claude/skills/game-reskin/scripts/codex_imagegen.py batch \
        design/art-1209/batch1/items.md --out-dir design/art-1209/batch1/delivery

參考圖：refs/style-anchor.png（兩隻角色：線、平塗、一層陰影）、refs/kit-anchor.png（定稿零件：卡框、小圖卡、盤框、
下注列底板、讀數牌）、refs/bg-mg-approved.png（定稿 MG 背景，只給背景類用）。

Claude 收圖紀錄（不是給生圖端的）：
  * 去背品紅；量殘邊。墨線粗細、平塗層數和 kit-anchor 一致；不可有噴槍、光澤、厚塗。
  * 一般／亮兩版：同尺寸同位置（逐像素比 alpha 外框）；不對就以一般版為準、Claude 調色做亮版。
  * 九宮格件：直邊整段均勻（逐列比對）。
  * 懷錶：錶面圓心、半徑五階一致（數字由遊戲寫在錶面）；×100 以上兩階最搶眼（A6）。
  * 花色四個：同畫布格內大小一致，套在 card-low 上 114 px 看得懂。
  * 背景：MG 底圖和定稿 A 構圖一致；物件層（彩旗、氣球、雲、旗）各自完整不被切；FG 不能暗。
  * 開場卡底圖：角色要貼的那一側留空；不能出現人物、猴子。
  * 大獎牌五階：一階比一階華麗，最高階一眼看得出。
  * 圖示 16 個：64 px 和 28 px 看得懂、不黏在一起。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

PALETTE = ('Colours (flat): ink #1e1614, cream #f5ecd6, circus red #c81e2a, deep red #7a1820, brass gold #e2a83c, '
           'dark gold #a8702c, wood brown #6e3a20, dusty teal #3f7f7c, pale sky #d6ebee, and hypno violet #6a3c9c used only '
           'where something hypnotic is shown.')
LINE = ('Even dark brown-black #1e1614 ink outlines, flat cartoon colours, each with at most one flat shadow tone and one small '
        'hard-edged highlight shape, exactly like reference images 1 and 2. NO gradients, NO airbrush, NO soft shading, NO glow, '
        'NO bevel or emboss effect, NO glossy plastic or metal shine, NO 3D render look, NO painterly brush strokes, NO texture '
        'noise.')
NO_TEXT = 'No lettering, no numbers, no logos, no brand marks, no signature, no watermark.'
BG = 'BACKGROUND: one perfectly uniform flat magenta #ff00ff everywhere around the object(s), no floor, no cast shadow, no gradient.'
REF12 = ("Reference image 1: refs/style-anchor.png (this game's two cartoon monkeys: copy their ink outlines, flat colours and "
         'one-tone cel shading; do NOT draw the monkeys or anything else from it).\n'
         "Reference image 2: refs/kit-anchor.png (this game's approved UI parts: symbol card, low symbol card, board frame with "
         'red-and-cream rosette corners, bet-bar strip, readout plate. The new art must look like part of this same set: same '
         'ink line weight, same colours, same red band with a brass gold pinstripe, same rosettes; do NOT copy these parts into '
         'the image unless asked).')
REF3 = ('Reference image 3: refs/bg-mg-approved.png (the approved main-game background: same drawing style, same colours).')
STRETCH = ('Its straight sides are perfectly uniform along their whole length between the corners (the game stretches them), '
           'so put no decoration in the middle of any side.')
SCENE = ('Original slot game background, drawn as a 2D cartoon illustration in exactly the style of reference images 1 and 3. '
         f'{LINE} {PALETTE} NO people, NO animals, NO monkeys, NO characters of any kind. No lettering anywhere: every sign, '
         f'banner and poster is blank. {NO_TEXT}')
REFS = 'refs/style-anchor.png, refs/kit-anchor.png'
REFS_BG = 'refs/style-anchor.png, refs/kit-anchor.png, refs/bg-mg-approved.png'

ITEMS = []


def part(kind, only):
    return (f'Original slot game art: {kind}, drawn as a 2D circus cartoon illustration. THE IMAGE CONTAINS ONLY {only}. '
            'Absolutely NO scenery, NO landscape, NO sky, NO tent, NO crowd, NO people, NO animals, NO extra objects and NO '
            f'extra illustration of any kind anywhere in the image. {LINE} {PALETTE} {NO_TEXT}')


def item(stem, canvas, body, note, n=2, refs=REFS, bg_ref=False):
    head = f"Canvas {canvas} px (keep the generator's native size if it differs; do not stretch or crop).\n{REF12}\n"
    if bg_ref:
        head += REF3 + '\n'
    with open(os.path.join(HERE, 'prompts', f'{stem}.txt'), 'w') as f:
        f.write(head + '\n' + body + '\n')
    ITEMS.append((stem, canvas, n, refs, note))


THICK = ('LINE SIZES ON THIS CANVAS (shown small in the game, so deliberately thick): every ink outline about 12 px thick; no '
         'detail thinner than 10 px.')

# ── symbols ──────────────────────────────────────────────────────────────────────────────────────────────
item('suit-sheet', '1024x1024',
     part('four playing-card suit shapes for low-value symbols', 'THE FOUR SHAPES LISTED BELOW') + '\n\n'
     'THE SHAPES: four shapes in a 2 by 2 grid. Imagine the canvas cut into four equal squares: one shape centred in each, '
     'each about 380 px tall, never touching. Top left: a five-pointed star. Top right: a crescent moon. Bottom left: a '
     'heart. Bottom right: a diamond (the same as the diamond on the teal card in reference image 2). Every shape is flat '
     'cream #f5ecd6 with a thick ink outline and one flat pale tan shadow tone on its lower right half, exactly like that '
     f'diamond, and nothing else (no face, no sparkle, no border). {THICK} {BG}',
     '小圖四種花色（貼在 card-low 上；欄位色 Claude 調：星金、月紅、菱青、心紫）')

WATCH = ('Each watch is a round pocket watch seen perfectly straight on: a thick round case ring, a small round crown with a '
         'loop bow on top, and inside the ring a big flat cream #f5ecd6 dial that is completely EMPTY (no hands, no numbers, no '
         'marks: the game writes a value on it). The dial is a perfect circle filling about 62% of the watch width. All watches '
         'are exactly the same size and shape; only the case colour and decoration differ.')
item('watches-tiers', '1536x1024',
     part('five pocket-watch multiplier tokens', 'THE FIVE WATCHES DESCRIBED BELOW') + '\n\n'
     f'THE WATCHES: five watches, three in the top row and two in the bottom row centred, each about 400 px tall with the '
     f'bow, at least 60 px apart. {WATCH} Top left (tier 1): dusty teal #3f7f7c case. Top middle (tier 2): blue #2f5f9a case. '
     'Top right (tier 3): hypno violet #6a3c9c case. Bottom left (tier 4, a big value): circus red #c81e2a case with a ring of '
     'eight small round brass marquee light bulbs set into the case. Bottom right (tier 5, the biggest value, the most '
     'exciting): brass gold #e2a83c case with the same ring of bulbs, and behind the watch a flat starburst of alternating '
     'red and cream rays reaching about 60 px beyond the case. '
     f'{THICK} {BG}',
     '懷錶倍數五階（<8 青、8–14 藍、15–99 紫、100–249 紅＋燈泡、250+ 金＋放射）')
item('watches-metal', '1536x1024',
     part('three plain pocket watches', 'THE THREE WATCHES DESCRIBED BELOW, side by side') + '\n\n'
     f'THE WATCHES: three watches in one row, each about 420 px tall with the bow, at least 80 px apart. {WATCH} Left: '
     'bronze case (flat warm brown #a8702c with a darker brown shadow tone). Middle: silver case (flat light grey #c9cfd4 with '
     'a mid grey shadow tone). Right: brass gold case #e2a83c. No bulbs, no rays. '
     f'{THICK} {BG}',
     '懷錶三色（MultiplierFx 的銅、銀、金）')

# ── backgrounds ──────────────────────────────────────────────────────────────────────────────────────────────
item('bg-mg-plate', '1536x1024',
     SCENE + '\n\n'
     'Redraw reference image 3 with the same composition, the same places and the same colours (the ticket booth wagon on '
     'the left, the lamp post, the big striped tent and small tents in the middle distance, the wooden fence and faded tent '
     'on the right, the sandy ground), but WITHOUT the strings of bunting flags, WITHOUT the balloons and WITHOUT the clouds: '
     'show plain pale sky where they were. The pennants on the tent poles stay. These removed things are drawn separately and '
     'moved by the game. Bright afternoon, never dark.',
     'MG 底圖（定稿 A 去掉彩旗、氣球、雲；會動的另畫）', refs=REFS_BG, bg_ref=True)
item('bg-mg-objects', '1536x1024',
     part('separate moving pieces for a circus background', 'THE PIECES LISTED BELOW, each separate and complete') + '\n\n'
     'THE PIECES, drawn exactly like those in reference image 3, each separate with magenta all round it, none touching '
     'another and none cut by the canvas edge: (1) across the top, one string of small triangular bunting flags (red, cream, '
     'gold, teal) hanging in a gentle curve, about 1400 px wide; (2) below it, a second, shorter string of bunting about 900 '
     'px wide; (3) on the left, one cluster of five round balloons (red, gold, teal, cream, red) on thin strings gathered at '
     'one knot, about 300 px tall; (4) in the middle, three separate flat cartoon clouds of different sizes (about 260, 200 '
     f'and 140 px wide); (5) on the right, one small red pennant flag on a short pole stub, about 140 px. {BG}',
     'MG 會動的物件（兩串彩旗、氣球、三朵雲、小旗）', refs=REFS_BG, bg_ref=True)
item('bg-fg-plate', '1536x1024',
     SCENE + '\n\n'
     'THE SCENE, seen straight on: INSIDE the big top tent during an evening show, but bright and cheerful, never dark: '
     'red-and-cream striped tent walls rising to the top of the image, two tall tent poles, a round circus ring with a red '
     'and gold curb on a pale sawdust floor in the lower quarter, empty wooden bleachers faded into the background on both '
     'sides. The MIDDLE half of the image (from 25% to 75% of the width) will be covered by the game board: keep it simple '
     'and calm, only the striped wall and the floor. The RIGHT quarter is where a character stands: keep it calm and pale, '
     'colours knocked back toward cream. Lighting is flat and warm; NO light beams in this image (they are drawn separately). '
     'The game crops the top 80 px and the bottom 80 px.',
     'FG 底圖（大帳篷內、明亮；光束另畫）', refs=REFS_BG, bg_ref=True)
item('bg-fg-objects', '1536x1024',
     part('separate moving pieces for a circus tent interior', 'THE PIECES LISTED BELOW, each separate and complete') + '\n\n'
     'THE PIECES, each separate with magenta all round it, none touching another and none cut by the canvas edge: (1) across '
     'the top, one string of round light bulbs (cream bulbs with ink outlines on a dark wire) hanging in a gentle curve, about '
     '1400 px wide; (2) two tall spotlight beams, each a long flat pale cream cone shape (one flat tone, hard edged, slightly '
     'see-through looking but drawn flat), about 260 px wide at the bottom and 700 px long, one leaning left and one leaning '
     'right; (3) one string of small triangular pennant flags in red, gold and violet, about 900 px wide; (4) a small cluster '
     f'of twelve confetti pieces (small flat rectangles and curls in red, gold, teal, cream). {BG}',
     'FG 會動的物件（燈泡串、兩道光束、彩旗、彩紙）')
item('curtain', '1024x1536',
     part('one half of a closed stage curtain', 'THE ONE CURTAIN PANEL DESCRIBED BELOW') + '\n\n'
     'THE CURTAIN PANEL: one tall rectangle filling the whole canvas from edge to edge and top to bottom: a circus red #c81e2a '
     'stage curtain hanging in five or six big vertical folds, each fold drawn with one flat deep red #7a1820 shadow tone and '
     'ink lines, a brass gold #e2a83c fringe band along the bottom edge, and across the top edge a scalloped valance in red '
     'with a gold pinstripe. It must fill the canvas completely (no magenta anywhere); its left and right edges are straight '
     'vertical lines (two of these panels meet in the middle of the screen).',
     '轉場布幕（半邊；兩片在畫面中間合起）', n=2)
item('props-row', '1536x1024',
     part('two standing fairground props', 'THE TWO PROPS DESCRIBED BELOW, side by side') + '\n\n'
     'THE PROPS, side by side, each about 800 px tall, at least 120 px apart, both standing on the same baseline: LEFT, a big '
     'round lollipop sign with a violet-and-cream hypno spiral face on a red-and-cream striped wooden post with a small round '
     'base; RIGHT, a bunch of three round balloons (red, gold, teal) on thin strings tied to a small brown sandbag weight '
     f'sitting on the ground. {BG}',
     '盤面左下道具列（螺旋棒棒糖牌、氣球）')

# ── bet bar kit ─────────────────────────────────────────────────────────────────────────────────────────────
item('round-buttons', '1536x1024',
     part('two round buttons', 'THE TWO BUTTONS DESCRIBED BELOW, side by side') + '\n\n'
     'THE BUTTONS: two round buttons of exactly the same size (each about 560 px across), one centred in the left half of the '
     'canvas and one centred in the right half, both seen straight on. LEFT (normal): a flat cream #f5ecd6 face, completely '
     'EMPTY (an icon is added by the game), inside a brass gold #e2a83c bezel ring about 56 px wide with one hard-edged cream '
     'highlight arc at its upper left and one flat dark gold shadow arc at its lower right, then a circus red #c81e2a outer '
     'ring about 30 px wide and the ink outline. RIGHT (lit, the same button when hovered): exactly the same shape, size and '
     f'ring widths, but the face is a flat warm light gold #f3cf6a, still completely EMPTY. {THICK} {BG}',
     '小圓鈕一般＋亮（選單、−、＋、自動、加速）')
item('spin-button', '1536x1024',
     part('two big spin buttons', 'THE TWO BUTTONS DESCRIBED BELOW, side by side') + '\n\n'
     'THE BUTTONS: two big round push buttons of exactly the same size (each about 640 px across), one centred in the left '
     'half and one in the right half, straight on. LEFT (normal): a circus red #c81e2a push-button face drawn flat (one flat '
     'deep red shadow crescent at its lower right, one hard-edged cream highlight arc at its upper left), otherwise '
     'completely EMPTY (an arrow is added by the game); round it a brass gold bezel ring about 44 px wide; round that an outer '
     'ring of 16 alternating red and cream wedge segments about 60 px wide, like the rosettes of reference image 2; ink '
     'outline outside. RIGHT (lit): exactly the same shape, size and rings, but the face is a brighter orange red #f0553a and '
     f'the cream segments of the outer ring are brass gold. {THICK} {BG}',
     '轉動鈕一般＋亮（紅鈕＋金圈＋紅白圓章圈）')
item('buy-sign', '1536x1024',
     part('two upright buy-bonus signs', 'THE TWO SIGNS DESCRIBED BELOW, side by side') + '\n\n'
     'THE SIGNS: two upright rectangular signs with rounded corners (corner radius about 44 px), exactly the same size (each '
     'about 460 px wide and 640 px tall), one centred in the left half and one in the right half, straight on, same baseline. '
     'LEFT (normal): a circus red #c81e2a plate with a brass gold #e2a83c border band about 26 px wide and ink outlines, a small '
     'cream marquee bulb in each corner. In the upper 40% of the plate: one pocket watch on a short chain, seen straight on, '
     'with a violet-and-cream hypno spiral dial, about 220 px tall. The lower 55% of the plate is one flat cream #f5ecd6 panel '
     'with its own thin ink outline, completely EMPTY (the game writes BUY / BONUS on it in two lines). RIGHT (lit, the same '
     'sign when hovered): exactly the same drawing, size and layout, but the plate is a brighter orange red #f0553a, the '
     f'border band is a brighter gold and the four bulbs are warm yellow #f3cf6a. {THICK} {BG}',
     'BUY BONUS 直立牌一般＋亮（字由遊戲寫兩行）')
item('icon-sheet', '1024x1024',
     part('a sheet of sixteen small user-interface icons', 'THE SIXTEEN ICONS LISTED BELOW') + '\n\n'
     'THE ICONS: sixteen icons in a 4 by 4 grid. Imagine the canvas cut into 16 equal square cells (256 px each): one icon '
     'centred in each cell, each about 160 px big, never touching its neighbours, at least 40 px of magenta round each. Every '
     'icon is ONE solid ink #1e1614 shape drawn with a brush: chunky, slightly hand-made, rounded stroke ends, no colour, no '
     'circle or square behind it. Row 1, left to right: three horizontal bars (menu); a circular arrow going round a small '
     'play triangle (auto spin); one lightning bolt (turbo); two lightning bolts side by side (faster turbo). Row 2: a minus '
     'sign; a plus sign; a small letter i inside a ring (info); a 3 by 3 grid of small squares (pay table). Row 3: a cog wheel '
     'with a hole in the middle (settings); a loudspeaker with three curved sound waves (sound on); a loudspeaker with one '
     'diagonal slash across it (sound off); an X (close). Row 4: a clock face with a curved arrow round it (history); a small '
     'house (home); four short arrows pointing out to the four corners (full screen); a counter-clockwise circular arrow '
     '(replay).',
     '手繪墨色圖示 16 個（取代梅杜莎通用白圖示）')

# ── HTML panel kit ─────────────────────────────────────────────────────────────────────────────────────────
item('popup-frame', '1536x1024',
     part('an empty panel frame for a menu window', 'THE ONE FRAME DESCRIBED BELOW') + '\n\n'
     'THE FRAME: one horizontal rectangle about 1400 px wide and 860 px tall, centred, straight on, corner radius about 40 px. '
     'Its frame band is about 64 px wide: flat circus red #c81e2a with one brass gold #e2a83c pinstripe along the middle of '
     'the band, ink outlines. On each of the four corners sits one small red-and-cream rosette (about 110 px across) like '
     'reference image 2. Inside the band: a flat cream #f5ecd6 field, completely EMPTY, with one flat slightly darker cream '
     f'shadow band along the inside of its top edge. {STRETCH} {BG}',
     '彈窗框（押注、自動轉、選單、設定、付費表、購買視窗）')
item('option-tiles', '1536x1024',
     part('two small selection tiles', 'THE TWO TILES DESCRIBED BELOW, side by side') + '\n\n'
     'THE TILES: two horizontal tiles of exactly the same size (each about 640 px wide and 280 px tall), corner radius about '
     '40 px, one centred in the left half and one in the right half, straight on. LEFT (not selected): a flat cream #f5ecd6 '
     'face, completely EMPTY, a circus red #c81e2a border band about 26 px wide, ink outlines, one flat slightly darker cream '
     'shadow band along the inside of the bottom edge. RIGHT (selected): a flat circus red face, completely EMPTY, a brass '
     f'gold border band about 26 px wide, ink outlines, one flat deep red shadow band along the inside of the bottom edge. '
     f'{STRETCH} {BG}',
     '押注金額／自動轉次數選項格（一般＋選中）')
item('cta-button', '1536x1024',
     part('two wide push buttons', 'THE TWO BUTTONS DESCRIBED BELOW, side by side') + '\n\n'
     'THE BUTTONS: two wide buttons of exactly the same size (each about 680 px wide and 220 px tall), corner radius about 56 '
     'px (NOT fully round ends), one centred in the left half and one in the right half, straight on. LEFT (normal): a flat '
     'circus red #c81e2a face, completely EMPTY (a word is added by the game), a brass gold #e2a83c border band about 20 px '
     "wide, ink outlines, and one flat deep red band along the inside of the bottom edge showing the button's thickness. "
     'RIGHT (lit): exactly the same, but the face is a brighter orange red #f0553a and the border band a brighter gold. '
     f'{STRETCH} {BG}',
     '購買／確認／START 鈕（一般＋亮）')
item('feature-card', '1024x1536',
     part('one tall empty feature card', 'THE ONE CARD DESCRIBED BELOW') + '\n\n'
     'THE CARD: one tall card about 860 px wide and 1400 px tall, centred, straight on, corner radius about 40 px, like a '
     'circus poster. A circus red #c81e2a border band about 44 px wide with one brass gold #e2a83c pinstripe along its middle, '
     'ink outlines, one small cream marquee bulb on each corner. Inside, a flat cream #f5ecd6 field. Across the top of the '
     'field, just inside the border, runs one band of diagonal red and cream stripes about 60 px tall. Under that band the '
     'field is completely EMPTY (a picture, a title, a price and a button are added by the game). At the bottom centre of the '
     'field, just above the border, sits one small brass gold five-pointed star (about 90 px). The left and right sides are '
     f'perfectly uniform along their length (the game stretches the card). {BG}',
     '購買視窗與開場頁功能卡（直式）')

# ── feature plaques ────────────────────────────────────────────────────────────────────────────────────────
item('fs-counter', '1536x1024',
     part('one empty free-spins counter plaque', 'THE ONE PLAQUE DESCRIBED BELOW') + '\n\n'
     'THE PLAQUE: one horizontal plaque about 1100 px wide and 690 px tall, centred, straight on, corner radius about 50 px, '
     'like a circus marquee sign: a circus red #c81e2a band about 70 px wide with a row of evenly spaced small cream marquee '
     'bulbs all the way round it (about 22 bulbs), brass gold rim outside and inside, ink outlines; inside, a flat cream '
     '#f5ecd6 field, completely EMPTY (the game writes the spins left), with one flat darker cream shadow band along its top '
     f'edge. {THICK} {BG}',
     'FG 剩餘次數牌')
item('fs-sign', '1536x1024',
     part('one big empty marquee sign', 'THE ONE SIGN DESCRIBED BELOW') + '\n\n'
     'THE SIGN: one wide marquee sign about 1400 px wide and 760 px tall, centred, straight on: a scalloped top edge rising '
     'to a centre crest that carries one round violet-and-cream hypno spiral disc (about 170 px); a circus red #c81e2a frame '
     'band about 80 px wide with a row of evenly spaced cream marquee bulbs all the way round; brass gold rims; ink outlines; '
     'two small striped red-and-cream ribbon tails hanging from the lower corners. Inside: one flat cream #f5ecd6 field, '
     f'completely EMPTY (the game writes FREE SPINS and a number). {THICK} {BG}',
     'FG 開場大招牌（字由遊戲排）')
item('amount-plates', '1536x1024',
     part('three empty total-multiplier plaques', 'THE THREE PLAQUES DESCRIBED BELOW, in one row') + '\n\n'
     'THE PLAQUES: three horizontal plaques in one row, exactly the same size (each about 440 px wide and 280 px tall), at '
     'least 50 px apart, straight on, corner radius about 36 px, each with a flat cream #f5ecd6 field that is completely '
     'EMPTY (the game writes the value). LEFT (level 1): a brass gold band about 34 px wide with a red pinstripe, ink '
     'outlines. MIDDLE (level 2): the same plaque, plus a row of small cream marquee bulbs set into the band. RIGHT (level 3, '
     'the hottest): the same plaque with the bulbs lit warm yellow #f3cf6a, a circus red band instead of gold, and a flat '
     f'starburst of red and cream rays behind it reaching about 50 px out. {THICK} {BG}',
     'FG 累計倍數牌三階（一般、燈泡、燈亮＋放射）')

BANNER = ('one wide empty win banner plaque about 1400 px wide, centred, straight on, with a flat cream #f5ecd6 centre field '
          'about 1000 px wide and 260 px tall that is completely EMPTY (the game writes the win title and amount on it)')
for stem, extra, note in [
    ('banner-big', 'A simple circus red #c81e2a plaque with a brass gold rim and ink outlines; two short ribbon tails in red '
     'at the left and right ends.', '大獎牌 1 BIG（最樸素）'),
    ('banner-super', 'A circus red plaque with a brass gold rim; one small brass five-pointed star at each end and two short '
     'red ribbon tails.', '大獎牌 2 SUPER（加星）'),
    ('banner-mega', 'A circus red plaque with a brass gold rim and a row of small cream marquee bulbs all round it; a brass '
     'star at each end; red-and-cream striped ribbon tails.', '大獎牌 3 MEGA（加燈泡）'),
    ('banner-epic', 'A scalloped circus red plaque with a brass gold rim, a row of cream marquee bulbs all round it, a red '
     'and cream rosette at each end, and a crest at the top centre with one brass star; striped ribbon tails.',
     '大獎牌 4 EPIC（加圓章、頂冠）'),
    ('banner-max', 'The grandest: a scalloped circus red plaque with a brass gold rim, a row of warm yellow lit marquee bulbs '
     'all round it, a big red-and-cream rosette at each end, a top crest carrying one round violet-and-cream hypno spiral '
     'disc, and behind the whole plaque a flat starburst of alternating red and cream rays reaching about 90 px out.',
     '大獎牌 5 MAX（最華麗：燈亮、螺旋徽、放射）'),
]:
    item(stem, '1536x1024', part('a win banner', 'THE ONE BANNER DESCRIBED BELOW') + '\n\n'
         f'THE BANNER: {BANNER}. {extra} {THICK} {BG}', note)

# ── feature intro backdrops (Claude pastes the cast from its master art) ──────────────────────────────────────
INTRO = ('A circus poster panel illustration that fills the whole canvas edge to edge (no magenta), drawn in the style of '
         'reference images 1 and 3, bright and cheerful, NO people, NO monkeys, NO characters of any kind, no lettering. The '
         'game crops it to a 4:3 picture: keep everything important inside the middle 1360 px of the width.')
item('intro-1', '1536x1024', f'{INTRO} {LINE} {PALETTE}\n\nTHE PICTURE: on a red-and-cream striped stage backdrop, the game '
     'symbols tumbling down in a happy cascade: a black top hat with a red band, a red-and-cream swirl lollipop, a violet '
     'crystal ball on a brass stand, a brass hand bell, a peeled banana, and two cream playing-card suit shapes (a star and a '
     'heart), with small flat confetti pieces; in the lower right, a round violet-and-cream hypno spiral sign on a short '
     'stick.', '開場卡 1：圖騰消除＋Scatter（不畫角色）', refs=REFS_BG, bg_ref=True)
item('intro-2', '1536x1024', f'{INTRO} {LINE} {PALETTE}\n\nTHE PICTURE: a red stage curtain backdrop with a brass gold '
     'starburst behind the centre. In the right half: one big brass pocket watch on a swinging chain coming from the top '
     'edge, its dial a violet-and-cream hypno spiral, with three smaller watches (teal, red, gold) flying toward the viewer '
     'and small flat star glints. The LEFT 40% of the picture is plain curtain only (a character is placed there by the '
     'game).', '開場卡 2：懷錶倍數（左 40% 留給團長）', refs=REFS_BG, bg_ref=True)
item('intro-3', '1536x1024', f'{INTRO} {LINE} {PALETTE}\n\nTHE PICTURE: inside the big top: a circus ring under two flat '
     'pale spotlight beams, a round marquee plaque with cream bulbs standing on the ring with an EMPTY cream centre, '
     'confetti in the air. The RIGHT 40% of the picture is plain striped tent wall only (a character is placed there by the '
     'game).', '開場卡 3：FG 累計倍數（右 40% 留給助手）', refs=REFS_BG, bg_ref=True)

# ── effects ───────────────────────────────────────────────────────────────────────────────────────────────
item('fx-sheet', '1024x1024',
     part('a sheet of small flat effect pieces', 'THE SIXTEEN PIECES LISTED BELOW') + '\n\n'
     'THE PIECES: sixteen pieces in a 4 by 4 grid, one centred in each 256 px cell, each about 170 px big, never touching. '
     'Row 1: four confetti pieces (a red rectangle, a gold curl, a teal zigzag ribbon, a cream triangle), each slightly '
     'tilted. Row 2: a cream four-pointed star glint with concave sides; a brass gold four-pointed star glint; a small violet '
     'and cream hypno spiral swirl; a round puff of cream smoke. Row 3: three different cracked-glass line patterns (ink lines '
     'radiating from a point, like a cracked watch glass), and one short horizontal speed streak in cream. Row 4: a small '
     'red-and-cream ray burst disc; a brass coin seen flat; a cream heart sparkle; a tiny red rosette. All flat with ink '
     f'outlines. {BG}',
     '特效零件（彩紙、星芒、螺旋、煙、錶面裂紋、速度線、小放射）')
item('ray-burst', '1024x1024',
     part('one big circus ray burst', 'THE ONE RAY BURST DESCRIBED BELOW') + '\n\n'
     'THE RAY BURST: one round starburst about 940 px across, centred: 24 long pointed rays alternating circus red #c81e2a and '
     'cream #f5ecd6 radiating from the centre, each ray with a thin ink outline, the centre a small brass gold disc. The rays '
     f'end in a clean jagged circle. {BG}',
     '中獎／大獎放射光（圖騰後面、大獎牌後面）')

rows = ['# 催眠猴 12-09 整批重畫生圖單（batch1）', '', '說明在 build_order.py 開頭。', '',
        '| 項目 | 提示詞 | 參考圖 | 候選 | 畫布 | 內容 |', '|---|---|---|---:|---|---|']
for stem, canvas, n, refs, note in ITEMS:
    rows.append(f'| {stem} | prompts/{stem}.txt | {refs} | {n} | {canvas.replace("x", "×")} | {note} |')
with open(os.path.join(HERE, 'items.md'), 'w') as f:
    f.write('\n'.join(rows) + '\n')
print(f'{len(ITEMS)} items, {sum(i[2] for i in ITEMS)} images')
