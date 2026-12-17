"""Render original Magnetic Pulse cues and seamless music as 16-bit PCM WAV."""
from pathlib import Path
import math
import sys
import wave

import numpy as np

OUT = Path(__file__).resolve().parents[1] / "static/assets/audio/pulse"
RATE = 32_000
TAU = 2 * np.pi
RNG = np.random.default_rng(4152)


def timeline(seconds):
    return np.arange(round(seconds * RATE)) / RATE


def envelope(t, attack=.008, decay=.12):
    return np.minimum(1, t / attack) * np.exp(-t / decay)


def sweep(t, start, end):
    pitch = start * np.exp(np.log(end / start) * t / max(t[-1], .001))
    return TAU * np.cumsum(pitch) / RATE


def metal(seconds, start, end, attack=.004, decay=.14, color=.55):
    t = timeline(seconds)
    p = sweep(t, start, end)
    return envelope(t, attack, decay) * (
        .70 * np.sin(p + color * np.sin(p * 1.49))
        + .18 * np.sin(p * 2.17) + .12 * np.sin(p * 4.06)
    )


def air(seconds, start, end, attack=.012, decay=.15):
    t = timeline(seconds)
    noise = RNG.uniform(-1, 1, len(t))
    return envelope(t, attack, decay) * noise * np.sin(sweep(t, start, end)) * .63


def note(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def mix(seconds, *layers):
    dst = np.zeros(round(RATE * seconds))
    for offset, weight, data in layers:
        i = round(RATE * offset)
        count = min(len(data), len(dst) - i)
        dst[i:i + count] += data[:count] * weight
    return dst


def notes(pitches, gap, duration, color=.36):
    length = (len(pitches) - 1) * gap + duration
    return mix(length, *((i * gap, .79 - .06 * (i % 3),
                         metal(duration, note(pitch), note(pitch) * .998, .007, duration * .40, color))
                        for i, pitch in enumerate(pitches)))


def store(name, data, peak, loop=False):
    if not loop:
        ramp = np.linspace(0, 1, 160)
        data[:len(ramp)] *= ramp
        data[-len(ramp):] *= ramp[::-1]
    data *= peak / np.max(np.abs(data))
    channels = 1 if data.ndim == 1 else data.shape[1]
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / (name + ".wav")), "wb") as file:
        file.setparams((channels, 2, RATE, 0, "NONE", "not compressed"))
        file.writeframes((data * 32767).round().astype("<i2").tobytes())
    with wave.open(str(OUT / (name + ".wav")), "rb") as file:
        readback = np.frombuffer(file.readframes(file.getnframes()), "<i2").reshape(-1, channels) / 32768
        assert file.getframerate() == RATE and np.max(np.abs(readback)) <= peak + .001, name
        if loop:
            assert np.max(np.abs(readback[0] - readback[-1])) < .045, name
            rms = np.sqrt(np.mean(readback ** 2))
            assert .045 < rms < .18, (name, rms)
        else:
            assert np.max(np.abs(readback[[0, -1]])) == 0, name
    print(f"{name:16} {len(data) / RATE:5.2f}s  {channels}ch  peak {peak:.2f}")


def render_music(name, bpm, cool):
    beat = 60 / bpm
    length = round(beat * 32 * RATE)
    out = np.zeros((length, 2))

    def place(beat_index, data, gain, pan=0):
        offset = round(beat_index * beat * RATE)
        positions = (offset + np.arange(len(data))) % length
        out[positions, 0] += data * gain * math.sqrt((1 - pan) / 2)
        out[positions, 1] += data * gain * math.sqrt((1 + pan) / 2)

    chords = [(38, 53, 57, 64), (37, 52, 57, 62), (34, 53, 57, 60), (36, 55, 60, 64)]
    if cool:
        chords = [(38, 53, 60, 64), (41, 53, 60, 67), (34, 53, 57, 65), (36, 55, 59, 64)]
    for bar in range(8):
        root, third, fifth, high = chords[(bar // 2 + bar % 2) % len(chords)]
        bar_start = bar * 4
        for step, pitch in enumerate([third, fifth, high, fifth, third, high, fifth, high]):
            if not cool and step in (1, 5):
                continue
            pluck = metal(.44, note(pitch + (12 if cool else 0)), note(pitch + (12 if cool else 0)) * .998,
                          .009, .16, .48 if cool else .24)
            pan = (step % 3 - 1) * .47
            place(bar_start + step / 2, pluck, .095 if cool else .076, pan)
            place(bar_start + step / 2 + .75, pluck, .019, -pan)
        for step, offset in enumerate((0, 1.5, 2, 3.5)):
            f = note(root + (12 if step == 3 else 0))
            place(bar_start + offset, metal(.61, f, f * .997, .016, .24, .24), .27)
        for step in (0, 2, 2.75):
            place(bar_start + step, metal(.24, 124, 43, .003, .054, .14), .23)
        for step in (1, 3):
            place(bar_start + step, air(.15, 3700, 850, .002, .042), .36, -.09)
            place(bar_start + step, metal(.14, 246, 154, .003, .035), .057)
        for step in range(8):
            place(bar_start + step / 2 + .03, air(.070, 7300, 3800, .002, .022), .10 if step % 2 else .061, .24)
        for pitch, pan in ((third, -.49), (fifth, .54), (high, .17)):
            t = timeline(beat * 4 + .46)
            pulse = np.minimum(1, t / .32) * np.minimum(1, (t[-1] - t) / .46)
            pad = np.sin(TAU * note(pitch) * t + .21 * np.sin(t * 1.6))
            place(bar_start, pad * pulse * (.82 + .18 * np.sin(TAU * t / (beat * 2))), .038, pan)
    store(name, out, .48, loop=True)


def render_award_cues():
    global RNG
    RNG = np.random.default_rng(5813)
    cues = {
        "winCore": mix(.17, (0, .68, metal(.14, 245, 82, .003, .048, .93)),
                       (.021, .60, notes([64, 71], .041, .090)),
                       (.009, .34, air(.081, 4070, 1170, .003, .031))),
        "winLever": mix(.070, (0, .71, metal(.062, 1020, 322, .0019, .014, .27)),
                        (0, .28, air(.044, 4630, 1820, .003, .012))),
        "winLeverLatch": mix(.069, (0, .85, metal(.06, 720, 518, .003, .018)),
                             (0, .29, metal(.049, 322, 195, .002, .015))),
        "winGyro": mix(.19, (0, .68, metal(.16, 310, 840, .013, .12, .47)),
                       (.026, .35, metal(.137, 770, 449, .012, .076)),
                       (.043, .26, air(.14, 2660, 1860, .023, .064))),
        "winRotor": mix(.18, (0, .71, air(.16, 1480, 3650, .008, .12)),
                        (.005, .61, metal(.16, 154, 426, .007, .105, .95)),
                        (.028, .30, metal(.132, 710, 1088, .014, .069))),
        "winFuse": mix(.125, (0, .64, metal(.117, 530, 1640, .006, .064, 1.10)),
                       (.051, .47, metal(.049, 1490, 1130, .003, .017))),
        "winGear": mix(.12, (0, .82, metal(.046, 716, 331, .002, .014, .77)),
                       (.037, .61, metal(.068, 424, 239, .002, .019, .63)),
                       (.004, .27, air(.07, 5010, 1840, .002, .022))),
        "winClamp": mix(.15, (0, .58, metal(.09, 192, 123, .002, .038, .85)),
                        (.040, .56, air(.058, 2450, 590, .004, .021)),
                        (.058, .71, metal(.075, 380, 132, .003, .024))),
        "winCell": mix(.086, (0, .68, metal(.086, 920, 468, .003, .032, .56)),
                       (0, .28, air(.046, 3450, 1620, .003, .015))),
        "winCellArc": mix(.083, (0, .69, metal(.081, 1160, 562, .002, .029, .71)),
                          (0, .39, air(.055, 3910, 1920, .003, .015))),
        "awardRead": mix(.128, (0, .46, metal(.080, 366, 215, .003, .024)),
                         (0, .72, notes([74, 81], .035, .084))),
        "awardTotal": mix(.18, (0, .52, metal(.112, 201, 87, .003, .042)),
                          (0, .85, notes([74, 81, 86], .026, .117)),
                          (.019, .19, metal(.14, 1396, 1391, .007, .054, .11))),
    }
    for name, data in cues.items():
        store(name, data, .66 if name.startswith("award") else .58)


def render_cascade_cues():
    global RNG
    RNG = np.random.default_rng(52607)
    cues = {
        "clear": (.86, mix(.112, (0, 1.07, metal(.083, 192, 53, .003, .029, .65)),
                           (.001, .38, metal(.063, 95, 43, .003, .025, .22)),
                           (0, 1.10, air(.044, 7400, 1910, .001, .011)),
                           (.006, .61, metal(.056, 2190, 770, .002, .013, .94)),
                           (.019, .23, air(.073, 4900, 920, .003, .022)))),
        "clearTail": (.53, mix(.128, (0, .37, air(.115, 4600, 1280, .006, .059)),
                               (.004, .46, metal(.049, 1810, 830, .002, .016, .62)),
                               (.024, .26, metal(.040, 1490, 530, .003, .013, .48)),
                               (.046, .23, metal(.042, 920, 381, .002, .016, .81)),
                               (.069, .15, metal(.041, 651, 210, .003, .012, .55)))),
        "refillLand": (.69, mix(.068, (0, .86, metal(.063, 258, 107, .002, .018, .51)),
                               (0, .57, air(.035, 4870, 1720, .0015, .011)),
                               (.004, .61, metal(.041, 1182, 770, .0015, .010, .44)))),
    }
    for name, (peak, clip) in cues.items():
        store(name, clip, peak)


def render_cast_cues():
    """12-12 character cues, rendered alone so other cues in the folder are left untouched.
    tension: rising coil whine while a reel teases a feature; castCheer: servo lift and a short
    rising triad when the operator throws the big-win celebration."""
    global RNG
    RNG = np.random.default_rng(91212)
    cues = {
        "tension": (.55, mix(1.25, (0, .62, air(1.2, 420, 3800, .55, 2.4)),
                             (0, .48, metal(1.2, 74, 310, .45, 2.0, .7)),
                             (.62, .30, notes([69, 76], .22, .26)),
                             (.98, .26, metal(.24, 1320, 1410, .01, .09)))),
        "castCheer": (.62, mix(.62, (0, .52, metal(.26, 310, 640, .02, .11, .9)),
                               (0, .45, air(.22, 900, 3600, .02, .08)),
                               (.10, .72, notes([69, 76, 81], .058, .26)))),
    }
    for name, (peak, clip) in cues.items():
        store(name, clip, peak)


if __name__ == "__main__" and "--cast" in sys.argv:
    render_cast_cues()
elif __name__ == "__main__" and "--cascade" in sys.argv:
    render_cascade_cues()
elif __name__ == "__main__" and "--awards" in sys.argv:
    render_award_cues()
    render_cascade_cues()
elif __name__ == "__main__":
    cues = {
        "ignite": mix(.87, (0, .75, metal(.32, 144, 65)), (.02, .60, air(.48, 440, 3200, .15)),
                      (.19, .58, notes([50, 57, 62, 69], .087, .38))),
        "open": mix(.27, (0, .7, metal(.24, 147, 50, decay=.08)), (.04, .55, air(.18, 2480, 660))),
        "switch": mix(.10, (0, .7, metal(.087, 880, 409, decay=.031)), (0, .37, air(.063, 3300, 1000, .002))),
        "land": mix(.17, (0, .9, metal(.14, 238, 73, .003, .036)), (0, .66, air(.09, 4050, 1000, .003, .037))),
        "charge": mix(.53, (0, .66, metal(.53, 74, 229, .14, .8)), (.035, .57, air(.48, 390, 3920, .19, .59)),
                       (.18, .27, metal(.33, 243, 520, .08, .36))),
        "beamWarm": mix(.38, (0, .91, metal(.32, 315, 52, .003, .086, 1.4)),
                         (0, .88, air(.26, 6460, 850, .002, .059)), (.034, .38, metal(.24, 613, 188, .008, .11))),
        "beamCold": mix(.44, (0, .84, metal(.40, 630, 60, .003, .101, 1.62)),
                         (0, .82, air(.32, 9640, 1100, .002, .097)), (.038, .37, metal(.29, 1450, 368, .005, .14))),
        "hit": mix(.21, (0, .88, metal(.19, 190, 69, .003, .054)), (.015, .72, air(.084, 4100, 980, .003, .04)),
                    (.026, .22, metal(.15, 820, 610))),
        "double": mix(.43, (0, .84, metal(.22, 153, 54, .003, .062)), (0, .85, air(.19, 6800, 1530)),
                       (.032, .72, notes([74, 86, 93], .046, .24))),
        "fly": mix(.34, (0, 1, air(.34, 660, 3690, .045, .30)), (.07, .43, metal(.25, 505, 940, .085, .22))),
        "add": mix(.26, (0, .4, metal(.15, 330, 188)), (.024, .63, notes([74, 78], .033, .17))),
        "multiply": mix(.47, (0, .57, metal(.25, 184, 64)), (.023, .66, notes([69, 76, 81, 88], .055, .26))),
        "score": mix(.53, (0, .41, metal(.29, 177, 76)), (.04, .71, notes([62, 69, 74], .067, .32))),
        "chain": mix(.58, (0, .43, metal(.28, 234, 78)), (.024, .72, notes([65, 72, 77, 81], .061, .31))),
        "transition": mix(.60, (0, .62, air(.57, 5250, 430, .094, .23)), (.06, .82, metal(.5, 124, 42, .07, .16))),
        "stinger_fg_intro": mix(1.30, (0, .53, metal(.7, 110, 49, .029, .31)),
                                 (.086, .72, notes([62, 65, 69, 76, 81], .129, .55)), (.32, .43, air(.62, 780, 2540, .22))),
        "stinger_fg_outro": mix(1.17, (0, .63, notes([81, 76, 74, 69, 62], .14, .58)), (.31, .41, metal(.53, 166, 59, .054, .28))),
        "win_big": mix(1.01, (0, .6, metal(.49, 209, 52)), (.11, .72, notes([62, 69, 74, 78], .129, .49))),
        "win_super": mix(1.19, (0, .64, metal(.48, 198, 49)), (.09, .73, notes([62, 69, 74, 81, 86], .13, .55))),
        "win_mega": mix(1.44, (0, .72, metal(.52, 207, 48)), (.06, .68, notes([62, 69, 76, 81, 86, 90], .142, .65)),
                        (.28, .37, air(.94, 1680, 4500, .34, .59))),
        "win_epic": mix(1.55, (0, .73, metal(.60, 212, 45)), (.07, .72, notes([57, 62, 69, 74, 81, 90, 93], .132, .66))),
        "win_max": mix(1.74, (0, .79, metal(.62, 212, 44)), (.05, .73, notes([57, 62, 69, 74, 81, 86, 90, 93], .135, .73)),
                       (.54, .36, air(.91, 3300, 860, .20, .48))),
    }
    loud = {"ignite", "beamWarm", "beamCold", "double", "stinger_fg_intro", "stinger_fg_outro"}
    for name, data in cues.items():
        peak = .79 if name in loud or name.startswith("win_") else .58
        store(name, data, peak)
    render_music("bgm_main", 116, False)
    render_music("bgm_freespin", 129, True)
    render_award_cues()
    render_cascade_cues()
