#!/usr/bin/env python3
"""Stage-B decision sheet for Stone: symbol candidate pairs (game look, with the
master frame) + the whole thing in the running game (desktop / 4:3 / portrait,
MG and FG). ★ = Claude's recommendation (already in the build).
Run with /Applications/anaconda3/bin/python3 after the captures exist."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parents[1]
G = H / '收圖_B/game'
CAP = Path(sys.argv[1])  # scratchpad folder with bgB_desk, bgB_1024x768, bgB_port, bgC_port
F = '/System/Library/Fonts/STHeiti Medium.ttc'
f_t = ImageFont.truetype(F, 40); f_h = ImageFont.truetype(F, 30); f_s = ImageFont.truetype(F, 24)
INK = (21, 25, 31); PAPER = (229, 226, 214); RED = (196, 55, 44)

PICK = {'H2': 1, 'H3': 1, 'H4': 1, 'P': 1, 'L1': 2, 'L2': 1, 'L4': 2, 'L5': 1}
WHY = {
    'H2': '1：頭轉的角度比較有個性', 'H3': '1：綠色話筒在灰藍底上跳得出來（2 的黑話筒和夾克混在一起）',
    'H4': '1：鏡片透明看得到眼睛（2 是茶色鏡片）', 'P': '1：天線、兩顆燈、捲線，空白牌正好放倍數章',
    'L1': '2：蒸氣上方留了空間，待機時杯子會跳', 'L2': '1：線條乾淨、左右對稱，小格好認',
    'L4': '2：盤帶孔比較大、比較置中', 'L5': '1：側面輪廓清楚，鞋帶結不貼頂框',
}
NAME = {'H2': 'H2 選曲人', 'H3': 'H3 打電話的', 'H4': 'H4 老奶奶', 'P': 'P 訊號包',
        'L1': 'L1 咖啡', 'L2': 'L2 耳機', 'L4': 'L4 卡帶', 'L5': 'L5 球鞋'}

W = 2000
S = 300
rows = []
# --- part 1: candidate pairs, 4 per row-block (each block = name + c1 + c2 + why)
blk_w = 2 * S + 30
per_row = 3
codes = list(PICK)
part1_h = 90 + ((len(codes) + per_row - 1) // per_row) * (S + 120)
sheet1 = Image.new('RGB', (W, part1_h), PAPER)
d = ImageDraw.Draw(sheet1)
d.text((30, 20), 'Static Shift 第二段圖騰：每種兩張候選（已套統一框）　★ = 我的推薦（遊戲裡現在用的就是 ★）', font=f_t, fill=INK)
for i, c in enumerate(codes):
    bx = 30 + (i % per_row) * (blk_w + 40); by = 90 + (i // per_row) * (S + 120)
    d.text((bx, by), NAME[c], font=f_h, fill=INK)
    for j in (1, 2):
        im = Image.open(G / f'{c}_c{j}.png').convert('RGBA').resize((S, S), Image.LANCZOS)
        bg = Image.new('RGBA', (S, S), PAPER + (255,)); bg.alpha_composite(im)
        x = bx + (j - 1) * (S + 30); y = by + 42
        sheet1.paste(bg.convert('RGB'), (x, y))
        tag = f'候選{j}' + (' ★' if PICK[c] == j else '')
        d.text((x + 6, y + S + 4), tag, font=f_s, fill=RED if PICK[c] == j else INK)
    d.text((bx + 120, by + 42 + S + 4), '', font=f_s, fill=INK)
    d.text((bx, by + 42 + S + 34), WHY[c], font=ImageFont.truetype(F, 21), fill=INK)

# --- part 2: in-game
shots = [
    (CAP / 'bgB_desk/mg-000.jpg', ['主遊戲 16:9：層架盤帶機兩盤轉（每 11 秒快倒帶）、螢幕與控台波形、', '盆栽搖、鴿子走、門上吊燈晃']),
    (CAP / 'bgB_desk/fs-intro.jpg', ['免費遊戲 16:9：鐵塔信號燈交替閃、訊號弧、遠方霓虹星、', '串燈、衛星碟轉、雲飄過月亮']),
    (CAP / 'bgB_1024x768/mg-000.jpg', ['主遊戲 4:3']),
    (CAP / 'bgB_1024x768/fs-intro.jpg', ['免費遊戲 4:3']),
]
fc = ImageFont.truetype(F, 22)
w = 960
heights = []
for p, _ in shots:
    im = Image.open(p); heights.append(round(im.height * w / im.width))
row_h = [max(heights[0], heights[1]), max(heights[2], heights[3])]
part2 = Image.new('RGB', (W, 75 + row_h[0] + row_h[1] + 2 * 80), PAPER)
d2 = ImageDraw.Draw(part2)
d2.text((30, 15), '全部接進遊戲後（新底圖＋分層會動的物件＋新圖騰；框不動，框裡的人物物件在動）', font=f_t, fill=INK)
for k, (p, cap) in enumerate(shots):
    im = Image.open(p).convert('RGB'); h = heights[k]
    im = im.resize((w, h), Image.LANCZOS)
    x = 30 + (k % 2) * (w + 20); y = 75 + (0 if k < 2 else row_h[0] + 80)
    part2.paste(im, (x, y))
    for i, line in enumerate(cap): d2.text((x, y + h + 6 + i * 28), line, font=fc, fill=INK)

ports = [(CAP / 'bgC_port/mg-000.jpg', ['直式主遊戲：吊燈＋光、垂藤、', 'STATIC 燈箱閃、鴿子']),
         (CAP / 'bgB_port/fs-intro.jpg', ['直式免費遊戲：信號燈、霓虹星、', '衛星碟、雲、訊號弧'])]
ph = 900
part3 = Image.new('RGB', (W, ph + 100), PAPER)
d3 = ImageDraw.Draw(part3)
for k, (p, cap) in enumerate(ports):
    im = Image.open(p).convert('RGB'); w = round(im.width * ph / im.height)
    im = im.resize((w, ph), Image.LANCZOS)
    x = 30 + k * (w + 40)
    part3.paste(im, (x, 10))
    for i, line in enumerate(cap): d3.text((x, ph + 16 + i * 28), line, font=ImageFont.truetype(F, 22), fill=INK)
notes = ['說明',
         '- 新底圖：主遊戲夜間錄音室、免費遊戲電台鐵塔屋頂，直式各有自己的底圖。',
         '- 會動的物件都是單獨一層，用程式動，不在盤面和角色後面放會動的東西。',
         '- 圖騰都是同一套框：大圖、P、WILD 是米色框，小圖是靛藍框。',
         '- 待機時框不動，只有框裡的人物或物件在動。',
         '- Scatter 是放射星盤加紅色 SCATTER 緞帶。',
         '- Buy 鍵的圖示用不帶字的星盤。',
         '- 付費表、購買免費遊戲的卡片都已換成新圖。',
         '- 還沒打包、沒上傳；平台仍是前端 v13。']
nx = 30 + 2 * (round(780 * ph / 1688) + 40) + 20
for i, line in enumerate(notes):
    d3.text((nx, 40 + i * 44), line, font=f_h if i == 0 else ImageFont.truetype(F, 26), fill=INK)

out = Image.new('RGB', (W, sheet1.height + part2.height + part3.height), PAPER)
out.paste(sheet1, (0, 0)); out.paste(part2, (0, sheet1.height)); out.paste(part3, (0, sheet1.height + part2.height))
out.save(H / '收圖_B/選圖_給Stone.jpg', quality=88)
print(out.size)
