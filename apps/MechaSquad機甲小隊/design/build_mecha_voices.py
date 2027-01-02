"""The pilots' calls: shouts and breaths without words (MECHASQUAD_音效需求單.md §3), so nothing to translate and no restricted word.

    python -X utf8 design/build_mecha_voices.py [--reshape]   -> static/assets/audio/mecha_squad/voice/<pilot>_<line>_<n>.m4a

Kokoro 82M (Apache-2.0) says the syllables on this machine; the take is kept in design/source/mecha_squad_audio/voice and
--reshape only does the acting again. It reads, it does not act: a shout here climbs into its loudest vowel and falls off it
by varying the playing speed the way a tape is (LootKnight's design/build_cast_voices.py).
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from build_mecha_squad_audio import OUT, RATE, band, encode, high, level

APP = Path(__file__).resolve().parents[1]
MASTERS = APP / 'design/source/mecha_squad_audio/voice'
KOKORO = Path('D:/AI-work/temp/midnight-bloom/english-voice')
# the mix of voices, semitones the whole voice is moved by, reading speed
CAST = {
    'striker': ({'af_bella': 0.5, 'af_sky': 0.5}, 0.0, 1.0),
    'scout': ({'am_puck': 0.6, 'am_eric': 0.4}, 1.2, 1.05),
    'mechanic': ({'bm_george': 0.5, 'am_onyx': 0.5}, -1.6, 0.92),
}
# line -> takes in IPA; how far the loudest vowel rises and the end falls, semitones
LINES = {
    'pick': {'striker': ('hˈɑː!', 'jˈæː!'), 'scout': ('wˈuːhˈuː!', 'hˈeɪ!'), 'mechanic': ('hˈʌmf!', 'hˈɑː!')},
    'act': {'striker': ('hjˈɑː!', 'hˈɑː!', 'jˈɑː!'), 'scout': ('hˈʌp!', 'jˈʌp!', 'hˈeɪ!'), 'mechanic': ('hˈoʊ!', 'hˈʌp!', 'hˈɑː!')},
    'sigh': {'striker': ('ˈʌɡ…', 'hˈʌ…'), 'scout': ('ˈɔː…', 'ˈaʊ…'), 'mechanic': ('hˈʌmf…', 'mˌmm…')},
    'scout': {'striker': ('jˈæː!', 'hˈɑː hˈɑː!'), 'scout': ('wˈuː!', 'hˈiː hˈiː!'), 'mechanic': ('hˈɛh hˈɛh!', 'hˈoʊ hˈoʊ!')},
    'feature': {'striker': ('hjˈɑːː!',), 'scout': ('wˈuːhˈuːː!',), 'mechanic': ('hˈɑː hˈɑː hˈɑː!',)},
    'win': {'striker': ('wˈuːhˈuː!', 'hˈɑː hˈɑː hˈɑː!'), 'scout': ('jˈɪphˈiː!', 'wˈuːː!'), 'mechanic': ('hˈoʊ hˈoʊ hˈoʊ!', 'hˈɑː hˈɑː!')},
}
TEMPER = {'pick': (2.0, -1.0, 0.95), 'act': (3.2, -2.0, 1.08), 'sigh': (0.2, -3.0, 0.85), 'scout': (2.2, -0.8, 1.0), 'feature': (3.4, -1.2, 0.85), 'win': (2.6, -0.6, 0.95)}


def loud(x, rate, s):
    n = max(1, int(rate * s))
    return np.sqrt(np.maximum(1e-12, signal.fftconvolve(x * x, np.ones(n) / n, 'same')))


def trim(x, rate, floor=0.05):
    on = np.flatnonzero(loud(x, rate, 0.02) > loud(x, rate, 0.02).max() * floor)
    return x[max(0, on[0] - int(0.01 * rate)):on[-1] + int(0.05 * rate)]


def act(x, rate, tune, rise, fall):
    for whistle in (4800, 9600):  # the model leaves a thin tone at these two
        x = signal.filtfilt(*signal.iirnotch(whistle / (rate / 2), 40), x)
    x = trim(x, rate)
    p = np.arange(len(x)) / len(x)
    top = np.clip(np.argmax(loud(x, rate, 0.06)) / len(x), 0.15, 0.8)
    semis = tune + rise * np.exp(-0.5 * ((p - top) / 0.18) ** 2) + fall * np.clip((p - max(top + 0.1, 0.6)) / 0.4, 0, 1) ** 2
    at = np.cumsum(2 ** (-semis / 12))
    x = signal.resample_poly(np.interp(np.arange(int(at[-1])), at, x), RATE, rate)
    x = high(x, 110) / np.max(np.abs(x))
    x = np.tanh((x + 0.5 * band(x, 1400, 4200)) * 1.8)
    x[:200] *= np.linspace(0, 1, 200)
    x[-2200:] *= np.linspace(1, 0, 2200) ** 1.5
    return x


def main():
    kokoro = None
    MASTERS.mkdir(parents=True, exist_ok=True)
    lengths = {}
    for line, cast in LINES.items():
        rise, fall, speed = TEMPER[line]
        for who, takes in cast.items():
            mix, tune, pace = CAST[who]
            for n, said in enumerate(takes, 1):
                name = f'{who}_{line}_{n}'
                master = MASTERS / f'{name}.wav'
                if '--reshape' not in sys.argv or not master.exists():
                    if kokoro is None:
                        sys.path.insert(0, str(KOKORO / 'python'))
                        from kokoro_onnx import Kokoro
                        kokoro = Kokoro(str(KOKORO / 'kokoro-v1.0.int8.onnx'), str(KOKORO / 'voices-v1.0.bin'))
                    style = sum(kokoro.get_voice_style(v) * share for v, share in mix.items())
                    take, rate = kokoro.create(said, voice=style, speed=pace * speed, lang='en-us', is_phonemes=True)
                    sf.write(master, take, rate, subtype='PCM_16')
                take, rate = sf.read(master)
                x = level(act(take, rate, tune, rise, fall), -19 if line == 'sigh' else -14.5, 0.62)
                encode(OUT / f'voice/{name}.m4a', x, '72k')
                lengths[name] = round(len(x) / RATE, 2)
    (MASTERS / 'manifest.json').write_text(json.dumps({'source': 'Kokoro 82M v1.0 synthetic voice, shaped by design/build_mecha_voices.py', 'url': 'https://github.com/thewh1teagle/kokoro-onnx', 'license': 'Apache-2.0 (model), MIT (kokoro-onnx)', 'cast': {k: v[0] for k, v in CAST.items()}, 'seconds': lengths}, indent=1) + '\n', encoding='utf-8')
    print(len(lengths), lengths)


if __name__ == '__main__':
    main()
