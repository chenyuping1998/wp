"""Audio v3 (2026-11-22): Kenney CC0 recordings as the object layer of every cue.

v2 (build_engine.py) arranged every effect from the same D-minor phrase on
orchestral samples, so a reel stop, a scatter, a ladder step and a plus-spins
cue all sounded like one melody on different instruments, and the functional
sounds (stops, buttons, counting, landing) had no physical object behind them.

v3 keeps from v2: the music mastering chain
(room, true-peak headroom, loop windows), the provenance/licence trail, the
file names, durations and loudness ladders the frontend and
check_wild_alchemy_audio.py rely on. It replaces Studio.cue:

  * every functional cue is built on a recorded object from
    wp/library/sounds/kenney (impact / interface / casino / rpg packs),
    different per theme: Spray = tin cans, concrete, spray hiss; Gallery =
    marble, glass, heavy doors, clock bell; Fjord = wood, planks, shield plate;
  * the musical cues use one Kenney jingle family per theme (Spray = sax,
    Gallery = pizzicato, Fjord = orchestral hits), each jingle transposed so
    its tonic lands on D, the key of the v2 music;
  * Kenney is never used raw: transposed, presence EQ (+3 dB at 2.4 kHz for
    phone speakers), layered with the theme's own v2 recordings.

Used Kenney files are copied into raw/kenney/ and listed in KENNEY_SOURCES.json
(CC0-1.0, sha256), so LICENSES.json and the acceptance check cover them.
"""
from pathlib import Path
import json, hashlib, shutil, runpy, math
import numpy as np
from scipy import signal
from scipy.io import wavfile

HERE = Path(__file__).resolve().parent
V2 = runpy.run_path(str(HERE / 'build_engine.py'))
arrange_spray_music = runpy.run_path(str(HERE / 'spray_music.py'))['arrange']
Studio = V2['Studio']
SR = V2['SR']
FF = V2['FF']
KENNEY = Path(__file__).resolve().parents[5] / 'library' / 'sounds' / 'kenney'

JINGLE_DIR = {'spray': 'Sax jingles/jingles_SAX', 'gallery': 'Pizzicato jingles/jingles_PIZZI', 'fjord': 'Hit jingles/jingles_HIT'}

# The conversion's own cues (2026-11-23): the swarm leaving the prop, landing on the
# first person, each cell gathering, the colour change to gold, a person holding.
# WildTransfer times them on the BGM's tempo (game/conversionRhythm.ts).
# kept short: the audio package has a 10 MB ceiling (check_wild_alchemy_audio.py) and was at 9.9 MB
V2['DUR'].update({'cast_release': .5, 'cast_impact': .62, 'convert_charge': .3, 'convert_gold': .78, 'convert_seal': .42})

# Per theme: the object recordings each cue is built on (pack/Audio/<name>.ogg).
# Many Kenney impacts are mostly sub-300 Hz (wood medium/heavy, plank, soft,
# mining, plate heavy: 80-100% of the energy), which a phone cannot play. Those
# are only ever a BODY layer, transposed up, under a bright transient ('stop2',
# 'accent'): measured 2026-11-22, see AUDIO_V3_NOTES.txt. A tuple is
# (file, semitones).
PALETTE = {
    'spray': {
        'btn': 'interface-sounds/click_003', 'btn2': 'interface-sounds/scratch_002',
        'spin': 'interface-sounds/maximize_004',
        'stop': ('impact-sounds/impactMetal_light_001', -4), 'stop2': ('impact-sounds/impactTin_medium_002', 3),
        'block': ('impact-sounds/impactMetal_heavy_001', 0), 'block2': ('impact-sounds/impactMetal_light_004', -6),
        # 11-28: the scatter is the metro: its doors unlatch, shut, slide open (Lumina) instead of a metal tick
        'scatter': ['lumina/electric-metro-door-unlatches', 'lumina/electric-metro-door-unlatches', 'lumina/electric-metro-door-shuts-into-seal', 'lumina/electric-metro-door-slides-open', 'lumina/electric-metro-door-slides-open'],
        'coin': 'rpg-audio/handleCoins', 'coin2': 'lumina/coin-counter-count-batch', 'stack': 'casino-audio/chips-stack-2',
        'vial': 'impact-sounds/impactGlass_light_001',
        'hit': 'impact-sounds/impactMetal_heavy_003', 'accent': ('impact-sounds/impactMetal_light_002', -5),
        'bell': 'impact-sounds/impactBell_heavy_003',
        # 11-28: the charge rises as a spray's hiss (Lumina mister), not a sci-fi phaser
        'rise': 'lumina/irrigation-mister-loop', 'whoosh': 'interface-sounds/maximize_007', 'thud': 'impact-sounds/impactMetal_medium_000',
        'door_in': 'interface-sounds/maximize_002', 'door_out': 'interface-sounds/minimize_003',
    },
    'gallery': {
        'btn': 'ui-audio/click3', 'btn2': None,
        'spin': 'rpg-audio/bookFlip2',
        'stop': ('impact-sounds/impactPlate_light_001', 4), 'stop2': ('ui-audio/click5', 0),
        'block': ('impact-sounds/impactPlate_medium_001', 2), 'block2': ('rpg-audio/doorClose_1', -2),
        'scatter': ['impact-sounds/impactGlass_light_000', 'impact-sounds/impactGlass_light_001', 'impact-sounds/impactGlass_light_002', 'impact-sounds/impactGlass_light_003', 'impact-sounds/impactGlass_light_004'],
        'coin': 'rpg-audio/handleCoins2', 'coin2': 'casino-audio/chips-handle-3', 'stack': 'impact-sounds/impactGlass_light_003',
        'vial': 'impact-sounds/impactGlass_medium_001',
        'hit': 'impact-sounds/impactPlate_medium_000', 'accent': ('impact-sounds/impactGlass_light_002', -3),
        'bell': 'impact-sounds/impactBell_heavy_000',
        'rise': 'rpg-audio/creak1', 'whoosh': 'rpg-audio/cloth4', 'thud': 'rpg-audio/doorClose_2',
        'door_in': 'rpg-audio/doorOpen_1', 'door_out': 'rpg-audio/doorClose_3',
    },
    'fjord': {
        'btn': ('impact-sounds/impactWood_light_002', 7), 'btn2': 'ui-audio/click4',
        'spin': 'rpg-audio/cloth4',
        'stop': ('impact-sounds/impactWood_medium_001', 7), 'stop2': ('rpg-audio/handleSmallLeather2', 0),
        'block': ('impact-sounds/impactWood_heavy_002', 5), 'block2': ('impact-sounds/impactPlate_light_001', -2),
        'scatter': ['impact-sounds/impactPlate_light_000', 'impact-sounds/impactPlate_light_001', 'impact-sounds/impactPlate_light_002', 'impact-sounds/impactPlate_light_003', 'impact-sounds/impactPlate_light_004'],
        'coin': 'rpg-audio/handleCoins', 'coin2': 'rpg-audio/handleSmallLeather2', 'stack': 'impact-sounds/impactPlate_light_004',
        'vial': 'rpg-audio/metalPot2',
        'hit': 'impact-sounds/impactPlate_medium_001', 'accent': ('impact-sounds/impactPlate_light_003', 2),
        'bell': 'impact-sounds/impactBell_heavy_003',
        'rise': 'rpg-audio/creak2', 'whoosh': 'rpg-audio/cloth4', 'thud': ('impact-sounds/impactWood_heavy_004', 5),
        'door_in': 'rpg-audio/doorOpen_2', 'door_out': 'rpg-audio/doorClose_1',
    },
}
# Octave added on top of the tonic tuning: the pizzicato family is cello-low
# (centroid ~400 Hz); an octave up it is a violin pizzicato.
JINGLE_OCTAVE = {'spray': 0, 'gallery': 12, 'fjord': 0}
# A second copy of the tune an octave higher (semitones, gain): pizzicato stays
# dull even an octave up (1-4 kHz share ~0.2), a violin line doubling it carries.
JINGLE_DOUBLE = {'gallery': (12, .5)}

# Jingle numbers per cue (same indices in every family; durations differ a little).
JINGLES = {
    # sax 03/07/12/13 are low-register tunes (1-4 kHz share 0.07-0.14); 00/01/02/16 carry (0.21)
    'spray':   {'line': [0], 'plus': [2], 'ladder': [1, 16], 'release': [16], 'bell': [1, 16], 'intro': [1, 2], 'outro': [2, 0], 'cap': [1, 2],
                'tiers': [[1], [1, 16], [2, 1], [0, 2, 1], [1, 2, 0, 16]]},
    'gallery': {'line': [0], 'plus': [3], 'ladder': [7], 'release': [16], 'bell': [7], 'intro': [1, 7], 'outro': [2, 12], 'cap': [7, 3],
                'tiers': [[1], [1, 13], [12, 3], [13, 3, 7], [1, 12, 3, 7]]},
    'fjord':   {'line': [0], 'plus': [11], 'ladder': [15], 'release': [3], 'bell': [15], 'intro': [15, 11], 'outro': [11, 9], 'cap': [15, 11],
                'tiers': [[11], [9, 11], [10, 15], [3, 11, 15], [9, 10, 11, 15]]},
}


def peaking(x, f0, gain_db, q=0.8):
    a_ = 10 ** (gain_db / 40)
    w = 2 * math.pi * f0 / SR
    alpha = math.sin(w) / (2 * q)
    b = [1 + alpha * a_, -2 * math.cos(w), 1 - alpha * a_]
    a = [1 + alpha / a_, -2 * math.cos(w), 1 - alpha / a_]
    return signal.lfilter(b, a, x, axis=0).astype(np.float32)


# 2026-11-25 (user: "音效太小"): the functional cues were mastered for a quiet bed (reel_stop peaked
# at -16 dBFS and played at 0.38, ~-25 dBFS against music at -20 LUFS / -7.6 dBTP) and vanished under
# the music on a phone. Their peaks now sit at -4..-7 dBFS; the runtime volumes went up with them and a
# master compressor (game/masterBus.ts) keeps the sum off the ceiling.
LOUDER = {'btn': -9, 'spin': -6, 'reel_stop': -5, 'reel_stop_block': -4, 'vial_fill': -7, 'line_win': -6,
          'plus_spins': -6, 'ladder_step': -6, 'wild_charge': -6, 'transition': -5, 'cast_release': -5,
          'cast_impact': -4, 'convert_charge': -7, 'convert_gold': -4, 'convert_seal': -5}


class StudioV3(Studio):
    def __init__(self, root, theme):
        super().__init__(root, theme)
        self.kdir = self.raw / 'kenney'
        self.kdir.mkdir(exist_ok=True)
        self.kfile = self.src / 'KENNEY_SOURCES.json'
        self.ksources = {}
        if self.kfile.exists():
            for row in json.loads(self.kfile.read_text(encoding='utf-8')):
                self.ksources[row['id']] = row
        self.sources.update(self.ksources)
        self.pal = PALETTE[theme]
        self.jn = JINGLES[theme]
        self.tune_cache = {}

    def music(self, feature):
        if self.theme == 'spray':
            return arrange_spray_music(self, feature)
        return super().music(feature)

    def refresh_music_metadata(self, arrangement):
        arrangement['meter'] = '4/4 (32 bars)' if self.theme == 'spray' else arrangement['meter']
        arrangement['files'].update(self.metrics)
        return arrangement

    def rebuild_music(self):
        """Regenerate music while retaining the shipped cue and ambience metadata."""
        for feature in (False, True):
            self.music(feature)

        for path in (self.out / 'loop_windows.json', self.root / 'src/game/audioLoopWindows.json'):
            windows = json.loads(path.read_text(encoding='utf-8'))
            windows.update(self.loops)
            path.write_text(json.dumps(windows, indent=2) + '\n', encoding='utf-8')

        license_path = self.src / 'LICENSES.json'
        music_files = {row['output_filename'] for row in self.licenses}
        licenses = json.loads(license_path.read_text(encoding='utf-8'))
        cue_licenses = [row for row in licenses if row['output_filename'] not in music_files]
        license_path.write_text(json.dumps(self.licenses + cue_licenses, ensure_ascii=False, indent=2) + '\n',
                                encoding='utf-8')

        arrangement_path = self.src / 'ARRANGEMENT.json'
        arrangement = self.refresh_music_metadata(json.loads(arrangement_path.read_text(encoding='utf-8')))
        arrangement_path.write_text(json.dumps(arrangement, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    # --- Kenney sources ----------------------------------------------------
    def kreg(self, rel):
        """'pack/name' or 'music-jingles/<family>NN' -> registered source key."""
        pack, name = rel.split('/', 1)
        if pack == 'lumina':
            # 2026-11-28 (user: the sounds should match each theme): a Lumina SFX render
            # (design/source/<theme>_audio/lumina/wa-<id>.wav, Lumina Open Game Audio License 1.0,
            # recordings under it CC0) used as an object layer like a Kenney file
            key = 'k_lum_' + name
            if key not in self.sources:
                src = self.src / 'lumina' / f'wa-{name}.wav'
                if not src.exists():
                    raise FileNotFoundError(src)
                dst = self.kdir / f'lum_{name}.wav'
                shutil.copy2(src, dst)
                data = dst.read_bytes()
                row = dict(id=key, source_url='https://github.com/LuminaBench/lumina-sfx', download_url='https://github.com/LuminaBench/lumina-sfx',
                           author=f'Lumina SFX recipe {name}', license='LuminaOGAL-1.0', original_filename=f'wa-{name}.wav',
                           source_file=f'kenney/lum_{name}.wav', file=f'kenney/lum_{name}.wav', sha256=hashlib.sha256(data).hexdigest(),
                           output_filename='', midi=None, bytes=len(data))
                self.sources[key] = row
                self.ksources[key] = row
            return key
        if pack == 'music-jingles':
            path = KENNEY / pack / 'Audio' / (name + '.ogg')
        else:
            path = KENNEY / pack / 'Audio' / (name + '.ogg')
        stem = Path(name).name
        key = 'k_' + stem
        if key not in self.sources:
            if not path.exists():
                raise FileNotFoundError(path)
            dst = self.kdir / (stem + '.ogg')
            if not dst.exists():
                shutil.copy2(path, dst)
            data = dst.read_bytes()
            row = dict(id=key, source_url=f'https://kenney.nl/assets/{pack}', download_url=f'https://kenney.nl/assets/{pack}',
                       author='Kenney (www.kenney.nl)', license='CC0-1.0', original_filename=f'{pack}/Audio/{name}.ogg',
                       source_file='kenney/' + stem + '.ogg', file='kenney/' + stem + '.ogg', sha256=hashlib.sha256(data).hexdigest(),
                       output_filename='', midi=None, bytes=len(data))
            self.sources[key] = row
            self.ksources[key] = row
        return key

    def jingle(self, n):
        return self.kreg(f'music-jingles/{JINGLE_DIR[self.theme]}{n:02d}')

    def tonic_shift(self, key):
        """Semitones that move the jingle's final tonic onto D (pitch class 2), biased upward."""
        if key in self.tune_cache:
            return self.tune_cache[key]
        x = self.rawsound(key).mean(axis=1)
        tail = x[int(len(x) * 0.55):]
        spec = np.abs(np.fft.rfft(tail * np.hanning(len(tail))))
        freqs = np.fft.rfftfreq(len(tail), 1 / SR)
        chroma = np.zeros(12)
        band = (freqs > 90) & (freqs < 1800)
        midi = 69 + 12 * np.log2(freqs[band] / 440)
        np.add.at(chroma, np.round(midi).astype(int) % 12, spec[band] ** 2)
        pc = int(np.argmax(chroma))
        # Onto D, preferring up (-3..+8): these families sit low (sax 600-900 Hz
        # centroid, hits 70% below 300 Hz) and a phone loses that register.
        shift = ((2 - pc + 3) % 12) - 3
        self.tune_cache[key] = shift
        return shift

    def ksample(self, key, semi=0.0, duration=None, offset=0.0, reverse=False):
        self.used.add(key)
        x = self.rawsound(key)[int(offset * SR):].copy()
        if semi:
            ratio = 2 ** (semi / 12)
            x = signal.resample(x, max(1, round(len(x) / ratio))).astype(np.float32)
        if duration is not None:
            n = int(duration * SR)
            x = x[:n]
            if len(x) < n:
                x = np.pad(x, ((0, n - len(x)), (0, 0)))
        if reverse:
            x = x[::-1].copy()
        f = min(int(.03 * SR), max(1, len(x) // 4))
        a = min(int(.002 * SR), max(1, len(x) // 8))
        x[:a] *= np.linspace(0, 1, a)[:, None]
        x[-f:] *= np.linspace(1, 0, f)[:, None]
        return x

    def kput(self, mix, rel_or_key, t=0.0, gain=.3, semi=0.0, duration=None, pan=0.0, offset=0.0, reverse=False, wrap=False, tune=False):
        if isinstance(rel_or_key, tuple):  # (path, transpose) from the palette
            rel_or_key, base = rel_or_key
            semi += base
        key = rel_or_key if rel_or_key.startswith('k_') else self.kreg(rel_or_key)
        if tune:
            semi += self.tonic_shift(key)
        x = self.ksample(key, semi, duration, offset, reverse) * gain
        x[:, 0] *= min(1, 1 - pan)
        x[:, 1] *= min(1, 1 + pan)
        pos = round(t * SR)
        if wrap:
            for a in range(0, len(x), len(mix)):
                part = x[a:a + len(mix)]
                p = (pos + a) % len(mix)
                n = min(len(part), len(mix) - p)
                mix[p:p + n] += part[:n]
                mix[:len(part) - n] += part[n:]
        else:
            n = min(len(x), len(mix) - pos)
            if n > 0:
                mix[pos:pos + n] += x[:n]
        return len(x) / SR

    def jseq(self, mix, numbers, t=0.0, gain=.5, gap=.06, semi=0.0, accent=None, accent_gain=.25):
        """Jingles one after another (each tuned to D); an object accent on every downbeat."""
        for n in numbers:
            if t >= len(mix) / SR - .05:
                break
            if accent:
                self.kput(mix, accent, t, accent_gain)
            j = self.new(len(mix) / SR - t if t < len(mix) / SR else 0.0)
            used = self.kput(j, self.jingle(n), 0, gain, semi=semi + JINGLE_OCTAVE[self.theme], tune=True)
            if self.theme in JINGLE_DOUBLE:
                up, g2 = JINGLE_DOUBLE[self.theme]
                self.kput(j, self.jingle(n), 0, gain * g2, semi=semi + JINGLE_OCTAVE[self.theme] + up, tune=True)
            j = peaking(j, 3000, 4.0, q=.8)  # the tune's own presence, before the cue-wide EQ
            pos = round(t * SR)
            mix[pos:pos + len(j)] += j[:len(mix) - pos]
            t += used + gap
        return t

    # --- mastering (v2 chain; only the effect EQ changed) --------------------
    def write(self, name, x, peak=None, loop=False, bgm=False):
        if bgm:
            return super().write(name, x, peak, loop, bgm)
        peak = LOUDER.get(name, peak)
        # Phone speakers reproduce little below ~300 Hz: the small, repeated
        # cues are cut higher so their energy sits where it is heard; the
        # musical cues keep a body but lose the boom of drums and drones.
        low = {'btn': 300, 'reel_stop': 220, 'vial_fill': 250, 'line_win': 180, 'spin': 160,
               'reel_stop_block': 120}.get(name, 140 if not name.startswith('scatter_') else 200)
        x = signal.sosfilt(signal.butter(2, low, fs=SR, btype='highpass', output='sos'), x, axis=0).astype(np.float32)
        top = {'btn': 9000, 'reel_stop': 8000, 'coin_shimmer': 7000, 'reel_tension': 6000}.get(name, 12000)
        x = signal.sosfilt(signal.butter(2, top, fs=SR, btype='lowpass', output='sos'), x, axis=0).astype(np.float32)
        x = peaking(x, 250, -3.0, q=.7)
        x = peaking(x, 2500, 4.0, q=.7)
        # Loudness ladders are set AFTER the EQ: filtering moves each file's RMS
        # differently, which broke the rising order when set inside cue().
        rms_target = None
        if name in ['coin_shimmer', 'reel_tension']:
            rms_target = -29.5 if name == 'coin_shimmer' else -31
        elif name.startswith('scatter_'):
            rms_target = -26 + 1.8 * (int(name[-1]) - 1)
        elif name.startswith('win_tier_'):
            rms_target = -22.5 + ['big', 'super', 'mega', 'epic', 'max'].index(name.removeprefix('win_tier_'))
        if rms_target is not None:
            x *= 10 ** (rms_target / 20) / max(np.sqrt(np.mean(x * x)), 1e-9)
            peak = None
        # v2's write() would low-pass again; hand it a copy with its filters
        # neutralised by writing through the shared tail of the chain instead.
        return self._finish(name, x, peak, loop)

    def _finish(self, name, x, peak, loop):
        x = self.room(x, .09, loop)
        if peak is not None:
            x *= 10 ** (peak / 20) / max(np.max(np.abs(x)), 1e-9)
        tp = np.max(np.abs(signal.resample_poly(x, 4, 1, axis=0)))
        if tp > 10 ** (-1.5 / 20):
            x *= 10 ** (-1.5 / 20) / tp
        if loop:
            core = len(x)
            n = min(round(.016 * SR), len(x) // 20)
            q = np.linspace(0, 1, n)[:, None]
            x[:n] *= q
            x[-n:] *= 1 - q
            tail = x[:round(.12 * SR)].copy()
            tail *= np.linspace(1, 0, len(tail))[:, None] ** 2
            tail[-round(.055 * SR):] = 0
            x = np.concatenate([x, tail])
            self.loops[name] = {'start': 0, 'end': core / SR, 'frames': core, 'sample_rate': SR, 'postroll': .12}
        else:
            n = min(round(.075 * SR), len(x) // 3)
            x[-n:] *= np.linspace(1, 0, n)[:, None] ** 2
            x[-round(.052 * SR):] = 0
        filename = 'sfx/' + name + '.wav'
        master = self.src / 'masters' / f'{name}.wav'
        master.parent.mkdir(exist_ok=True)
        wavfile.write(master, SR, (np.clip(x, -1, 1) * 32767).astype('<i2'))
        shutil.copy2(master, self.out / filename)
        self.provenance(filename)
        self.metrics[name] = {'duration': len(x) / SR, 'recordings': sorted(self.used),
                              'arrangement': 'v3: Kenney CC0 object layer + theme recordings'}
        return x

    # --- cues ---------------------------------------------------------------
    def cue(self, name):
        self.used = set()
        theme, P, J = self.theme, self.pal, self.jn
        sec = .52 if theme == 'spray' and name == 'line_win' else V2['DUR'][name]
        loop = name in ['coin_shimmer', 'reel_tension']
        x = self.new(sec)
        lead = {'fjord': 'pluck', 'gallery': 'harpsi', 'spray': 'piano'}[theme]
        swish = {'fjord': 'cloth', 'gallery': 'cloth', 'spray': 'spray'}[theme]
        drum = {'fjord': 'frame', 'gallery': 'thump', 'spray': 'bassdrum'}[theme]
        drone = {'fjord': 'horn', 'gallery': 'harp', 'spray': 'brass'}[theme]

        def hit(key, t=0, g=.3, d=.22, n=None, **kw):
            self.put(x, key, t, g, d, note=n, **kw)

        def phrase(notes, t=0, step=.13, g=.24, inst=lead, hold=.3):
            for i, n in enumerate(notes):
                hit(inst, t + i * step, g, hold, n)

        target = -8.0
        if name == 'btn':
            self.kput(x, P['btn'], 0, .35 if theme == 'fjord' else .5, semi=0 if theme == 'fjord' else 2)
            if P['btn2']:
                self.kput(x, P['btn2'], .004, .35 if theme == 'fjord' else .08, semi=0 if theme == 'fjord' else 5, duration=.08)
            target = -20
        elif name == 'spin':
            self.kput(x, P['spin'], 0, .6 if theme == 'gallery' else .45, semi=-2, duration=.5)
            if theme == 'spray':
                hit('spray', g=.16, d=.32, offset=.1)
                hit('bassdrum', g=.22, d=.22)
            elif theme == 'gallery':
                phrase([74, 77, 81], step=.065, g=.08, inst='pizz', hold=.22)
            else:
                hit('frame', g=.26, d=.26)
                self.kput(x, P['rise'], .02, .10, semi=-3, duration=.3)
            target = -14
        elif name == 'reel_stop':
            self.kput(x, P['stop'], 0, .4 if theme == 'fjord' else .55)
            self.kput(x, P['stop2'], .004, .45 if theme == 'fjord' else .22)
            if theme == 'fjord':
                self.kput(x, P['scatter'][0], .002, .12, semi=8, duration=.18)  # shield-rim tick
            target = -16
        elif name == 'reel_stop_block':
            self.kput(x, P['block'], 0, .45)
            self.kput(x, P['block2'], .006, .4)
            self.kput(x, P['stop'], .003, .3, semi=-2)  # the bright edge of the block landing
            hit('thump', t=.012, g=.06, d=.3)
            target = -12
        elif name.startswith('scatter_'):
            level = int(name[-1])
            self.kput(x, P['scatter'][level - 1], 0, .7, semi=2 * (level - 1) + (3 if theme == 'fjord' else 0))
            phrase([74, 77, 81, 84, 86][:level], t=.02, step=.08, g=.09, inst='chime', hold=.4)
            if level >= 4:
                self.kput(x, P['bell'], .05, .12 * (level - 3), semi=5 + level)
            x *= 10 ** ((-26 + 1.8 * (level - 1)) / 20) / max(np.sqrt(np.mean(x * x)), 1e-9)
            target = None
        elif name == 'coin_shimmer':
            # v2's attack-free sustain bed, quieter, plus coins handled around the loop
            inst = {'fjord': 'bow', 'gallery': 'violin', 'spray': 'piano'}[theme]
            hop = sec / 5
            grain_n = round(hop * 2 * SR)
            for ni, note in enumerate([50, 57, 62]):
                source = self.sample(inst, 1.35, note)
                start = round((.16 + ni * .04) * SR)
                grain = source[start:start + grain_n].copy()
                if len(grain) < grain_n:
                    grain = np.pad(grain, ((0, grain_n - len(grain)), (0, 0)))
                grain *= np.hanning(grain_n)[:, None] * (.14 if ni == 0 else .08)
                for j in range(5):
                    pos = round((j * hop + ni * .11) * SR) % len(x)
                    c = min(len(grain), len(x) - pos)
                    x[pos:pos + c] += grain[:c]
                    x[:len(grain) - c] += grain[c:]
            for i, t in enumerate([0.05, .52, 1.01, 1.47]):
                self.kput(x, P['coin'] if i % 2 == 0 else P['coin2'], t, .2, semi=3 + (i % 3), duration=.45, pan=(-.25, .25)[i % 2], wrap=True)
            target = None
        elif name == 'reel_tension':
            inst = {'fjord': 'bow', 'gallery': 'violin', 'spray': 'piano'}[theme]
            hop = sec / 5
            grain_n = round(hop * 2 * SR)
            for ni, note in enumerate([50, 57, 62]):
                source = self.sample(inst, 1.35, note)
                start = round((.16 + ni * .04) * SR)
                grain = source[start:start + grain_n].copy()
                if len(grain) < grain_n:
                    grain = np.pad(grain, ((0, grain_n - len(grain)), (0, 0)))
                grain *= np.hanning(grain_n)[:, None] * (.22 if ni == 0 else .13)
                for j in range(5):
                    pos = round((j * hop + ni * .11) * SR) % len(x)
                    c = min(len(grain), len(x) - pos)
                    x[pos:pos + c] += grain[:c]
                    x[:len(grain) - c] += grain[c:]
            for t in [0, .24, 1.2, 1.44]:
                self.kput(x, P['stop'], t, .05 if t % 1.2 == 0 else .03, semi=-5, wrap=True)
            target = None
        elif name == 'line_win' and theme == 'spray':
            # One can press across the whole straight-line sweep, with a soft release.
            hit('spray', t=.003, g=.78, d=.425, offset=3.045)
            self.kput(x, P['btn'], 0, .09, semi=4, duration=.035)
            phrase([81, 86], t=.29, step=.072, g=.038, inst='chime', hold=.095)
        elif name == 'line_win':
            self.jseq(x, J['line'], 0, .55)
            self.kput(x, P['coin2'], .02, .14, semi=2, duration=.4)
            target = -15
        elif name == 'vial_fill':
            self.kput(x, P['vial'], 0, .45, semi=4)
            hit(swish, t=.01, g=.05, d=.22, offset=.4)
            phrase([69, 74], t=.05, step=.09, g=.1, inst='harp' if theme == 'gallery' else lead, hold=.2)
            target = -17
        elif name == 'ladder_step':
            self.kput(x, P['accent'], 0, .4)
            if theme == 'fjord':
                phrase([62, 65, 69, 74], t=.03, step=.16, g=.2, inst='horn', hold=.5)
                self.kput(x, P['bell'], .02, .14, semi=-5)
            else:
                self.jseq(x, J['ladder'], .02, .55)
            target = -10
        elif name == 'plus_spins':
            self.jseq(x, J['plus'], 0, .55)
            self.kput(x, P['stack'], .01, .3, semi=1)
            target = -11
        elif name == 'wild_charge':
            self.kput(x, P['rise'], .1, .22, semi=-4, duration=1.3)
            if theme == 'spray':
                hit('spray', g=.16, d=1.25, offset=.1, reverse=True)
            elif theme == 'gallery':
                hit('stone_scrape', g=.12, d=1.3, offset=.05)
            else:
                for i in range(12):
                    hit('frame', i * .115, g=.03 + i * .008, d=.14)
                hit('choir', g=.05, d=1.1, n=50, offset=.4)
            for i, n in enumerate([50, 57, 62, 65]):
                hit('bow' if theme == 'fjord' else 'violin' if theme == 'gallery' else 'piano', i * .18, g=.09, d=.85, n=n)
            target = -11
        elif name == 'wild_release':
            self.kput(x, P['hit'], 0, .4, semi=-2)
            self.kput(x, P['accent'], .002, .35)
            self.jseq(x, J['release'], .03, .45)
            if theme == 'fjord':
                phrase([62, 69, 74], t=.08, step=.13, g=.16, inst='horn', hold=.55)
            elif theme == 'spray':
                hit('spray', t=.01, g=.1, d=.35, offset=1.0)
            else:
                self.kput(x, P['vial'], .05, .2, semi=7)
            target = -8
        elif name == 'transition':
            self.kput(x, P['whoosh'], 0, .4, semi=-3)
            hit(swish, g=.16, d=1.6, offset=.3)
            if theme == 'gallery':
                hit('stone_scrape', g=.1, d=1.5, offset=.05)
            self.kput(x, P['thud'], .9, .35, semi=-2)
            target = -12
        elif name == 'feature_bell':
            self.kput(x, P['bell'], 0, .4, semi=-2 if theme != 'fjord' else -7)
            if theme == 'gallery':
                hit('clock_bell', g=.15, d=2.1, offset=50)
                self.jseq(x, J['bell'], .25, .45)
            elif theme == 'fjord':
                phrase([62, 65, 69, 74], t=.05, step=.23, g=.2, inst='horn', hold=.9)
                self.jseq(x, J['bell'], 1.0, .35)
            else:
                self.jseq(x, J['bell'], .05, .55)
                hit('brass', g=.06, d=1.3, n=62)
            target = -7
        elif name in ['fs_intro', 'fs_outro', 'win_cap']:
            key = {'fs_intro': 'intro', 'fs_outro': 'outro', 'win_cap': 'cap'}[name]
            self.kput(x, P['door_in'] if name != 'fs_outro' else P['door_out'], 0, .3, semi=-2)
            self.kput(x, P['hit'], .12, .25, semi=-2)
            self.jseq(x, J[key], .12, .55, accent=P['accent'], accent_gain=.25)
            for n in [57, 62]:
                hit(drone, g=.03, d=1.5, n=n + 12)
            hit(drum, g=.08, d=.35)
            if theme == 'fjord' and name != 'fs_outro':
                hit('choir', t=.3, g=.08, d=1.4, n=62, offset=.4)
            if name == 'win_cap':
                self.kput(x, P['bell'], .02, .25, semi=-4)
                self.kput(x, P['coin'], .4, .2, semi=2)
            target = -4.5 if name == 'win_cap' else -8
        elif name.startswith('win_tier_'):
            level = ['big', 'super', 'mega', 'epic', 'max'].index(name.removeprefix('win_tier_'))
            self.kput(x, P['hit'], 0, .3, semi=-2)
            self.jseq(x, J['tiers'][level], .04, .55, gap=.05, accent=P['accent'], accent_gain=.22 + .03 * level)
            if level >= 1:
                for j in range(level + 1):
                    hit(drum, j * .64, g=.06, d=.3)
            if level >= 2:
                for i in range(level):
                    self.kput(x, P['coin'], .3 + i * .7, .12 + .02 * level, semi=1 + i, duration=.6, pan=(-.3, .3)[i % 2])
                for n in [57, 62]:
                    hit(drone, g=.022, d=sec - .12, n=n + 12)
            if level >= 3:
                self.kput(x, P['bell'], .02, .12 + .04 * (level - 3), semi=-4)
                if theme == 'fjord':
                    hit('choir', t=.3, g=.05 + (level - 3) * .015, d=min(1.7, sec - .45), n=62, offset=.4)
            x *= 10 ** ((-22.5 + 1.0 * level) / 20) / max(np.sqrt(np.mean(x * x)), 1e-9)
            target = None
        # 2026-11-26 (user: the Spray Monkey conversion as spray paint, with its sound): the can is shaken,
        # sprays, the paint lands wet, and the WILD is sprayed on (cap click, spray burst, one bright note)
        elif name == 'cast_release' and theme == 'spray':
            for k, t in enumerate((0.0, 0.07)):
                self.kput(x, P['scatter'][k + 2], t, .16, semi=9, duration=.06)
            hit('spray', t=.08, g=.7, d=.4, offset=.2)
            self.kput(x, P['whoosh'], .1, .18, semi=5, duration=.35)
            target = -5
        elif name == 'cast_impact' and theme == 'spray':
            self.kput(x, P['thud'], 0, .35, semi=3)
            hit('spray', t=0, g=.5, d=.3, offset=.9)
            self.kput(x, P['accent'], .01, .2, semi=6, duration=.2)
            phrase([81, 86], t=.06, step=.06, g=.06, inst='chime', hold=.4)
            target = -4
        elif name == 'convert_gold' and theme == 'spray':
            self.kput(x, P['btn'], 0, .4, semi=7, duration=.06)
            # the hiss leads (user: the spray was too quiet), the note sits under it
            hit('spray', t=.03, g=.8, d=.6, offset=.4)
            phrase([86], t=.16, step=.1, g=.05, inst='chime', hold=.5)
            self.kput(x, P['vial'], .14, .08, semi=9)
            target = -4
        elif name == 'cast_release':
            # the swarm leaves the prop on the snap: a lifting whoosh, the theme's own hiss, a bright tick
            self.kput(x, P['whoosh'], 0, .42, semi=2, duration=.52)
            hit(swish, t=0, g=.12, d=.46, offset=.15)
            self.kput(x, P['accent'], .008, .22, semi=5, duration=.2)
            target = -12
        elif name == 'cast_impact':
            # it lands on the first person: a soft body under a bright strike, a short shimmer above
            self.kput(x, P['hit'], 0, .3, semi=-1)
            self.kput(x, P['accent'], .003, .32, semi=2)
            phrase([74, 81, 86], t=.04, step=.05, g=.07, inst='chime', hold=.45)
            target = -11
        elif name == 'convert_charge':
            # a cell gathers: a short rising tick under one held note of the tune's key
            self.kput(x, P['rise'], 0, .16, semi=0, duration=.42)
            hit(lead, t=0, g=.08, d=.42, n=69)
            target = -16
        elif name == 'convert_gold':
            # the colour change: a quick gilded run up (D Dorian) over a soft ring, the glass of the vial
            phrase([69, 74, 77, 81, 86], t=0, step=.075, g=.1, inst='chime', hold=.5)
            self.kput(x, P['bell'], .26, .12, semi=7)
            self.kput(x, P['vial'], .02, .12, semi=5)
            if theme == 'spray':
                hit('spray', t=0, g=.06, d=.4, offset=.2)
            target = -11
        elif name == 'convert_seal':
            # a person holds: the seal stamps down
            self.kput(x, P['thud'], 0, .45)
            self.kput(x, P['stop2'], .004, .3)
            target = -12
        else:
            raise ValueError(name)
        return self.write(name, x, peak=target, loop=loop)

    def run(self):
        super().run()
        self.kfile.write_text(json.dumps(sorted(self.ksources.values(), key=lambda r: r['id']), ensure_ascii=False, indent=2), encoding='utf-8')
        arr = self.refresh_music_metadata(json.loads((self.src / 'ARRANGEMENT.json').read_text(encoding='utf-8')))
        arr['version'] = 3
        arr['policy'] = 'Music: original arrangements from CC0 real recordings (v2). Effects (v3): Kenney CC0 recordings as the object layer, transposed/EQ\'d and layered with the theme recordings; jingles tuned to D.'
        arr['kenney'] = {'jingle_family': JINGLE_DIR[self.theme].split('/')[0], 'palette': PALETTE[self.theme],
                         'jingle_tonic_shift': {k: v for k, v in sorted(self.tune_cache.items())}}
        (self.src / 'ARRANGEMENT.json').write_text(json.dumps(arr, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    import sys
    StudioV3(sys.argv[1], sys.argv[2]).run()
