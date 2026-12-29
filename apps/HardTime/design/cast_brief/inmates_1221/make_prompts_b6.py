"""Hard Time bruiser, batch 6 (2026-12-22): both arms HALF raised, the step between the guard and both arms up (Stone: 拳手加畫).
Inputs from design/cast_v7/tools/order6_inputs.py. Writes batch6/prompts/bruiser-half-raise.txt and batch6/items.md."""
from pathlib import Path
src = (Path(__file__).parent / 'make_prompts_b2.py').read_text().split('ITEMS = {}')[0]
ns = {'__file__': __file__}; exec(src, ns)
HERE = Path(__file__).parent / 'batch6'
W, H, N = 1536, 1024, 3
P = (ns['STYLE'] +
     f"EDIT the FIRST attached image. It is {ns['BRU_LOOK'].split(', the khaki prison jacket')[0]}, seen from the head to the waist while he is throwing "
     "both arms up in victory, on a flat magenta #FF00FF background. " + ns['holes'](W, H) +
     "Inside the green holes paint BOTH HIS ARMS HALF RAISED, each as ONE whole, continuous, heavily muscled arm. "
     "On the LEFT of the image his near arm comes out from behind the strap and the armhole edge of the undershirt: a round shoulder, "
     "the upper arm level, pointing to the left, the elbow bent to a right angle at the far left and as high as his chest, the forearm "
     "going up from there and leaning slightly toward his head, the wrapped fist closed beside his head at the height of his forehead. "
     "On the RIGHT of the image his other arm does the same to the right: a round shoulder, the upper arm nearly level and a little "
     "down toward the elbow, the elbow bent to a right angle, the forearm straight up, the wrapped fist closed at the height of his eyes. "
     "There is clear magenta between each fist and his head: no arm and no fist touches or covers the head, the face or the neck. "
     "The SECOND attached image is only a guide for the pose and is not to be edited or copied as it is: it shows the same man in the "
     "same place with the arms put together from cut-out pieces. Take from it the exact position, length and thickness of both arms, the "
     "places of the shoulders, elbows, wrists and fists, and the fists themselves (curled fingers toward the viewer, dirty cream hand "
     "wraps over the knuckles and the wrists). What is BROKEN in the guide must be painted properly: the steps and torn edges at both "
     "elbows, the gaps at both shoulders, the cut lines across the upper arms. The THIRD attached image shows the same man a moment later "
     "with both arms fully up: match its painting, its skin colour, its ink line weight and its tattoo design (flames on the shoulder and "
     "below the wraps, ocean waves around the elbow), but not its pose. "
     "The outline of each arm is smooth ink. The top of the shoulder comes out of the undershirt's strap in one soft muscle curve, runs "
     "over the deltoid and the biceps and meets the forearm in the crook of the elbow in one clean point with one short soft skin "
     "crease; below, the triceps runs in one continuous curve round the elbow, a natural rounded elbow without a corner, step, ball or "
     "notch, into the outer side of the forearm, which swells gently and tapers to the wrist. No other dark line crosses an arm and the "
     "tattoo lines run on unbroken. Under each upper arm the armpit is a natural soft shadow, and the bare side of the chest goes down "
     "from it in one short curve and ends behind the armhole edge of the undershirt. "
     "Everything of the holes outside the arms is flat magenta. Two arms, two fists, five fingers on each hand. " + ns['NEG'])
(HERE / 'prompts/bruiser-half-raise.txt').write_text(P + '\n')
(HERE / 'items.md').write_text(
    '# Hard Time 新囚犯第 6 批（12-22）\n\n| 提示詞 | 內容 | 畫布 | 候選 | 輸入圖 |\n|---|---|---|---|---|\n'
    f'| `bruiser-half-raise.txt` | B 兩手舉到一半（護臉 ↔ 舉雙拳換圖的過渡，去程、回程都用） | {W}×{H} | {N} | '
    'bruiser-half-raise-input.png, bruiser-half-raise-guide.png, bruiser-half-raise-ref.png |\n')
print(len(P))
