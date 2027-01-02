"""獎圖大動作：手繪關鍵格 × 變形（旋轉、擠壓、彎曲，RotSprite 取樣，不產生新色）→ 30 fps 畫格；位移另存，遊戲內以 60 fps 補間。

    python design/cels/zombie_symbol_motion.py D:/AI-work/temp/zombie/motion    # 只出檢查用接觸表

build_zombie_game.py 呼叫 build()。標籤：w 中獎、d 停輪落地、j 待機。
每列 K：(毫秒, 關鍵格, dx, dy, 旋轉度數(順時針), sx, sy, 彎曲)。dx/dy/彎曲以素材點計；擠壓與彎曲的支點在物件底部，旋轉支點在中心。
人物與殭屍是切底的半身，不離地（dy=0、不旋轉），只靠擠壓、彎曲。
"""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

import zombie_symbol_parts as zp

STEP = 1000 / 30


def K(t, src=None, dx=0, dy=0, rot=0, sx=1, sy=1, bend=0):
    return dict(t=t, src=src, dx=dx, dy=dy, rot=rot, sx=sx, sy=sy, bend=bend)


def buzz(t0, t1, n, src, **amp):
    """t0..t1 之間左右交替 n 次，逐次變小"""
    out = []
    for i in range(n):
        s, k = (-1) ** i, 1 - 0.55 * i / max(1, n - 1)
        out.append(K(t0 + (t1 - t0) * i / (n - 1), src[i % len(src)], **{a: v * s * k if a in ('dx', 'rot', 'bend') else v for a, v in amp.items()}))
    return out


CROUCH = dict(sx=1.14, sy=0.8)
STRETCH = dict(sx=0.9, sy=1.15)
SPLAT = dict(sx=1.18, sy=0.76)

WIN = {
    # 霰彈槍：折開、裝兩發、闔上、轉一圈、瞄準、開火後座、槍口冒煙（zombie_symbol_parts h1_win）
    'H1': [K(0, 'a1'), K(80, 'a1', dy=1, rot=6, **CROUCH), K(170, 'a1', dy=-9, rot=-16), K(270, 'a1', dy=-8, rot=-13), K(375, 'a1', dy=1, rot=4, sx=1.1, sy=0.86), K(450, 'a1', dy=-14, rot=-50), K(540, 'a1', dy=-20, rot=-200),
           K(640, 'a1', dy=-13, rot=-340), K(720, 'a1', dy=1, rot=-366, **SPLAT), K(800, 'a1', dx=3, dy=-1, rot=-352), K(880, 'a1', dx=4, rot=-354),
           K(930, 'a1', dx=-11, dy=-5, rot=-402), K(1030, 'a1', dx=-6, dy=-1, rot=-382), K(1140, 'a1', dx=2, rot=-354), K(1230, 'a1', dx=-1, rot=-362), K(1300, 'a15', rot=-360)],
    # 急救箱：蹲、跳起掀蓋、落地壓扁、再跳、蓋子啪地關上
    'H2': [K(0, 'a1'), K(110, 'a3', dy=1, **SPLAT), K(200, 'a5', dy=-11, rot=-10, **STRETCH), K(300, 'a6', dy=-15, rot=-4), K(420, 'a7', dy=0, **SPLAT),
           K(540, 'a7', dy=-8, rot=11, sx=0.95, sy=1.08), K(660, 'a8', rot=3, **CROUCH), K(770, 'a9', dy=-5, rot=-9), K(880, 'a10', **CROUCH),
           K(960, 'a11', dy=1, sx=1.2, sy=0.72), K(1060, 'a13', dy=-4, sx=0.94, sy=1.1), K(1160, 'a13', sx=1.06, sy=0.94), K(1300, 'a15')],
    # 罐頭：三罐輪流拋兩圈，一罐一罐落回原位
    'H3': [K(0, 'a1'), K(110, 'a3', dy=1, **SPLAT), K(190, 'a11', sy=1.04), K(990, 'a11'), K(1060, 'a12', dy=1, **SPLAT), K(1140, 'a13', dy=-5, bend=4, sx=0.96, sy=1.1), K(1220, 'a13', bend=-3, sx=1.05, sy=0.94), K(1300, 'a15')],
    # 對講機：天線拉長三倍像鞭子甩，整台左右跳，喇叭一鼓一鼓
    'H4': [K(0, 'a1'), K(110, 'a1', dy=1, **SPLAT), K(210, 'a1', dy=-13, **STRETCH), K(320, 'a1', **CROUCH), K(420, 'a1', dx=-8, dy=-8, rot=-22), K(510, 'a1', dx=-9, rot=-12, sy=0.9),
           K(610, 'a1', dy=-9, rot=10), K(700, 'a1', dx=9, rot=20, sy=0.9), K(800, 'a1', dx=2, dy=-9, rot=-10), K(890, 'a1', dx=-6, rot=-17, sy=0.9),
           K(980, 'a1', dy=-6, rot=6), K(1070, 'a1', dy=1, **SPLAT), K(1170, 'a1', dy=-3, sx=0.95, sy=1.08), K(1300, 'a15')],
    # 信號彈：點火抖、噴火衝天、炸開、張開小降落傘晃下來
    'S': [K(0, 'a1'), K(70, 'a2', dx=-1, dy=1, **CROUCH), K(130, 'a3', dx=2, dy=1, sx=1.16, sy=0.76), K(190, 'a4', dx=-2, dy=1, sx=1.16, sy=0.74), K(250, 'a5', dx=1, dy=1, sx=1.18, sy=0.72),
          K(340, 'a6', dy=-18, sx=0.84, sy=1.22), K(440, 'a7', dy=-27, sx=0.9, sy=1.12), K(540, 'a8', dy=-29, rot=-8), K(620, 'a9', dy=-29, rot=8, sx=1.16, sy=1.16),
          K(700, 'a10', dy=-25, rot=-13), K(800, 'a1', dx=3, dy=-20, rot=13), K(900, 'a1', dx=-3, dy=-13, rot=-11), K(980, 'a1', dx=1, dy=-5, rot=6), K(1050, 'a1', dy=1, **SPLAT), K(1120, 'a12', dy=-4, sx=0.94, sy=1.08), K(1180, 'a13', sx=1.05, sy=0.95), K(1300, 'a15')],
    # 汽水：猛搖、憋住、噴發，翻過來被泡沫頂上天，沒氣掉下來
    'L1': [K(0, 'a1'), *buzz(80, 430, 5, ['a2', 'a5', 'a3', 'a5', 'a3'], dx=7, dy=-4, rot=24), K(530, 'a7', dy=1, sx=1.22, sy=0.7), K(610, 'a8', dy=-7, rot=10, sx=0.88, sy=1.18), K(680, 'a8', dy=-8, rot=90),
           K(760, 'a9', dy=-21, rot=176), K(840, 'a9', dx=-4, dy=-25, rot=192), K(920, 'a9', dx=4, dy=-25, rot=168), K(1000, 'a9', dy=-20, rot=186), K(1060, 'a8', dy=-10, rot=290), K(1120, 'a12', dy=1, rot=360, **SPLAT), K(1200, 'a13', dy=-4, rot=356, sx=0.96, sy=1.07), K(1300, 'a15', rot=360)],
    # 麥片：跳起翻倒、上下倒三次、翻正壓一下
    'L2': [K(0, 'a1'), K(110, 'a2', dy=1, **SPLAT), K(220, 'a6', dx=-3, dy=-14, rot=6), K(320, 'a7', dx=-2, dy=-9, rot=24), K(400, 'a7', dx=-2, dy=-14, rot=14), K(490, 'a8', dx=-2, dy=-7, rot=32),
           K(570, 'a8', dx=-2, dy=-13, rot=18), K(660, 'a9', dx=-2, dy=-6, rot=34), K(770, 'a10', dx=-1, dy=-11, rot=-4), K(880, 'a11', rot=-14), K(960, 'a12', dy=1, **SPLAT),
           K(1060, 'a14', dy=-4, rot=5, sx=0.95, sy=1.08), K(1160, 'a15', sx=1.05, sy=0.95), K(1300, 'a15')],
    # 電池：兩顆繞著轉、電弧拉在中間，啪地併攏放電
    'L3': [K(0, 'a1'), K(100, 'a10', dy=1, **SPLAT), K(200, 'a10', dy=-3), K(440, 'a10', dy=-5), K(530, 'a9', dy=-15, **STRETCH), K(600, 'a8', dx=-2, dy=-18, rot=-12), K(670, 'a9', dx=2, dy=-18, rot=10), K(740, 'a7', dx=-2, dy=-14, rot=-8), K(830, 'a9', **SPLAT),
           K(930, 'a10', dy=-6, rot=12), K(1030, 'a11', sx=1.08, sy=0.9), K(1140, 'i8', dy=-2, rot=-4), K(1300, 'a15')],
    # 膠帶：滾到左邊把膠帶鋪一地，滾回來收起，再飛起來扯一長條
    'L4': [K(0, 'a1'), K(90, 'a2', dx=4, rot=10, **CROUCH), K(230, 'a3', dx=-11, dy=-3, rot=-110), K(320, 'a3', dx=-17, dy=0, rot=-180, sx=1.05, sy=0.95), K(400, 'a3', dx=-16, rot=-168), K(560, 'a3', dx=2, dy=-2, rot=20),
           K(690, 'a3', dx=12, rot=80), K(780, 'a3', dx=6, dy=1, rot=20, **SPLAT), K(880, 'a3', dx=0, dy=-20, rot=-170), K(960, 'a3', dx=-2, dy=-26, rot=-280), K(1050, 'a3', dx=-1, dy=-13, rot=-350), K(1120, 'a4', dy=1, rot=-360, **SPLAT),
           K(1210, 'a10', dy=-4, rot=-366, sy=1.05), K(1300, 'a15', rot=-360)],
    # WILD：整張牌彈出來左右甩頭
    'W': [K(0, 'i1'), K(90, 'i2', sx=1.06, sy=0.86), K(190, 'i3', dy=-7, rot=-8, sx=1.06, sy=1.14), K(320, 'i4', dy=-8, rot=8, sx=1.1, sy=1.12), K(450, 'i5', dy=-5, rot=-7, sx=1.08, sy=1.08),
          K(580, 'i6', dy=-5, rot=6, sx=1.08, sy=1.08), K(700, 'i8', dy=-2, rot=-3), K(800, 'i9', sx=1.08, sy=0.88), K(910, 'i10', dy=-3, sx=1.02, sy=1.07), K(1020, 'i11', sx=1.03, sy=0.96), K(1300, 'i12')],
}
for s in ('SVSH', 'SVCH', 'SVCR'):  # 倖存者：後縮蓄力、往前挺、後座、得意晃頭
    WIN[s] = [K(0, 'a1'), K(120, 'a3', bend=-6, sx=1.06, sy=0.86), K(250, 'a5', bend=8, sx=1.02, sy=1.12), K(330, 'a7', bend=-10, sx=1.04, sy=1.04), K(460, 'a9', bend=-5, sy=1.16),
              K(600, 'a10', bend=6, sy=1.12), K(740, 'a11', bend=-6, sy=1.08), K(880, 'a12', bend=5, sx=1.04, sy=0.94), K(1000, 'a13', bend=-2, sy=1.05), K(1120, 'a14', sx=1.02, sy=0.97), K(1300, 'a15')]


# ── 停輪（沒中獎也每次都演）─────────────────────────────────────────────
# 轉輪停下後整排還會彈 0.45 秒，動作太早做會被它蓋掉（2027-01-01 慢放量到的），所以：
#   0–330 ms 砸扁、蓄力　→　330–760 ms 大跳，各圖自己的戲　→　760 ms 一定落地（贏分、射擊從這之後開始）　→　餘波到 1300 ms
DOWN = 760
LAND_END = 1300


def drop(a, b, rot=0):
    """砸扁 → 小彈 → 蓄力蹲低"""
    return [K(0, a, dy=2, sx=1.22, sy=0.7), K(110, b, dy=-3, rot=rot, sx=0.95, sy=1.08), K(230, a, dy=1, rot=-rot, sx=1.16, sy=0.78), K(310, a, dy=1, rot=-rot, sx=1.18, sy=0.76)]


LAND = {
    # 霰彈槍：彈起折開退出兩顆殼，甩一圈闔上落地
    'H1': drop('a1', 'a1', 6) + [K(420, 'a1', dx=-1, dy=-14, rot=-26), K(520, 'a1', dy=-22, rot=-16), K(610, 'a1', dx=1, dy=-18, rot=140), K(690, 'a1', dx=1, dy=-8, rot=300), K(DOWN, 'a1', dy=1, rot=370, **SPLAT),
           K(860, 'a1', dy=-4, rot=346, sx=0.97, sy=1.05), K(950, 'a1', dx=-2, rot=366), K(1050, 'a1', dx=1, rot=355), K(1150, 'a1', rot=362), K(LAND_END, 'a1', rot=360)],
    # 急救箱：跳起時蓋子彈開、繃帶竄出來，落地把蓋子壓回去，紅心跳兩下
    'H2': drop('a3', 'a1', 4) + [K(400, 'a4', dy=-13, rot=-10, **STRETCH), K(490, 'a6', dy=-20, rot=-5), K(580, 'a7', dy=-20, rot=8), K(670, 'a7', dy=-10, rot=5), K(DOWN, 'a8', dy=1, sx=1.2, sy=0.72),
           K(840, 'a10', dy=-4, rot=-4, sx=0.96, sy=1.08), K(920, 'a11', dy=1, sx=1.16, sy=0.8), K(1010, 'i3', sx=1.07, sy=1.1), K(1090, 'i4', sx=0.98, sy=0.95), K(1170, 'i3', sx=1.05, sy=1.06), K(LAND_END, 'a1')],
    # 罐頭：見 PARTS（三罐拆開演），這裡是頭尾的整張
    'H3': drop('a3', 'a1', 0) + [K(DOWN, 'a12', dy=1, sx=1.18, sy=0.76), K(860, 'a13', dy=-4, bend=5, sx=0.96, sy=1.08), K(960, 'a13', bend=-6, sx=1.05, sy=0.93), K(1070, 'a12', dy=-2, bend=3, sy=1.04), K(1180, 'a14', bend=-1, sy=0.98), K(LAND_END, 'a1')],
    # 對講機：天線抽長甩來甩去，落地後來電，喇叭鼓起來、整台左右跳
    'H4': drop('a1', 'a1', 5) + [K(400, 'a1', dx=-2, dy=-12, rot=-18, **STRETCH), K(510, 'a1', dy=-17, rot=14), K(630, 'a1', dx=2, dy=-12, rot=-12), K(DOWN, 'a1', dy=1, sx=1.2, sy=0.74),
           *buzz(840, 1160, 7, ['a1'], dx=4, rot=13, dy=-3), K(1220, 'a1', sx=1.05, sy=0.95), K(LAND_END, 'a1')],
    # 信號彈：點火冒煙、衝上去炸開一團、落回底座
    'S': [K(0, 'a2', dy=2, sx=1.2, sy=0.7), K(90, 'a2', dx=1, dy=-2, sy=1.06), *buzz(160, 300, 4, ['a3', 'a4'], dx=2, dy=1, sx=1.16, sy=0.78), K(400, 'a6', dy=-15, sx=0.84, sy=1.24), K(490, 'a7', dy=-24, sx=0.9, sy=1.1), K(570, 'a9', dy=-25, rot=-8, sx=1.16, sy=1.16),
          K(660, 'a9', dy=-16, rot=7, sx=1.08, sy=1.08), K(DOWN, 'a10', dy=1, sx=1.16, sy=0.78), K(860, 'a11', dy=-5, rot=-4, sx=0.95, sy=1.1), K(960, 'a12', sx=1.08, sy=0.92), K(1070, 'i5', dy=-2, rot=3, sy=1.05), K(1180, 'i9', sy=0.98), K(LAND_END, 'a1')],
    # 汽水：翻一整圈，落地把自己搖噴了
    'L1': drop('a2', 'a1', -5) + [K(410, 'a7', dx=2, dy=-15, rot=-95), K(510, 'a7', dy=-22, rot=-210), K(620, 'a7', dx=-2, dy=-14, rot=-318), K(DOWN, 'a7', dy=1, rot=-360, sx=1.2, sy=0.72),
           K(850, 'a8', dy=-5, rot=-360, sx=0.9, sy=1.16), K(930, 'a9', dy=-5, rot=-354), K(1020, 'a10', rot=-364, **CROUCH), K(1110, 'a12', dy=-2, rot=-357), K(1200, 'a13', rot=-361, sx=1.03, sy=0.97), K(LAND_END, 'a1', rot=-360)],
    # 麥片：整盒拋上天，左一把、右一把接回來
    'L2': drop('a1', 'a1', 6) + [K(400, 'a1', dx=-1, dy=-13, rot=-10, **STRETCH), K(500, 'a1', dx=-3, dy=-18, rot=-16), K(620, 'a1', dx=3, dy=-12, rot=16), K(DOWN, 'a1', dy=1, sx=1.2, sy=0.74),
           K(860, 'a1', dx=-6, dy=-3, rot=-13), K(920, 'a1', dx=-5, rot=-9, sx=1.06, sy=0.9), K(995, 'a1', dx=5, dy=-2, rot=12), K(1060, 'a1', dx=3, rot=7, sx=1.08, sy=0.88), K(1160, 'a1', dy=-3, rot=-4, sy=1.05), K(LAND_END, 'a1')],
    # 電池：見 PARTS（兩顆拆開演）
    'L3': drop('a11', 'a1', 5) + [K(400, 'a10'), K(690, 'a10', sx=0.97, sy=1.04), K(DOWN, 'a9', dy=1, sx=1.14, sy=0.8), K(840, 'a8', dx=-3, dy=-4, rot=-9), K(900, 'a9', dx=3, dy=-4, rot=8), K(960, 'a7', dx=-2, dy=-2, rot=-6), K(1060, 'a10', dy=1, **CROUCH), K(1170, 'a11', dy=-3, rot=5, sy=1.05), K(LAND_END, 'a1')],
    # 膠帶：溜溜球，頭黏在地上、卷彈上天，落地把膠帶頭甩出去再捲回來
    'L4': drop('a2', 'a1', 4) + [K(400, 'a3', dy=-13, rot=-40, **STRETCH), K(480, 'a3', dy=-24, rot=-170), K(560, 'a3', dx=2, dy=-28, rot=-280), K(650, 'a3', dx=1, dy=-20, rot=-340), K(DOWN, 'a4', dy=1, rot=-360, **SPLAT),
           K(850, 'a6', dx=-4, dy=-4, rot=-376), K(950, 'a7', dx=-5, rot=-368), K(1040, 'a8', dx=4, rot=-348, sx=1.05, sy=0.94), K(1150, 'a10', dy=-2, rot=-364), K(LAND_END, 'a1', rot=-360)],
}
UP = [K(0, 'a1', sx=1.12, sy=0.68), K(110, 'a1', sy=1.05), K(230, 'a2', bend=-3, sx=1.1, sy=0.74), K(310, 'a2', bend=-4, sx=1.1, sy=0.72)]
LAND |= {
    # 警長：帽子彈飛、左輪在指頭上轉三圈，帽子扣回頭上、瞄準
    'SVSH': UP + [K(400, 'a1', bend=-5, sx=0.96, sy=1.16), K(500, 'a1', bend=5, sy=1.12), K(600, 'a1', bend=-4, sy=1.1), K(700, 'a1', bend=3, sy=1.02), K(DOWN, 'a5', bend=10, sx=1.04, sy=0.92),
                  K(880, 'a5', bend=5, sy=1.05), K(1010, 'i7', bend=-3, sy=1.02), K(1140, 'i10', bend=1, sy=0.98), K(LAND_END, 'a15')],
    # 啦啦隊：竄起來把砲扛高、仰頭大笑、甩馬尾
    'SVCH': UP + [K(400, 'a9', bend=6, sx=0.95, sy=1.24), K(500, 'a10', bend=-7, sy=1.2), K(600, 'a11', bend=5, sy=1.16), K(680, 'a12', bend=-4, sy=1.08), K(DOWN, 'a12', bend=3, sx=1.06, sy=0.86),
                  K(870, 'a11', bend=-5, sy=1.06), K(980, 'a13', bend=5, sy=0.97), K(1110, 'a14', bend=-2, sy=1.03), K(LAND_END, 'a15')],
    # 外送員：披薩盒拋上天翻一圈接住
    'SVCR': UP + [K(400, 'a1', bend=6, sx=0.96, sy=1.18), K(500, 'a1', bend=-5, sy=1.14), K(600, 'a1', bend=4, sy=1.12), K(700, 'a1', bend=-1, sy=1.04), K(DOWN, 'a1', bend=5, sx=1.05, sy=0.88),
                  K(880, 'a14', bend=-4, sy=1.06), K(1000, 'i4', bend=4), K(1130, 'i6', bend=-1, sy=1.02), K(LAND_END, 'a15')],
}
RISE = [K(0, 'l5', sx=1.16, sy=0.62), K(110, 'l6', bend=3, sy=0.92), K(230, 'l6', bend=5, sx=1.1, sy=0.66), K(310, 'l6', bend=6, sx=1.12, sy=0.62)]
LAND |= {
    # 殭屍：從格子底下竄起來往左撲，抓空，各有各的餘波
    'ZO': RISE + [K(400, 'i1', bend=3, sx=0.96, sy=1.16), K(500, 'i1', bend=-7, sy=1.12), K(620, 'i1', bend=-10, sy=1.06), K(720, 'i1', bend=-3, sy=0.96), K(DOWN, 'i1', bend=3, sx=1.08, sy=0.84),  # 頭彈飛翻一圈掉回脖子上，再咬兩口
                  K(860, 'i5', bend=-6, sy=1.1), K(940, 'i3', bend=-3, sy=0.9), K(1020, 'i5', bend=-6, sy=1.08), K(1110, 'l12', bend=3, sy=0.94), K(1210, 'l14', bend=-1, sy=1.02), K(LAND_END, 'l15')],
    'ZC': RISE + [K(410, 'i1', bend=-3, sx=0.96, sy=1.12), K(530, 'i1', bend=-6, sy=1.08), K(650, 'i1', bend=4, sy=1.06), K(DOWN, 'i1', bend=-3, sx=1.06, sy=0.88),  # 脖子拉得老長左右張望，縮回來搖頭
                  *buzz(850, 1130, 4, ['l12', 'i4'], bend=7, sy=1.03), K(1210, 'l14', sy=1.02), K(LAND_END, 'l15')],
    'ZJ': RISE + [K(400, 'i1', bend=4, sx=0.96, sy=1.22), K(480, 'i1', bend=-9, sy=1.18), K(600, 'i1', bend=-5, sy=1.16), K(700, 'i1', bend=-10, sy=1.1), K(DOWN, 'i1', bend=-3, sx=1.08, sy=0.84),  # 眼珠彈出來，落地跟著耳機點頭
                  K(840, 'i4', bend=4, sy=1.12), K(930, 'i3', bend=-5, sy=0.86), K(1020, 'i4', bend=4, sy=1.1), K(1110, 'i3', bend=-4, sy=0.9), K(1200, 'l14', sy=1.02), K(LAND_END, 'l15')],
}


def P(t, dx=0, dy=0, rot=0, sx=1, sy=1):
    return K(t, 'p', dx, dy, rot, sx, sy)


# 拆開演的物件：(起, 迄, [(來源畫格, 遮罩(x, y), 動作)…後面的畫在上面])。其他拆件演出在 zombie_symbol_parts.py
PARTS = {
    'H3': (330, 745, [  # 下面兩罐往兩邊蹦開，上面那罐翻一圈，掉回來疊好
        ('a11', lambda x, y: (y >= 32) & (x < 31), [P(330), P(440, -7, -11, -16), P(560, -8, -8, -8), P(660, -3, 1, 4, 1.06, 0.9), P(745, 0, 0)]),
        ('a11', lambda x, y: (y >= 32) & (x >= 31), [P(330), P(440, 7, -13, 16), P(560, 8, -9, 8), P(660, 3, 1, -4, 1.06, 0.9), P(745, 0, 0)]),
        ('a11', lambda x, y: y < 32, [P(330, 0, 6), P(440, 0, -12, 100), P(540, 0, -17, 220), P(640, 0, -8, 330), P(745, 0, 6, 360)]),
    ]),
}

IDLE = {
    'H1': [K(0, 'a1'), K(150, 'a1', dy=1, sx=1.06, sy=0.9), K(330, 'a1', dy=-5, rot=-14), K(600, 'a1', dy=-5, rot=-10), K(760, 'a1', dy=1, rot=7, sx=1.08, sy=0.88), K(870, 'a1', dy=-3, rot=-5), K(980, 'a1', rot=2), K(1200, 'a1')],
    'H2': [K(0, 'i1'), K(440, 'i1'), K(540, 'a3', dy=1, sx=1.1, sy=0.84), K(640, 'a4', dy=-5, rot=-6, sy=1.06), K(780, 'a4', dy=-4, rot=-3), K(900, 'a4', dy=-4, rot=5), K(990, 'a3', dy=1, sx=1.14, sy=0.8), K(1070, 'i11', dy=-3, sx=0.96, sy=1.06), K(1200, 'i12')],
    'H3': [K(0, 'a1'), K(120, 'a3', dy=1, sx=1.14, sy=0.8), K(210, 'a4', dy=-5), K(310, 'a5', sx=1.06, sy=0.94), K(430, 'a6', bend=-7), K(560, 'a8', bend=7), K(690, 'a7', bend=-8), K(820, 'a9', bend=7), K(930, 'a11', dy=-3), K(1010, 'a12', dy=1, sx=1.14, sy=0.82), K(1100, 'a13', dy=-3, sx=0.96, sy=1.06), K(1240, 'a1')],
    'H4': [K(0, 'a1'), K(120, 'a1', dy=1, sx=1.08, sy=0.9), K(240, 'a1', dy=-3, sy=1.05), *buzz(340, 940, 7, ['a1'], dx=2, rot=7), K(1020, 'a1', dy=1, sx=1.08, sy=0.9), K(1110, 'a1', dy=-2, sy=1.04), K(1200, 'a1')],
    'S': [K(0, 'i1'), K(140, 'i2', dx=-1, sx=1.08, sy=0.88), K(220, 'i3', dx=1, sx=1.1, sy=0.86), K(340, 'i5', dy=-7, rot=-7, sx=0.94, sy=1.12), K(500, 'i6', dy=-8, rot=7, sx=1.06, sy=1.08), K(640, 'i9', dy=-5, rot=-3), K(760, 'i10', sx=1.1, sy=0.87), K(900, 'i11', dy=-2, sy=1.05), K(1150, 'i12')],
    'L1': [K(0, 'i1'), K(150, 'i2', dx=-3, rot=-17), K(330, 'i5', dx=4, rot=18), K(500, 'i3', dx=-3, rot=-12), K(650, 'i5', dx=2, rot=8), K(760, 'i11', sx=1.1, sy=0.87), K(860, 'i10', dy=-5, sx=0.95, sy=1.08), K(980, 'i11', sx=1.05, sy=0.94), K(1150, 'i12')],
    'L2': [K(0, 'a1'), K(150, 'a1', dx=-2, rot=-10), K(280, 'a1', dy=1, sx=1.12, sy=0.82), K(360, 'a1', dy=-4, sx=0.94, sy=1.1), K(470, 'a1', sx=1.03, sy=0.97), K(690, 'a1', dy=1, sx=1.08, sy=0.88), K(760, 'a1', dy=-1, sx=1.03, sy=0.97), K(850, 'a1', dy=1, sx=1.1, sy=0.86), K(950, 'a1', dy=-3, rot=4, sy=1.05), K(1060, 'a1', rot=-2), K(1200, 'a1')],
    'L3': [K(0, 'a1'), K(1070, 'a11'), K(1140, 'a11', sx=1.05, sy=0.94), K(1220, 'a11', dy=-1, sy=1.03), K(1300, 'a1')],
    'L4': [K(0, 'i1'), K(160, 'i3', dx=-6, rot=-34), K(340, 'i3', dx=7, dy=-2, rot=38), K(520, 'i4', dx=-4, rot=-20), K(680, 'i5', dx=2, rot=10), K(800, 'i8', sx=1.08, sy=0.88), K(920, 'i10', dy=-3, sy=1.06), K(1120, 'i12')],
    'W': [K(0, 'i1'), K(160, 'i3', rot=-5), K(340, 'i5', rot=5, dy=-2, sy=1.04), K(520, 'i7', rot=-4), K(700, 'i10', dy=-2, sy=1.05), K(860, 'i11', sx=1.03, sy=0.94), K(1100, 'i12')],
}
for s in ('SVSH', 'SVCH', 'SVCR'):
    IDLE[s] = [K(0, 'i1'), K(180, 'i2', bend=-4, sy=0.95), K(380, 'i4', bend=5, sy=1.07), K(580, 'i6', bend=5, sy=1.05), K(780, 'i9', bend=-3, sy=0.96), K(980, 'i11', sy=1.03), K(1200, 'i12')]
IDLE |= {
    'ZO': [K(0, 'i1'), K(200, 'i1', bend=2, sy=0.97), K(480, 'i1', bend=-4, sy=1.04), K(700, 'i1', bend=-3, sy=1.02), K(800, 'i1', bend=3, sy=0.94), K(900, 'i1', bend=-1, sy=1.03), K(1020, 'i11', bend=1, sy=0.99), K(1180, 'i12')],
    'ZC': [K(0, 'i1'), K(160, 'i1', bend=2, sy=0.94), K(380, 'i1', bend=-4, sy=1.05), K(560, 'i1', bend=-4, sy=1.04), K(740, 'i1', bend=4, sy=1.05), K(900, 'i1', bend=3, sy=1.03), K(990, 'i1', bend=-2, sy=0.94), K(1090, 'i11', sy=1.02), K(1200, 'i12')],
    'ZJ': [K(0, 'i1'), K(140, 'i3', bend=5, sy=0.93), K(300, 'i1', bend=-3, sy=1.05), K(420, 'i1', bend=-7, sy=1.1), K(700, 'i1', bend=-6, sy=1.08), K(810, 'i1', bend=4, sy=0.93), K(900, 'i5', bend=-4, sy=1.05), K(990, 'i3', bend=4, sy=0.94), K(1080, 'i5', bend=-2, sy=1.03), K(1200, 'i12')],
}

TABLES = {'w': WIN, 'd': LAND, 'j': IDLE}


def epx(a):
    u = a.view(np.uint32)[..., 0]
    p = np.pad(u, 1)
    A, B, C, D = p[:-2, 1:-1], p[1:-1, 2:], p[1:-1, :-2], p[2:, 1:-1]
    h, w = u.shape
    o = np.zeros((h * 2, w * 2), np.uint32)
    o[::2, ::2] = np.where((C == A) & (C != D) & (A != B), A, u)
    o[::2, 1::2] = np.where((A == B) & (A != C) & (B != D), B, u)
    o[1::2, ::2] = np.where((D == C) & (D != B) & (C != A), C, u)
    o[1::2, 1::2] = np.where((B == D) & (B != A) & (D != C), D, u)
    return np.ascontiguousarray(o)[..., None].view(np.uint8).reshape(h * 2, w * 2, 4)


def clean(a):
    a = np.ascontiguousarray(a).copy()
    a[a[..., 3] == 0] = 0
    return a


class Art:
    """一張獎圖的全部關鍵格，共用底部支點"""

    def __init__(self, frames, rest):
        self.fr = {k: clean(v) for k, v in frames.items()}
        r = self.fr[rest]
        ys, xs = np.nonzero(r[..., 3])
        self.foot = ys.max() + 1 - r.shape[0] / 2
        self.mid = (ys.min() + ys.max() + 1) / 2 - r.shape[0] / 2
        self.cx = (xs.min() + xs.max() + 1) / 2 - r.shape[1] / 2
        self.tall = ys.max() + 1 - ys.min()

    @lru_cache(maxsize=64)
    def big(self, src):
        return epx(epx(epx(self.fr[src])))

    def draw(self, src, rot, sx, sy, bend, size=104):
        a = self.fr[src]
        h, w = a.shape[:2]
        c = size // 2
        if abs(rot % 360) < 0.6 and abs(sx - 1) < 0.008 and abs(sy - 1) < 0.008 and abs(bend) < 0.4:
            o = np.zeros((size, size, 4), np.uint8)
            o[c - h // 2:c - h // 2 + h, c - w // 2:c - w // 2 + w] = a
            return o
        y, x = np.mgrid[0:size, 0:size] + 0.5
        x, y = x - c - self.cx, y - c - self.mid
        r = np.deg2rad(rot)
        x, y = x * np.cos(r) + y * np.sin(r), -x * np.sin(r) + y * np.cos(r)
        f = self.foot - self.mid
        y = f + (y - f) / sy
        up = np.clip((f - y) / self.tall, 0, 1.4)
        x = (x - bend * up ** 1.6) / sx
        b = self.big(src)
        ix, iy = np.floor((x + self.cx + w / 2) * 8).astype(int), np.floor((y + self.mid + h / 2) * 8).astype(int)
        ok = (ix >= 0) & (iy >= 0) & (ix < w * 8) & (iy < h * 8)
        o = np.zeros((size, size, 4), np.uint8)
        o[ok] = b[iy[ok], ix[ok]]
        return o


def sample(keys, T=None):
    """關鍵姿勢之間用單調三次內插（PCHIP）：順、不過衝；關鍵格取最近的那張"""
    t = np.array([k['t'] for k in keys], float)
    if T is None:
        T = np.linspace(0, t[-1], int(round(t[-1] / STEP)) + 1)
    cols = {}
    h = np.diff(t)
    for c in ('dx', 'dy', 'rot', 'sx', 'sy', 'bend'):
        v = np.array([k[c] for k in keys], float)
        d = np.diff(v) / h
        m = np.zeros(len(v))
        for i in range(1, len(v) - 1):
            if d[i - 1] * d[i] > 0:
                w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
                m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
        i = np.clip(np.searchsorted(t, T, 'right') - 1, 0, len(t) - 2)
        u = (T - t[i]) / h[i]
        cols[c] = (2 * u**3 - 3 * u**2 + 1) * v[i] + (u**3 - 2 * u**2 + u) * h[i] * m[i] + (3 * u**2 - 2 * u**3) * v[i + 1] + (u**3 - u**2) * h[i] * m[i + 1]
    out = []
    for j, x in enumerate(T):
        src = keys[int(np.argmin(abs(t - x)))]['src']
        out.append((src, {c: float(cols[c][j]) for c in cols}))
    return out


def despeck(o):
    """取樣後掉出來的孤立單點拿掉（原圖的散落小物都大於 1 點）"""
    a = np.pad(o[..., 3] > 0, 1)
    n = sum(a[1 + j:a.shape[0] - 1 + j, 1 + i:a.shape[1] - 1 + i].astype(int) for j in (-1, 0, 1) for i in (-1, 0, 1)) - 1
    o[(o[..., 3] > 0) & (n == 0)] = 0
    return o


def part(a, mask):
    """從一張畫格切出一個部件，切口補上外框"""
    a = clean(a)
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    o = np.where(mask(x, y)[..., None], a, 0).astype(np.uint8)
    solid = o[..., 3] > 0
    ink = min(map(tuple, a[a[..., 3] > 0][:, :3].tolist()), key=sum)
    p = np.pad(solid & (o[..., :3].astype(int).sum(-1) > sum(ink) + 60), 1)
    edge = ~solid & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
    o[edge] = (*ink, 255)
    return o


def apart(frames, spec, n):
    """PARTS 的畫格：{第幾張: 104 點畫布}；位移直接畫進點格"""
    t0, t1, layers = spec
    T = [i * LAND_END / (n - 1) for i in range(n)]
    at = [i for i, t in enumerate(T) if t0 <= t <= t1]
    out = {i: np.zeros((136, 136, 4), np.uint8) for i in at}
    for src, mask, keys in layers:
        art = Art({'p': part(frames[src], mask)}, 'p')
        for i, (_, p) in zip(at, sample(keys, np.array([T[i] for i in at]))):
            g = np.roll(art.draw('p', p['rot'], p['sx'], p['sy'], 0, 136), (round(p['dy']), round(p['dx'])), (0, 1))
            on = g[..., 3] > 0
            out[i][on] = g[on]
    return out


def build(frames_of, only=None):
    """frames_of(名字) → {'a1': 圖, 'i1': …}。回傳 (圖集用 [(鍵, 圖, 錨點)], 動作表)"""
    atlas, table = [], {}
    names = sorted({n for t in TABLES.values() for n in t})
    for name in names:
        if only and only[0] != name:
            continue
        rest = 'l1' if name[0] == 'Z' else 'i1' if name == 'W' else 'a1'
        art, rig = Art(frames_of(name), rest), zp.Rig(name, frames_of(name), rest)
        seen = {}
        for tag, tab in TABLES.items():
            if name not in tab or only and only[1] != tag:
                continue
            rows = []
            poses = sample(tab[name])
            split = apart(frames_of(name), PARTS[name], len(poses)) if tag == 'd' and name in PARTS else {}
            T = np.linspace(0, tab[name][-1]['t'], len(poses))
            acted = zp.frames(rig, tag, tab[name], T, sample)
            for i, (src, p) in enumerate(poses):
                lift = None
                if i in acted:
                    o, dx, dy, lift = acted[i]
                    o, p = despeck(o), {**p, 'dx': dx, 'dy': dy}
                elif i in split:
                    o, p = despeck(split[i]), {**p, 'dx': 0, 'dy': 0}
                else:
                    o = despeck(art.draw(src, p['rot'], p['sx'], p['sy'], p['bend']))
                ys, xs = np.nonzero(o[..., 3])
                y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
                assert y0 > 0 and x0 > 0 and y1 < o.shape[0] and x1 < o.shape[1], (name, tag, src)
                g = np.ascontiguousarray(o[y0:y1, x0:x1])
                c = o.shape[0] // 2
                sig = (g.tobytes(), g.shape, c - x0, c - y0)
                if sig not in seen:
                    seen[sig] = f'zs{name}m{len(seen) + 1}'
                    atlas.append((seen[sig], g, (c - x0, c - y0)))
                rows.append((seen[sig], int(x1 - x0), int(y1 - y0), int(c - x0), int(c - y0), round(p['dx'], 1), round(p['dy'], 1)) + ((lift,) if lift is not None else ()))  # 第 8 欄只有走位已畫進畫格的才有
            table[f'{name}_{tag}'] = rows
    return atlas, table


def sheet(atlas, table, out):
    img = {k: a for k, a, _ in atlas}
    out.mkdir(parents=True, exist_ok=True)
    for tag in TABLES:
        names = [n for n in table if n.endswith('_' + tag)]
        for part in range(0, len(names), 5):
            row = names[part:part + 5]
            cols = max(len(table[n]) for n in row)
            step = 2 if cols > 24 else 1
            n_c = (cols + step - 1) // step
            cw, ch = 84, 92
            s = Image.new('RGB', (n_c * cw, len(row) * ch), (58, 42, 70))
            for j, n in enumerate(row):
                for i, (k, w, h, ax, ay, dx, dy, *_) in enumerate(table[n][::step]):
                    s.paste((92, 70, 110), (i * cw + 10, j * ch + 30, i * cw + 74, j * ch + 78))
                    g = Image.fromarray(img[k])
                    s.paste(g, (i * cw + 42 - ax + round(dx), j * ch + 54 - ay + round(dy)), g)
            s.save(out / f'{tag}{part // 5}.png')


if __name__ == '__main__':
    import build_zombie_game as g
    at, tb = build(g.act_frames)
    px = sum(a.shape[0] * a.shape[1] for _, a, _ in at)
    print(len(at), '張', round(px * 4 / 1e6, 1), 'MB', {k: len(v) for k, v in list(tb.items())[:4]})
    sheet(at, tb, Path(sys.argv[1]))
