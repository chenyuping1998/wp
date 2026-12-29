"""Hard Time bruiser, batch 5 (2026-12-22): the lead arm HALF extended, between the guard and the straight arm (Stone: 加).
Inputs from design/cast_v7/tools/order5_inputs.py. Writes batch5/prompts/bruiser-half-arm.txt and batch5/items.md."""
from pathlib import Path
src = (Path(__file__).parent / 'make_prompts_b2.py').read_text().split('ITEMS = {}')[0]
ns = {'__file__': __file__}; exec(src, ns)
HERE = Path(__file__).parent / 'batch5'
W, H, N = 1536, 1024, 3
P = (ns['STYLE'] +
     f"EDIT the FIRST attached image. It is {ns['BRU_LOOK'].split(', the khaki prison jacket')[0]}, seen from the head to the waist in the middle of throwing "
     "a punch toward the right of the image, on a flat magenta #FF00FF background. " + ns['holes'](W, H) +
     "Inside the green hole paint his PUNCHING ARM as ONE whole, continuous, heavily muscled arm, HALF stretched out toward the "
     "right: the round shoulder comes out from behind the edge of the cream undershirt, the upper arm runs to the right and down, "
     "the elbow is the lowest point of the arm and is bent at roughly a right angle, a little more open, and from there the forearm "
     "runs to the right and up to the wrapped wrist and the closed fist, which is as high as the shoulder. "
     "The SECOND attached image is only a guide for the pose and is not to be edited or copied as it is: it shows the same man in the "
     "same place with this arm put together from cut-out pieces. Take from it the exact position, length and thickness of the arm, the "
     "place of the shoulder, the elbow, the wrist and the fist, and the fist itself (thumb on the left, curled fingers toward the "
     "viewer, cream hand wraps with faint rusty stains from the wrist to the knuckles). What is BROKEN in the guide must be painted "
     "properly: the small spike and the cut in the crook of the elbow, the brown patch and the torn edge in the armpit, the notch "
     "under the elbow. The THIRD attached image shows the same arm fully stretched a moment later: match its painting, its skin "
     "colour, its ink line weight and its tattoo design (flames on the shoulder, ocean waves around the elbow, flames running along "
     "the forearm to the wraps), but not its pose. "
     "The arm's outline is smooth ink above and below. Above, the deltoid and the biceps come down in soft muscle curves and meet the "
     "forearm in the crook of the elbow in one clean point, with one short soft skin crease running from it into the arm; below, the "
     "triceps runs in one continuous curve round the elbow, a natural rounded elbow without a corner, step, ball or notch, into the "
     "underside of the forearm, which swells gently and tapers to the wrist. No other dark line crosses the arm. The tattoo lines "
     "run on unbroken across the elbow. The armpit is a natural soft shadow: the bare side of the chest and the back of the armpit "
     "join the underside of the upper arm in one curve that ends behind the edge of the undershirt. "
     "Everything of the hole outside the arm is flat magenta. One arm, one fist, five fingers. " + ns['NEG'])
(HERE / 'prompts/bruiser-half-arm.txt').write_text(P + '\n')
(HERE / 'items.md').write_text(
    '# Hard Time 新囚犯第 5 批（12-22）\n\n| 提示詞 | 內容 | 畫布 | 候選 | 輸入圖 |\n|---|---|---|---|---|\n'
    f'| `bruiser-half-arm.txt` | B 出拳半伸的整條前手臂（彎 72°，去程、回程換圖的過渡） | {W}×{H} | {N} | '
    'bruiser-half-arm-input.png, bruiser-half-arm-guide.png, bruiser-half-arm-ref.png |\n')
print(len(P))
