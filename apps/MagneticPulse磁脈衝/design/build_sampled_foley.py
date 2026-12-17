"""Build Magnetic Pulse foley from project recordings and local Lumina renders."""
from base64 import b64decode
from fractions import Fraction
import json
from pathlib import Path
from subprocess import check_output, run
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "source" / "foley"
OUT = ROOT.parent / "static" / "assets" / "audio" / "pulse"
RATE = 32000
LUMINA = ROOT.parents[2] / "library" / "sounds" / "lumina-sfx"
LUMINA_RECIPES = {
    "pulse-capacitor": "capacitor-charge-up",
    "pulse-ceramic-crack": "ceramic-pot-cracked-under-pressure",
    "pulse-glass": "window-glass-shatter",
    "pulse-detent": "equipment-wheel-next-detent",
    "pulse-latch": "armored-target-defeated-panel-latch",
}


def sample(path, duration, band, speed=1, *, skip=0, trim_onset=True):
    data, rate = sf.read(path, always_2d=True)
    return shape(data.mean(axis=1), rate, duration, band, speed, skip, trim_onset)


def shape(mono, rate, duration, band, speed, skip, trim_onset):
    mono = mono[round(skip * rate):]
    ratio = Fraction(RATE / (rate * speed)).limit_denominator(1000)
    mono = signal.resample_poly(mono, ratio.numerator, ratio.denominator)
    mono = signal.sosfilt(signal.butter(2, band, "bandpass", fs=RATE, output="sos"), mono)
    if trim_onset:
        onset = np.flatnonzero(np.abs(mono) > np.max(np.abs(mono)) * .045)[0]
        mono = mono[max(0, onset - 24):]
    mono = mono[:round(duration * RATE)].copy()
    attack = min(len(mono), 20)
    mono[:attack] *= np.linspace(0, 1, attack)
    tail = min(len(mono), 320)
    mono[-tail:] *= np.linspace(1, 0, tail)
    return mono / max(1e-6, np.max(np.abs(mono)))


def recording(name):
    code = (
        "const path = './recipes/_recordings/' + process.argv[1] + '.ts';"
        "console.log(JSON.stringify((await import(path)).default));"
    )
    source = json.loads(check_output(
        ["node", "--experimental-strip-types", "--input-type=module", "-e", code, name],
        cwd=LUMINA,
    ))
    return [
        (np.frombuffer(b64decode(take), dtype="<i2").astype(float) / 32768, source["sampleRate"])
        for take in source["takes"]
    ]


def render(name, duration, peak, *layers):
    result = np.zeros(round(duration * RATE))
    for start, volume, clip in layers:
        index = round(start * RATE)
        length = min(len(clip), len(result) - index)
        result[index:index + length] += clip[:length] * volume
    result *= peak / np.max(np.abs(result))
    sf.write(OUT / (name + ".wav"), result, RATE, subtype="PCM_16")


def main():
    with TemporaryDirectory(prefix="magnetic-pulse-lumina-") as staging:
        stage = Path(staging)
        for name, recipe in LUMINA_RECIPES.items():
            run(["node", "--experimental-strip-types", "scripts/remix.mjs", recipe,
                 "--id", name, "--format", "wav", "--dest", staging], cwd=LUMINA, check=True)

        plate = sample(RAW / "impactPlate_medium_001.ogg", .128, (140, 5200), .88)
        light_plate = sample(RAW / "impactPlate_light_001.ogg", .058, (270, 6400))
        latch = sample(RAW / "click3.ogg", .033, (520, 6200), .91)
        chips = sample(RAW / "chips-handle-3.ogg", .147, (380, 5400))
        scatter = sample(RAW / "chips-handle-3.ogg", .110, (380, 5400))
        crack = sample(stage / "pulse-ceramic-crack.wav", .052, (460, 7300), skip=.278)
        glass = sample(stage / "pulse-glass.wav", .069, (1350, 6100), skip=.037)
        second_crack = sample(stage / "pulse-ceramic-crack.wav", .033, (740, 6900), 1.10, skip=.278)
        detent = sample(stage / "pulse-detent.wav", .023, (950, 5600))
        iris = sample(stage / "pulse-latch.wav", .075, (155, 5900))
        magnetic_stop = sample(stage / "pulse-latch.wav", .039, (265, 6300), .94)
        air_take = recording("truck-air-brake-release")[0]
        drawer = recording("steel-drawer-open")[0]
        rocker_takes = recording("response-rocker")
        pressure = shape(*air_take, .092, (460, 3400), 1, .10, False)
        pressure *= np.linspace(0, 1, len(pressure))**.6
        rail = shape(*drawer, .104, (270, 2600), 1, .340, False)
        rail[:256] *= np.linspace(0, 1, 256)
        motor_air = shape(*air_take, .530, (430, 3000), 1, .03, False)
        coil = sample(stage / "pulse-capacitor.wav", .530, (180, 2750), 1.3 / .53, trim_onset=False)
        buildup = np.linspace(0, 1, len(coil))
        coil *= (.14 + .86 * buildup**1.25) * np.minimum(1, (1 - buildup) / .08)
        charge = sample(OUT / "charge.wav", .530, (68, 3700), skip=.021, trim_onset=False)

        motor_air *= (.055 + .945 * buildup**.9)
        render("coilCharge", .530, .69, (0, .65, charge), (0, .31, coil), (0, .43, motor_air))

        body = plate[:round(.064 * RATE)] * np.exp(-np.linspace(0, 3.5, round(.064 * RATE)))
        body[-96:] *= np.linspace(1, 0, 96)
        debris = scatter[:round(.061 * RATE)].copy()
        debris[-192:] *= np.linspace(1, 0, 192)
        light_contact = light_plate[:round(.026 * RATE)].copy()
        light_contact[-160:] *= np.linspace(1, 0, 160)
        alt_contact = shape(*rocker_takes[2], .024, (390, 5600), 1, 0, True)
        seat_contact = shape(*rocker_takes[0], .030, (510, 6500), .94, 0, True)
        engagement = shape(*drawer, .108, (410, 5100), 1.08, .155, True)
        warm_air = shape(*air_take, .084, (460, 5900), .94, .048, False)
        cold_air = shape(*air_take, .071, (840, 7200), 1.19, .104, False)
        door_rail = shape(*drawer, .232, (330, 4350), .93, .285, False)
        door_rail[:384] *= np.linspace(0, 1, 384)
        door_air = shape(*air_take, .181, (390, 3300), 1.09, .18, False)
        door_air[:480] *= np.linspace(0, 1, 480)
        final_contact = plate[:round(.048 * RATE)].copy()
        final_contact[-288:] *= np.linspace(1, 0, 288)
        stop_body = sample(RAW / "impactPlate_medium_001.ogg", .031, (320, 5100), .96)

        render("uiTap", .032, .62, (0, .91, alt_contact), (.003, .25, light_contact))
        render("stakeTick", .038, .67, (0, .80, seat_contact), (.002, .38, detent))
        render("spinEngage", .124, .80, (0, .82, magnetic_stop), (.003, .47, stop_body), (.012, .53, engagement))
        render("beamWarm", .089, .70, (0, .64, stop_body), (.005, .68, warm_air))
        render("beamCold", .078, .69, (0, .55, light_contact), (.007, .72, cold_air))
        render("hit", .063, .77, (0, .74, stop_body), (.002, .61, crack))
        render("double", .092, .83, (0, .86, final_contact), (.003, .52, glass), (.017, .35, seat_contact))
        render("clearWind", .092, .33, (0, 1, pressure))
        render("clearFoley", .064, .84, (0, .90, body), (.002, .58, crack))
        render("clearFoleyHeavy", .064, .87, (0, .93, body), (.002, .67, crack), (.007, .38, second_crack))
        render("clearCrackEcho", .035, .66, (0, .93, second_crack), (.001, .31, light_contact))
        render("clearFoleyTail", .078, .37, (0, .35, debris), (.006, .72, glass))
        render("clearSeat", .041, .73, (0, 1, seat_contact), (.001, .46, light_contact), (.003, .27, latch))
        render("clearSeatHeavy", .068, .87, (0, .83, magnetic_stop), (.001, .47, seat_contact),
               (.004, .56, body), (.016, .33, light_contact))
        render("refill", .104, .30, (0, 1, rail))
        render("refillFoley", .029, .56, (0, .86, light_contact), (.002, .27, detent))
        render("refillFoleyAlt", .027, .54, (0, .91, alt_contact), (0, .38, light_contact))
        render("refillFoleySeat", .049, .67, (0, 1, final_contact), (.003, .24, alt_contact))
        render("reelStop", .033, .70, (0, .83, stop_body), (0, .45, alt_contact), (.003, .30, detent))
        render("reelStopEnd", .044, .76, (0, .83, magnetic_stop), (.001, .50, light_contact), (.004, .24, detent))
        render("irisLock", .086, .70, (0, .85, iris), (0, .37, plate[:round(.075 * RATE)] *
               np.linspace(1, 0, round(.075 * RATE))))
        render("startupDoorOpen", .239, .73, (0, .46, alt_contact), (.003, .79, door_rail), (.008, .50, door_air))
        render("winCountBed", .480, .60,
               (0, .63, chips), (.096, .44, latch), (.164, .31, light_plate),
               (.239, .52, chips), (.342, .37, latch), (.399, .38, light_plate))
        render("winCountLock", .150, .74, (0, .79, plate), (.012, .50, latch))


if __name__ == "__main__":
    main()
