"""Hard Time inmates, batch 2 (2026-12-21): hole-fill edits on the approved masters (Bruiser B, Digger r2-A).

Inputs come from design/cast_v7/tools/order2_inputs.py (the master on magenta, the region to paint pure green).
Rules carried over from earlier orders (art-request-rules §「補畫被擋住的部位」, Delft 11-25, Hairpin 11-24): holes
in the input, never "remove X" on a whole master; a removed hand goes with its whole arm; small parts enlarged; a
blink holes only the eye openings. Codex only paints; Claude aligns, takes the hole pixels and splits.
Writes batch2/prompts/*.txt and batch2/items.md for wp/.claude/skills/game-reskin/scripts/codex_imagegen.py.
"""
from pathlib import Path

HERE = Path(__file__).parent / 'batch2'

STYLE = (
    "Semi-realistic painted character illustration for a slot game: painted rendering with soft shading, a dark ink "
    "outline around the figure, matte worn cloth with a faint dusty texture, a muted palette of khaki, concrete grey "
    "and warm skin tones, one soft light from the upper LEFT with gentle shadows on the right. "
)


def holes(w, h):
    return (
        "The bright pure green #00FF00 areas are HOLES. Keep every pixel outside the green areas exactly as it is: do "
        "not move, redraw, recolour, sharpen, blur or restyle anything outside them, and keep the canvas "
        f"{w}x{h} with everything at the same size and position. Paint only inside the green areas. Where nothing of "
        "the figure would be visible inside a hole, fill it with the same flat magenta #FF00FF as the background. No "
        "green may remain anywhere. Match the surrounding painting, ink line weight and colours exactly and carry every "
        "contour, seam, fold, tattoo line and texture across the edge of a hole without a visible seam. "
    )


NEG = (
    "No text, no letters, no numbers, no glow, no light rays, no sparkles, no cold white or cyan light, no new objects, "
    "not a 3D render, not a photograph. "
)
DIG = "an adult man about 45 years old (mature adult face, never a teenager)"
BRU = "an adult man about 35 years old (mature adult face, never a teenager)"
DIG_LOOK = (f"a tall, lean prison inmate, {DIG}, with thin round wire-rimmed glasses and short dark-brown hair greying "
            "at the temples, in a buttoned khaki prison jacket with a blank name patch and the sleeves rolled up below "
            "the elbows, khaki trousers and dark work shoes")
BRU_LOOK = (f"a big, heavily muscled prison inmate, {BRU}, shaved bald head, short dark beard, bold dark flame and "
            "ocean-wave tattoos on both arms and on the sides of his neck, a sleeveless warm-cream ribbed undershirt, "
            "the khaki prison jacket tied around his waist by its sleeves, khaki trousers and dark work boots")

ITEMS = {}

ITEMS['digger-body-noarms'] = (1024, 1536, 2, 'D 身體無手（拆層補底：軀幹、兩側袖下、手與湯匙底下的前襟）', (
    STYLE + f"EDIT the attached input image. It is a finished full-body picture of {DIG_LOOK}, standing turned toward "
    "the left of the image, on a flat magenta #FF00FF background. " + holes(1024, 1536) +
    "Inside the holes paint the man WITHOUT HIS ARMS. On the right of the image his near arm, its rolled sleeve, the "
    "hand and the spoon it held are all removed: paint the front and the right side of the buttoned khaki jacket that "
    "they covered, continuing the buttons, the button placket, the edge of the chest pocket, the seams and the cloth "
    "folds, and end the jacket at the right shoulder in a plain rounded shoulder seam (the top of a sleeve cut off at "
    "the shoulder). On the left of the image his far arm and the hand that rested on his hip are removed too: paint the "
    "left side of the jacket and its front down to the hem there, ending at the left shoulder the same way; the opening "
    "that was between that arm and his body becomes the jacket's left side contour, with magenta beyond it. The body "
    "keeps its shape, width and position; no arm, hand, spoon or other object appears. " + NEG))

ITEMS['digger-raise'] = (1024, 1536, 3, 'D 舉手手臂（大獎：近手舉湯匙過頭；換圖用）', (
    STYLE + f"EDIT the attached input image. It is a close crop of {DIG_LOOK}, at the moment he raises a dented "
    "dull-steel tablespoon high above his head in triumph, on a flat magenta #FF00FF background. " + holes(1024, 1536) +
    "Inside the long green hole paint his NEAR ARM RAISED: it comes out of the jacket at his right shoulder (lower "
    "right of the hole) in the same khaki sleeve cloth; the upper arm goes up beside the right side of his head, the "
    "elbow only slightly bent and pointing outward to the right, the forearm continues up and a little outward. The "
    "sleeve is rolled up to just below the elbow like his other sleeve, so the bare, lean forearm and wrist show. At "
    "the top of the hole his hand is a closed fist holding the spoon that is already drawn above it: the spoon's "
    "handle goes down into the fist between the thumb and the curled fingers; the spoon's bowl stays exactly as drawn. "
    "The arm and the hand do not cover his face or his glasses. Lower down, where his arm used to cross his chest, "
    "fill the rest of the hole with the front of his buttoned khaki jacket (buttons, placket, chest pocket, folds). "
    "A lean adult man's arm and hand, the same skin as his face. " + NEG))

ITEMS['digger-glasses-push'] = (1024, 1536, 3, 'D 半舉手臂：推眼鏡（idle_fidget、探照燈落下；也當大獎舉手的過渡）', (
    STYLE + f"EDIT the attached input image. It is a close crop of {DIG_LOOK}, at the moment he pushes his glasses "
    "up with the hand that holds his spoon, on a flat magenta #FF00FF background. " + holes(1024, 1536) +
    "Inside the green hole paint his NEAR ARM BENT UP TO PUSH HIS GLASSES: the arm comes from his right shoulder in "
    "the khaki sleeve; the elbow is low, in front of the right side of his chest; the forearm, bare below the rolled "
    "sleeve, rises to his face; his hand is beside his right cheek with the tips of the index and middle fingers on "
    "the outer edge of the near lens rim of his glasses, pushing them up. The same hand still holds the dented "
    "dull-steel tablespoon, gripped against the palm by the thumb and the last two fingers, the bowl pointing down "
    "and to the right, away from his face. The hand does not cover his eyes, his nose or his mouth. Where the hole "
    "covers his cheek, jaw and ear beside the hand, keep them as they are around it. Lower down, where his arm used "
    "to cross his chest, fill the rest of the hole with the front of his buttoned khaki jacket (buttons, placket, "
    "chest pocket, folds). A lean adult man's arm and hand, five fingers, the same skin as his face. " + NEG))

FACE = (STYLE + f"EDIT the attached input image. It is an enlarged close-up of the head of {DIG_LOOK.split(', in a')[0]}, "
        "in three-quarter view looking toward the left of the image, on a flat magenta #FF00FF background. "
        + holes(1024, 1024) +
        "The thin green lines are exactly where his round wire-rimmed glasses were: he now wears NO glasses. Inside "
        "the green lines paint what the wire covered: the skin of his face, the eyelids and the corners of the eyes, "
        "the eyebrows, the bridge of the nose, and beside the ear the hair and the ear that continue there; past the "
        "edge of his face, magenta. No part of the glasses remains. ")
ITEMS['digger-face'] = (1024, 1024, 2, 'D 沒有眼鏡的臉（眼鏡另一層，鏡框底下的臉）', (
    FACE + "His eyes stay open, looking the same way, exactly as they are. " + NEG))
ITEMS['digger-blink'] = (1024, 1024, 2, 'D 眨眼（head_blink；同時沒有眼鏡）', (
    FACE + "The two small green ovals are his eye openings: inside them paint his eyes CLOSED in a calm blink. On "
    "each eye the upper eyelid comes down as one gently curved dark line with a few short lashes at its outer end, "
    "in his own skin colour; the far eye, at the edge of his face, is only a short curved lid line and the outline "
    "of his face stays exactly as it is. His eyebrows stay exactly as they are; his sly half-smile stays. " + NEG))

ITEMS['digger-hands'] = (1024, 1536, 2, 'D 兩隻張開的空手（hand_r_open 甩出、hand_l_open 敲掌心）', (
    STYLE + "EDIT the attached input image. It shows two separate bare forearms of " + DIG + ", each coming out of a "
    "rolled-up khaki jacket sleeve, enlarged, on a flat magenta #FF00FF background: on the LEFT half his arm nearer "
    "the viewer (its hand was in front of his chest), on the RIGHT half his other arm (its hand rested on his hip). "
    + holes(1024, 1536) +
    "Inside each round green hole paint his HAND, OPEN AND EMPTY, coming straight out of that wrist: a lean adult "
    "man's hand, the same warm skin, the same ink outline and painting as the forearm. LEFT half: the hand continues "
    "toward the left of the image, fingers straight and slightly apart, relaxed as if it has just let go of "
    "something, the back of the hand toward the viewer, the thumb on the upper side. RIGHT half: an open flat hand, "
    "palm toward the viewer, fingers together and straight, continuing the direction of the forearm, the thumb on "
    "the upper side. Each wrist keeps exactly its position and width; nothing is held in either hand; the rest of "
    "each hole stays magenta. Five fingers on each hand. " + NEG))

ITEMS['digger-spoon'] = (1024, 1536, 2, 'D 整支湯匙（prop_spoon：手指擋住的柄）', (
    "Semi-realistic painted illustration, dark ink outline. EDIT the attached input image. It shows one enlarged "
    "dented tablespoon on a flat magenta #FF00FF background, matte dull grey steel with a warm grey highlight (never "
    "shiny white). " + holes(1024, 1536) +
    "The green area is the middle of the spoon's handle, which was hidden behind fingers: paint the handle there as "
    "one straight, continuous piece joining the neck of the spoon at the top to the end of the handle at the "
    "bottom, the same width, the same dull grey metal, highlight and dark ink outline as the visible parts; the rest "
    "of the hole stays magenta. No hand, no fingers, nothing else. " + NEG))

ITEMS['bruiser-body-noarms'] = (1024, 1536, 2, 'B 身體無護臉手（拆層補底：胸側、肩、脖子、鬍子下緣）', (
    STYLE + f"EDIT the attached input image. It is a finished full-body picture of {BRU_LOOK}, in a side-on boxing "
    "stance facing right, on a flat magenta #FF00FF background. " + holes(1024, 1536) +
    "Inside the holes paint him WITHOUT HIS GUARD ARM: on the left of the image that arm (the tattooed upper arm, "
    "the forearm and the hand-wrapped fist that was raised in front of his chin) is removed. Paint what it covered: "
    "the left side of his chest and ribs in the cream ribbed undershirt with its armhole edge, the undershirt's "
    "shoulder strap, the top of his bare left shoulder ending in a plain rounded shoulder, the side of his neck with "
    "its flame tattoo, and the bottom of his beard and jaw where the fist was. His other arm (it was behind his chest) "
    "has been taken out too: in the narrow green band beside the right edge of the undershirt paint the bare side of "
    "his chest and armpit below his right shoulder, just beyond the undershirt's armhole edge. Where "
    "nothing of him would be visible, magenta. No arm, hand, fist or other object appears; the body keeps its shape. "
    + NEG))

ITEMS['bruiser-upper-arms'] = (1024, 1536, 2, 'B 兩隻完整上臂（護臉手上臂被前臂擋住的下半、前手上臂被胸口擋住的肩頭與肘端）', (
    STYLE + f"EDIT the attached input image. It shows two separate tattooed upper arms of {BRU_LOOK.split(', a sleeveless')[0]}, "
    "each one alone on a flat magenta #FF00FF background with the rest of the body removed: on the LEFT half the "
    "upper arm of his guard arm (the round shoulder at the top, the bicep below), on the RIGHT half the upper arm "
    "of his other arm. Each is one strong muscular upper arm covered in bold dark flame and ocean-wave tattoo "
    "shapes. " + holes(1024, 1536) +
    "Inside the holes COMPLETE each upper arm as one whole, continuous muscular limb. LEFT half: the lower part of "
    "the upper arm that his forearm covered, ending at the elbow in a rounded elbow end, the bicep on the inner side. "
    "RIGHT half: at the upper left, the round top of the shoulder that his chest covered; at the lower right, the "
    "rest of the upper arm down to a rounded elbow end. Continue the outline, the muscle shapes and the tattoo shapes "
    "across the holes; the arm tapers naturally toward the elbow, with no lumps and no stacked balls of muscle. Where "
    "the arm would not reach, magenta. No forearm, no hand, no undershirt. " + NEG))

ITEMS['bruiser-trousers'] = (1024, 1536, 2, 'B 褲頭（綁在腰上的外套底下的褲子）', (
    STYLE + f"EDIT the attached input image. It shows only the legs of {BRU_LOOK.split(', a sleeveless')[0]}: worn "
    "khaki prison trousers and dark work boots in a wide boxing stance, on a flat magenta #FF00FF background, "
    "everything above the legs removed. " + holes(1024, 1536) +
    "The green band at the top is where a khaki jacket was tied around his waist and covered the trousers: paint the "
    "top of the trousers there as they look without the jacket: the waistband with belt loops, the front fly, the "
    "tops of both thighs and the crotch, in the same worn khaki cloth, folds and dust as the legs below, with the "
    "dark ink outline along the outer sides; above the waistband, magenta. No jacket, no shirt, no belt buckle. "
    + NEG))

ITEMS['bruiser-raise'] = (1024, 1536, 3, 'B 兩手舉手手臂（進 FG 大吼舉拳；換圖用）', (
    STYLE + f"EDIT the attached input image. It is a crop of {BRU_LOOK}, at the moment he throws BOTH ARMS UP in a "
    "victory roar, on a flat magenta #FF00FF background. " + holes(1024, 1536) +
    "Inside the green holes paint both arms raised. On the left of the image his near arm comes out of his left "
    "shoulder: the upper arm goes up and outward to the left with the elbow bent, the forearm goes up, and the "
    "hand-wrapped fist is closed at the top left, above the height of his head. On the right of the image his other "
    "arm comes out of his right shoulder: the upper arm goes outward to the right, the elbow bent about 90 degrees, "
    "the forearm goes straight up and the wrapped fist is closed at the top right. Both fists are tight closed "
    "fists wrapped in dirty cream cloth hand wraps covering the knuckles and the wrists; both arms are powerful, "
    "covered in bold dark flame and ocean-wave tattoo shapes, and taper naturally from the shoulder to the wrist "
    "(no lumps, no stacked balls of muscle). Neither arm covers his face. Lower in the holes, where his guard arm "
    "used to be in front of his chest and chin, paint his cream ribbed undershirt, the side of his chest, his neck "
    "with its flame tattoo and the bottom of his beard; beside the right edge of the undershirt, the bare side of his "
    "chest and armpit under his raised right arm. " + NEG))

ITEMS['bruiser-blink'] = (1024, 1024, 2, 'B 眨眼（head_blink）', (
    STYLE + f"EDIT the attached input image. It is an enlarged close-up of the head of {BRU_LOOK.split(', bold')[0]}, "
    "in three-quarter view looking toward the right of the image, on a flat magenta #FF00FF background. "
    + holes(1024, 1024) +
    "The two small green ovals are his eye openings: inside them paint his eyes CLOSED in a short blink. On the near "
    "eye the upper eyelid comes down as one curved dark line under his heavy brow, in his own skin colour; the far "
    "eye, at the edge of his face, is only a short dark lid line and the outline of his face stays exactly as it "
    "is. His eyebrows and his tough scowl stay exactly as they are. " + NEG))


def main():
    (HERE / 'prompts').mkdir(parents=True, exist_ok=True)
    rows = ['| 提示詞 | 內容 | 畫布 | 候選 | 輸入圖 |', '|---|---|---|---|---|']
    for name, (w, h, n, what, text) in ITEMS.items():
        (HERE / 'prompts' / f'{name}.txt').write_text(text.strip() + '\n', encoding='utf-8')
        rows.append(f'| `{name}.txt` | {what} | {w}×{h} | {n} | {name}-input.png |')
    (HERE / 'items.md').write_text('\n'.join(rows) + '\n', encoding='utf-8')
    print('\n'.join(rows))
    print(sum(v[2] for v in ITEMS.values()), 'images')


if __name__ == '__main__':
    main()
