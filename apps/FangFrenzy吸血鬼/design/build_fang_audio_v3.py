"""Fang Frenzy audio v3 (2026-11-28): every cue arranged from real recordings only.

Why: v2 left the reel stops, scatters, spin, small wins, roll-up and tension on the Mummy's own finished files
(darbuka hits) and made the rest with oscillators. Reviewers hear the three sibling games and flag "AI sound".
v3 replaces all of it with one gothic palette, nothing synthesised:
  VCSL / VSCO-2-CE (CC0)  harpsichord, bowed psaltery (bow + pluck), violin arco + pizz, contrabass pizz, harp,
                          hand chimes (pitched down = the castle bell), finger cymbal, timpani, F horn, bass drum
  OGA 75 CC0 hits         wood (coffin lid), metal (chains, gates), glass (the goblet)
  Lumina (OGAL-1.0)       thunder, howling wind, coffin creak, chains, wing flaps, reveals, chime
Music is a D-minor 6/8 (i VI iv V), unlike Gallery Night's 3/4 harpsichord waltz.
The Count's "voice" cues are foley stingers (cape, wings, pizzicato laugh), not a synthetic voice.

    python design/build_fang_audio_v3.py        (needs numpy, scipy, soundfile, imageio_ffmpeg)

Writes static/assets/audio/fang3/*.ogg, design/source/fang_audio_v3/{SOURCES,LICENSES,manifest}.json.
"""
from pathlib import Path
import json, shutil, hashlib, subprocess, math, sys
import numpy as np
from scipy import signal
import soundfile as sf
import imageio_ffmpeg

SR = 44100
FF = imageio_ffmpeg.get_ffmpeg_exe()
APP = Path(__file__).resolve().parents[1]
LIB = APP.parents[1] / 'library/sounds'
SRC = APP / 'design/source/fang_audio_v3'
RAW = SRC / 'raw'
OUT = APP / 'static/assets/audio/fang3'
MASTERS = SRC / 'masters'

# key: (path under library/sounds, midi of the recorded note or None)
INSTR = {
    'harpsi': ('cc0-raw/VCSL/Harpsi2_Normal_C4_rr1_Main.wav', 60),
    'bow': ('cc0-raw/VCSL/BowedPsaltery_C4_Main_LongBow_rr1.wav', 60),
    'pluck': ('cc0-raw/VCSL/BowedPsaltery_C4_Main_Pluck_rr1.wav', 60),
    'violin': ('cc0-raw/VSCO-2-CE/LLVln_ArcoVib_C4_p.wav', 60),
    'vpizz': ('cc0-raw/VSCO-2-CE/LLVln_Pizz_C4_p_RR1.wav', 60),
    'bass': ('cc0-raw/VSCO-2-CE/BKCtbss_Pizz_A1_v1_rr1.wav', 33),
    'harp': ('cc0-raw/VCSL/KSHarp_D4_mf1.wav', 62),
    'chime': ('cc0-raw/VCSL/sus_C4_r01_main.wav', 60),
    'fcymb': ('cc0-raw/VCSL/Fing_Cymb.wav', None),
    'timp': ('cc0-raw/VCSL/Timpani1_Hit_v3_rr3_Sum.wav', 45),
    'horn': ('cc0-raw/VSCO-2-CE/MOHorn_sus_C3_v1_1.wav', 48),
    'bdrum': ('cc0-raw/VCSL/BDrumNew_hit_v5_rr1_Sum.wav', None),
    'wood1': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_wood_hit_01.ogg', None),
    'wood2': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_wood_hit_02.ogg', None),
    'wood3': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_wood_hit_03.ogg', None),
    'metal1': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_metal_hit_01.ogg', None),
    'metal2': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_metal_hit_03.ogg', None),
    'glass1': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_glass_hit_01.ogg', None),
    'glass2': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_glass_hit_02.ogg', None),
    # Kenney (CC0), 2026-11-29: symbol-act foley, the Count's cape, chips on the bet buttons
    'kwoodh': ('kenney/impact-sounds/Audio/impactWood_heavy_002.ogg', None),
    'kwoodl': ('kenney/impact-sounds/Audio/impactWood_light_001.ogg', None),
    'kwoodl2': ('kenney/impact-sounds/Audio/impactWood_light_003.ogg', None),
    'kglass': ('kenney/impact-sounds/Audio/impactGlass_light_002.ogg', None),
    'kglass2': ('kenney/impact-sounds/Audio/impactGlass_light_004.ogg', None),
    'kcloth': ('kenney/rpg-audio/Audio/cloth3.ogg', None),
    'kcloth2': ('kenney/rpg-audio/Audio/cloth1.ogg', None),
    'kbelt': ('kenney/rpg-audio/Audio/clothBelt2.ogg', None),
    'kchips': ('kenney/casino-audio/Audio/chips-stack-3.ogg', None),
    'kchip': ('kenney/casino-audio/Audio/chip-lay-2.ogg', None),
    'kcollide': ('kenney/casino-audio/Audio/chips-collide-2.ogg', None),
    'glassbreak': ('cc0-raw/oga-75-cc0-breaking-falling-hit-sfx/bfh1_glass_breaking_02.ogg', None),
    # 2026-12-12 (user: keep improving the Count's acting and sounds): foley for every hit of his moves
    'vclap1': ('cc0-raw/VCSL/Clap_rr1.wav', None),
    'vclap2': ('cc0-raw/VCSL/Clap_rr2.wav', None),
    'kstep1': ('kenney/impact-sounds/Audio/footstep_concrete_000.ogg', None),
    'kstep2': ('kenney/impact-sounds/Audio/footstep_concrete_002.ogg', None),
    'kstep3': ('kenney/impact-sounds/Audio/footstep_concrete_004.ogg', None),
    'kknock': ('kenney/impact-sounds/Audio/impactWood_medium_001.ogg', None),
    'kknock2': ('kenney/impact-sounds/Audio/impactWood_medium_003.ogg', None),
    'kglass0': ('kenney/impact-sounds/Audio/impactGlass_light_000.ogg', None),
    'kcloth4': ('kenney/rpg-audio/Audio/cloth4.ogg', None),
}
LUMINA = {k: f'lumina/fang-{v}.wav' for k, v in {
    'thunder': 'thunder', 'wind': 'wind', 'creak': 'coffin-creak', 'chain': 'chain', 'chainpull': 'chain-pull',
    'wings': 'wings', 'reveal': 'reveal', 'glassreveal': 'glass-reveal', 'qchime': 'chime',
    'hinge': 'hinge', 'drips': 'drips', 'squelch': 'squelch', 'stink': 'stink', 'flap': 'flap', 'swarm': 'swarm',
    'swarm2': 'swarm2', 'hiss': 'hiss', 'rain': 'rain', 'hearth': 'hearth', 'owl': 'owl', 'wolf': 'wolf', 'farthunder': 'far-thunder',
    # 2026-12-19 (user: make the background scarier): far-off things in the castle
    'raven': 'raven', 'stepsabove': 'steps-above', 'doorfar': 'door-far', 'beamcreak': 'beam-creak', 'heartbeat': 'heartbeat'}.items()}
LUMINA_RECIPE = {'thunder': 'close-lightning-thunder', 'wind': 'howling-wind-loop', 'creak': 'cupboard-door-creak',
                 'chain': 'chain-rattle-short', 'chainpull': 'chain-pulled-slowly-through-a-ring', 'wings': 'crow-leaves-a-fence-post',
                 'reveal': 'clean-title-reveal-with-soft-hit', 'glassreveal': 'glass-edge-panel-reveal', 'qchime': 'quest-completed-chime',
                 'hinge': 'old-gate-hinge-oiled-turn', 'drips': 'greenhouse-drips-loop', 'squelch': 'mud-squelch-footstep',
                 'stink': 'plasma-vent-hiss', 'flap': 'duck-flapping-after-a-bath', 'swarm': 'sparrows-startle-out-of-ivy',
                 'swarm2': 'ducks-scatter-from-a-reed-bed', 'hiss': 'cat-hisses-and-springs-away', 'rain': 'rain-on-window-loop',
                 'hearth': 'hearth-fire-behind-an-iron-grate-low-simmer-loop', 'owl': 'owl-double-hoot',
                 'wolf': 'wolf-howl-behind-the-treeline', 'farthunder': 'distant-rolling-thunder',
                 'raven': 'raven-caw', 'stepsabove': 'wood-planks-slow-stalking-approach', 'doorfar': 'room-door-slam',
                 'beamcreak': 'barn-timber-creak', 'heartbeat': 'low-health-heartbeat-loop'}

# ------------------------------------------------------------------ sources
def catalog():
    out = {}
    for pack in json.loads((LIB / 'cc0-raw/catalog.json').read_text(encoding='utf-8')):
        for f in pack['files']:
            out[f['path']] = dict(f, pack=pack['pack'], source_url=pack.get('source_url'), license=pack.get('license', 'CC0-1.0'))
    return out

def gather():
    RAW.mkdir(parents=True, exist_ok=True); cat = catalog(); rows = []
    for key, (rel, midi) in INSTR.items():
        if rel.startswith('kenney/'):
            pack = rel.split('/')[1]
            meta = dict(source_url=f'https://kenney.nl/assets/{pack}', author='Kenney (kenney.nl)', original_filename=rel.split('/', 1)[1])
        else:
            meta = cat[rel]
        dst = RAW / Path(rel).name
        if not dst.exists(): shutil.copy2(LIB / rel, dst)
        rows.append(dict(id=key, file=dst.name, midi=midi, source_url=meta.get('download_url') or meta['source_url'],
                         author=meta.get('author', ''), license='CC0-1.0', original_filename=meta.get('original_filename', dst.name),
                         sha256=hashlib.sha256(dst.read_bytes()).hexdigest()))
    for key, rel in LUMINA.items():
        p = SRC / rel
        rows.append(dict(id=key, file='../' + rel, midi=None, source_url='https://github.com/luminabench/lumina-sfx',
                         author='Lumina SFX (recipe ' + LUMINA_RECIPE[key] + ')', license='LuminaOGAL-1.0',
                         original_filename=LUMINA_RECIPE[key], sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    (SRC / 'SOURCES.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
    return {r['id']: r for r in rows}

SOURCES = None
CACHE = {}

def raw(key):
    if key not in CACHE:
        p = (RAW / SOURCES[key]['file']).resolve()
        b = subprocess.check_output([FF, '-v', 'error', '-i', str(p), '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-'])
        x = np.frombuffer(b, dtype='<f4').reshape(-1, 2).copy()
        x /= max(np.abs(x).max(), 1e-4)
        env = np.abs(x).max(1); idx = np.flatnonzero(env > .015)
        if len(idx) and key not in ('wind',): x = x[max(0, idx[0] - 60):]
        CACHE[key] = x
    return CACHE[key]

USED = set()

def sample(key, dur, note=None, offset=0.0, rate=1.0, fade=.04):
    USED.add(key)
    x = raw(key)[int(offset * SR):]
    r = rate
    if note is not None and SOURCES[key]['midi'] is not None: r *= 2 ** ((note - SOURCES[key]['midi']) / 12)
    if r != 1.0:
        n = min(len(x), int(dur * SR * r) + 8)
        x = signal.resample(x[:n], max(1, round(n / r)))
    n = int(dur * SR); x = x[:n].copy()
    if len(x) < n: x = np.pad(x, ((0, n - len(x)), (0, 0)))
    f = min(int(fade * SR), len(x) // 3); a = min(int(max(.002, fade if fade > .1 else .002) * SR), len(x) // 8)
    if a: x[:a] *= np.linspace(0, 1, a)[:, None]
    if f: x[-f:] *= np.linspace(1, 0, f)[:, None]
    return x

class Mix:
    def __init__(self, sec): self.x = np.zeros((round(sec * SR), 2), np.float32)
    def put(self, key, t=0, g=.3, d=.5, n=None, pan=0, offset=0, rate=1.0, wrap=False, rev=False, fade=.04):
        s = sample(key, d, n, offset, rate, fade) * g
        if rev:
            s = s[::-1].copy(); a = min(int(.02 * SR), len(s) // 3); s[:a] *= np.linspace(0, 1, a)[:, None]
        s[:, 0] *= min(1, 1 - pan); s[:, 1] *= min(1, 1 + pan)
        p = round(t * SR); L = len(self.x)
        if wrap:
            idx = (p + np.arange(len(s))) % L
            np.add.at(self.x, idx, s)
        else:
            m = min(len(s), L - p)
            if m > 0: self.x[p:p + m] += s[:m]
        return self

def room(x, amount, circular):
    y = x.copy()
    for sec, g in [(.029, .45), (.067, .3), (.118, .18), (.197, .11), (.31, .06)]:
        d = round(sec * SR)
        if circular: y += np.roll(x[:, ::-1], d, axis=0) * amount * g
        elif d < len(x): y[d:] += x[:-d, ::-1] * amount * g
    return y

MANIFEST, LICENSES = [], []
# dB of the >1 kHz band over the loudest 300 ms, measured on the Mummy cues that passed review (2026-11-28)
PHONE_TARGET = {'reel_stop': -34, 'scatter': -23, 'win_small': -21.5, 'win_medium': -22.5, 'win_big': -23, 'win_super': -23,
                'win_mega': -22.5, 'win_epic': -22.5, 'win_max': -22.5, 'bigwin_hit': -22.5, 'win_cap': -22, 'sun_win': -23,
                'fg_trigger': -22.5, 'sun_stop': -27, 'scarab_stop': -27, 'spin': -30, 'btn': -37,
                # 2026-11-29 additions: symbol acts, the Count, chips
                'act_h3': -22, 'act_h2': -21, 'count_hiss': -25, 'count_tremble': -29, 'ui_chip': -37,
                'line_draw': -25,
                # 2026-12-12 the Count's foley: steps and knocks are wood/stone thumps with nothing over 1 kHz until lifted
                'count_clap': -27, 'count_slap': -28, 'count_knock': -29, 'count_step': -33, 'count_stomp': -30, 'count_tap': -30, 'count_rub': -33}

def phone_db(x):
    hi = signal.sosfilt(signal.butter(4, 1000, fs=SR, btype='highpass', output='sos'), x.mean(1))
    w = int(.3 * SR)
    c = np.concatenate([[0], np.cumsum(hi ** 2)]); e = (c[w:] - c[:-w]) / w if len(hi) > w else [np.mean(hi ** 2)]
    return 20 * np.log10(np.sqrt(np.max(e)) + 1e-9)

def write(name, x, peak=-3.0, loop=False, bgm=False, presence=True):
    global USED
    x = room(x, .2 if bgm else .12, loop)
    x = signal.sosfilt(signal.butter(2, 38, fs=SR, btype='highpass', output='sos'), x, axis=0).astype(np.float32)
    if presence:
        # a phone speaker plays nothing under ~400 Hz. The bell, harp, horn and timpani recordings are almost all
        # fundamental, so drive their 500 Hz-3 kHz band softly into saturation and keep the harmonics it makes
        # above 1.4 kHz (an exciter: processing of the recordings, not a new source)
        band = signal.sosfilt(signal.butter(2, [500, 3000], fs=SR, btype='bandpass', output='sos'), x, axis=0)
        drive = 8 / max(np.abs(band).max(), 1e-6)
        ex = np.tanh(band * drive) / drive
        ex = signal.sosfilt(signal.butter(3, 1400, fs=SR, btype='highpass', output='sos'), ex, axis=0)
        x = x + ex * (.9 if bgm else 2.2)
    if bgm:
        x *= 10 ** (-20 / 20) / max(np.sqrt(np.mean(x * x)), 1e-9) * 1.25
    else:
        x *= 10 ** (peak / 20) / max(np.abs(x).max(), 1e-9)
        # phone check: the loudest 300 ms of the >1 kHz band must reach what the reviewed Mummy cue reached.
        # When it does not, take the low end down step by step (the peak is set by the bells and timpani)
        goal = next((v for k, v in PHONE_TARGET.items() if name.startswith(k)), None)
        for _ in range(8):
            if goal is None or phone_db(x) >= goal: break
            low = signal.sosfilt(signal.butter(2, 320, fs=SR, btype='lowpass', output='sos'), x, axis=0)
            x = x - low * .3
            x *= 10 ** (peak / 20) / max(np.abs(x).max(), 1e-9)
        if goal is not None and phone_db(x) < goal:
            # still short: spend the headroom left under -1.6 dBTP, then a gentle soft knee on the peaks
            x *= min(10 ** ((goal - phone_db(x)) / 20), 10 ** (-1.8 / 20) / max(np.abs(x).max(), 1e-9))
            if phone_db(x) < goal:
                k = 10 ** ((goal - phone_db(x)) / 20)
                x = np.tanh(x * k * 1.4) / 1.4
    tp = np.abs(signal.resample_poly(x, 4, 1, axis=0)).max()
    if tp > 10 ** (-1.6 / 20): x *= 10 ** (-1.6 / 20) / tp
    if loop:
        # every loop is mixed circularly (wrap=True, circular room), so the end already runs into the start: keep the
        # length exact, a whole number of bars, so game/musicClock.ts stays on the grid loop after loop
        pass
    else:
        n = min(round(.06 * SR), len(x) // 3); x[-n:] *= np.linspace(1, 0, n)[:, None] ** 2; x[-round(.045 * SR):] = 0
    MASTERS.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    master = MASTERS / f'{name}.wav'; sf.write(master, np.clip(x, -1, 1), SR, subtype='PCM_16')
    out = OUT / f'{name}.ogg'
    subprocess.run([FF, '-v', 'error', '-y', '-i', str(master), '-c:a', 'libvorbis', '-q:a', '4' if bgm else '5', '-ar', str(SR), str(out)], check=True)
    MANIFEST.append(dict(file=out.name, loop=loop, bgm=bgm, seconds=round(len(x) / SR, 3), recordings=sorted(USED),
                         sha256=hashlib.sha256(out.read_bytes()).hexdigest(), source_file=str(master.relative_to(APP)).replace('\\', '/')))
    for k in sorted(USED):
        s = SOURCES[k]
        LICENSES.append(dict(output_filename='fang3/' + out.name, source_url=s['source_url'], author=s['author'], license=s['license'],
                             original_filename=s['original_filename'], sha256=s['sha256']))
    USED = set()

# ------------------------------------------------------------------ music
D_MINOR = [50, 46, 43, 45]          # D  Bb  G  A  (roots, i VI iv V)
CHORD = {50: [0, 3, 7], 46: [0, 4, 7], 43: [0, 3, 7], 45: [0, 4, 7]}
MOTIF = [74, 72, 70, 69, 70, 72, 74, 77, 76, 74, 73, 74, 69, 70, 72, 69]

def bgm(which):
    q = {'base': .6, 'freespin': .5, 'hold': .56}[which]   # dotted quarter
    e = q / 3; bar = 2 * q; bars = 24; m = Mix(bar * bars)
    for b in range(bars):
        t = b * bar; root = D_MINOR[(b // 2) % 4]; ch = CHORD[root]
        if which == 'hold':
            for k in range(6): m.put('bass' if k in (0, 3) else 'vpizz', t + k * e, .2 if k in (0, 3) else .07, .3, n=root - 12 if k in (0, 3) else root + 12, pan=.1, wrap=True)
            m.put('timp', t, .16, .5, n=38, wrap=True); m.put('timp', t + e, .1, .4, n=38, wrap=True)    # the heartbeat
            if b % 2 == 0: m.put('bow', t, .07, bar * 2, n=root, pan=-.2, wrap=True)
            if b % 2 == 1: m.put('chime', t, .05, 1.6, n=62, pan=.3, wrap=True)
            continue
        m.put('bass', t, .22, .8, n=root - 12, wrap=True); m.put('bass', t + 3 * e, .14, .6, n=root - 5, wrap=True)
        for k in (1, 2, 4, 5):
            for d in ch: m.put('vpizz', t + k * e, .045, .26, n=root + 12 + d, pan=-.18, wrap=True)
        if b % 2 == 0:
            m.put('bow', t, .06, bar * 2, n=root, pan=.2, wrap=True); m.put('bow', t, .04, bar * 2, n=root + 7, pan=-.2, wrap=True)
        step = 2 if which == 'base' else 1
        for k in range(0, 6, 3 if which == 'base' else 2):
            note = MOTIF[(b * 2 + k // 2) % 16]
            if which == 'base' and b % 4 == 3 and k: continue
            m.put('violin', t + k * e, .07 if which == 'base' else .08, (3 if which == 'base' else 2) * e + .2, n=note, pan=.12, wrap=True)
        if which == 'freespin':
            for k in range(6): m.put('harp', t + k * e, .06, .45, n=root + 24 + ch[k % 3] + (12 if k > 2 else 0), pan=.25, wrap=True)
            if b % 2 == 0: m.put('timp', t, .14, .7, n=root - 12, wrap=True); m.put('horn', t, .06, bar, n=root, wrap=True)
            m.put('fcymb', t + 3 * e, .025, .5, pan=-.3, wrap=True)
        if b % 4 == 0: m.put('chime', t, .06, 2.2, n=50, pan=-.3, wrap=True)          # the castle bell, an octave down
    m.put('wind', 0, .035 if which == 'base' else .02, bar * bars, offset=.5, wrap=True)
    write({'base': 'bgm_main', 'freespin': 'bgm_freespin', 'hold': 'bgm_hold'}[which], m.x, loop=True, bgm=True)

# ------------------------------------------------------------------ cues
def stop_cues():
    W = write
    # 2026-12-19 (user: the stop was too high-pitched, wants a low thud): a heavy coffin lid dropping shut.
    # No harpsichord or metal any more; heavy wood + kick drum + timpani + low bass, a small step down the reels.
    # 12-19 second pass (user: not that low, not that loud): the original coffin-lid wood (OGA hits, which carry
    # mid range; Kenney's impactWood is nearly all sub-1 kHz and made the phone booster pump the level up) pitched
    # down a little from the first version, a soft kick and bass under it, no harpsichord or metal.
    for i, n in enumerate([45, 45, 47, 47, 48], 1):
        m = (Mix(.32).put('wood3', 0, .5, .25, rate=.9 + .02 * i).put('wood1', 0, .35, .26, rate=.85)
             .put('bdrum', 0, .18, .25).put('bass', 0, .2, .26, n=n))
        W(f'reel_stop_{i}', m.x, -11)
    # 2026-12-19 (user: the Scatter landing was too high): the amulet lands an octave lower with a timpani
    # thump under it; the bell still climbs reel by reel but stays in the middle register.
    for i, n in enumerate([62, 65, 69, 72, 74], 1):
        m = (Mix(.75 + .07 * i).put('timp', 0, .4, .5, n=38 + i).put('bdrum', 0, .35, .3)
             .put('chime', 0, .32, .7 + .07 * i, n=n - 24).put('pluck', 0, .38, .6, n=n - 12).put('harpsi', .005, .16, .45, n=n - 12))
        if i >= 3: m.put('pluck', .06, .24, .5, n=n - 5)
        if i >= 5: m.put('fcymb', .02, .08, .6, rate=.75)
        W(f'scatter_{i}', m.x, -7 + .4 * i)

def cues():
    def arp(m, notes, t=0, step=.08, g=.25, inst='pluck', hold=.5, pan=0):
        for i, n in enumerate(notes): m.put(inst, t + i * step, g, hold, n=n, pan=pan)
        return m
    W = write
    W('btn', Mix(.14).put('wood3', 0, .5, .1, rate=1.5).put('harpsi', 0, .25, .12, n=86).x, -14)
    W('spin', arp(Mix(.55).put('chain', 0, .25, .4, offset=.05), [62, 65, 69], 0, .05, .3, 'pluck', .4).x, -10)
    stop_cues()
    W('win_small', Mix(.6).put('glass1', 0, .4, .4).put('harpsi', .02, .3, .5, n=69).put('harpsi', .1, .3, .45, n=74).x, -9)
    W('win_medium', arp(Mix(1.0).put('glass2', 0, .4, .5), [62, 65, 69, 74], .02, .07, .3, 'pluck', .6).x, -8)
    line_draw()
    W('cat_land', Mix(.4).put('wings', 0, .4, .35, offset=.1).put('wood3', .05, .3, .2).x, -10)
    W('scarab_rise', arp(Mix(1.0).put('chainpull', 0, .4, .9), [57, 62, 65, 69], .1, .12, .25, 'pluck', .5).x, -8)
    W('scarab_press', Mix(.45).put('metal2', 0, .45, .35).put('timp', 0, .3, .4, n=45).put('harpsi', 0, .25, .3, n=81).x, -8)
    W('scarab_tick', Mix(.07).put('harpsi', 0, .5, .07, n=88).x, -16)
    W('scarab_stop', Mix(.7).put('metal2', 0, .4, .4).put('chime', 0, .35, .7, n=69).put('pluck', 0, .3, .5, n=81).x, -8)
    W('scarab_fly', Mix(.8).put('wings', 0, .5, .8).x, -10)
    W('scarab_sink', Mix(.7).put('wings', 0, .35, .6, offset=.3, rate=.85).put('bow', 0, .25, .7, n=62, rate=.97).x, -11)
    for i in (1, 2, 3):
        m = arp(Mix(.7 + .25 * i), [74, 77, 81, 86, 89, 93][:2 + 2 * i], 0, .06, .3, 'pluck', .6).put('fcymb', 0, .12 * i, .7).put('chime', 0, .3, .7 + .2 * i, n=62 + 3 * i)
        if i == 3: m.put('horn', 0, .2, .9, n=50)
        W(f'scarab_mult_{i}', m.x, -7)
    W('sun_tick', Mix(.06).put('vpizz', 0, .5, .06, n=91).put('wood3', 0, .2, .05, rate=1.8).x, -16)
    W('sun_count', Mix(.4).put('chime', 0, .4, .4, n=74).put('harpsi', 0, .35, .3, n=86).x, -10)
    W('sun_stop', Mix(.9).put('metal2', 0, .35, .4).put('timp', 0, .3, .6, n=50).put('chime', .03, .3, .85, n=62).put('harpsi', .03, .3, .5, n=86).put('fcymb', .03, .2, .8).x, -7)
    W('sun_show', arp(Mix(1.6).put('reveal', 0, .4, 1.5).put('glassreveal', 0, .25, 1.2).put('chime', .1, .3, 1.5, n=50), [74, 81, 86], .2, .1, .3).x, -7)
    m = Mix(1.2).put('chainpull', 0, .35, 1.1)
    for k, t in enumerate([0, .14, .26, .36, .45]): m.put('timp', t, .2 + .05 * k, .5, n=45)
    W('sun_start', m.x, -7)
    W('sun_levelup', arp(Mix(1.2).put('glassreveal', 0, .4, 1.1), [62, 65, 69, 74, 77, 81, 86], .05, .06, .25, 'pluck', .5).x, -6)
    for i in (1, 2, 3, 4):
        m = arp(Mix(.9 + .4 * i).put('chime', 0, .35, .9 + .3 * i, n=50 + 2 * i).put('fcymb', 0, .15, .8), [74, 81, 86, 89, 93][:1 + i], 0, .09, .3, 'pluck', .7)
        if i >= 3: m.put('horn', 0, .25, .5 + .3 * i, n=50)
        if i == 4: m.put('timp', 0, .4, .8, n=38)
        W(f'sun_win_{i}', m.x, -6)
    W('coin_land', Mix(.5).put('metal2', 0, .35, .3, rate=1.5).put('glass2', 0, .25, .3).put('chime', 0, .3, .45, n=81).x, -9)
    W('coin_reset', arp(Mix(.5), [93, 89, 86, 81], 0, .05, .3, 'pluck', .3).x, -12)
    W('hs_tally', arp(Mix(.8).put('chime', 0, .3, .8, n=74), [62, 65, 69, 74], 0, .05, .3, 'harpsi', .4).x, -8)
    m = Mix(2.0)
    for k in range(10): m.put('chime', k * .18, .25 - .015 * k, .6, n=[81, 86, 89, 93][k % 4], pan=(-.4 if k % 2 else .4))
    W('coin_shimmer', m.x, -11)
    W('bandage_pop', Mix(.4).put('wings', 0, .4, .3, offset=.2).put('wood2', .03, .25, .2, rate=1.3).x, -10)
    W('bandage_sweep', Mix(.8).put('wings', 0, .45, .7, offset=.1, rate=.9).put('bow', .05, .2, .7, n=69).x, -9)
    W('bigwin_hit', Mix(2.0).put('thunder', 0, .45, 1.9).put('timp', 0, .4, 1.2, n=38).put('glassbreak', 0, .3, .8).put('metal1', 0, .3, .6).put('chain', .05, .3, .8).put('horn', .02, .25, 1.5, n=50).x, -3)
    tiers = [('win_big', 1.6, 1), ('win_super', 2.2, 2), ('win_mega', 2.9, 3), ('win_epic', 3.6, 4), ('win_max', 4.6, 5)]
    for name, sec, lv in tiers:
        m = Mix(sec).put('timp', 0, .45, 1.0, n=38 + 2 * lv).put('horn', 0, .32, sec * .8, n=50).put('horn', .05, .22, sec * .7, n=57)
        arp(m, [74, 77, 81, 86, 89, 93, 98][:3 + lv], .05, .09, .3, 'pluck', .9); arp(m, [62, 65, 69, 74, 77, 81, 86][:3 + lv], .05, .09, .18, 'harpsi', .7)
        m.put('fcymb', .05 + .09 * (2 + lv), .2, 1.0); m.put('glass1', 0, .2, .4)
        if lv >= 2: m.put('violin', .2, .2, sec * .7, n=74).put('violin', .2, .15, sec * .7, n=69, pan=-.3)
        if lv >= 3: m.put('chime', 0, .35, sec * .9, n=50, pan=.3)
        if lv >= 5: m.put('thunder', 0, .35, 2.4)
        W(name, m.x, -4)
    W('win_panel', arp(Mix(1.5).put('reveal', 0, .4, 1.4), [50, 57, 62, 65, 69], .05, .06, .3, 'pluck', 1.0).x, -7)
    W('win_cap', Mix(3.5).put('chime', 0, .45, 3.4, n=50).put('chime', .02, .3, 3.3, n=62).put('horn', 0, .35, 3.0, n=50).put('horn', 0, .25, 3.0, n=57).put('timp', 0, .5, 1.5, n=38).put('timp', .6, .35, 1.2, n=38).x, -4)
    m = Mix(3.0).put('creak', 0, .45, 1.6).put('timp', 1.1, .45, 1.0, n=38)
    for k in range(3): m.put('chime', .9 + k * .55, .4, 1.4, n=50)
    W('fg_trigger', m.x, -5)
    W('fg_intro', arp(Mix(3.3).put('thunder', 0, .45, 2.4).put('wind', .4, .25, 2.8).put('violin', .5, .3, 2.6, n=62).put('violin', .5, .2, 2.6, n=69, pan=-.3), [50, 57, 62, 65, 69, 74, 77, 81], 1.0, .07, .25, 'pluck', 1.4).x, -4)
    W('win_rollup_end', arp(Mix(1.0).put('chime', 0, .4, 1.0, n=62), [62, 65, 69, 74], 0, .03, .3, 'pluck', .9).x, -8)
    # loops (exact musical lengths)
    m = Mix(2.4)   # two 6/8 bars of the base tempo (dotted quarter .6 s), so it can start on a bar line
    for k in range(24): m.put('harpsi', k * .1, .2 if k % 6 == 0 else .12, .2, n=[62, 65, 69, 74, 69, 65][k % 6] + (12 if k >= 12 else 0), wrap=True)
    W('win_rollup_loop', m.x, -12, loop=True)
    m = Mix(2.4).put('chime', 0, .3, 1.6, n=74, wrap=True).put('chime', 1.2, .2, 1.2, n=69, wrap=True).put('bow', 0, .15, 2.4, n=62, wrap=True)
    W('scarab_button_idle', m.x, -16, loop=True)
    m = Mix(2.4).put('violin', 0, .3, 2.4, n=62, wrap=True).put('violin', 0, .2, 2.4, n=63, wrap=True).put('bow', 0, .25, 2.4, n=74, wrap=True).put('bow', 0, .2, 2.4, n=75, wrap=True)
    for t in (0, .3, 1.2, 1.5): m.put('timp', t, .3 if t in (0, 1.2) else .18, .5, n=38, wrap=True)
    W('reel_tension', m.x, -11, loop=True)
    W('sun_wait_loop', Mix(2.4).put('wind', 0, .4, 2.4, offset=2, wrap=True).put('chime', 0, .2, 2.0, n=62, wrap=True).x, -16, loop=True)
    m = Mix(1.2)
    for k in range(8): m.put('pluck', k * .15, .22, .3, n=[86, 89, 93, 89][k % 4], wrap=True)
    W('sun_score_loop', m.x, -12, loop=True)
    # the Count, as foley stingers (cape and wings), no synthetic voice
    W('cat_wave', Mix(.8).put('wings', 0, .4, .6, offset=.15).put('pluck', .1, .3, .5, n=74).put('pluck', .22, .3, .5, n=77).x, -9)
    m = Mix(1.2)
    for k in range(5): m.put('pluck', k * .13, .4 - .05 * k, .2, n=81 - 2 * k)    # ha-ha-ha in pizzicato
    W('cat_laugh', m.put('bow', 0, .15, 1.0, n=62).x, -8)
    W('cat_cheer', arp(Mix(1.1).put('wings', 0, .4, .7, offset=.1).put('fcymb', .25, .2, .7), [62, 66, 69, 74], .05, .06, .35, 'harpsi', .6).x, -7)
    W('cat_disappoint', Mix(1.1).put('bow', 0, .35, .5, n=69).put('bow', .35, .35, .7, n=64).put('bass', .3, .3, .7, n=38, rate=.98).x, -9)
    W('voice_sun_start', arp(Mix(1.0).put('qchime', 0, .4, 1.0), [74, 81], .05, .15, .3, 'pluck', .7).x, -9)
    for i in (1, 2, 3):
        W(f'voice_levelup_{i}', arp(Mix(.9 + .1 * i).put('qchime', 0, .35, .9 + .1 * i, rate=1 + .06 * i), [62 + 2 * i, 69 + 2 * i, 74 + 2 * i], .05, .1, .3, 'pluck', .7).x, -9)
    W('tomb_rumble', Mix(2.0).put('thunder', 0, .4, 2.0, offset=.6, rate=.8).put('chainpull', 0, .3, 1.8).x, -8)

def extra_cues():
    """2026-11-29: what still moved in silence. Times follow the Blender acts (36 frames at 24 fps, tools/blender-fx/
    acts_fang.py) and the Count's moves (tools/mascot-rig/lib/acting.ts)."""
    W = write
    # symbol acts (one per win: the best paying symbol only, Sound.svelte)
    m = Mix(1.5)
    for t in (.08, .18, .28): m.put('kwoodl', t, .22, .12, rate=1.35)                     # the coffin rattles
    m.put('hinge', .34, .55, .7).put('wings', .46, .35, .55, offset=.1)                  # the lid swings, a bat out
    m.put('kwoodh', 1.06, .7, .4).put('kwoodl2', 1.17, .25, .15, rate=1.2)               # slam, a little bounce
    W('act_h1', m.x, -6)
    m = Mix(1.5).put('kglass', .08, .5, .4).put('drips', .2, .5, .45, offset=1.0)          # clink, the slurp
    for k, n in enumerate([81, 84, 88]): m.put('pluck', .58 + k * .05, .25, .3, n=n)      # the umbrella spins
    m.put('drips', .66, .45, .35, offset=2.4).put('kglass2', 1.12, .3, .3)                # blood drops, set down
    W('act_h2', m.x, -7)
    m = Mix(1.5)
    for k, n in enumerate([81, 79, 81]): m.put('pluck', .1 + k * .07, .28, .14, n=n)       # the snicker
    m.put('squelch', .38, .55, .3, offset=.2).put('stink', .5, .25, .8, rate=.9)         # cloves pop, the stink
    m.put('squelch', .9, .3, .25, offset=.2, rate=1.3)                                    # and back
    W('act_h3', m.x, -7)
    m = Mix(1.5).put('flap', 0, .55, 1.4, offset=.2).put('wings', .5, .35, .4, offset=.1)
    m.put('kwoodl', 1.08, .3, .15, rate=1.5).put('chime', 1.14, .2, .35, n=86)           # lands, blinks
    W('act_h4', m.x, -7)
    m = Mix(1.5).put('kcloth', .26, .45, .4).put('swarm', .3, .55, 1.15, offset=.35)
    for k in range(5): m.put('pluck', .12 + k * .11, .32 - .04 * k, .16, n=81 - 2 * k)    # ha-ha-ha
    W('act_w', m.x, -6)
    W('act_s', Mix(1.5).put('wings', .08, .3, .7, offset=.05).put('chime', .1, .4, 1.3, n=81).put('harp', .55, .25, .9, n=86).x, -8)
    W('act_low', Mix(1.0).put('wings', 0, .35, .45, offset=.12).put('kwoodl2', .35, .18, .1, rate=1.6).put('kwoodl', .83, .35, .14, rate=1.3).x, -11)
    # the Count
    W('count_hiss', Mix(1.0).put('hiss', 0, .7, .9).put('bow', 0, .14, .8, n=75).x, -7)
    W('count_cape', Mix(.8).put('kcloth2', 0, .6, .5).put('wings', .05, .3, .5, offset=.2, rate=.85).x, -8)
    W('count_bats', Mix(1.6).put('swarm2', 0, .6, 1.5).put('flap', .1, .35, 1.2, offset=.3).x, -7)
    m = Mix(1.2)
    for k in range(4): m.put('kbelt', k * .2, .4 - .07 * k, .22, rate=1.1 + .05 * k)
    W('count_tremble', m.put('bow', 0, .12, 1.1, n=62).x, -10)
    ambience()
    line_bats()
    W('bg_bat', Mix(.9).put('wings', 0, .4, .8, offset=.08, rate=1.15).x, -18, presence=False)
    # bet buttons and the buy confirm
    W('ui_chip', Mix(.3).put('kchip', 0, .6, .28).x, -10)
    W('ui_buy', Mix(1.0).put('kcollide', 0, .55, .5).put('kchips', .08, .4, .5).put('chime', .1, .3, .85, n=86).x, -8)

def lowpass(x, hz):
    return signal.sosfilt(signal.butter(2, hz, fs=SR, btype='lowpass', output='sos'), x, axis=0).astype(np.float32)

def ambience():
    W = write
    # the hall. 2026-12-19 (user: make the background more horror/thriller): the rain and hearth go down, the eerie
    # wind comes in, and under them a dark string drone from the violin and bowed psaltery recordings pitched two
    # octaves down - D with an Eb a semitone above it (slow beating) and a G# tritone that swells in and out.
    # Everything wraps, so the 14.4 s loop has no seam.
    m = Mix(14.4)
    for t in (0, 6.9): m.put('rain', t, .32, 7.2, wrap=True, fade=.6)
    for t in (3.0, 9.9): m.put('hearth', t, .22, 7.27, wrap=True, fade=.8)
    for t in (1.5, 8.7): m.put('wind', t, .42, 7.6, wrap=True, fade=1.6)
    for t in (0, 7.2): m.put('violin', t, .3, 7.6, n=38, wrap=True, fade=2.2)
    for t in (3.6, 10.8): m.put('violin', t, .16, 7.4, n=39, wrap=True, fade=2.4)
    m.put('bow', 5.0, .14, 6.5, n=44, wrap=True, fade=2.6)
    m.put('bow', 12.2, .1, 5.5, n=50, wrap=True, fade=2.2)
    W('amb_bed', m.x, -17, loop=True, presence=False)
    W('amb_owl', Mix(2.1).put('owl', 0, .6, 2.05).x, -14, presence=False)
    W('amb_wolf', Mix(3.3).put('wolf', 0, .6, 3.3).x, -14, presence=False)
    W('amb_thunder', Mix(4.0).put('farthunder', 0, .7, 4.0, fade=1.2).x, -12, presence=False)
    W('amb_raven', Mix(1.6).put('raven', 0, .6, 1.55).x, -15, presence=False)
    # someone walking on the floor above: the steps muffled through the boards
    W('amb_steps', lowpass(Mix(2.6).put('stepsabove', 0, .7, 2.55).x, 900), -15, presence=False)
    W('amb_door', lowpass(Mix(2.0).put('doorfar', 0, .7, 1.95, fade=.6).x, 1400), -14, presence=False)
    W('amb_creak', Mix(1.8).put('beamcreak', 0, .6, 1.75).x, -15, presence=False)
    W('amb_heart', Mix(5.0).put('heartbeat', 0, .7, 3.2).put('heartbeat', 3.2, .55, 1.8, fade=.9).x, -14, presence=False)
    # a ghost's breath: a high violin note and the bell, played backwards so they swell in and cut off
    m = Mix(2.6).put('violin', 0, .35, 2.4, n=79, rev=True).put('chime', .3, .2, 2.0, n=74, rev=True).put('wind', 0, .2, 2.5, offset=2.0, fade=.8)
    W('amb_ghost', m.x, -17, presence=False)

def line_bats():
    # 2026-12-19 (user: little black bats fly right along the win line, with a soft sound): a quick, light flutter of
    # small wings - the duck-flap and crow recordings sped up (a smaller animal), cut into short beats that travel
    # left to right across the stereo field over ~1 s, the way the bats cross the board. Quiet on purpose.
    m = Mix(1.15)
    beats = [0, .07, .13, .2, .26, .33, .4, .47, .55, .63, .72, .82]
    for k, t in enumerate(beats):
        pan = -.65 + 1.3 * k / (len(beats) - 1)
        g = .5 * (1 - .45 * k / len(beats))
        m.put('flap', t, g, .09, offset=.25 + .11 * (k % 4), rate=1.55 + .05 * (k % 3), pan=pan, fade=.03)
        if k % 3 == 0: m.put('wings', t + .01, g * .5, .12, offset=.12, rate=1.4, pan=pan, fade=.04)
    W = write
    W('line_bats', signal.sosfilt(signal.butter(2, 450, fs=SR, btype='highpass', output='sos'), m.x, axis=0).astype(np.float32), -15, presence=False)

def count_foley():
    """2026-12-12: one cue per hit of the Count's moves (Mascot.svelte plays them at the times in src/game/countFoley.ts,
    shifted with the move so they stay on the beat). Two takes where a hit repeats, so a clap run is not one sample."""
    W = write
    W('count_clap_1', Mix(.4).put('vclap1', 0, .8, .35, rate=.94).put('kcloth4', .004, .12, .12, rate=1.6).x, -7)
    W('count_clap_2', Mix(.4).put('vclap2', 0, .8, .35, rate=.97).put('kcloth4', .004, .1, .12, rate=1.75).x, -7.5)
    W('count_knock', Mix(.35).put('kknock', 0, .8, .3, rate=1.35).put('kknock2', .006, .25, .2, rate=1.7).put('kwoodl', .002, .45, .12, rate=2.1).x, -7)
    W('count_slap', Mix(.4).put('vclap2', 0, .7, .3, rate=.78).put('kcloth4', 0, .35, .25, rate=1.1).x, -8)
    W('count_step_1', Mix(.4).put('kstep1', 0, .8, .35, rate=.92).put('kwoodl2', .003, .2, .06, rate=2.6).x, -10)
    W('count_step_2', Mix(.4).put('kstep2', 0, .8, .35, rate=.9).put('kwoodl2', .003, .18, .06, rate=2.4).x, -10)
    W('count_stomp', Mix(.6).put('kstep3', 0, .9, .4, rate=.82).put('kwoodh', .004, .3, .4, rate=.75).put('timp', .006, .18, .5, n=38).put('kwoodl', .003, .3, .1, rate=1.9).x, -7)
    W('count_tap', Mix(.45).put('vpizz', 0, .7, .4, n=74).put('kwoodl2', .002, .12, .08, rate=2.2).x, -9)
    W('count_clink', Mix(1.1).put('kglass0', 0, .75, .5, rate=1.08).put('fcymb', .004, .22, .9, rate=1.35).put('chime', .01, .12, 1.0, n=93).x, -8)
    W('count_rub', Mix(.3).put('kcloth4', 0, .7, .26, rate=1.35).x, -13)

def line_draw():
    # A distinct attack at each lit reel, using VCSL's harp and finger cymbal.
    cue = Mix(.24).put('harp', 0, .72, .20, n=74)
    cue.put('harpsi', .003, .23, .11, n=86).put('fcymb', .005, .13, .13, rate=1.12)
    write('line_draw', cue.x, -7)

def main():
    global SOURCES
    SOURCES = gather()
    if sys.argv[1:] == ['--count-foley']:
        MANIFEST.extend(row for row in json.loads((SRC / 'manifest.json').read_text()) if not row['file'].startswith('count_') or row['file'] in ('count_hiss.ogg', 'count_cape.ogg', 'count_bats.ogg', 'count_tremble.ogg'))
        LICENSES.extend(row for row in json.loads((SRC / 'LICENSES.json').read_text()) if not any(row['output_filename'] == f'fang3/count_{n}' for n in ('clap_1.ogg', 'clap_2.ogg', 'knock.ogg', 'slap.ogg', 'step_1.ogg', 'step_2.ogg', 'stomp.ogg', 'tap.ogg', 'clink.ogg', 'rub.ogg')))
        count_foley()
    elif sys.argv[1:] == ['--stops']:
        keep = lambda f: not f.startswith('reel_stop_') and not f.startswith('scatter_')
        MANIFEST.extend(row for row in json.loads((SRC / 'manifest.json').read_text()) if keep(row['file']))
        LICENSES.extend(row for row in json.loads((SRC / 'LICENSES.json').read_text()) if keep(row['output_filename'][6:]))
        stop_cues()
    elif sys.argv[1:] == ['--ambience']:
        keep = lambda f: not f.startswith('amb_')
        MANIFEST.extend(row for row in json.loads((SRC / 'manifest.json').read_text()) if keep(row['file']))
        LICENSES.extend(row for row in json.loads((SRC / 'LICENSES.json').read_text()) if keep(row['output_filename'][6:]))
        ambience()
    elif sys.argv[1:] == ['--line-bats']:
        MANIFEST.extend(row for row in json.loads((SRC / 'manifest.json').read_text()) if row['file'] != 'line_bats.ogg')
        LICENSES.extend(row for row in json.loads((SRC / 'LICENSES.json').read_text()) if row['output_filename'] != 'fang3/line_bats.ogg')
        line_bats()
    elif sys.argv[1:] == ['--line-draw']:
        MANIFEST.extend(row for row in json.loads((SRC / 'manifest.json').read_text()) if row['file'] != 'line_draw.ogg')
        LICENSES.extend(row for row in json.loads((SRC / 'LICENSES.json').read_text()) if row['output_filename'] != 'fang3/line_draw.ogg')
        line_draw()
    else:
        if OUT.exists(): shutil.rmtree(OUT)
        for w in ('base', 'freespin', 'hold'): bgm(w)
        cues()
        extra_cues()
        count_foley()
    (SRC / 'manifest.json').write_text(json.dumps(MANIFEST, indent=1), encoding='utf-8')
    (SRC / 'LICENSES.json').write_text(json.dumps(LICENSES, indent=1), encoding='utf-8')
    total = sum(p.stat().st_size for p in OUT.iterdir())
    print(len(MANIFEST), 'files', round(total / 1024), 'KB')

if __name__ == '__main__':
    main()
