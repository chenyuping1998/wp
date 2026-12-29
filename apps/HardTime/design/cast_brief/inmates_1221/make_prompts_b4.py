"""Hard Time bruiser, batch 4 (2026-12-22): the lead arm straightened in the punch (Stone: 加畫伸直手臂), then the underpaint the
shipping clips bare: lead armpit + inner elbow (idle 1.2 s), throat + collar beside the guard fist (punch 0.36 s).
Inputs from design/cast_v7/tools/order4_inputs.py, order4b_inputs.py, order4c_inputs.py. Writes batch4/prompts/*.txt and batch4/items.md."""
from pathlib import Path
src = (Path(__file__).parent / 'make_prompts_b2.py').read_text().split('ITEMS = {}')[0]
ns = {'__file__': __file__}; exec(src, ns)
HERE = Path(__file__).parent / 'batch4'
W, H, N = 1536, 1024, 3
P = (ns['STYLE'] +
     f"EDIT the FIRST attached image. It is {ns['BRU_LOOK'].split(', the khaki prison jacket')[0]}, seen from the head to the waist in the middle of throwing "
     "a straight punch toward the right of the image, on a flat magenta #FF00FF background. " + ns['holes'](W, H) +
     "Inside the green hole paint his PUNCHING ARM as ONE whole, continuous, heavily muscled arm, stretched out "
     "toward the right and almost straight: the round shoulder comes out from behind the edge of the cream undershirt, "
     "the upper arm runs to the right and slightly down, the elbow is only softly bent and sits a little lower than a "
     "straight line from the shoulder to the wrist, the forearm runs to the right and very slightly up, then the "
     "wrapped wrist and the closed fist. "
     "The SECOND attached image is only a guide and is not to be edited or copied as it is: it shows the same man in "
     "the same place with this arm put together from cut-out pieces. Take from it the exact position, length and "
     "thickness of the arm, the place of the shoulder, the elbow, the wrist and the fist, the colours, the fist (thumb "
     "on top, curled fingers toward the viewer, knuckles to the right, cream hand wraps with faint rusty stains from "
     "the wrist to the knuckles) and the tattoo design (flames on the shoulder, ocean waves around the elbow, flames "
     "running along the forearm to the wraps). What is BROKEN in the guide must be painted properly: the dent and the "
     "cut line across the elbow, the flat brown patch in the armpit, the torn corner below it and the small spike on "
     "top of the forearm. "
     "The arm's outline is one smooth ink line above and one below: the deltoid, the biceps and the triceps flow into "
     "the elbow without a step, notch, fold line or ball, the forearm swells gently below the elbow and tapers to the "
     "wrist; no dark line crosses the arm at the elbow. The tattoo lines run on unbroken from the upper arm across the "
     "elbow onto the forearm. The armpit is a natural soft shadow: the bare side of the chest and the back of the "
     "armpit join the underside of the upper arm in one curve that ends behind the edge of the undershirt. "
     "Everything of the hole outside the arm is flat magenta. One arm, one fist, five fingers. " + ns['NEG'])
(HERE / 'prompts/bruiser-punch-arm.txt').write_text(P + '\n')
LOOK = ns['BRU_LOOK'].split(', the khaki prison jacket')[0]
Q = (ns['STYLE'] + f"EDIT the attached image. It is a close-up of {LOOK}: the undershirt's side on the left, his raised, bent, "
     "tattooed arm with the wrapped fist in the middle, on a flat magenta #FF00FF background. " + ns['holes'](W, H) +
     "There are TWO green holes, both on the upper arm. Fill each with what belongs there and nothing else. "
     "HOLE 1, the ARMPIT, between the edge of the undershirt and the upper arm: bare tan skin in a natural soft armpit shadow, "
     "a little darker close to the undershirt and deepest at the bottom, flowing into the skin of the shoulder above and of the "
     "upper arm on its right with no line or step between them; no tattoo in it. At its lower end the dark ink outline of the arm's "
     "underside comes in from the right and runs on in one smooth curve, slightly upward, until it disappears behind the edge of "
     "the undershirt; below that line is flat magenta. "
     "HOLE 2, the INNER ELBOW, between the biceps on the left and the forearm on the right: the biceps' round ink outline comes "
     "down from the upper left and meets the forearm's ink outline in one clean point; under that point the skin of the biceps "
     "tucks in behind the dark inner outline of the forearm, softly shaded towards that line, and the dark ocean-wave tattoo of "
     "the biceps runs on into the crease. The little triangle above the point is flat magenta. At the lower end of the hole the "
     "waves on both sides join without a break. " + ns['NEG'])
(HERE / 'prompts/bruiser-idle-arm.txt').write_text(Q + '\n')
R = (ns['STYLE'] + f"EDIT the attached image. It is a close-up of {LOOK}: the bearded chin at the top, his neck, one wrapped fist "
     "raised in front of the neck on the left, the undershirt's neckline and one shoulder, on a flat magenta #FF00FF background. "
     + ns['holes'](W, H) + "There are green holes in two places. "
     "PLACE 1, the THROAT, right under the beard: the front of the neck, tan skin in the soft shadow of the chin, its long neck "
     "muscles running on from the skin below the hole up under the beard; the short beard hairs overlap it at the top. On the "
     "right the throat ends in one dark ink outline that comes out from under the chin and runs down in a short smooth curve to "
     "the start of the shoulder line at the undershirt's strap; to the right of that outline is flat magenta. "
     "PLACE 2, beside and below the wrapped fist: the bare upper chest and collarbone in the fist's soft shadow, and the "
     "undershirt's neckline: the cream ribbed band with its two thin dark seams runs on in the same smooth curve from the right "
     "until it disappears behind the wrapped wrist, with the vertically ribbed cloth below it. No tattoo there. " + ns['NEG'])
(HERE / 'prompts/bruiser-throat.txt').write_text(R + '\n')
(HERE / 'items.md').write_text(
    '# Hard Time 新囚犯第 4 批（12-22）\n\n| 提示詞 | 內容 | 畫布 | 候選 | 輸入圖 |\n|---|---|---|---|---|\n'
    f'| `bruiser-punch-arm.txt` | B 出拳伸直的整條前手臂（肩、腋下、手肘、纏手拳頭；出拳停住 0.34–0.66 s 換圖用） | {W}×{H} | {N} | '
    'bruiser-punch-arm-input.png, bruiser-punch-arm-guide.png |\n'
    f'| `bruiser-idle-arm.txt` | B 前手腋下＋手肘內側（待機 1.2 s 露最多） | {W}×{H} | {N} | bruiser-idle-arm-input.png |\n'
    f'| `bruiser-throat.txt` | B 下巴底下的喉嚨＋拳頭旁的領口（出拳 0.36 s 露最多） | {W}×{H} | {N} | bruiser-throat-input.png |\n')
print(len(P))
