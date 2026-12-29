"""Hard Time inmates, batch 7 (2026-12-23, Stone 照你的: the new motions first): bruiser chest thump x2, digger dig x2.
Inputs from design/cast_v7/tools/order7_inputs.py. Writes batch7/prompts/*.txt and batch7/items.md."""
from pathlib import Path
src = (Path(__file__).parent / 'make_prompts_b2.py').read_text().split('ITEMS = {}')[0]
ns = {'__file__': __file__}; exec(src, ns)
HERE = Path(__file__).parent / 'batch7'; N = 3
BRU, DIG = ns['BRU_LOOK'].split(', the khaki prison jacket')[0], ns['DIG_LOOK']


def guide(third):
    return ("The SECOND attached image is only a guide for the pose and is not to be edited or copied as it is: it shows the same man in the same place with "
            "the arm put together from cut-out pieces. Take from it the exact position, length and thickness of the arm, the places of the shoulder, elbow, "
            "wrist and hand. What is BROKEN in the guide must be painted properly: steps and torn edges at the elbow and the wrist, gaps at the shoulder, cut "
            "lines, stray specks. " + third)


BREF = guide("The THIRD attached image shows the same man a moment earlier in his guard: match its painting, its skin colour, its ink line weight, its hand wraps and "
             "its tattoo design (flames on the shoulders and below the wraps, ocean waves around the elbows), but not its pose. ").replace("with the arm put together", "with both arms put together").replace("thickness of the arm, the places of the shoulder, elbow, wrist and hand", "thickness of both arms, the places of the shoulders, elbows, wrists and fists")
BARM = ("The outline of each arm is smooth ink. Each arm is ONE whole, continuous, heavily muscled arm: the round deltoid comes out from behind the strap and the "
        "armhole edge of the undershirt in one soft muscle curve and runs into the upper arm; the bent elbow is a natural rounded elbow without a corner, step, ball or "
        "notch; the forearm swells gently and tapers to the wrapped wrist; the wrist is straight, the back of the hand in line with the forearm. The tattoo lines run on "
        "unbroken. Where an arm lies in front of the undershirt it has the same ink outline and throws a short soft shadow on the cloth just below it. The undershirt "
        "in the holes is the same warm-cream ribbed cloth, ribs running on, with its strap over the near shoulder joining the piece of strap above the hole and its armhole edge. "
        "Neither fist nor arm touches or covers his head, beard or face. Everything of the holes outside the man is flat magenta. Two arms, two fists, five fingers on each hand. ")
HEAD = lambda who, what, w, h: ns['STYLE'] + f"EDIT the FIRST attached image. It is {who}, seen from the head to the waist {what}, on a flat magenta #FF00FF background. " + ns['holes'](w, h)
ITEMS = {
 'bruiser-thump-near': ('B 雙拳敲胸：近手拳頭敲在胸口、另一手離胸一半（也是護臉 ↔ 敲胸的過渡）', 1536, 1024, 'bruiser-ref', HEAD(BRU, "while he is drumming on his own chest with both fists after a big win", 1536, 1024) +
  "Inside the green holes paint BOTH HIS ARMS. On the LEFT of the image his near arm: the upper arm hangs down and out to the left, the elbow bent sharply at the far left at the height of his lower ribs, "
  "the forearm coming back to the right and a little upward across the undershirt, and the wrapped fist pressed flat against the middle of his chest, just below the neckline: the moment of the blow, knuckles and thumb side "
  "toward the viewer. On the RIGHT of the image his other arm: the upper arm goes down and out to the right, the elbow bent sharply at the right, the forearm going up from there and leaning back toward his chest, the wrapped fist closed "
  "in the air in front of his shoulder at the height of his collar bone, on its way to the chest, with clear magenta between that fist and his chin. " + BREF + BARM + ns['NEG']),
 'bruiser-thump-lead': ('B 雙拳敲胸：另一手拳頭敲在胸口、近手收回肩前', 1536, 1024, 'bruiser-ref', HEAD(BRU, "while he is drumming on his own chest with both fists after a big win", 1536, 1024) +
  "Inside the green holes paint BOTH HIS ARMS. On the RIGHT of the image his far arm: the upper arm goes down and out to the right from his shoulder, the elbow bent sharply at the right at the height of his ribs, the forearm coming back to "
  "the left and a little upward in front of the upper arm and across the side of the undershirt, and the wrapped fist pressed flat against the lower middle of his chest: the moment of the blow, curled fingers toward the viewer. The part of the upper arm "
  "above the forearm stays visible with its flame tattoo, and the two are clearly two parts of one bent arm, joined by one round elbow at the right. On the LEFT of the image his near arm: the upper arm hangs down and out to the left, the elbow bent sharply at the far left, "
  "the forearm going up to the right, and the wrapped fist drawn back in the air in front of his near shoulder and the strap, below his jaw and clear of his beard, ready for the next blow. " + BREF + BARM + ns['NEG']),
}
DREF = guide("The THIRD attached image shows the same man a moment earlier, standing at rest with the spoon upright: match its painting, its cloth, its skin, its ink line weight and the size of the spoon, but not the pose of this arm. ")
DARM = ("The arm is ONE whole, continuous arm of a lean adult man: the khaki sleeve comes out of the shoulder seam of the jacket in one smooth line, with soft folds, and is rolled up into one pale cuff round the elbow as in the third image; the bent "
        "elbow is a natural rounded elbow without a corner, step or notch; the bare forearm tapers evenly to the wrist; the wrist is straight, the hand in line with the forearm. He holds the dented steel tablespoon in his closed fist like a chisel, "
        "the BOWL POINTING STRAIGHT DOWN below the little finger and the end of the handle showing just above the thumb; the handle is one straight line through the fist, the spoon as big as in the guide. "
        "No spoon and no metal anywhere else. Behind and beside the arm carry on the front of the buttoned khaki jacket: the placket and its buttons, the chest pocket with the blank name patch above it, the side of the jacket with its ink outline, the "
        "hem. The arm has the same ink outline where it lies in front of the jacket and throws a short soft shadow on the cloth just below it. Between the inner side of the sleeve and the side of the jacket there is flat magenta where the "
        "guide shows it. Everything of the holes outside the man is flat magenta. One arm, one hand, five fingers, one spoon. ")
ITEMS |= {
 'digger-dig-up': ('D 往下挖：近手把湯匙倒拿、提到胸前', 1024, 1536, 'digger-ref', HEAD(DIG, "while he is about to dig down with his spoon", 1024, 1536).replace('from the head to the waist', 'from the chin to the hips') +
  "Inside the green hole paint his NEAR ARM DRAWN UP TO STAB DOWN WITH THE SPOON: on the right of the image the upper arm goes down and out to the right, the elbow is bent and stands out at the right at the height of the lower edge of his chest "
  "pocket, the forearm rises from there to the left in front of his chest, and the fist is in front of the chest pocket, a little below the shoulder and below the collar. " + DREF + DARM + ns['NEG']),
 'digger-dig-down': ('D 往下挖：近手往下插到腹前', 1024, 1536, 'digger-ref', HEAD(DIG, "at the end of a stab straight down with his spoon", 1024, 1536).replace('from the head to the waist', 'from the chin to the hips') +
  "Inside the green hole paint his NEAR ARM PUSHED DOWN: on the right of the image the upper arm hangs down along his side to the elbow at the right at the height of his waist, the forearm goes from there to the left, almost level, in front of his "
  "belly, and the fist is in front of the lowest part of the button row at the height of the elbow, the bowl of the spoon just above the hem of the jacket. " + DREF + DARM + ns['NEG']),
}
ITEMS |= {
 'bruiser-thump-mid': ('B 雙拳敲胸：兩拳都在半路（每次換手經過的 1–2 格）', 1536, 1024, 'bruiser-ref', HEAD(BRU, "while he is drumming on his own chest with both fists after a big win", 1536, 1024) +
  "Inside the green holes paint BOTH HIS ARMS half way between two blows, neither fist touching the chest. On the LEFT of the image his near arm: the upper arm hangs down and out to the left, the elbow bent sharply at the far left at the height of his lower ribs, "
  "the forearm going up to the right, the wrapped fist in the air in front of the near side of his chest, over the strap of the undershirt, well below his jaw. On the RIGHT of the image his other arm: the upper arm goes down and out to the right, the elbow bent sharply at the right, the forearm coming "
  "back to the left and upward in front of the upper arm, and the wrapped fist in the air in front of the far edge of his chest at the height of the armpit, curled fingers toward the viewer. The upper arm stays visible above and beside the forearm with its tattoo. " + BREF + BARM + ns['NEG']),
 'digger-dig-mid': ('D 往下挖：手在提起和插到底的半路（每次經過的 1–2 格，也是平常拿法 ↔ 倒拿的過渡）', 1024, 1536, 'digger-ref', HEAD(DIG, "while he is stabbing straight down with his spoon", 1024, 1536).replace('from the head to the waist', 'from the chin to the hips') +
  "Inside the green hole paint his NEAR ARM HALF WAY DOWN: on the right of the image the upper arm hangs down and a little out to the elbow at the right, just above his waist, the bare forearm goes from there to the left and slightly upward in front of his chest, and the fist is in front of the button row just "
  "below the chest pocket. " + DREF + DARM + ns['NEG']),
}
rows = []
for k, (zh, w, h, ref, p) in ITEMS.items():
    (HERE / f'prompts/{k}.txt').write_text(p + '\n'); rows.append(f'| `{k}.txt` | {zh} | {w}×{h} | {N} | {k}-input.png, {k}-guide.png, {ref}.png |'); print(k, len(p))
(HERE / 'items.md').write_text('# Hard Time 新囚犯第 7 批（12-23）\n\n| 提示詞 | 內容 | 畫布 | 候選 | 輸入圖 |\n|---|---|---|---|---|\n' + '\n'.join(rows) + '\n')
