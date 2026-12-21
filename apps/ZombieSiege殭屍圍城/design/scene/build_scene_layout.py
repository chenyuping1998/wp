"""Writes src/game/sceneLayout.json: Bounty Blade's three scenes (round B, 2026-11-14).

Plate space is 1920x1080 (each scene's 00_base.jpg). The board covers roughly
x 205-1400, y 95-920 at 16:9 (left of centre, style frame) and the side character
stands in x > 1420, so objects go to the top strip, the left band and the right edge.
edgeAnchor: on a narrower screen the plate is cropped at both sides and the side
objects slide in by the crop. One table per scene below = the layout record.
Motions: components/SceneLife.svelte.
"""
import json, pathlib

def L(key, x, y, ax=0.5, ay=0.5, s=1.0, motion=None, only=None):
    d = {"key": key, "x": x, "y": y, "ax": ax, "ay": ay, "s": s}
    if motion: d["motion"] = motion
    if only: d["only"] = only
    return d

K = lambda prefix, scene, names: [f"bbScene{scene}{prefix}{n:02d}" for n in names]

mg = [
    # clouds drift (sky above the board and behind the character's head)
    L("bbSceneMgLights04", 300, 70, s=0.55, motion={"type": "drift", "speed": 9, "period": 7, "amp": 3}),
    L("bbSceneMgLights05", 1100, 150, s=0.45, motion={"type": "drift", "speed": 6, "period": 9, "amp": 2, "phase": 0.3}),
    L("bbSceneMgLights06", 1650, 40, s=0.4, motion={"type": "drift", "speed": 7, "period": 8, "amp": 3, "phase": 0.6}),
    L("bbSceneMgLights07", 700, 240, s=0.55, motion={"type": "drift", "speed": 11, "period": 6, "amp": 2, "phase": 0.1}),
    # bamboo stalks sway about their foot (left band)
    L("bbSceneMgLeaves04", 70, 1100, ay=1, s=0.95, motion={"type": "swing", "amp": 1.4, "period": 4.4}),
    L("bbSceneMgLeaves05", 175, 1110, ay=1, s=0.85, motion={"type": "swing", "amp": 1.1, "period": 5.2, "phase": 0.4}),
    # sprigs hang into the frame
    L("bbSceneMgLeaves00", 120, -6, ax=0.25, ay=0.05, s=0.8, motion={"type": "swing", "amp": 3, "period": 3.1}),
    L("bbSceneMgLeaves12", 40, 420, ax=0.1, ay=0.3, s=0.7, motion={"type": "swing", "amp": 3.5, "period": 2.7, "phase": 0.5}),
    L("bbSceneMgLeaves06", 1890, 0, ax=0.85, ay=0.05, s=0.7, motion={"type": "swing", "amp": 2.6, "period": 3.4, "phase": 0.2}),
    # nobori banners stand at the sides, noren under the right eave
    L("bbSceneMgCloth00", 120, 1000, ax=0.2, ay=1, s=0.8, motion={"type": "flutter", "period": 2.3}),
    L("bbSceneMgCloth01", 1885, 790, ax=0.2, ay=1, s=0.7, motion={"type": "flutter", "period": 2.6, "phase": 0.4}),
    L("bbSceneMgCloth04", 1800, 392, ax=0.5, ay=0, s=0.5, motion={"type": "flutter", "period": 3.0, "phase": 0.2}),
    # paper streamer, lanterns and the wind chime hang from the top edge
    L("bbSceneMgCloth03", 1480, -20, ax=0.15, ay=0.02, s=0.36, motion={"type": "swing", "amp": 5, "period": 2.2}),
    L("bbSceneMgLights00", 55, -30, ax=0.5, ay=0, s=0.3, motion={"type": "swing", "amp": 3, "period": 2.4, "glowAt": [0.5, 0.55], "glowSize": 120}),
    L("bbSceneMgLights01", 1620, -20, ax=0.5, ay=0, s=0.36, motion={"type": "swing", "amp": 3.4, "period": 2.1, "phase": 0.6, "glowAt": [0.5, 0.55], "glowSize": 110}),
    L("bbSceneMgLights03", 1760, 0, ax=0.5, ay=0, s=0.42, motion={"type": "swing", "amp": 7, "period": 1.5, "phase": 0.2}),
    # sparrows cross now and then, single leaves fall from the bamboo
    {"key": "bbSceneMgLeaves01", "x": 0, "y": 0, "motion": {"type": "fly", "keys": ["bbSceneMgLeaves01", "bbSceneMgLeaves02"], "every": [7, 12], "dur": 4.2, "ys": [50, 200], "s": 0.3, "dir": 1}},
    {"key": "bbSceneMgLeaves03", "x": 0, "y": 0, "motion": {"type": "fly", "keys": ["bbSceneMgLeaves03"], "every": [11, 17], "dur": 3.6, "ys": [70, 160], "s": 0.28, "dir": 1}},
    {"key": "bbSceneMgLeaves07", "x": 0, "y": 0, "motion": {"type": "fall", "keys": K("Leaves", "Mg", [7, 8, 9, 10, 11, 13, 14, 15, 16, 17]), "zones": [[0, -60, 420, 40], [1700, -60, 1920, 0]], "count": 7, "period": 10, "dist": 1150, "spread": 260, "s": [0.3, 0.5]}},
]

fg = [
    L("bbSceneFgSky04", 1546, 202, s=0.57, motion={"type": "glow", "period": 5, "tint": 0xfff3d8}),
    L("bbSceneFgSky05", 400, 60, s=0.5, motion={"type": "drift", "speed": 5, "period": 9, "amp": 2}),
    L("bbSceneFgSky03", 1300, 130, s=0.7, motion={"type": "drift", "speed": 8, "period": 7, "amp": 3, "phase": 0.3}),
    L("bbSceneFgSky09", 900, 230, s=0.5, motion={"type": "drift", "speed": 6, "period": 8, "amp": 2, "phase": 0.6}),
    L("bbSceneFgSky13", 100, 300, s=0.6, motion={"type": "drift", "speed": 7, "period": 10, "amp": 2, "phase": 0.8}),
    L("bbSceneFgGrove02", 60, 1100, ay=1, s=1.0, motion={"type": "swing", "amp": 1.3, "period": 4.6}),
    L("bbSceneFgGrove03", 1880, 1100, ay=1, s=0.95, motion={"type": "swing", "amp": 1.2, "period": 5.0, "phase": 0.3}),
    L("bbSceneFgGrove04", 175, 1110, ay=1, s=0.85, motion={"type": "swing", "amp": 1.0, "period": 5.6, "phase": 0.6}),
    L("bbSceneFgGrove00", 140, -10, ax=0.3, ay=0.05, s=0.8, motion={"type": "swing", "amp": 2.8, "period": 3.2}),
    L("bbSceneFgGrove01", 1820, -10, ax=0.7, ay=0.05, s=0.8, motion={"type": "swing", "amp": 2.6, "period": 3.6, "phase": 0.4}),
    L("bbSceneFgGrove05", 620, -14, ax=0.5, ay=0.05, s=0.6, motion={"type": "swing", "amp": 2.2, "period": 3.9, "phase": 0.2}),
    L("bbSceneFgGrove06", 1260, -14, ax=0.5, ay=0.05, s=0.6, motion={"type": "swing", "amp": 2.4, "period": 3.3, "phase": 0.7}),
    L("bbSceneFgGrove08", 1560, -6, ax=0.5, ay=0.0, s=0.42, motion={"type": "swing", "amp": 1.5, "period": 4.0, "phase": 0.1}),
    {"key": "bbSceneFgSky00", "x": 0, "y": 0, "motion": {"type": "fireflies", "keys": K("Sky", "Fg", [0, 1, 2, 6, 7, 8, 10, 11, 12, 14, 15, 16]), "zones": [[20, 420, 300, 980], [1460, 520, 1900, 980], [450, 30, 1400, 110]], "count": 14, "s": [0.7, 1.0]}},
    {"key": "bbSceneFgGrove09", "x": 0, "y": 0, "motion": {"type": "fall", "keys": K("Grove", "Fg", list(range(9, 19))), "zones": [[0, -60, 500, 30], [1500, -60, 1920, 0]], "count": 8, "period": 11, "dist": 1150, "spread": 240, "s": [0.35, 0.55]}},
]

sfg = [
    L("bbSceneSfgAir00", 300, 760, s=0.9, motion={"type": "drift", "speed": 12, "period": 6, "amp": 4}),
    L("bbSceneSfgAir04", 1300, 640, s=1.0, motion={"type": "drift", "speed": 9, "period": 8, "amp": 3, "phase": 0.4}),
    L("bbSceneSfgAir05", 800, 880, s=1.1, motion={"type": "drift", "speed": 14, "period": 7, "amp": 3, "phase": 0.7}),
    L("bbSceneSfgCloth00", 105, 1010, ax=0.2, ay=1, s=0.72, motion={"type": "flutter", "period": 2.4}),
    L("bbSceneSfgCloth01", 1865, 990, ax=0.2, ay=1, s=0.66, motion={"type": "flutter", "period": 2.7, "phase": 0.5}),
    L("bbSceneSfgCloth02", 1780, 430, ax=0.5, ay=0, s=0.36, motion={"type": "flutter", "period": 3.1}),
    L("bbSceneSfgCloth03", 45, -14, ax=0.5, ay=0, s=0.36, motion={"type": "swing", "amp": 3, "period": 2.3, "glowAt": [0.5, 0.55], "glowSize": 110}),
    L("bbSceneSfgCloth04", 330, -24, ax=0.5, ay=0, s=0.3, motion={"type": "swing", "amp": 2.6, "period": 2.6, "phase": 0.4, "glowAt": [0.5, 0.55], "glowSize": 90}),
    L("bbSceneSfgCloth05", 1470, -24, ax=0.5, ay=0, s=0.3, motion={"type": "swing", "amp": 2.8, "period": 2.5, "phase": 0.7, "glowAt": [0.5, 0.55], "glowSize": 90}),
    L("bbSceneSfgCloth06", 1890, -10, ax=0.5, ay=0, s=0.36, motion={"type": "swing", "amp": 3.2, "period": 2.2, "phase": 0.2, "glowAt": [0.5, 0.55], "glowSize": 110}),
    L("bbSceneSfgAir02", 150, 1075, ax=0.5, ay=1, s=0.42, motion={"type": "brazier", "period": 2, "glowAt": [0.5, 0.15], "glowSize": 190}),
    L("bbSceneSfgAir03", 1835, 1075, ax=0.5, ay=1, s=0.42, motion={"type": "brazier", "period": 2.3, "phase": 0.5, "glowAt": [0.5, 0.15], "glowSize": 190}),
    L("bbSceneSfgAir12", 1640, 205, ax=0.5, ay=0.9, s=0.42, motion={"type": "perch", "every": [6, 11]}),
    {"key": "bbSceneSfgAir01", "x": 0, "y": 0, "motion": {"type": "fly", "keys": ["bbSceneSfgAir01", "bbSceneSfgAir06"], "every": [8, 14], "dur": 4.6, "ys": [50, 230], "s": 0.36, "dir": 1}},
    {"key": "bbSceneSfgAir07", "x": 0, "y": 0, "motion": {"type": "fall", "keys": K("Air", "Sfg", [7, 8, 9, 10, 11, 13, 14, 15, 16, 17]), "zones": [[0, -60, 520, 30], [1450, -60, 1920, 0]], "count": 8, "period": 10.5, "dist": 1150, "spread": 220, "s": [0.25, 0.4]}},
]

out = {
    "_doc": "Bounty Blade scenes (generated by design/scene/build_scene_layout.py, edit there). Plate space 1920x1080; motions in components/SceneLife.svelte.",
    "mg": {"base": "bbSceneMg", "edgeAnchor": True, "layers": mg},
    "fg": {"base": "bbSceneFg", "edgeAnchor": True, "layers": fg},
    "sfg": {"base": "bbSceneSfg", "edgeAnchor": True, "layers": sfg},
}
root = pathlib.Path(__file__).resolve().parents[2]
(root / "src/game/sceneLayout.json").write_text(json.dumps(out, indent="\t") + "\n")

# registry of the object keys (assetsScene.ts)
lines = []
for scene, folder in (("Mg", "mg"), ("Fg", "fg"), ("Sfg", "sfg")):
    for f in sorted((root / f"static/assets/sprites/bountyBlade/scene/{folder}").glob("*.png")):
        stem = f.stem  # cloth_00
        name, n = stem.split("_")
        key = f"bbScene{scene}{name.capitalize()}{n}"
        lines.append(f"\t{key}: scene(new URL('../../assets/sprites/bountyBlade/scene/{folder}/{f.name}', import.meta.url).href),")
(root / "src/game/assetsScene.ts").write_text(
    "// Bounty Blade scene object layers (2026-11-14 delivery, design/ASSETS_1114.md), generated by\n"
    "// design/scene/build_scene_layout.py. Base plates are bbSceneMg/Fg/Sfg in assetsBounty.ts.\n"
    "// Placement: game/sceneLayout.json; motion: components/SceneLife.svelte.\n"
    "// Each URL is a literal: Vite rewrites a templated new URL() into a glob over src/.\n"
    "const scene = (src: string) => ({ type: 'sprite' as const, src, preload: true });\n\n"
    "export default {\n" + "\n".join(lines) + "\n} as const;\n")
print(len(lines), "object keys")
