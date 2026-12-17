"""Render Loot Knight's chip melodies and CC0 percussion to the game's cue files."""

import hashlib
import json
import re
import subprocess
import wave
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg
import numpy as np


APP = Path(__file__).resolve().parents[1]
LIBRARY = APP.parents[1] / 'library/sounds'
OUT = APP / 'static/assets/audio/loot_knight'
RATE = 44100
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SAMPLES = {
    'stone': 'Darbuka_2_hit_vl2_rr1.wav',
    'step': 'HDrumS_Hit_v3_rr1_Sum.wav',
    'metal': 'Fing_Cymb.wav',
    'wood': 'Marimba_hit_Outrigger_C4_med_01.wav',
    'string': 'Harpsi2_Normal_C4_rr1_Main.wav',
    'kick': 'BDrumNew_hit_v5_rr1_Sum.wav',
}


def seconds(duration):
    return np.arange(round(duration * RATE)) / RATE


def note(midi, duration, *, shape='pulse', slide=0.0, release=0.09):
    t = seconds(duration)
    phase = np.cumsum(440 * 2 ** ((midi + slide * t / duration - 69) / 12)) / RATE
    if shape == 'triangle':
        tone = 1 - 4 * np.abs(phase % 1 - 0.5)
    else:
        # Band-limited partials preserve the bite of a console pulse at high notes.
        tone = sum(np.sin(2*np.pi*phase*k) * np.sin(np.pi*k*0.27) / k for k in range(1, 8))
    return tone * np.minimum(1, t / 0.009) * np.minimum(1, (duration - t) / release)


@lru_cache(maxsize=None)
def raw_sample(file):
    path = LIBRARY/'cc0-raw/VCSL'/file
    cmd = [FFMPEG, '-v', 'error', '-i', str(path), '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-']
    return np.frombuffer(subprocess.check_output(cmd), dtype='<f4').astype(np.float64)


def sample(kind, duration, shift=0):
    recording = raw_sample(SAMPLES[kind])
    indices = np.arange(round(duration*RATE)) * 2 ** (shift / 12)
    converted = np.interp(indices, np.arange(len(recording)), recording, right=0)
    t = seconds(duration)
    if kind in ('stone', 'step', 'metal', 'wood'):
        converted = 0.77 * converted + 0.38 * np.diff(converted, prepend=0)
    peak = max(0.01, np.max(np.abs(converted)))
    return converted / peak * np.minimum(1, t / 0.003) * np.minimum(1, (duration-t) / 0.04)


KENNEY = LIBRARY / 'kenney'


@lru_cache(maxsize=None)
def raw_kenney(rel):
    cmd = [FFMPEG, '-v', 'error', '-i', str(KENNEY/rel), '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-']
    return np.frombuffer(subprocess.check_output(cmd), dtype='<f4').astype(np.float64)


def kenney(rel, duration, shift=0.0, bright=0.45):
    """A Kenney CC0 recording (README rule 1: never as-is): pitched by `shift` semitones, its 1–4 kHz lifted by
    mixing in the first difference (`bright`), trimmed with short fades, normalised."""
    recording = raw_kenney(rel)
    indices = np.arange(round(duration*RATE)) * 2 ** (shift / 12)
    converted = np.interp(indices, np.arange(len(recording)), recording, right=0)
    converted = converted + bright * 2.2 * np.diff(converted, prepend=0)
    t = seconds(duration)
    peak = max(0.01, np.max(np.abs(converted)))
    return converted / peak * np.minimum(1, t / 0.002) * np.minimum(1, (duration-t) / 0.05)


# 12-12 foley: the side figures' drawn acts (PixelFigure step cues) and the duel / door moments, built from
# Kenney CC0 recordings (rpg-audio, impact-sounds) layered with one chip tone in the game's key, so the figures
# sound like armour, steel and cloth rather than a melody. (layer: (kenney path, at s, level, shift, length))
R, I = 'rpg-audio/Audio/', 'impact-sounds/Audio/'
FOLEY = {
    'cast_swing': ([(R+'knifeSlice.ogg', 0, .8, 2, .32), (R+'cloth2.ogg', 0, .45, 3, .28)], [], .36),
    'cast_jump': ([(R+'cloth1.ogg', 0, .8, 2, .3), (R+'beltHandle1.ogg', .03, .55, 1, .25)], [(74, .02, .10)], .34),
    'cast_cheer': ([(I+'impactBell_heavy_001.ogg', 0, .55, 7, .9), (R+'drawKnife2.ogg', 0, .45, 3, .45)], [(74, 0, .16), (81, .08, .16), (86, .16, .18)], .95),
    'cast_land': ([(I+'impactMetal_medium_002.ogg', 0, .8, -1, .4), (I+'footstep_concrete_003.ogg', 0, .7, 0, .3), (I+'impactPlate_light_000.ogg', .005, .75, 3, .3), (R+'beltHandle2.ogg', .02, .5, 3, .25)], [(74, 0, .09)], .42),
    'cast_clang': ([(I+'impactMetal_light_001.ogg', 0, .9, 1, .45), (I+'impactPlate_light_002.ogg', .01, .5, 2, .35)], [(81, 0, .10)], .5),
    'cast_pump': ([(I+'impactPlate_medium_001.ogg', 0, .85, 0, .4), (R+'beltHandle2.ogg', 0, .45, 2, .3)], [(74, .02, .12), (81, .1, .12)], .5),
    'cast_ready': ([(R+'metalLatch.ogg', 0, .7, 1, .35), (R+'cloth3.ogg', .02, .5, 2, .3)], [], .38),
    'cast_nod': ([(I+'footstep_wood_002.ogg', 0, .8, 1, .22), (R+'cloth4.ogg', 0, .35, 3, .2), (R+'beltHandle1.ogg', 0, .7, 4, .2)], [], .24),
    'cast_kneel': ([(I+'impactSoft_heavy_002.ogg', 0, .8, 1, .45), (I+'impactMetal_light_003.ogg', .03, .8, 1, .35), (I+'impactPlate_light_001.ogg', .02, .6, 2, .3)], [(74, 0, .09), (69, .14, .09)], .6),
    'cast_toss': ([(R+'cloth1.ogg', 0, .55, 5, .3), (R+'knifeSlice2.ogg', .02, .45, 4, .3)], [], .32),
    'cast_catch': ([(R+'metalClick.ogg', 0, .8, 1, .2), (R+'handleSmallLeather.ogg', 0, .5, 2, .25)], [(86, 0, .07)], .3),
    'cast_staff': ([(I+'impactWood_heavy_001.ogg', 0, .85, 0, .45), (I+'impactPlank_medium_002.ogg', .01, .45, 2, .3), (I+'impactMetal_light_000.ogg', .01, .7, 5, .3)], [(69, 0, .1), (81, .06, .09)], .5),
    'cast_magic': ([(R+'cloth2.ogg', 0, .35, 4, .3)], [(69, 0, .14), (74, .07, .14), (81, .14, .14), (86, .21, .16), (93, .28, .12)], .9),
    'sword_draw': ([(R+'drawKnife1.ogg', 0, .9, 1, .5), (R+'drawKnife3.ogg', .04, .5, 3, .45)], [(81, .2, .07)], .55),
    'sword_cut': ([(R+'knifeSlice.ogg', 0, .8, 0, .3), (I+'impactMetal_heavy_001.ogg', .03, .9, 2, .4)], [(86, .03, .1)], .45),
    'duel_fall': ([(I+'impactSoft_heavy_004.ogg', 0, .8, 0, .45), (I+'impactPlate_heavy_002.ogg', .05, .7, 0, .45), (I+'impactMetal_light_004.ogg', .05, .8, 0, .4), (I+'impactPlate_light_003.ogg', .07, .6, 2, .35)], [(75, 0, .1), (70, .16, .1), (62, .3, .1)], .6),
    'door_slide': ([(R+'creak2.ogg', 0, .7, 0, .4), (R+'doorOpen_1.ogg', 0, .7, 2, .4)], [], .4),
}


def foley(name):
    layers, tones, duration = FOLEY[name]
    result = np.zeros(round(duration*RATE))
    for rel, at, level, shift, length in layers:
        put(result, kenney(rel, min(length, duration-at), shift), at, level)
    for pitch, at, level in tones:
        put(result, note(pitch, min(.22, duration-at)), at, level)
    return result, {'kenney:'+rel for rel, *_ in layers}


def put(buffer, part, time, level=1):
    start = round(time * RATE)
    length = min(len(part), len(buffer) - start)
    if length > 0:
        buffer[start:start+length] += part[:length] * level


def flourish(pitches, duration, instrument='metal', interval=0.115):
    result = np.zeros(round(duration*RATE))
    for index, pitch in enumerate(pitches):
        at = index * interval
        remaining = duration - at
        if remaining <= 0.015:
            break
        put(result, note(pitch, min(remaining, interval*2.8)), at, 0.35)
        put(result, note(pitch-12, min(remaining, interval*2.1), shape='triangle'), at, 0.18)
        put(result, sample(instrument, min(0.22, remaining), index % 4 - 1), at, 0.20)
    return result


def sweep(name, duration, up):
    t = seconds(duration)
    random = np.random.default_rng(int.from_bytes(hashlib.sha256(name.encode()).digest()[:4], 'little'))
    noise = random.standard_normal(len(t))
    noise = np.diff(noise, prepend=0) / 3
    envelope = np.sin(np.pi * t / duration) ** 1.2
    return noise * envelope * 0.27 + 0.5 * note(69 if up else 84, duration, slide=19 if up else -19)


MOTIFS = {
    'btn': ([88], .095, 'wood'), 'spin': ([62, 69, 77], .27, 'metal'),
    'line_win': ([77, 81], .50, 'metal'), 'board_number': ([81], .19, 'string'),
    'plus_spins': ([62, 65, 69, 74], .83, 'string'), 'feature_bell': ([74, 81, 84], .82, 'metal'),
    'wild_pop': ([74, 86], .31, 'wood'), 'meter_fill': ([77], .30, 'metal'),
    'volley_multiplier': ([65, 69, 74], .70, 'metal'), 'multiplier_stamp': ([62, 74], .54, 'stone'),
    'duel_multiplier': ([63, 75], .66, 'metal'), 'duel_expand': ([67, 63, 62], .67, 'step'),
    'duel_fall': ([63, 58, 50], .54, 'step'), 'duel_winner': ([62, 69, 74, 77, 81], 1.56, 'string'),
    'slash_unlock': ([62, 65, 69, 72, 74], 1.42, 'metal'),
    'slash_startle': ([54, 60, 63], .77, 'wood'), 'slash_cut': ([57, 74, 81], .64, 'wood'),
    'slash_multiplier': ([69, 74, 77], .72, 'metal'),
    'score_preview': ([62, 69, 74, 77], .83, 'string'), 'score_preview_big': ([62, 69, 74, 77, 81, 86], 1.34, 'metal'),
    'fs_intro': ([81, 79, 77, 74, 72, 69, 65, 62], 2.80, 'string'),
    'fs_outro': ([62, 65, 69, 74, 78, 81, 86], 3.42, 'metal'),
    'win_tier_big': ([62, 65, 69, 72, 74, 77, 81], 2.50, 'wood'),
    'win_tier_super': ([62, 69, 74, 77, 81, 77, 81, 84, 89], 3.50, 'step'),
    'win_tier_mega': ([62, 69, 74, 77, 81, 74, 79, 82, 86, 81, 86, 89], 5.0, 'metal'),
    'win_tier_max': ([62, 65, 69, 74, 77, 81, 86, 84, 81, 77, 81, 86, 89, 93], 6.0, 'metal'),
    'cast_pump': ([62, 74, 81], .55, 'metal'), 'cast_nod': ([65], .20, 'wood'),
    'cast_land': ([53], .30, 'stone'), 'poster_tear': ([74, 81, 86, 81], .86, 'metal'),
}


def cue(name):
    if name == 'minerail_whistle':
        duration = 0.31
        t = seconds(duration)
        # Two hollow pipes with a short pressure rise and a breath at the tail.
        pressure = 1 + 0.045 * (1 - np.exp(-t / 0.030)) - 0.10 * (t / duration) ** 4
        phase = 2 * np.pi * np.cumsum(pressure) / RATE
        pipes = np.sin(488 * phase) + 0.64 * np.sin(628 * phase) + 0.15 * np.sin(1464 * phase)
        air = np.diff(np.random.default_rng(42).normal(size=len(t) + 1))
        envelope = np.minimum(1, t / 0.020) * np.minimum(1, (duration - t) / 0.10)
        return (pipes + 0.035 * air) * envelope, set()
    if name in FOLEY:
        return foley(name)
    if name.startswith('scatter_'):
        index = int(name[-1]) - 1
        return flourish([(62, 65, 69, 72, 76)[index], (74, 77, 81, 84, 88)[index]], .47, 'wood'), {'wood'}
    if name.startswith('clapper_') or name == 'reel_stop_block':
        index = int(name[-1]) - 1 if name.startswith('clapper_') else 0
        result = sample('stone', 0.28, index - 2) * 0.75
        put(result, note(67 + index, 0.083), 0.006, 0.35)
        put(result, sample('metal', 0.092, index), 0.008, 0.22)
        return result, {'stone', 'metal'}
    if name in ('coin_shimmer', 'reel_tension'):
        result = np.zeros(RATE * 2)
        order = [74, 77, 81, 84, 86, 84, 81, 77] if name == 'coin_shimmer' else [62, 62, 65, 65, 69, 69, 72, 69]
        for i, pitch in enumerate(order * 2):
            put(result, note(pitch, .125, shape='triangle' if name == 'reel_tension' else 'pulse'), i*.125, .35)
        return result, set()
    if name in MOTIFS:
        pitches, duration, instrument = MOTIFS[name]
        interval = max(0.065, min(0.38, duration / max(1, len(pitches) + 1)))
        result = flourish(pitches, duration, instrument, interval)
        if name.startswith('win_tier'):
            for i, pitch in enumerate(pitches[::2]):
                put(result, note(pitch - 24, .45, shape='triangle'), i * interval * 2, .22)
                put(result, sample('step', .22, i % 3), i * interval * 2, .14)
            return result, {instrument, 'step'}
        return result, {instrument}
    lengths = {'wild_charge': .75, 'wild_release': .40, 'volley_expand': .60, 'duel_flash': .21,
               'sword_draw': .55, 'sword_cut': .28, 'door_slide': .37}
    duration = lengths[name]
    result = sweep(name, duration, name in ('wild_charge', 'sword_draw', 'volley_expand'))
    instrument = 'step' if name in ('door_slide', 'volley_expand') else 'metal'
    put(result, sample(instrument, min(.25, duration), -2), duration*.17, .33)
    return result, {instrument}


def music(bpm, key, mode):
    beat = 60 / bpm
    bars = 32 if bpm <= 128 else 36
    length = round(bars * 4 * beat * RATE)
    mix = np.zeros(length)
    chords = ((0, 3, 7), (-2, 2, 5), (-4, 0, 3), (-5, -1, 2))
    if mode == 2:
        chords = ((0, 3, 7), (1, 5, 8), (-2, 2, 5), (-5, 0, 3))
    melodies = ((7, 10, 12, 7, 5, 3, 2, 0), (3, 7, 10, 15, 12, 10, 7, 5), (0, 1, 7, 8, 7, 3, 1, 0))
    for bar in range(bars):
        start = bar * 4 * beat
        chord = chords[(bar if bar < bars//2 else bar + 2) % len(chords)]
        for step in range(8):
            at = start + step * beat / 2
            root = chord[0]
            if step % 2 == 0 or mode == 2:
                put(mix, note(key - 24 + (chord[2] if step % 4 == 2 else root), beat * .48, shape='triangle'), at, .29)
            put(mix, note(key - 12 + chord[(step + bar) % 3], beat * .36), at, .08 if mode == 0 else .12)
            if step in (0, 3, 4, 6) or bar % 4 == 3:
                degree = melodies[mode][(step + (bar // 4) * 2) % 8]
                pitch = key + (degree if (bar < bars//2 or mode == 2) else degree + (7 if step % 2 else 0))
                put(mix, note(pitch, beat * (.76 if step % 2 == 0 else .41)), at, .17)
            if step in (0, 4):
                put(mix, sample('kick', .23, mode - 2), at, .18)
            if step in (2, 6):
                put(mix, sample('step', .19, mode), at, .17)
            if step % 2 == 1 and mode:
                put(mix, sample('metal', .105, -3), at, .035)
    # Keep the loop boundary quiet in both the PCM and the encoded stream.
    edge = round(.012 * RATE)
    mix[:edge] *= np.linspace(0, 1, edge)
    mix[-edge:] *= np.linspace(1, 0, edge)
    return mix


def encode(path, audio, peak):
    factor = peak / max(.01, np.max(np.abs(audio)))
    pcm = np.rint(np.clip(audio * factor, -1, 1) * 32767).astype('<i2').tobytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == '.wav':
        with wave.open(str(path), 'wb') as stream:
            stream.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
            stream.writeframes(pcm)
    else:
        subprocess.run([FFMPEG, '-y', '-v', 'error', '-f', 's16le', '-ar', str(RATE), '-ac', '1', '-i', '-', '-c:a', 'aac', '-b:a', '76k', '-movflags', '+faststart', str(path)], input=pcm, check=True)


def main():
    sounds = APP/'src/components/Sound.svelte'
    contents = sounds.read_text(encoding='utf-8')
    pattern = r'(?:hairpin_heat|loot_knight)/sfx/([a-z0-9_]+)\.(?:wav|m4a)'
    names = sorted(set(re.findall(pattern, contents)))
    catalog = json.loads((LIBRARY/'cc0-raw/catalog.json').read_text(encoding='utf-8'))
    samples = {Path(item['path']).name: item for pack in catalog for item in pack['files']}
    credits = []

    def document(relative, kinds):
        for kind in sorted(kinds):
            if kind.startswith('kenney:'):
                rel = kind[7:]
                pack = rel.split('/')[0]
                credits.append({'output_filename': relative, 'source_url': f'https://kenney.nl/assets/{pack}', 'source_file': f'kenney/{rel}', 'author': 'Kenney (www.kenney.nl)', 'license': 'CC0-1.0', 'sha256': hashlib.sha256((KENNEY/rel).read_bytes()).hexdigest()})
                continue
            file = SAMPLES[kind]
            original = samples[file]
            source_path = LIBRARY/original['path']
            credits.append({'output_filename': relative, 'source_url': original['download_url'], 'author': original['author'], 'license': 'CC0-1.0', 'sha256': hashlib.sha256(source_path.read_bytes()).hexdigest()})

    cue_paths = {}
    for name in names:
        audio, sources = cue(name)
        suffix = 'm4a' if len(audio) > 1.5 * RATE else 'wav'
        relative = f'sfx/{name}.{suffix}'
        encode(OUT/relative, audio, .76 if name not in ('coin_shimmer', 'reel_tension') else .49)
        cue_paths[name] = 'loot_knight/'+relative
        document(relative, sources)
    for mode, (name, bpm, key) in enumerate((('bgm_base', 112, 62), ('bgm_feature', 128, 69), ('bgm_slash', 140, 62))):
        audio = music(bpm, key, mode)
        encode(OUT/f'{name}.m4a', audio, .72)
        (OUT/f'{name}.json').write_text(json.dumps({'bpm': bpm, 'start': 0, 'end': len(audio)/RATE})+'\n', encoding='utf-8')
        document(f'{name}.m4a', {'kick', 'step', 'metal'} if mode else {'kick', 'step'})
    sources = APP/'design/source/loot_knight_audio'
    sources.mkdir(parents=True, exist_ok=True)
    (sources/'LICENSES.json').write_text(json.dumps(credits, indent=2)+'\n', encoding='utf-8')
    sounds.write_text(re.sub(pattern, lambda match: cue_paths[match[1]], contents).replace("'hairpin_heat/bgm_", "'loot_knight/bgm_"), encoding='utf-8')
    size = sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file())
    assert size <= 6_000_000, size
    print(f'{len(names)} original cues, 3 music loops, {size/1e6:.2f} MB')


if __name__ == '__main__':
    main()
