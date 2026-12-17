"""Mix Laser Shrimp's cues and loops from archived recordings and Lumina renders."""
import hashlib
import json
from functools import lru_cache
from math import gcd
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

APP = Path(__file__).resolve().parents[1]
SOURCE = APP / 'design/source/laser_audio'
OUTPUT = APP / 'static/assets/audio/laser-shrimp'
RATE = 44_100
MUSIC_BEATS = 32
LICENSES = json.loads((SOURCE / 'LICENSES.json').read_text(encoding='utf8'))


@lru_cache(maxsize=24)
def load(name):
    entry = LICENSES[name]
    path = SOURCE / entry['raw_file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == entry['sha256'], path
    signal, rate = sf.read(path, dtype='float32', always_2d=True)
    signal = signal.mean(axis=1)
    divisor = gcd(rate, RATE)
    signal = resample_poly(signal, RATE // divisor, rate // divisor)
    onset = np.flatnonzero(np.abs(signal) > np.max(np.abs(signal)) * .012)[0]
    signal = signal[max(0, onset - 28):]
    return signal / max(.001, np.max(np.abs(signal)))


@lru_cache(maxsize=256)
def clip(name, length, pitch=0, lowpass=0, reverse=False, source_start=0, highpass=0,
         attack_time=.003, tail_time=.052):
    raw = load(name)
    position = source_start * RATE + np.arange(round(length * RATE)) * 2 ** (pitch / 12)
    signal = np.interp(position, np.arange(len(raw)), raw, right=0)
    if lowpass:
        signal = sosfilt(butter(2, lowpass, fs=RATE, output='sos'), signal)
    if highpass:
        signal = sosfilt(butter(2, highpass, btype='highpass', fs=RATE, output='sos'), signal)
    if reverse:
        signal = signal[::-1].copy()
    attack = min(len(signal) // 5, round(attack_time * RATE))
    tail = min(len(signal) // 2, round((.007 if reverse else tail_time) * RATE))
    signal[:attack] *= np.linspace(0, 1, attack)
    signal[-tail:] *= np.linspace(1, 0, tail) ** 2
    return signal.astype('float32')


def layer(name, level, length, when=0, pitch=0, lowpass=0, reverse=False, pan=0,
          source_start=0, highpass=0, attack_time=.003, tail_time=.052):
    return when, level, pan, clip(name, length, pitch, lowpass, reverse, source_start, highpass,
                                 attack_time, tail_time)


def mix(length, *layers, stereo=False, loop=False):
    size = round(length * RATE)
    mixdown = np.zeros((size, 2) if stereo else size, dtype='float32')
    for delay, level, pan, signal in layers:
        start = round(delay * RATE)
        sample = signal * level
        if stereo:
            sample = sample[:, None] * np.sqrt(np.array([1 - pan, 1 + pan]) * .5)
        first = min(len(sample), size - start)
        mixdown[start:start + first] += sample[:first]
        if loop and first < len(sample):
            mixdown[:len(sample) - first] += sample[first:]
    assert np.max(np.abs(mixdown)) < .88
    return mixdown


def make_cues():
    bank = {}

    def cue(name, length, *layers):
        bank[name] = mix(length, *layers)

    for i in range(6):
        cue(f'reel{i}', .185, layer(f'metal{i + 1}', .34, .155, lowpass=3800 + i * 270),
            layer(f'wood{i % 3 + 1}', .21, .13, .012, -2, 2700),
            layer('kick', .11 if i < 5 else .22, .13, .019, -3, 330))
        cue(f'reelWeighted{i}', .19,
            layer(f'metal{i + 1}', .39, .13, lowpass=4300 + i * 230, attack_time=.001),
            layer('kick', .22 if i < 5 else .31, .15, .002, -3, 770, attack_time=.002),
            layer(f'wood{i % 3 + 1}', .20, .105, .007, -2, 3100, highpass=260, attack_time=.002),
            layer('metal2', .18 if i == 0 else .085, .083, .001, 1, 5100, highpass=920, attack_time=.001))

    materials = dict(crystal='glass', coil='metal2', shell='wood3', capsule='metal4',
                     coral='wood1', energy='plucked', beacon='metal5', wild='metal6')
    for art, source in materials.items():
        cue(f'reelContact{art}', .155, layer(source, .27, .14, lowpass=3900))
        cue(f'seat{art}', .105, layer(source, .17, .093, pitch=-3, lowpass=2400))
        cue(f'rebound{art}', .19, layer(source, .27, .15, pitch=-2, lowpass=4700),
            layer('kick', .16, .15, .014, -5, 420))

    for rung, factor in enumerate((2, 4, 8, 16)):
        cue(f'factor{factor}', .37,
            layer('lumina-factor', .23, .13, pitch=rung * 3 - 2, lowpass=5300),
            layer('keys', .29, .24, .023, rung * 3 + 9),
            layer('plucked', .19, .26, .073, rung * 3 + 16))
        if factor == 4:
            cue('tallyLock4', .19,
                layer('metal3', .33, .088, pitch=-1, lowpass=5900, highpass=480, attack_time=.001),
                layer('wood3', .14, .095, .004, -2, 3500, highpass=310, attack_time=.001),
                layer('marimba', .23, .13, .018, 16, 5700))
        else:
            cue(f'tallyLock{factor}', .15, layer('metal3', .13, .112, lowpass=4700),
                layer('marimba', .23, .12, .015, rung * 3 + 14))
    for i, pitch in enumerate((2, 5, 9, 14)):
        cue(f'beacon{i + 1}', .37, layer('keys', .34, .31, pitch=pitch + 12),
            layer('glass', .12, .277, .035, pitch, 5400))
        cue(f'beaconLink{i}', .19, layer('plucked', .31, .18, pitch=pitch + 7))
        cue(f'gateContact{i + 1}', .22, layer('bubble', .15, .16, pitch=-4, lowpass=2000),
            layer('marimba', .22, .175, .021, pitch - 5))

    for i, pitch in enumerate((2, 5, 9, 14, 17)):
        cue(f'tick{i}', .06, layer('wood2', .12, .055, lowpass=4900),
            layer('marimba', .16, .057, pitch=pitch + 7))
    for i, pitch in enumerate((2, 5, 9)):
        cue(f'line{i}', .265, layer('marimba', .29, .235, pitch=pitch + 9),
            layer('plucked', .14, .22, .026, pitch + 14))
    for i in range(4):
        cue(f'settlement{i}', .30, layer('kick', .17 + i * .05, .14, pitch=-3, lowpass=610),
            layer('metal4', .07 * i, .09, pitch=-2, lowpass=4200),
            layer('wood3', .058 * i, .093, .060, -3, 2900, highpass=280),
            *(layer('keys', .23 - j * .042, .18, .044 * j, 2 + i * 2 + offset)
              for j, offset in enumerate((0, 7, 12))))
    for i in range(1, 4):
        cue(f'tier{i}', .75, layer('kick', .36, .29, pitch=-4, lowpass=620),
            layer('shards', .19, .45, .045, -4, 4200),
            *(layer('keys', .24 - j * .028, .43, .044 * j, i * 3 + offset)
              for j, offset in enumerate((0, 7, 12, 17))))

    for hot in (0, 1):
        cue(f'charge{hot}', .48,
            layer('lumina-charge', .32 + hot * .09, .45, .022, hot * 2, 4900),
            layer('thrust', .19 + hot * .06, .46, pitch=-5, lowpass=2600, reverse=True),
            layer('plucked', .13, .30, .176, 8 + hot * 5, reverse=True))
        cue(f'lockOn{hot}', .12, layer('marimba', .3, .11, pitch=17 + hot * 5))
        cue(f'fire{hot}', .34,
            layer('lumina-overload' if hot else 'lumina-fire', .58 if hot else .46, .29 if hot else .21, lowpass=7800),
            layer('lumina-beam-cut', .20 if hot else .28, .15, .003, pitch=-2 if hot else 0,
                  lowpass=6800, highpass=820, attack_time=.001),
            layer('thrust', .24, .29, .014, -2 - hot * 4, 3700),
            layer(f'metal{4 + hot}', .14, .15, .006, lowpass=3900),
            layer('kick', .13 + .11 * hot, .16, .018, -5, 490))
        cue(f'impact{hot}', .26,
            layer('lumina-impact', .29 + .08 * hot, .19, pitch=-2 * hot, lowpass=6000, source_start=.013),
            layer('lumina-arc-snap', .20 + .055 * hot, .13, pitch=1 if hot else 0,
                  lowpass=6100, highpass=1150, attack_time=.001),
            layer('kick', .31, .23, pitch=-3 - hot * 2, lowpass=540),
            layer('glass' if hot else 'metal1', .28, .19, .005, -1, 4200))
        cue(f'beamTail{hot}', .18,
            layer('lumina-arc-snap', .15 + .04 * hot, .127, pitch=-2 - 3 * hot,
                  lowpass=3700, source_start=.027, highpass=470, attack_time=.006),
            layer('bubble', .075, .15, .016, 4 if hot else 1, 2800, highpass=290, attack_time=.019))
    cue('spin', .29, layer('metal2', .32, .18, lowpass=3200), layer('thrust', .21, .235, .035, -7, 2500))
    cue('quiet', .22, layer('wood3', .14, .20, pitch=-5, lowpass=1500))
    # Character foley (12-12): the shrimp is underwater, so his voice is bubbles plus a plucked chirp.
    # Rising tension while the fourth beacon reel is still spinning.
    cue('tension', 1.30,
        layer('thrust', .20, 1.25, pitch=-9, lowpass=1800, reverse=True, attack_time=.30),
        layer('glass', .10, 1.00, .25, 7, 6000, reverse=True),
        layer('keys', .14, .60, .70, 14),
        layer('keys', .12, .55, .95, 19))
    # Cheer: two bubble pops and an upward chirp, with a light brass clack from the suit.
    cue('cheerFoley', .55,
        layer('bubble', .22, .30, pitch=3, lowpass=5000),
        layer('bubble', .16, .28, .09, 8, 6000),
        layer('plucked', .20, .22, .05, 19),
        layer('plucked', .17, .22, .14, 24),
        layer('metal3', .08, .10, 0, 2, 4800, highpass=600))
    # Sigh on a dead spin: a deflating bubble and two falling notes.
    cue('sigh', .62,
        layer('bubble', .18, .45, pitch=-5, lowpass=2600),
        layer('thrust', .12, .50, .05, -10, 1400),
        layer('marimba', .14, .22, .12, 2),
        layer('marimba', .12, .25, .30, -3))
    cue('consoleOpen', .17, layer('metal4', .18, .11, lowpass=2900), layer('keys', .18, .12, .035, 5))
    for i, pitch in enumerate((2, 7, 12)):
        cue(f'consoleSelect{i}', .24, layer('marimba', .21, .19, pitch=pitch + 5),
            layer('keys', .20, .16, .067, pitch + 12))
    cue('factorHold', .17, layer('metal3', .14, .12, lowpass=2300), layer('marimba', .17, .13, .018, 7))
    cue('wildGather', .25, layer('shards', .24, .235, pitch=-1, lowpass=4600, reverse=True),
        layer('lumina-arc-snap', .11, .175, .058, -4, 4400, highpass=650, reverse=True))
    cue('wild', .39, layer('kick', .38, .235, pitch=-6, lowpass=760),
        layer('lumina-wild', .48, .29, .002, lowpass=6800, source_start=.078, attack_time=.001),
        layer('shards', .34, .18, .005, -1, 6500, highpass=480, attack_time=.001),
        layer('metal2', .15, .113, .010, -2, 5200, highpass=920, attack_time=.002))
    cue('aftershock', .20, layer('kick', .14, .17, pitch=-7, lowpass=530),
        layer('lumina-arc-snap', .105, .115, .011, -5, 3550, highpass=720, attack_time=.004),
        layer('metal2', .11, .092, .006, -2, 5200, highpass=920, attack_time=.002))
    cue('wildRead', .22, layer('lumina-factor', .26, .13, pitch=5, lowpass=5600, highpass=700),
        layer('plucked', .20, .17, .018, 14, 4800, highpass=450))
    cue('wildSeat', .17, layer('metal6', .16, .15, lowpass=2900, highpass=260),
        layer('wood3', .16, .115, .006, -3, 2800, highpass=205))
    cue('scoreOpen', .18, layer('metal4', .28, .15, lowpass=3500), layer('marimba', .14, .105, .031, 7))
    cue('scoreSeal', .24, layer('keys', .24, .17, pitch=14), layer('plucked', .19, .20, .027, 21))
    cue('scoreLift', .31, layer('bubble', .19, .25, pitch=3, lowpass=3000, reverse=True),
        layer('plucked', .19, .19, .092, 12))
    cue('scoreBank', .16, layer('metal3', .19, .10, pitch=1, lowpass=4500),
        layer('marimba', .21, .125, .012, 16))
    cue('haulLift', .47, layer('bubble', .24, .36, pitch=1, lowpass=3600, reverse=True),
        layer('plucked', .21, .24, .145, 8), layer('keys', .17, .22, .23, 15))
    cue('haulBank', .33, layer('metal3', .26, .12, pitch=-1, lowpass=5300),
        layer('kick', .26, .15, pitch=-4, lowpass=590),
        layer('wood3', .16, .105, .060, -3, 3200, highpass=260),
        layer('marimba', .25, .20, .010, 13), layer('keys', .19, .21, .06, 20))
    cue('dive', .63,
        layer('lumina-dive', .38, .61, lowpass=3800, source_start=.48,
              highpass=145, attack_time=.027, tail_time=.22),
        layer('thrust', .18, .39, pitch=-7, lowpass=2100, attack_time=.017),
        layer('bubble', .12, .29, .111, -4, 2650, highpass=245, attack_time=.020),
        layer('bubble', .28, .32, .092, 5, 5100, highpass=940, attack_time=.026, tail_time=.14))
    cue('surface', .69,
        layer('lumina-surface', .43, .66, lowpass=4100, highpass=170),
        layer('bubble', .22, .31, .07, 7, 4700, highpass=340),
        layer('bubble', .074, .24, .32, -1, 3200, highpass=220))
    cue('surfaceSeal', .94,
        layer('plucked', .115, .17, pitch=7, lowpass=3600),
        layer('lumina-factor', .055, .12, .012, -5, 3000),
        layer('lumina-surface', .48, .86, .055, lowpass=3500, source_start=.34,
              highpass=112, attack_time=.11, tail_time=.36),
        layer('bubble', .095, .22, .056, 4, 3900, highpass=270, attack_time=.04),
        layer('bubble', .10, .46, .45, -5, 2400, highpass=155, attack_time=.09, tail_time=.22))
    cue('bonus', .78, layer('kick', .28, .30, pitch=-5, lowpass=610),
        layer('metal3', .10, .09, pitch=-2, lowpass=4100, highpass=850, attack_time=.001),
        layer('plucked', .12, .25, .055, 14, 4400, highpass=240),
        *(layer('keys', .24, .34, .085 * i, pitch) for i, pitch in enumerate((2, 9, 14, 17, 21))))
    cue('bonusRefill', .39, *(layer('marimba', .22, .24, .058 * i, pitch)
        for i, pitch in enumerate((9, 14, 19))))
    cue('maxSalvage', 1.18, layer('kick', .38, .40, pitch=-4, lowpass=740),
        layer('shards', .29, .43, .065, -2, 5600),
        *(layer('keys', .26 - i * .028, .55, .07 + .09 * i, pitch)
          for i, pitch in enumerate((2, 9, 14, 17, 21, 26))))

    # Short attacks mark the frame. The recorded layers give each projectile a distinct rhythm and material.
    cue('ammoFireecho', .18,
        layer('lumina-fire', .34, .14, pitch=1, lowpass=7600, attack_time=.001),
        layer('plucked', .31, .11, pitch=12, highpass=560),
        layer('plucked', .15, .09, .047, 12, 4400))
    cue('ammoImpactecho', .18,
        layer('glass', .38, .12, pitch=4, lowpass=7400, highpass=500),
        layer('wood2', .21, .06, .004, 2, 4900))
    cue('ammoExtraecho', .18,
        layer('glass', .27, .125, pitch=7, lowpass=6700, highpass=600),
        layer('plucked', .30, .12, .013, 19, 6200))

    cue('ammoFirepierce', .16,
        layer('lumina-beam-cut', .52, .135, pitch=4, highpass=950, attack_time=.001),
        layer('metal4', .22, .08, .011, 3, 6000, highpass=700))
    cue('ammoImpactpierce', .125,
        layer('metal1', .41, .10, pitch=4, lowpass=7000, highpass=750, attack_time=.001),
        layer('lumina-impact', .19, .09, .006, 3, 5800, source_start=.013))
    cue('ammoExtrapierce', .15,
        layer('metal4', .34, .10, pitch=7, lowpass=7000, highpass=620, attack_time=.001),
        layer('lumina-beam-cut', .24, .096, .009, 5, 6100, highpass=1100))

    cue('ammoFiresplit', .19,
        layer('lumina-fire', .25, .13, pitch=3, lowpass=6800, attack_time=.001),
        layer('wood1', .26, .065, pitch=1, highpass=440, attack_time=.001),
        layer('marimba', .25, .12, .026, 16, 5600, highpass=620))
    cue('ammoImpactsplit', .125,
        layer('wood3', .39, .10, pitch=3, highpass=510, attack_time=.001),
        layer('marimba', .28, .10, .007, 14, 5500))
    cue('ammoExtrasplit', .18,
        layer('wood1', .25, .065, pitch=3, highpass=550, attack_time=.001),
        layer('marimba', .26, .12, .006, 14, 5300),
        layer('marimba', .21, .11, .032, 21, 5600))

    cue('ammoFirearc', .17,
        layer('lumina-arc-snap', .55, .13, pitch=-2, highpass=850, attack_time=.001),
        layer('lumina-beam-cut', .20, .095, .031, -5, 5900, highpass=1200))
    cue('ammoImpactarc', .16,
        layer('lumina-arc-snap', .49, .10, pitch=2, lowpass=7600, highpass=850, attack_time=.001),
        layer('metal2', .21, .10, .012, 4, 6200))
    cue('ammoExtraarc', .18,
        layer('lumina-arc-snap', .39, .095, pitch=5, highpass=950, attack_time=.001),
        layer('lumina-arc-snap', .23, .10, .038, -3, 5900, highpass=730))

    cue('ammoFiresonar', .22,
        layer('plucked', .39, .18, pitch=15, lowpass=6300, highpass=660),
        layer('bubble', .31, .16, .006, 7, 4800, highpass=400))
    cue('ammoImpactsonar', .20,
        layer('marimba', .28, .16, pitch=21, lowpass=6700, highpass=720),
        layer('bubble', .33, .15, .006, 10, 6200, highpass=630))
    cue('ammoExtrasonar', .23,
        layer('plucked', .28, .135, pitch=19, highpass=680),
        layer('plucked', .19, .145, .035, 15, 5400, highpass=630),
        layer('plucked', .12, .14, .072, 12, 5100, highpass=560))

    cue('ammoFiremagnet', .20,
        layer('metal3', .39, .09, pitch=-1, lowpass=5500, highpass=570, attack_time=.001),
        layer('thrust', .32, .17, .014, -4, 5900, highpass=650),
        layer('metal6', .16, .09, .051, -3, 4600))
    cue('ammoImpactmagnet', .18,
        layer('metal6', .48, .14, pitch=1, lowpass=6700, highpass=620, attack_time=.001),
        layer('wood3', .24, .085, .014, -3, 3500, highpass=300))
    cue('ammoReleasemagnet', .18,
        layer('metal3', .30, .105, pitch=3, highpass=620, attack_time=.001),
        layer('metal1', .26, .11, .036, -5, 4800, highpass=450))

    cue('ammoFireoverload', .26,
        layer('lumina-overload', .41, .235, pitch=-1, lowpass=7800, attack_time=.001),
        layer('metal4', .23, .09, .002, 1, 6800, highpass=1060, attack_time=.001),
        layer('shards', .29, .13, .007, -2, 6500, highpass=850),
        layer('kick', .19, .17, .011, -4, 720))
    cue('ammoImpactoverload', .22,
        layer('lumina-impact', .32, .14, pitch=-3, lowpass=7600, source_start=.013, attack_time=.001),
        layer('shards', .32, .13, .006, 1, 7400, highpass=680),
        layer('lumina-arc-snap', .19, .10, .006, -1, 6700, highpass=1000, attack_time=.001),
        layer('metal4', .26, .11, .035, -2, 5700, highpass=900),
        layer('kick', .20, .145, .009, -3, 680))
    return bank


def music(free):
    beat = 60 / (118 if free else 104)
    roots = (2, -2, 5, 0, 2, -2, 5, -3)
    layers = []
    for bar, root in enumerate(roots):
        start = bar * 4 * beat
        for index, offset in enumerate((0, 1.75, 2.5) if free else (0, 2.5)):
            at = start + offset * beat
            layers.append(layer('kick', .17 if free else .15, .225, at, -4, 1550))
            layers.append(layer('bass', .18, beat * .74, at + .045, root + (7 if index == 2 else 0), 1250))
        for offset in (1, 3):
            layers.append(layer('snare', .072 if free else .055, .17, start + offset * beat, -2, 4100, pan=.12))
        for i in range(8 if free else 4):
            offset = (i / 2 if free else i + .5)
            layers.append(layer('hat', .043 if i % 2 else .027, .095, start + offset * beat, -1, 7000, pan=.25))
        chord = (0, 3, 7, 12) if bar in (0, 4) else (0, 4, 7, 12)
        for i, offset in enumerate((.24, .75, 1.52, 2.25, 2.75, 3.29) if free else (.5, 1.5, 2.25, 3.18)):
            at = start + offset * beat
            layers.append(layer('plucked' if i % 3 == 2 else 'keys', .092 if free else .082, beat * .95,
                                at, root + chord[(i + bar) % 4], 5700, pan=.22 * (-1) ** i))
        if bar % 2 == 1:
            layers.append(layer('marimba', .085, beat * .86, start + 3.62 * beat, root + 12, 5100, pan=-.29))
    trim_db = 5 if free else 7
    return mix(beat * MUSIC_BEATS, *layers, stereo=True, loop=True) * 10 ** (trim_db / 20)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    bank, position, segments = [], 0, {}
    for name, signal in make_cues().items():
        segments[name] = {'offset': position, 'length': len(signal)}
        bank.append(signal)
        position += len(signal)
    effects = OUTPUT / 'effects.wav'
    sf.write(effects, np.concatenate(bank), RATE, subtype='PCM_16')
    for name, free in (('main', False), ('free', True)):
        sf.write(OUTPUT / f'{name}.wav', music(free), RATE, subtype='PCM_16')
    pulses = [layer('keys', .105, .30, i * .18, pitch, 5300, pan=.24 * (-1) ** i)
              for i, pitch in enumerate((2, 9, 14, 9, 5, 12, 17, 12))]
    sf.write(OUTPUT / 'count.wav', mix(1.44, *pulses, stereo=True, loop=True) * 10 ** (3 / 20), RATE, subtype='PCM_16')
    effects_version = hashlib.sha256(effects.read_bytes()).hexdigest()[:16]
    (APP / 'src/game/audio-cues.generated.json').write_text(
        json.dumps({'sampleRate': RATE, 'musicBeats': MUSIC_BEATS, 'effectsVersion': effects_version, 'cues': segments},
                   separators=(',', ':')) + '\n', encoding='utf8')
    print(f'{len(segments)} sampled cues; {sum(file.stat().st_size for file in OUTPUT.glob("*.wav")):,} bytes')


if __name__ == '__main__':
    main()
