"""The figures' lines, spoken: design/voice_lines.json -> design/source/loot_knight_audio/voice/out/<id>.wav

    python -X utf8 design/build_cast_voices.py [--kokoro folder] [--only k_dash_1,b_cut_1] [--reshape]

2027-01-01 (使用者：「你這邊應該也能做語音台詞」). Kokoro 82M (Apache-2.0) speaks on this machine, as for Midnight Bloom; the
folder holds kokoro-v1.0.int8.onnx, voices-v1.0.bin and the kokoro_onnx package (python/). About 10 s a line on the CPU,
so what it said is kept in voice/masters and --reshape only does the acting again.

It reads; it does not act. The acting is done here, by varying the playing speed the way a tape is (no vocoder, so nothing
rings): a shout climbs into its loudest vowel and falls off it, a mutter sags, the boss is played back a little lower
as a whole, with more chest. (Much lower, or doubled, and the words go: a speech recognizer was the judge.) A sword shout is said three times and the best one kept.
Then design/install_cast_voices.py.
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

APP = Path(__file__).resolve().parent.parent
VOICE = APP / 'design/source/loot_knight_audio/voice'
MASTERS, OUT = VOICE / 'masters', VOICE / 'out'
KOKORO = Path('D:/AI-work/temp/midnight-bloom/english-voice')

# who: the mix of Kokoro's voices, its language, the semitones the whole voice is moved by, and the speed it is read at
# so that it comes out in time after that
CAST = {
    'driver': {'mix': {'bm_george': 0.6, 'bm_fable': 0.4}, 'lang': 'en-gb', 'tune': 0.0, 'speed': 1.06, 'chest': 0.0},
    'rival': {'mix': {'bm_lewis': 0.6, 'am_michael': 0.4}, 'lang': 'en-gb', 'tune': -1.2, 'speed': 1.05, 'chest': 0.4},
}
# temper: semitones the loudest syllable rises / the end falls, how much faster it is read, drive
TEMPER = {
    'shout': (3.0, -1.5, 1.04, 1.5),
    'bright': (1.8, -0.8, 1.04, 1.1),
    'talk': (0.9, -0.6, 1.0, 0.8),
    'mutter': (0.3, -1.6, 0.97, 0.6),
}
CUE = {
    'cut': 'shout', 'dash': 'shout', 'duel': 'shout', 'duelWon': 'shout', 'duelLost': 'shout', 'mega': 'shout', 'max': 'shout', 'slash': 'shout',
    'leap': 'bright', 'haul': 'bright', 'big': 'bright', 'super': 'shout', 'gate': 'bright', 'enter': 'bright', 'leave': 'shout',
    'nothing': 'mutter', 'tease': 'mutter', 'teaseLost': 'mutter', 'idle': 'talk',
}
OWN = {'b_lost_3': 'talk', 'b_duel_2': 'talk', 'b_max_1': 'mutter', 'b_dash_2': 'bright', 'k_lair_1': 'talk', 'k_leap_4': 'shout', 'b_haul_2': 'bright'}
# what is read instead of the written words, where spelling is no help (IPA), and what is said three times
SOUNDS = {
    'k_cut_1': 'hjˈɑː!', 'k_cut_2': 'hˈɑː!', 'b_cut_1': 'bˈɑː!', 'b_cut_2': 'hˈʌmf!', 'b_cut_3': 'hˈeɪ!',
    'k_tease_1': 'ʃʃʃ… sˈʌmθɪŋ ɪz mˈuːvɪŋ.', 'b_tlost_1': 'hˈɛh hˈɛh hˈɛh hˈɛh.', 'b_lost_2': 'hˈɑː hˈɑː hˈɑː! tˈuː ˈiːzi!',
    'k_leap_1': 'hˈɑː hˈɑː! tɹˈɛʒə!',
}
# read slower than the rest: a long vowel
SLOW = {'k_dash_1': 0.62, 'b_lost_1': 0.75}
# seconds to drop from the front of a take: an 'uh' before the word
FRONT = {'k_dash_1': 0.18}
THRICE = {'k_cut_1', 'k_cut_2', 'b_cut_1', 'b_cut_2', 'b_cut_3'}


def loud(x, rate, seconds=0.03):
    n = max(1, int(rate * seconds))
    return np.sqrt(np.maximum(1e-12, signal.fftconvolve(x * x, np.ones(n) / n, 'same')))


def pieces(x, rate, floor=0.06, gap=0.1):
    """the stretches with sound in them"""
    on = loud(x, rate) > loud(x, rate).max() * floor
    edge = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))
    spans = []
    for a, b in zip(edge[::2], edge[1::2]):
        if spans and a - spans[-1][1] < gap * rate:
            spans[-1][1] = b
        else:
            spans.append([a, b])
    return [(a, b) for a, b in spans if b - a > 0.06 * rate]


def best(x, rate):
    """of a shout said three times in one breath, the one with the most behind it: cut at the quietest moments between"""
    spans = pieces(x, rate) or [(0, len(x))]
    a, b = spans[0][0], spans[-1][1]
    env = loud(x, rate, 0.04)
    cuts = [a]
    for third in (1 / 3, 2 / 3):
        lo, hi = (int(a + (b - a) * (third + side)) for side in (-0.12, 0.12))
        cuts.append(lo + int(np.argmin(env[lo:hi])))
    cuts.append(b)
    a, b = max(zip(cuts, cuts[1:]), key=lambda s: (x[s[0]:s[1]] ** 2).mean() * (s[1] - s[0]) ** 0.5)
    one = x[a:b].copy()
    edge = int(0.012 * rate)
    one[:edge] *= np.linspace(0, 1, edge)
    one[-3 * edge:] *= np.linspace(1, 0, 3 * edge)
    return np.pad(one, int(0.03 * rate))


def tape(x, rate, semitones):
    """played at a speed that moves: semitones(0..1) over the spoken part"""
    spans = pieces(x, rate) or [(0, len(x))]
    a, b = spans[0][0], spans[-1][1]
    p = np.clip((np.arange(len(x)) - a) / max(1, b - a), 0, 1)
    speed = 2 ** (semitones(p) / 12)
    at = np.cumsum(1 / speed)                 # where each sample of the take lands
    n = int(at[-1])
    return np.interp(np.arange(n), at, x)


def act(x, rate, who, temper):
    rise, fall, _, drive = TEMPER[temper]
    for whistle in (4800, 9600):              # the model leaves a thin tone at these two
        x = signal.filtfilt(*signal.iirnotch(whistle / (rate / 2), 40), x)
    env = loud(x, rate, 0.06)
    spans = pieces(x, rate) or [(0, len(x))]
    a, b = spans[0][0], spans[-1][1]
    top = np.clip((int(np.argmax(env[a:b]))) / max(1, b - a), 0.12, 0.85)
    tune = CAST[who]['tune']

    def line(p):
        up = np.exp(-0.5 * ((p - top) / 0.16) ** 2)
        end = np.clip((p - max(top + 0.1, 0.7)) / 0.3, 0, 1)
        return tune + rise * up + fall * end * end

    x = signal.resample_poly(x, 2, 1)         # (room for the interpolation)
    x = signal.resample_poly(tape(x, rate * 2, line), 1, 2)
    x = x / max(1e-9, np.abs(x).max())
    if temper == 'shout':                     # effort is in the upper middle
        b2, a2 = signal.butter(2, [1400 / (rate / 2), 4200 / (rate / 2)], 'band')
        x = x + 0.55 * signal.lfilter(b2, a2, x)
    x = np.tanh(x / max(1e-9, np.abs(x).max()) * drive * 1.4) / np.tanh(drive * 1.4)
    if CAST[who]['chest']:
        b2, a2 = signal.butter(1, [90 / (rate / 2), 240 / (rate / 2)], 'band')
        x = x + CAST[who]['chest'] * signal.lfilter(b2, a2, x)
    return 0.8 * x / max(1e-9, np.abs(x).max())


def main():
    args = sys.argv[1:]
    home = Path(args[args.index('--kokoro') + 1]) if '--kokoro' in args else KOKORO
    only = set(args[args.index('--only') + 1].split(',')) if '--only' in args else None
    lines = [line for line in json.loads((APP / 'design/voice_lines.json').read_text('utf-8'))['lines'] if not only or line[0] in only]
    MASTERS.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    kokoro = None
    for name, who, cue, text, _ in lines:
        cast, temper = CAST[who], OWN.get(name, CUE.get(cue, 'talk'))
        master = MASTERS / f'{name}.wav'
        if '--reshape' not in args or not master.exists():
            if kokoro is None:
                sys.path.insert(0, str(home / 'python'))
                from kokoro_onnx import Kokoro
                kokoro = Kokoro(str(home / 'kokoro-v1.0.int8.onnx'), str(home / 'voices-v1.0.bin'))
            style = sum(kokoro.get_voice_style(voice) * share for voice, share in cast['mix'].items())
            said = SOUNDS.get(name, text)
            if name in THRICE:
                said = ' '.join([said] * 3)
            take, rate = kokoro.create(said, voice=style, speed=cast['speed'] * TEMPER[temper][2] * SLOW.get(name, 1), lang=cast['lang'], is_phonemes=name in SOUNDS)
            sf.write(master, take, rate, subtype='PCM_16')
        take, rate = sf.read(master)
        if name in THRICE:
            take = best(take, rate)
        take = take[int(FRONT.get(name, 0) * rate):]
        out = act(take, rate, who, temper)
        sf.write(OUT / f'{name}.wav', out, rate, subtype='PCM_16')
        print(name, temper, f'{len(out) / rate:.2f}s', text, flush=True)
    said = json.loads((APP / 'design/voice_lines.json').read_text('utf-8'))['lines']
    (VOICE / 'voice_manifest.json').write_text(json.dumps({
        'sourceType': 'Kokoro 82M v1.0 synthetic English speech, shaped by design/build_cast_voices.py',
        'sourceUrl': 'https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.1', 'license': 'Apache-2.0 (model), MIT (kokoro-onnx)',
        'cast': {who: {'voiceMix': cast['mix'], 'semitones': cast['tune']} for who, cast in CAST.items()},
        'lines': {line[0]: line[3] for line in said if (OUT / f'{line[0]}.wav').exists()},
    }, indent=1, ensure_ascii=False) + '\n', 'utf-8')


if __name__ == '__main__':
    main()
