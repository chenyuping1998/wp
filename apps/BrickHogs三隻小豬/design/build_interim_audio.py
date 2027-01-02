"""Brick Hogs's stand-in cues for what this game adds (houses, the wolf, the symbols' tricks), until the ordered set is in
(proposals/BrickHogs三隻小豬, audio order sheet). Synthesised here, with CC0 recordings layered under the knocks
(design/CREDITS_AUDIO.md).

    python design/build_interim_audio.py
"""
import subprocess
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import imageio_ffmpeg
import numpy as np

APP = Path(__file__).resolve().parents[1]
LIB = APP.parents[1] / "library/sounds"
OUT = APP / "static/assets/audio/brick_hogs/sfx"
SR = 44100
K = LIB / "kenney"
B = LIB / "cc0-raw/oga-75-cc0-breaking-falling-hit-sfx"
FF = imageio_ffmpeg.get_ffmpeg_exe()


def find(stem):
    hit = next(iter(sorted(K.rglob(f"{stem}.ogg")) or sorted(B.glob(f"{stem}.ogg"))), None)
    assert hit, stem
    return hit


def raw(stem, rate=1.0):
    pcm = subprocess.run([FF, "-v", "error", "-i", str(find(stem)), "-af", f"asetrate={int(SR * rate)},aresample={SR}" if rate != 1 else "anull",
                          "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, np.float32).astype(float)
    on = np.flatnonzero(np.abs(x) > 0.01 * np.abs(x).max())
    x = x[on[0]:] if len(on) else x
    return x / max(1e-9, np.abs(x).max())


def T(s):
    return np.arange(int(s * SR)) / SR


def band(x, lo, hi):
    """brick-wall band with soft edges; lo / hi may be arrays for a moving band (done in short overlapped frames)"""
    n = 2048
    hop = n // 4
    w = np.hanning(n)
    pad = np.concatenate([np.zeros(n), x, np.zeros(n)])
    out = np.zeros_like(pad)
    f = np.fft.rfftfreq(n, 1 / SR)
    lo, hi = (np.broadcast_to(np.asarray(v, float), x.shape) for v in (lo, hi))
    for i in range(0, len(pad) - n, hop):
        c = min(len(x) - 1, max(0, i + n // 2 - n))
        g = 1 / (1 + (lo[c] / np.maximum(f, 1)) ** 6) / (1 + (f / hi[c]) ** 6)
        out[i:i + n] += np.fft.irfft(np.fft.rfft(pad[i:i + n] * w) * g, n) * w
    return out[n:-n] / 1.5


def noise(s, seed):
    return np.random.default_rng(seed).standard_normal(int(s * SR))


def tone(f, s, decay, parts=(1, 0.4, 0.2)):
    t = T(s)
    f = np.broadcast_to(np.asarray(f, float), t.shape)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return sum(a * np.sin(ph * (i + 1)) for i, a in enumerate(parts)) * np.exp(-t / decay)


def mix(length, *layers):
    out = np.zeros(int(length * SR))
    for at, gain, x in layers:
        i = int(at * SR)
        x = x[:max(0, len(out) - i)]
        out[i:i + len(x)] += gain * x
    return out


def save(name, x, peak=0.8):
    n = int(0.004 * SR)
    x = x - x.mean()
    x[:n] *= np.linspace(0, 1, n)
    m = min(len(x) // 4, int(0.05 * SR))
    x[-m:] *= np.linspace(1, 0, m) ** 2
    x = np.tanh(1.4 * x / np.abs(x).max()) / np.tanh(1.4) * peak
    with wave.open(str(OUT / f"{name}.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((x * 32767).astype("<i2").tobytes())


def breath(s, seed, lo0, lo1, hi0, hi1, shape):
    u = np.linspace(0, 1, int(s * SR))
    return band(noise(s, seed), lo0 + (lo1 - lo0) * u, hi0 + (hi1 - hi0) * u) * shape(u)


def growl(s, f0, f1, seed, wobble=23):
    t = T(s)
    u = t / s
    f = f0 + (f1 - f0) * u + 6 * np.sin(2 * np.pi * 5.5 * t)
    saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
    x = saw * (0.65 + 0.35 * np.sin(2 * np.pi * wobble * t))
    return band(x + 0.25 * noise(s, seed), 180, 2600)


def rustle(s, seed, rate=70):
    """dry straw: many short bright crackles"""
    r = np.random.default_rng(seed)
    x = np.zeros(int(s * SR))
    for _ in range(int(rate * s)):
        i = int(r.uniform(0, max(0.01, s - 0.04)) * SR)
        g = T(r.uniform(0.008, 0.035))
        x[i:i + len(g)] += r.uniform(0.2, 1) * r.standard_normal(len(g)) * np.exp(-g / 0.007)
    return band(x, 1500, 9000)


CUES = {
    # the wolf
    "wolf_inhale": lambda: breath(0.9, 1, 500, 1400, 1800, 5200, lambda u: u ** 1.6 * (1 - np.maximum(0, u - 0.94) / 0.06)),
    "wolf_blow": lambda: mix(1.3, (0, 1, breath(1.3, 2, 900, 350, 7000, 2200, lambda u: np.minimum(1, u / 0.05) * (1 - u) ** 1.1)), (0, 0.5, breath(1.3, 3, 120, 90, 700, 400, lambda u: np.minimum(1, u / 0.04) * (1 - u) ** 2)), (0, 0.35, growl(0.5, 130, 90, 4) * np.exp(-T(0.5) / 0.2))),
    "wolf_huff": lambda: mix(1.1, *[(i * 0.34, 0.9 - 0.2 * i, breath(0.24, 10 + i, 700, 500, 3600, 1800, lambda u: np.sin(np.pi * u) ** 1.3)) for i in range(3)], (0.02, 0.35, growl(0.2, 170, 120, 14)), (0.36, 0.25, growl(0.2, 160, 110, 15))),
    "wolf_laugh": lambda: mix(1.0, *[(i * 0.17, 1 - 0.13 * i, growl(0.13, 250 - 16 * i, 165 - 10 * i, 20 + i, 31) * np.sin(np.pi * np.linspace(0, 1, int(0.13 * SR))) ** 0.7) for i in range(5)]),
    "arm_tracks": lambda: mix(1.5, *[(0.0, g, np.sin(2 * np.pi * np.cumsum(h * (330 + 200 * np.clip(T(1.4) / 0.35, 0, 1) - 130 * np.clip((T(1.4) - 0.8) / 0.6, 0, 1) + 5 * np.sin(2 * np.pi * 5 * T(1.4)))) / SR) * np.sin(np.pi * np.linspace(0, 1, int(1.4 * SR))) ** 0.8) for h, g in ((1, 1), (2, 0.35), (3, 0.12))], (0, 0.15, breath(1.4, 30, 900, 900, 3000, 3000, lambda u: np.sin(np.pi * u)))),
    # the houses
    "build_straw": lambda: mix(0.5, (0, 1, rustle(0.3, 40, 110)), (0.12, 0.7, raw("bookPlace1", 1.25))),
    "build_wood": lambda: mix(0.6, (0, 1, raw("impactPlank_medium_000", 1.1)), (0.13, 0.9, raw("impactPlank_medium_002", 1.24)), (0.26, 1, raw("bfh1_wood_hit_02", 1.1))),
    "build_brick": lambda: mix(0.7, (0, 0.9, raw("bfh1_rock_hit_01", 1.15)), (0.12, 1, raw("impactMining_001", 1.0)), (0.12, 0.6, band(raw("impactSoft_heavy_001", 0.9), 90, 900)), (0.2, 0.5, tone(880, 0.3, 0.07, (1, 0.5, 0.3)))),
    "arm_building": lambda: mix(1.1, *[(i * 0.16, 0.8, raw(s, r)) for i, (s, r) in enumerate((("impactPlank_medium_000", 1.0), ("impactPlank_medium_001", 1.12), ("impactPlank_medium_002", 1.25), ("bfh1_wood_hit_02", 1.1)))], (0.66, 0.7, tone(660, 0.4, 0.12)), (0.66, 0.6, tone(990, 0.4, 0.12))),
    "fall_straw": lambda: mix(0.9, (0, 1, rustle(0.8, 50, 150) * np.linspace(1, 0.1, int(0.8 * SR))), (0, 0.5, breath(0.5, 51, 1200, 500, 6000, 2500, lambda u: (1 - u) ** 1.5))),
    "fall_wood": lambda: mix(1.2, (0, 1, raw("bfh1_wood_breaking_02")), (0.12, 0.8, raw("bfh1_wood_falling_01", 1.1))),
    "brick_hold": lambda: mix(0.6, (0, 1, band(raw("impactMining_003", 0.85), 150, 5000)), (0.02, 0.6, breath(0.5, 60, 1500, 2600, 5000, 8000, lambda u: np.minimum(1, u / 0.1) * (1 - u) ** 2))),
    "house_creak": lambda: mix(0.8, (0, 1, band(raw("creak2"), 300, 6000)), (0.35, 0.8, band(raw("creak3", 1.1), 300, 6000))),
    "rung_up": lambda: mix(0.9, *[(i * 0.07, 0.8, tone(440 * 2 ** (s / 12), 0.8, 0.22, (1, 0.5, 0.25, 0.1))) for i, s in enumerate((0, 7, 12, 19))], (0, 0.5, raw("bookPlace2", 1.3))),
    "sky_blast": lambda: mix(0.9, (0, 1, raw("impactPunch_heavy_001", 1.5)), (0.01, 0.8, band(noise(0.06, 70), 900, 9000)), (0.1, 0.35, rustle(0.75, 71, 90) * np.linspace(1, 0.1, int(0.75 * SR)))),
    "doors": lambda: mix(0.8, (0, 1, raw("bookFlip2", 0.9)), (0.1, 0.6, breath(0.6, 80, 1400, 700, 7000, 3000, lambda u: np.sin(np.pi * u) ** 1.4))),
    # the symbols' tricks and weights
    "act_pot": lambda: mix(0.6, (0, 1, raw("metalPot1", 1.1)), (0.16, 0.6, raw("metalPot2", 1.35))),
    "act_cock": lambda: mix(0.6, (0, 1, tone(1500 + 260 * np.sin(2 * np.pi * 7 * T(0.35)), 0.35, 0.2, (1, 0.5, 0.35, 0.2))), (0.02, 0.5, band(raw("metalLatch", 1.3), 800, 9000))),
    "act_bellows": lambda: mix(0.6, (0, 1, breath(0.45, 90, 700, 1500, 3000, 6500, lambda u: np.sin(np.pi * u) ** 1.2)), (0, 0.4, band(raw("clothBelt"), 400, 6000))),
    "act_lantern": lambda: mix(0.5, (0, 1, raw("metalClick", 1.2)), (0.02, 0.5, tone(2100, 0.4, 0.1, (1, 0, 0.3)))),
    "act_basket": lambda: mix(0.5, (0, 0.6, rustle(0.2, 100, 60)), (0.03, 1, raw("impactWood_light_000", 1.3)), (0.15, 0.8, raw("impactWood_light_002", 1.5))),
    "act_nut": lambda: mix(0.35, (0, 1, raw("impactWood_light_001", 1.7)), (0.09, 0.6, raw("impactWood_light_003", 2.0))),
    "act_leaf": lambda: mix(0.35, (0, 1, rustle(0.25, 110, 130)), (0, 0.5, band(raw("cloth2", 1.4), 900, 9000))),
    "act_mushroom": lambda: mix(0.35, (0, 1, tone(300 + 500 * np.linspace(0, 1, int(0.18 * SR)) ** 0.6, 0.18, 0.09, (1, 0.35, 0.15))), (0, 0.4, raw("impactSoft_medium_001", 1.5))),
    "drop_iron": lambda: mix(0.45, (0, 1, band(raw("impactMetal_medium_001", 0.9), 200, 7000))),
    "drop_wood": lambda: mix(0.4, (0, 1, raw("impactWood_medium_001"))),
    "drop_soft": lambda: mix(0.35, (0, 1, raw("impactSoft_medium_002", 1.15)), (0, 0.35, rustle(0.15, 120, 90))),
}


def one(item):
    name, make = item
    save(name, make())
    return name


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as pool:
        print(len(list(pool.map(one, CUES.items()))), "cues written to", OUT)
