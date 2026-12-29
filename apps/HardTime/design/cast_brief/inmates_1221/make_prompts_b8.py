"""Hard Time inmates, batch 8 (2026-12-23, Stone 都做): the line throws. Digger throw x3, boss flick x3, the boss's thrown thing x1.
Inputs from design/cast_v7/tools/order8_inputs.py. Writes batch8/prompts/*.txt and batch8/items.md."""
from pathlib import Path
src = (Path(__file__).parent / 'make_prompts_b2.py').read_text().split('ITEMS = {}')[0]
ns = {'__file__': __file__}; exec(src, ns)
HERE = Path(__file__).parent / 'batch8'; N = 3; W, H = 1536, 1024; DIG = ns['DIG_LOOK']
BOSS = ("the boss of a prison yard, a broad-shouldered adult man about 55 years old (mature adult face, never a teenager), slicked-back black hair with grey streaks, in a buttoned khaki prison "
        "jacket with a blank name patch and long sleeves that end in pale folded cuffs, a pale cotton towel hanging over the shoulder on the right of the image")


def guide(who_pose, third):
    return ("The SECOND attached image is only a guide for the pose and is not to be edited or copied as it is: it shows the same man in the same place with "
            f"{who_pose} put together from cut-out pieces. Take from it the exact position, length and thickness of the arm, the places of the elbow, wrist and hand. What is BROKEN in the guide must be "
            "painted properly: steps and torn edges at the shoulder, the elbow and the wrist, gaps, cut lines, stray specks. " + third)


HEAD = lambda who, what: ns['STYLE'] + f"EDIT the FIRST attached image. It is {who}, seen from the chin to the hips {what}, on a flat magenta #FF00FF background. " + ns['holes'](W, H)
DREF = guide("his near arm", "The THIRD attached image shows the same man a moment earlier, standing at rest with the spoon upright: match its painting, its cloth, its skin, its ink line weight and the size of the spoon, but not the pose of this arm. ")
DARM = ("The arm is ONE whole, continuous arm of a lean adult man: the khaki sleeve comes out of the shoulder seam of the jacket in one smooth line, with soft folds, and is rolled up into one pale cuff just above the elbow as in the third image; the bent "
        "elbow is a natural rounded elbow without a corner, step or notch; the bare forearm tapers evenly to the wrist; the wrist is straight, the hand in line with the forearm. ")
DEND = ("Where the arm does not cover it, carry on the buttoned khaki jacket inside the hole: the shoulder, the placket and its buttons, the chest pocket with the blank name patch above it, the side of the jacket with its ink outline. The arm has "
        "the same ink outline where it lies in front of the jacket and throws a short soft shadow on the cloth just below it. Everything of the hole outside the man is flat magenta. ")
SPOON = "He holds the dented steel tablespoon in his closed fist by the end of its handle, thumb on top, the handle one straight line out of the fist, the spoon as big as in the guide. No second spoon. One near arm, one near hand, five fingers, one spoon. "
BREF = guide("the upper one of his two crossed arms", "The THIRD attached image shows the same man a moment earlier with his arms crossed: match its painting, its cloth, its skin, its ink line weight, the pale folded cuff and the size of the hand, but not the pose of this arm. ")
BARM = ("The arm is ONE whole, continuous arm: the khaki sleeve comes down from the shoulder under the towel on the right of the image, turns in one natural rounded elbow at the right, and the forearm in its sleeve with long soft folds tapers evenly up to the "
        "left to the pale folded cuff; the wrist comes out of the middle of the cuff and is straight, the hand in line with the forearm. ")
BEND = ("HIS OTHER ARM stays folded across his belly exactly as it lies in the third image, underneath: inside the hole paint the part of it that the raised arm uncovers, one unbroken khaki sleeve running from its elbow at the left of the image to the right, "
        "level across the belly, ending in its own pale folded cuff and disappearing with its hand behind the elbow of the raised arm. Between the two arms and above the raised one carry on the front of the buttoned khaki jacket: the collar points, the placket "
        "with its button, the chest pocket with the blank name patch above it, plain worn cloth, no old outline of an arm left on it. Both arms have the same dark ink outline where they lie in front of something and throw a short soft shadow on the cloth just "
        "below. Two arms, no third hand, five fingers on the hand. The hand is EMPTY. ")
ITEMS = {
 'digger-throw-back': ('D 甩湯匙：手收到近肩旁邊（蓄力，湯匙在手）', ['digger-ref8'], HEAD(DIG, "while he draws his arm back to fling his spoon") +
  "Inside the green hole paint his NEAR ARM DRAWN BACK: on the right of the image the upper arm goes down and out to the right, the elbow is bent sharply and stands out at the right at the height of his lower ribs, the forearm folds up from there, "
  "and the fist is beside his near shoulder, just below the height of the shoulder, clear of the jacket's shoulder line, with the spoon pointing up and to the right, away from his face, the hollow of the bowl toward the viewer. " + DREF + DARM + SPOON + DEND + ns['NEG']),
 'digger-throw-mid': ('D 甩湯匙：前臂甩到胸前一半（湯匙還在手；接住湯匙也用這張）', ['digger-ref8'], HEAD(DIG, "in the middle of flinging his spoon to the left of the image") +
  "Inside the green hole paint his NEAR ARM SWINGING ACROSS HIS CHEST: on the right of the image the upper arm hangs down close to his side, the elbow is bent at the height of his waist, the bare forearm goes from there up and to the left across the front of the jacket, "
  "and the fist is in front of the button row at the height of the chest pocket, the back of the hand and the knuckles toward the viewer, with the spoon pointing up and to the left, the bowl in front of the far side of his chest, below his chin and clear of his face. " + DREF + DARM + SPOON + DEND + ns['NEG']),
 'digger-throw-out': ('D 甩湯匙：手臂甩到底、五指張開空手（出手那一格；也用來等湯匙回來、選角進場拋接）', ['digger-ref8'], HEAD(DIG, "at the moment he has just let go of something he flung to the left of the image") +
  "Inside the green hole paint his NEAR ARM FLUNG ACROSS HIS CHEST TO THE LEFT: the upper arm comes from the shoulder at the right of the image down and to the left across the front of the jacket, the elbow is bent softly in front of the button row at the height of his ribs, "
  "the bare forearm goes on from there to the left and a little upward, and the hand is OPEN AND EMPTY in front of the upper part of his far sleeve: thumb up, the back of the hand toward the viewer, the four fingers relaxed, slightly spread and pointing to the left past the edge of that sleeve. "
  "The hand is as big as in the guide. " + DREF + DARM + "No spoon and no metal anywhere. One near arm, one near hand, five fingers. " + DEND + ns['NEG']),
 'boss-flick-mid': ('老大彈指：上面那隻手離開交叉的手臂一半（空手、鬆拳）', ['boss-ref'], HEAD(BOSS, "while he lifts one hand off his crossed arms") +
  "Inside the green hole paint his UPPER ARM LIFTED HALF WAY: the forearm rises from the elbow at the right of the image gently up to the left across his chest, and the hand is in front of the left side of his chest at the height of the chest pocket, a loose half-closed fist seen from its thumb side, "
  "thumb on top, knuckles pointing to the left. " + BREF + BARM + BEND + ns['NEG']),
 'boss-flick-hold': ('老大彈指：手舉到胸前、拇指和中指捏住（要彈的東西另外疊上去，手是空的）', ['boss-ref'], HEAD(BOSS, "while he is about to flick something small away with his fingers") +
  "Inside the green hole paint his UPPER ARM RAISED TO FLICK: the forearm rises from the elbow at the right of the image up to the left across his chest, and the hand is in front of the left side of his chest a little below the collar points, seen from its thumb side: the tip of the middle finger is curled back and pressed "
  "against the pad of the thumb, ready to snap forward, the index finger is bent loosely above them, the other two fingers are curled in; the pinched fingertips point to the left. " + BREF + BARM + BEND + ns['NEG']),
 'boss-flick-out': ('老大彈指：手指彈開、指向盤面（出手那一格）', ['boss-ref'], HEAD(BOSS, "at the moment his fingers have just flicked something small away to the left of the image") +
  "Inside the green hole paint his UPPER ARM RAISED WITH THE FINGERS SNAPPED OPEN: the forearm rises from the elbow at the right of the image up to the left across his chest, and the hand is in front of his far shoulder's sleeve, seen from its thumb side: the index and the middle finger are flicked out straight and point to the left, "
  "slightly spread, the thumb stands off below them, the other two fingers stay loosely curled. A relaxed, casual flick, not a pointing gesture and not a gun shape. " + BREF + BARM + BEND + ns['NEG']),
 'prop-butt': ('老大彈出去的東西：菸頭（單獨一張、放大畫，遊戲裡約 20 px 長）', [], "Semi-realistic painted prop illustration for a slot game: painted rendering with soft shading, a bold dark ink outline all round, matte, slightly worn, a muted palette. ONE single small object, alone in the middle of a flat magenta #FF00FF background, seen "
  "exactly from the side and lying level, as wide as two thirds of the canvas: the short smoked-down end of a cigarette, a fat stubby cylinder about three times as long as it is thick. The RIGHT third is a plain warm tan filter with a rounded end; the middle is slightly crumpled "
  "off-white paper; the LEFT end is burnt: a dark uneven char ring and a glowing deep orange ember with a little grey ash. Simple, chunky shapes that still read when the picture is only 20 pixels wide. No smoke, no sparks, no glow around it, no shadow on the background, no hand, no ashtray, no text, no brand, "
  "no letters, not a 3D render, not a photograph. The background is one flat pure magenta to the edges."),
}
rows = []
for k, (zh, refs, p) in ITEMS.items():
    (HERE / f'prompts/{k}.txt').write_text(p + '\n'); ins = [f'{k}-input.png', f'{k}-guide.png', *(f'{r}.png' for r in refs)] if refs else []
    rows.append(f"| `{k}.txt` | {zh} | {W}×{H} | {N if refs else 2} | {', '.join(ins) if ins else '—'} |"); print(k, len(p))
(HERE / 'items.md').write_text('# Hard Time 新囚犯第 8 批（12-23）：連線出手\n\n| 提示詞 | 內容 | 畫布 | 候選 | 輸入圖 |\n|---|---|---|---|---|\n' + '\n'.join(rows) + '\n')
