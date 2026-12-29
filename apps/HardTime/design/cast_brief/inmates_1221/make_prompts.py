"""Hard Time inmate pick, batch 1 (2026-12-21): full-body masters for the two new inmates.

SPEC.md「選角：三位囚犯」decisions 8, 9, 15: the Digger (越獄技師, medium volatility) is built on the
spine-motion-kit stand34 template (~/tools/spine-generator-ss, docs/站姿模板.md); the Bruiser (刺青拳手, high
volatility) on the main side-on boxing template (~/tools/spine-generator, docs/生圖交付規格.md). Stone checks
pose, build, age and outfit before anything is split (art-request-rules §2.6).

Style reference: only our own Boss (design/cast_brief/spine_v2/full_prisoner.png, copied to refs/). It is the
same prison and the same rendering; the new men must read as his cellmates. Positive specs; no competitor names.
Writes prompts/*.txt and items.md for wp/.claude/skills/game-reskin/scripts/codex_imagegen.py.
"""
from pathlib import Path

HERE = Path(__file__).parent

STYLE = (
    "Semi-realistic painted character illustration for a slot game, in exactly the same style as the attached reference "
    "image (an older prison inmate in a khaki uniform): the same painted rendering, the same dark ink outline weight around "
    "the figure, the same matte worn cloth with a faint rusty, dusty texture, the same muted palette of khaki, concrete grey "
    "and warm skin tones, and the same single soft light from the upper LEFT with gentle shadows on the right. "
    "He is a fellow inmate of the man in the reference image, wearing the same khaki prison uniform fabric and colour. "
)

KEY = (
    "Background: one flat solid magenta #FF00FF everywhere outside the figure (it will be keyed out), no floor, no cast "
    "shadow, no gradient and no magenta reflected on the figure. Keep every outer edge clean and solid with the dark ink "
    "outline: no hair-thin wisps, no semi-transparent fringe, no glow at the silhouette. "
)

NEG = (
    "Do not draw: any text, letters, numbers, inmate numbers, name tags with writing, logos, brand marks or signatures (the "
    "name patch stays blank); handcuffs or chains; weapons, knives, blood, wounds, bruises or scars from violence; gang "
    "signs, hate symbols, religious symbols or skulls; cigarettes; cold white-cyan or blue light, glow, rim light, light "
    "beams, lens flare, bloom or sparkles (the game adds its own lights); photographs, 3D or CGI plastic renders, anime, "
    "chibi or cartoon mascot style. "
)

ADULT = (
    "He is clearly an adult man with mature adult facial structure and adult body proportions, never a teenager. "
)

CANVAS = (
    "Full body, head to shoes, on a 1024 x 1536 canvas. Both shoes stand flat on the ground line at about y = 1456 px "
    "(80 px above the bottom edge), the midpoint between the feet at about x = 512 px. Keep at least 60 px of magenta above "
    "the top of the head and at least 40 px on both sides. Not an A-pose or a T-pose. "
)

# ── The Digger (越獄技師): stand34, standing right of the board, body and face turned toward the image LEFT ──
DIGGER = (
    STYLE + ADULT +
    "He is the escape artist of the cell block: a tall, lean, wiry man about 45 years old, clever and patient, with round "
    "thin wire-rimmed glasses, short neat dark-brown hair greying at the temples, a long face, a sly knowing half-smile. "
    "Costume: the khaki prison jacket buttoned up with a blank name patch on the chest and the sleeves rolled up to just "
    "below the elbows (bare forearms and wrists show), khaki trousers with grey concrete dust on both knees, dark worn "
    "work shoes. He holds one dented dull-steel tablespoon, the kind used to dig a tunnel; the spoon is matte grey metal "
    "with a warm grey highlight, never shiny white. "
    "Build, in head heights (one head = top of the hair to the chin, about 175 px): about 7.8 heads from the top of the "
    "hair to the soles; shoulders about 1.45 heads wide, waist about 0.95; upper arm about 0.32 head thick, forearm 0.27, "
    "thigh at the top 0.55, calf 0.38; long thin limbs that taper continuously, no bulges at elbows or knees. "
    + CANVAS +
    "Pose: a relaxed three-quarter standing pose. The whole body is turned about 30 degrees toward the LEFT edge of the "
    "image and the face and eyes also look toward the LEFT edge (three-quarter view of the face, not a profile, not "
    "looking back over the shoulder). Feet about shoulder width apart, legs not crossed, knees very slightly bent (5 to "
    "15 degrees), a clear gap of magenta between the legs from the crotch down. "
    "The arm on the LEFT side of the image (farther from the viewer, behind the body): the hand rests on the hip with "
    "the elbow pointing outward, a clear open gap of magenta between that arm and the body. "
    "The arm on the RIGHT side of the image (nearer the viewer, in front of the body): upper arm down along the side, "
    "elbow bent about 100 degrees, the forearm angled up so the hand is in front of the chest at about x = 600 px, "
    "y = 640 px, holding the spoon by the end of its handle between the thumb and the first two fingers, the bowl of the "
    "spoon pointing up and slightly toward the LEFT edge; the hand and the spoon are completely clear of the face, the "
    "glasses and the other arm, and the wrist is visible below the rolled sleeve. "
    + KEY + NEG
)

# ── The Bruiser (刺青拳手): main boxing template, drawn facing RIGHT (the game mirrors him to face the board) ──
BRUISER = (
    STYLE + ADULT +
    "He is the cell block's prize fighter: a big, heavily muscled man about 35 years old, shaved bald head, a thick neck, "
    "a short dark beard, heavy brows, a confident scowl that is tough but not cruel. "
    "Costume: a sleeveless off-white ribbed prison undershirt (warm cream, a little grubby, not bright white) tucked into "
    "khaki prison trousers, the khaki prison jacket tied around his waist by its sleeves, dark worn work boots. Both "
    "hands are wrapped in dirty cream cloth boxing hand wraps that cover the knuckles and the wrists (no gloves). "
    "Tattoos: bold dark-ink tattoos of flames and ocean waves covering both arms from shoulder to wrist and the sides of "
    "his neck, drawn as clean simple shapes; abstract patterns only, no words, no letters, no numbers, no faces, no "
    "skulls, no symbols. "
    "Build, in head heights (one head = top of the head to the chin, about 190 px): about 7 heads from the top of the "
    "head to the soles; shoulders about 2.1 heads wide, waist about 1.3; upper arm about 0.6 head thick, forearm 0.5, "
    "thigh at the top 0.8, calf 0.55; powerful limbs that taper continuously from shoulder to wrist and from hip to "
    "ankle, no stacked balls of muscle, no sausage segments, no swelling at the elbows or knees. "
    + CANVAS +
    "Pose: a side-on boxing guard stance FACING RIGHT, the body turned slightly toward the viewer (three-quarter), the "
    "face in three-quarter view looking toward the RIGHT edge of the image. The lead arm (nearer the viewer) is forward "
    "toward the RIGHT with the wrapped fist closed at chin height, elbow bent about 90 degrees, with clear space in front "
    "of the fist. The rear arm (farther from the viewer) guards with the wrapped fist closed beside the cheek, elbow "
    "bent about 90 degrees and tucked at the side, not flared out; the rear fist is drawn complete and separate from the "
    "face outline, overlapping nothing. Both fists are tight closed fists, never open hands. The arms do not touch the "
    "body: a clear gap of magenta between each arm and the torso. Feet planted apart front and back, knees bent about 10 "
    "to 15 degrees, a clear gap of magenta between the legs from the crotch down. "
    + KEY + NEG
)


def main():
    rows = ["| 提示詞 | 內容 | 畫布 | 候選 | 參考圖 |", "|---|---|---|---|---|"]
    for name, text in (("inmate-digger-full", DIGGER), ("inmate-bruiser-full", BRUISER)):
        (HERE / "prompts" / f"{name}.txt").write_text(text + "\n", encoding="utf-8")
        rows.append(f"| `{name}.txt` | {name} | 1024×1536 | 3 | ref-boss-style.png |")
    (HERE / "items.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("\n".join(rows))


# ── Round 2 (12-21): all three round-1 Diggers came back MIRRORED - spoon in the image-LEFT hand raised beside the
# face, hip hand on the image right. The stand34 template needs the opposite (L = image left = far arm on the hip,
# R = image right = near arm across the chest), so only the Digger is redrawn, with a grey pose mannequin built from
# the template's own layers (refs/ref-pose-stand34.png) as a second reference.
DIGGER_R2 = DIGGER + (
    "IMPORTANT, the most common mistake to avoid: do NOT mirror the pose. The spoon is in the hand on the RIGHT HALF of "
    "the image (x greater than 512 px), held low in front of the chest and stomach at about x = 600 px, y = 640 px, "
    "well below the chin; the forearm of that arm crosses in front of the body toward the middle. The hand on the LEFT "
    "HALF of the image is on the hip and holds nothing. The spoon is never raised beside the face or the shoulder. "
    "The second reference image is a grey mannequin showing ONLY this pose and the hand positions (darker grey = the "
    "far limbs behind the body, light grey = the near arm in front); copy its pose, never its flat grey style or "
    "shapes. The first reference image sets the painting style, the line work and the uniform. "
)


def main_r2() -> None:
    (HERE / "prompts" / "inmate-digger-full-r2.txt").write_text(DIGGER_R2 + "\n", encoding="utf-8")
    rows = ["| 提示詞 | 內容 | 畫布 | 候選 | 參考圖 |", "|---|---|---|---|---|",
            "| `inmate-digger-full-r2.txt` | inmate-digger-full-r2 | 1024×1536 | 3 | ref-boss-style.png, ref-pose-stand34.png |"]
    (HERE / "items_r2.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("\n".join(rows))


if __name__ == "__main__":
    import sys
    main_r2() if "--r2" in sys.argv else main()
