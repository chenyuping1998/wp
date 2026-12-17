# Jade Teahouse symbol acts (2026-11-23). Exec'd by render_acts.py AFTER acts_putt_saucer.py, whose helpers it uses
# (ps_stage, ps_pop, ps_deform, ell, InkBalls, spring, home, IDLE_DEP, IDLE_SCL, IDLE_FRAMES).
#
# Same brief as Putt/Saucer (Stake: "Static symbols"): each high symbol does ONE thing of its own with a physical
# consequence and a secondary reaction, as cards of the game's own painting lifting off the paper card:
#   h1 teapot     the lid rattles up on the steam, the pot tips and pours a stream of tea from the spout
#   h2 gaiwan     the lid lifts and slides, steam rolls out, the lid drops back with a rattle
#   h3 steamer    the bamboo lid flaps open and claps shut, steam billows, the buns bounce
#   h4 tea tray   the three cups hop in turn, a wave across the tray, each steaming
#   w  medallion  the golden monkey medallion flips over like a coin (its edge seen as it turns)
#   s  lantern    swings on its hook, the tassel a beat behind, the light inside flares
# Idles (24 frames): the same thing a size smaller, plus the small hop every idle has (also the stop reaction).
JADE_STEAM = ((0.99, 0.98, 0.95), (0.86, 0.86, 0.84))
JADE_TEA = ((0.93, 0.66, 0.2), (0.74, 0.42, 0.1))


def steam_puffs(f, t0, origin, n=4, spread=10, rise=70, life=14, r=0.05, drift=6):
    """soft puffs rising from a point (grid coords), each a little later and to the side"""
    out = []
    for k in range(n):
        u = (f - t0 - k * 1.6) / life
        if 0 < u < 1:
            x = origin[0] + (k - (n - 1) / 2) * spread + drift * math.sin(u * 5 + k)
            y = origin[1] - rise * u
            p = P(x, y)
            out.append((p[0], p[1], r * math.sin(math.pi * u) ** 0.6 * (1 + 0.6 * u)))
    return out


# ── THE 2D-SPINE LAYER (2026-11-23 third pass, user: 獎圖動態要做出 2D Spine 的那種效果；停輪沒得分也擺動大一點) ──
# A Spine artist animates a symbol as a soft body on a bone chain: planted at its base, it squashes, stretches and
# sways, the top a few frames behind the bottom (follow-through), so it reads as rubbery and alive rather than a
# card tilting in 3D. Every Jade act now runs its painting through that chain AFTER its own part moves (lid, cups,
# tassel...): weight u = 0 at the base to 1 at the top, bend = angle(t - lag*u) * u^1.3 about the base, squash about
# the base with volume kept. A hanging thing (the lantern) is the same chain upside down, from its hook.
#   win   anticipation squash -> stretch up -> a damped sway, three swings, home at f36
#   idle  (also every symbol's reaction when its reel stops, win or not) a landing squash, a rebound stretch and a
#         big damped sway — 8 degrees at the top — settling by f21
JELLY_WIN = dict(bend=[(0, 0), (3, 2), (6, -5), (10, 9), (14, -7), (18, 5), (22, -3.5), (26, 2), (30, -0.8), (36, 0)],
                 sq=[(0, 1), (3, 0.9), (6, 1.1), (10, 0.96), (14, 1.04), (18, 0.98), (22, 1.015), (27, 1.0), (36, 1)], lag=3.0)
JELLY_IDLE = dict(bend=[(0, 0), (2, 0), (5, 6), (9, -8), (13, 6), (17, -3.5), (20, 1.5), (22, -0.4), (24, 0)],
                  sq=[(0, 1), (2, 0.86), (5, 1.09), (8, 0.96), (11, 1.03), (14, 0.99), (17, 1.0), (24, 1)], lag=2.5)
JELLY_SIDE = {}
# 2026-11-23 fourth pass (user: 獎圖動作再大一點): the chain's sway x1.6, its squash/stretch x1.35, every act's own
# part moves (lid, cups, buns, tassel) x1.3. The idle frames are rendered 1.5 cards wide like the wins
# (build_putt_saucer_acts.py idle_view) so the bigger sway is never cut at the frame's edge.
JELLY_BEND_GAIN, JELLY_SQ_GAIN, PART_GAIN = 1.6, 1.35, 1.3


def jelly_xy(f, x0, y0, x, y, J, side, k, hang):
    base, top, cx = (20.0, 236.0, 128.0) if hang else (236.0, 20.0, 128.0)
    u = max(0.0, min(1.0, (base - y0) / (base - top)))
    a = R(track(f - J['lag'] * u, J['bend'])) * side * k * JELLY_BEND_GAIN * u ** 1.3
    sy = 1 + (track(f - 0.5 * J['lag'] * u, J['sq']) - 1) * k * JELLY_SQ_GAIN
    sx = 1 / math.sqrt(sy)
    ux, uy = (x - cx) * (1 + (sx - 1) * u), (y - base) * sy
    return cx + ux * math.cos(a) + uy * math.sin(a), base - ux * math.sin(a) + uy * math.cos(a)


def jd_deform(S, f, idle, ops, k=1.0, hang=False):
    """ps_deform's part moves, then the 2D-spine chain over the whole painting"""
    J = JELLY_IDLE if idle else JELLY_WIN
    side = JELLY_SIDE.setdefault(S['src'], 1 if len(JELLY_SIDE) % 2 == 0 else -1)
    sub = S['subject']; rest = S['rest']
    for i, v in enumerate(sub.data.vertices):
        x0, y0 = (rest[i * 3] + 1) * 128, (1 - rest[i * 3 + 1]) * 128
        x, y = x0, y0
        for (wf, piv, ang, dx, dy, sx, sy) in ops:
            kk = wf(x0, y0)
            if kk <= 1e-4: continue
            g = PART_GAIN
            a = R(ang) * kk * g
            ux, uy = (x - piv[0]) * (1 + (sx - 1) * kk * g), (y - piv[1]) * (1 + (sy - 1) * kk * g)
            x = piv[0] + ux * math.cos(a) + uy * math.sin(a) + dx * kk * g
            y = piv[1] - ux * math.sin(a) + uy * math.cos(a) + dy * kk * g
        x, y = jelly_xy(f, x0, y0, x, y, J, side, k, hang)
        v.co.x, v.co.y = x / 128 - 1, 1 - y / 128
    sub.data.update()


def jade_h1(idle=False):
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('h1', sub=48)
    lid = lambda x, y: ell(100, 52, 40, 28, 0.4)(x, y) * (1 - smooth((y - 82) / 8))
    steam = InkBalls(S['holder'], *JADE_STEAM, 0.03, 0.2, 0.72, ink=False)
    if not idle: tea = InkBalls(S['holder'], *JADE_TEA, 0.035, 0.8)
    for f in range(n):
        if idle:
            ps_pop(S, f, IDLE_DEP, IDLE_SCL)
            lift = 5 * (window(f, 4, 8, 1) + window(f, 10, 14, 1))
            jd_deform(S, f, idle, [(lid, (100, 80), 2 * math.sin(f * 1.9) * window(f, 3, 15, 2), 0, -lift, 1, 1)])
            steam.set(steam_puffs(f, 3, (24, 92), 3, 4, 50, 14, 0.035, 4))
            shoot('h1_idle', f); continue
        tip = [(0, 0), (4, -3), (10, 16), (20, 17), (26, -2), (31, 1), (36, 0)]
        ps_pop(S, f, rz=tip)
        # the lid jumps on the steam (f5-8), rattles while it pours, clinks home at f26
        lift = 14 * window(f, 4, 8, 1) + 4 * abs(math.sin(f * 2.3)) * window(f, 10, 22, 2) + 8 * window(f, 24, 27, 0.8)
        jd_deform(S, f, idle, [(lid, (100, 80), 6 * math.sin(f * 1.7) * window(f, 4, 26, 2), 0, -lift, 1, 1)])
        st = steam_puffs(f, 4, (100, 40), 4, 12, 80, 14, 0.055) + steam_puffs(f, 24, (100, 40), 3, 10, 60, 12, 0.045)
        steam.set(st)
        # the pour: a stream of tea from the spout tip, falling off the tile
        a = math.radians(track(f, tip) * ROT_GAIN)
        tipx, tipy = P(22, 100)[0], P(22, 100)[1]
        sx, sy = tipx * math.cos(a) - tipy * math.sin(a), tipx * math.sin(a) + tipy * math.cos(a)
        drops = []
        for k in range(18):
            e = 10 + k * 0.6
            age = (f - e) / 24
            if 0 <= age < 0.6 and e < 21:
                dy_ = sy - 0.5 * 9 * age * age - 0.1 * age
                # the stream thins away before the frame's bottom edge (card units: the frame ends near -1.1 in the lifted holder), so it is
                # never cut off in a straight line over the cell below
                drops.append((sx - 0.5 * age, dy_, 0.045 * (1 - age / 0.6) ** 0.4 * smooth((dy_ + 1.05) / 0.35)))
        tea.set(drops)
        shoot('h1', f)


def jade_h2(idle=False):
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('h2', sub=48)
    lid = lambda x, y: ell(128, 66, 62, 26, 0.35)(x, y) * (1 - smooth((y - 92) / 6))
    steam = InkBalls(S['holder'], *JADE_STEAM, 0.03, 0.2, 0.72, ink=False)
    for f in range(n):
        if idle:
            ps_pop(S, f, IDLE_DEP, IDLE_SCL)
            lift = 6 * window(f, 4, 11, 1.5)
            jd_deform(S, f, idle, [(lid, (128, 92), -3 * window(f, 4, 11, 1.5), 3 * window(f, 4, 11, 1.5), -lift, 1, 1)])
            steam.set(steam_puffs(f, 6, (150, 90), 2, 14, 45, 12, 0.04))
            shoot('h2_idle', f); continue
        ps_pop(S, f, tx=[(0, 0), (10, 5), (16, -2), (23, 3), (36, 0)])
        # up and aside (f6-12), held while the steam rolls out, dropped back (f18) and rattling, a smaller second lift
        lift = track(f, [(0, 0), (4, 2), (10, -22), (15, -20), (18, 1), (20, -3), (22, 0), (25, -9), (28, 0), (36, 0)])
        slide = track(f, [(0, 0), (10, 10), (15, 12), (18, 0), (25, 4), (28, 0), (36, 0)])
        rot = track(f, [(0, 0), (10, -9), (15, -7), (18, 2), (20, -1.5), (22, 0), (25, -4), (28, 0), (36, 0)])
        jd_deform(S, f, idle, [(lid, (128, 92), rot, slide, lift, 1, 1)])
        steam.set(steam_puffs(f, 9, (128, 92), 5, 16, 85, 15, 0.06) + steam_puffs(f, 24, (128, 92), 3, 14, 55, 12, 0.045))
        shoot('h2', f)


def jade_h3(idle=False):
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('h3', sub=48)
    lid = lambda x, y: ell(180, 78, 46, 56, 0.35)(x, y) * smooth((x - 140) / 10)
    buns = lambda x, y: ell(100, 118, 54, 30, 0.45)(x, y)
    steam = InkBalls(S['holder'], *JADE_STEAM, 0.03, 0.2, 0.74, ink=False)
    for f in range(n):
        if idle:
            ps_pop(S, f, IDLE_DEP, IDLE_SCL)
            flap = -6 * window(f, 4, 10, 1.5)
            jd_deform(S, f, idle, [(lid, (148, 128), flap, 0, 0, 1, 1), (buns, (100, 140), 0, 0, -4 * window(f, 7, 13, 1.5), 1.03, 0.97)])
            steam.set(steam_puffs(f, 5, (105, 100), 3, 18, 55, 13, 0.045))
            shoot('h3_idle', f); continue
        ps_pop(S, f)
        # the lid flaps open (f4-9), claps shut on the buns (f13), a second smaller flap (f22-26)
        flap = track(f, [(0, 0), (4, 3), (9, -16), (12, 2), (13.5, -2), (15, 0), (22, -8), (25, 1), (27, 0), (36, 0)])
        bounce = track(f, [(0, 0), (8, 0), (11, -14), (14, 0), (16, -5), (18, 0), (25, -7), (28, 0), (36, 0)])
        sq = 0.06 * (window(f, 13, 15, 0.8) + window(f, 17.5, 19, 0.8))
        jd_deform(S, f, idle, [(lid, (148, 128), flap, 0, 0, 1, 1), (buns, (100, 140), 0, 0, bounce, 1 + sq, 1 - sq * 1.2)])
        steam.set(steam_puffs(f, 8, (105, 100), 6, 20, 95, 15, 0.065) + steam_puffs(f, 22, (110, 100), 3, 18, 60, 12, 0.05))
        shoot('h3', f)


def jade_h4(idle=False):
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('h4', sub=48)
    cups = [((60, 100), 26), ((116, 92), 26), ((172, 100), 26)]
    steam = InkBalls(S['holder'], *JADE_STEAM, 0.03, 0.2, 0.7, ink=False)
    for f in range(n):
        if idle:
            ps_pop(S, f, IDLE_DEP, IDLE_SCL)
            ops = []
            for i, ((cx, cy), r) in enumerate(cups):
                h = 5 * window(f, 4 + 3 * i, 9 + 3 * i, 1.2)
                ops.append((ell(cx, cy, r + 4, r - 4, 0.4), (cx, cy + 18), 2 * h * (1 if i % 2 else -1) / 5, 0, -h, 1, 1))
            jd_deform(S, f, idle, ops)
            st = []
            for i, ((cx, cy), r) in enumerate(cups): st += steam_puffs(f, 3 + 4 * i, (cx, cy - 12), 1, 0, 40, 12, 0.03)
            steam.set(st)
            shoot('h4_idle', f); continue
        ps_pop(S, f, rz=[(0, 0), (6, -3), (12, 3), (18, -2), (24, 1.5), (30, 0), (36, 0)])
        ops = []
        st = []
        for i, ((cx, cy), r) in enumerate(cups):
            t0 = 6 + 3.5 * i
            h = 16 * window(f, t0, t0 + 6, 1.4) + 7 * window(f, t0 + 13, t0 + 17, 1.2)
            tilt = 7 * math.sin((f - t0) * 0.9) * window(f, t0, t0 + 10, 2) * (1 if i % 2 else -1)
            ops.append((ell(cx, cy, r + 4, r - 4, 0.4), (cx, cy + 18), tilt, 0, -h, 1 + 0.04 * window(f, t0 + 6, t0 + 8, 0.6), 1 - 0.06 * window(f, t0 + 6, t0 + 8, 0.6)))
            st += steam_puffs(f, t0 + 2, (cx, cy - 14), 2, 8, 55, 13, 0.035)
        jd_deform(S, f, idle, ops)
        steam.set(st)
        shoot('h4', f)


def jade_w(idle=False):
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('w', sub=24)
    edge = []
    if not idle:
        for k in range(1, 7):
            o = art(f'edge{k}', S['src'], -0.01 * k, tint=(0.55 - 0.03 * k, 0.4 - 0.03 * k, 0.12)); o.parent = S['holder']; opacity(o, 0.0); edge.append(o)
    for f in range(n):
        if idle:
            ps_pop(S, f, IDLE_DEP, IDLE_SCL, ty=[(0, 0), (6, 9), (14, -6), (20, 2), (24, 0)])
            brightness(S['subject'], 1 + 0.12 * window(f, 6, 12, 2))
            jd_deform(S, f, idle, [], k=0.6)
            shoot('w_idle', f); continue
        ps_pop(S, f, depth=[(0, 0), (4, -0.03), (10, 0.3), (24, 0.36), (30, 0.05), (36, 0)], scale=[(0, 1), (4, 0.96), (10, 1.1), (24, 1.12), (30, 1.0), (36, 1)])
        spin = track(f, [(0, 0), (8, 0), (10, -12), (22, 372), (25, 356), (28, 361), (31, 360), (36, 360)])
        S['holder'].rotation_euler = (0, R(spin), 0)
        c = math.cos(R(spin)); away = -1 if c >= 0 else 1
        for k, o in enumerate(edge, 1):
            o.location.z = away * 0.01 * k
            opacity(o, 1.0 if abs(c) < 0.5 else 0.0)
        S['shadow'].scale = (S['shadow'].scale.x * max(0.1, abs(c)), S['shadow'].scale.y, 1)
        # the gold catches the light as it comes round to face the player
        brightness(S['subject'], 1 + 0.35 * window(f, 21, 26, 1.5) * max(0, c))
        jd_deform(S, f, idle, [], k=0.45)
        shoot('w', f)


def jade_s(idle=False):
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage('s', sub=48)
    tassel = lambda x, y: ell(128, 205, 22, 34, 0.5)(x, y) * smooth((y - 176) / 8)
    for f in range(n):
        if idle:
            ps_pop(S, f, IDLE_DEP, IDLE_SCL)
            sw = 4 * math.sin(TAU * f / 24) * home(f, n, 6)
            jd_deform(S, f, idle, [(lambda x, y: 1.0, (128, 20), sw, 0, 0, 1, 1), (tassel, (128, 178), -1.6 * sw, 0, 0, 1, 1)], hang=True)
            brightness(S['subject'], 1 + 0.1 * window(f, 6, 14, 3))
            shoot('s_idle', f); continue
        ps_pop(S, f, depth=[(0, 0), (4, -0.02), (10, 0.25), (16, 0.08), (23, 0.16), (30, 0.03), (36, 0)])
        sw = track(f, [(0, 0), (4, -4), (10, 13), (16, -10), (22, 7), (27, -4), (31, 1.5), (36, 0)])
        tas = track(f, [(0, 0), (5, 3), (11, -18), (17, 15), (23, -10), (28, 6), (32, -2), (36, 0)])
        jd_deform(S, f, idle, [(lambda x, y: 1.0, (128, 20), sw, 0, 0, 1, 1), (tassel, (128, 178), tas, 0, 0, 1, 1)], hang=True)
        # the candle inside flares on each beat
        brightness(S['subject'], 1 + 0.3 * window(f, 9, 13, 1.5) + 0.2 * window(f, 21, 25, 1.5))
        shoot('s', f)


JADE_INK = ((0.17, 0.15, 0.14), (0.06, 0.05, 0.05))


def ink_drops(f, f0, x0, y0, n, seed, floor, life=11, r=0.026, power=1.0):
    """calligraphy ink flicked off a landing: n drops leave (x0, y0) (grid px) at frame f0, arc out and fall back to
    `floor`, where they flatten into a spot and dry away"""
    rng = random.Random(seed)
    out = []
    for k in range(n):
        side = -1 if k % 2 else 1
        vx = side * rng.uniform(2.2, 5.0) * power
        vy = -rng.uniform(4.5, 8.0) * power
        t = f - f0 - k * 0.35
        if t <= 0 or t > life + 6: continue
        x = x0 + side * rng.uniform(4, 22) + vx * t
        y = y0 + vy * t + 0.62 * t * t
        rr = r * rng.uniform(0.7, 1.15)
        if y >= floor:      # landed: a flat spot that dries
            y = floor; rr *= 1.25 * max(0.0, 1 - (t - (life - 2)) / 8)
        p = P(x, y)
        if rr > 0.004: out.append((p[0], p[1], rr))
    return out


def jade_low(name, idle=False):
    """A royal (A K Q J 10) is a letter typeset on a blank plate. The letter is the wood-block of a seal: the plate
    takes the press, the letter springs off it toward the player and turns once on its long axis (stacked copies give
    the block its carved edge as it turns), it comes down on the plate with a squash and flicks ink from under it,
    one smaller hop with a tilt, home. Idle: a press and a small tilted hop."""
    n = IDLE_FRAMES if idle else FRAMES
    S = ps_stage(name, find(SRC, f'{name}_letter'), sub=24)
    plate = art('plate', find(SRC, name), -0.02); plate.parent = S['tile']   # well behind: the press never sinks the letter into it
    letter, holder, sh = S['subject'], S['holder'], S['shadow']
    seed = sum(map(ord, name))
    if idle:
        tilt = [(0, 0), (3, 2), (8, -6 if seed % 2 else 6), (13, 3), (17, -1.5), (21, 0), (24, 0)]
        for f in range(n):
            ps_pop(S, f, [(t, max(0.0, d)) for t, d in IDLE_DEP], IDLE_SCL, rz=tilt)   # never sunk behind its plate
            jd_deform(S, f, True, [], k=1.0)
            shoot(f'{name}_idle', f)
        return
    edge = []
    for k in range(1, 7):
        o = art(f'edge{k}', S['src'], -0.011 * k, tint=(0.36 - 0.035 * k, 0.24 - 0.025 * k, 0.14 - 0.015 * k))
        o.parent = holder; opacity(o, 0.0); edge.append(o)
    drops = InkBalls(S['tile'], *JADE_INK, 0.02, 0.35, ink=False)
    for f in range(n):
        # never below the card (the press is in the squash), so the letter is never hidden behind its plate
        depth = track(f, [(0, 0), (4, 0), (11, 0.62), (17, 0.0), (19, 0.0), (25, 0.24), (30, 0.02), (33, 0.0), (36, 0)])
        swell = track(f, [(0, 1), (4, 0.96), (11, 1.16), (17, 1.0), (25, 1.06), (31, 1.0), (36, 1)])
        spin = track(f, [(0, 0), (4, -10), (11, 196), (16, 356), (18, 362), (21, 360), (36, 360)])
        sx = track(f, [(0, 1), (4, 1.1), (8, 0.92), (16, 1.0), (18, 1.16), (21, 0.95), (24, 1.0), (30, 1.03), (33, 0.98), (36, 1)])
        sy = track(f, [(0, 1), (4, 0.86), (8, 1.12), (16, 1.0), (18, 0.84), (21, 1.06), (24, 1.0), (30, 0.98), (33, 1.02), (36, 1)])
        tip = track(f, [(0, 0), (4, 2), (11, -5), (17, 0), (22, 4 if seed % 2 else -4), (27, -2 if seed % 2 else 2), (31, 0.6), (36, 0)])
        S['tile'].rotation_euler = (R(tip) * 0.25, R(-tip) * 0.2, 0)
        holder.location = (0, 0, max(0.0, depth)); holder.rotation_euler = (0, R(spin), R(tip) * 1.2); holder.scale = (sx * swell, sy * swell, 1)
        c = math.cos(R(spin)); away = -1 if c >= 0 else 1
        for k, o in enumerate(edge, 1):
            o.location.z = away * 0.011 * k
            opacity(o, 1.0 if abs(c) < 0.55 else 0.0)
        up = max(0.0, depth)
        sh.location = (0.1 * up, -0.14 * up, 0.001); ss = 1 + 0.12 * up; sh.scale = (ss * max(0.15, abs(c)), ss, 1)
        opacity(sh, 0.32 * smooth(up / 0.2))
        # the block comes down at f17: ink flicks out from under it and spots the plate
        dry = home(f, n, 5)
        jd_deform(S, f, False, [], k=0.8)
        drops.set([(x, y, r * dry) for x, y, r in ink_drops(f, 16.5, 128, 186, 7, seed, 214, power=1.0) + ink_drops(f, 25.5, 128, 186, 3, seed + 7, 212, life=6, power=0.55) if r * dry > 0.004])
        shoot(name, f)


JADE_ACTS = {'h1': jade_h1, 'h2': jade_h2, 'h3': jade_h3, 'h4': jade_h4, 'w': jade_w, 's': jade_s,
             **{n: (lambda n=n, idle=False: jade_low(n, idle)) for n in ('l1', 'l2', 'l3', 'l4', 'l5')}}
JADE_IDLE = {k: (lambda fn=fn: fn(idle=True)) for k, fn in JADE_ACTS.items()}
