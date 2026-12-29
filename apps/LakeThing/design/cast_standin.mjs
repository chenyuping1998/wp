/**
 * Stand-ins for the two leads until their rigs are there: plain shapes on the bones of new-games/lake-thing/research/cast.md §5, each at
 * the size and place that §2 gives it, with every clip of §1 at the furthest it may go (a nod is a nod of the full 11°, and so on), but for
 * one thing: an arm is swapped at the angle it was drawn at, as house rule B8 has it. §2 lets it swing over by up to 45° first, and the wrench
 * would sweep through the logo. They
 * are for measuring only (design/check_cast_room.mjs): no picture of the game is made from them, and the game never loads them.
 *
 * Units: the man of the house is 1500 high. x to the right, y up, degrees counterclockwise (positive: away from the board).
 */
const H = 1500;
const rad = (degrees) => (degrees * Math.PI) / 180;
const turned = ([x, y], degrees, [px, py]) => [px + (x - px) * Math.cos(rad(degrees)) - (y - py) * Math.sin(rad(degrees)), py + (x - px) * Math.sin(rad(degrees)) + (y - py) * Math.cos(rad(degrees))];
const rect = (x0, y0, x1, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
const disc = (x, y, rx, ry = rx) => Array.from({ length: 16 }, (_, k) => [x + rx * Math.cos(rad(k * 22.5)), y + ry * Math.sin(rad(k * 22.5))]);
/** a limb from a to b, as thick as its two ends */
const limb = ([ax, ay], [bx, by], ra, rb) => [...disc(ax, ay, ra), ...disc(bx, by, rb)];

/** a wrench in the fist: its shaft, and the short arm at its far end */
const wrench = (x, y, up) => (up ? [...rect(x - 0.011, y, x + 0.011, y + 0.14), ...rect(x - 0.011, y + 0.118, x + 0.049, y + 0.14)] : [...rect(x - 0.011, y - 0.15, x + 0.011, y), ...rect(x - 0.011, y - 0.15, x + 0.049, y - 0.128)]);
const book = ([x, y], degrees) => rect(x - 0.08, y - 0.0525, x + 0.08, y + 0.0525).map((point) => turned(point, degrees, [x, y]));
const [FAR, NEAR] = [[0.067, 0.555], [-0.037, 0.555]];

const FIGURES = {
	host: {
		rest: [-0.158, 1, 0.158],
		/** bone: [the one it hangs on, its joint] */
		bones: {
			hop: ['root', [0, 0]], legs: ['hop', [0, 0]], body: ['hop', [0.013, 0.36]], torso: ['body', [0.013, 0.36]],
			arm_far: ['torso', FAR], neck: ['torso', [0.0175, 0.597]], arm_near: ['torso', NEAR], manual: ['torso', NEAR],
			head: ['neck', [0.0175, 0.725]], glasses: ['head', [0.06, 0.845]],
		},
		/** slot: [its bone, { drawing: its points, the angle it was drawn at }], back to front; the first drawing is the one at rest */
		slots: {
			legs: ['legs', { legs: [[...rect(-0.05, 0.02, 0.0651, 0.46), ...rect(-0.075, 0, 0.0756, 0.03)]] }],
			arm_far: ['arm_far', {
				arm_far_down: [[...limb(FAR, [0.106, 0.395], 0.027, 0.0165), ...disc(0.108, 0.37, 0.027), ...wrench(0.108, 0.37, false)], 0],
				arm_far_half: [[...limb(FAR, [0.103, 0.465], 0.027, 0.021), ...disc(0.15, 0.56, 0.027), ...wrench(0.15, 0.56, true)], 81],
				arm_far_up: [[...limb(FAR, [0.163, 0.692], 0.027, 0.0165), ...disc(0.175, 0.71, 0.027), ...wrench(0.175, 0.71, true)], 133],
			}],
			neck: ['neck', { neck: [rect(0.0085, 0.5, 0.0265, 0.76)] }],
			torso: ['torso', { torso: [[[-0.047, 0.57], [-0.03, 0.595], [0, 0.604], [0.04, 0.604], [0.075, 0.59], [0.086, 0.56], [0.086, 0.355], [-0.066, 0.355], [-0.064, 0.5]]] }],
			manual: ['manual', { manual: [book([-0.07, 0.497], 12)] }],
			arm_near: ['arm_near', {
				arm_near_pocket: [limb(NEAR, [-0.043, 0.4], 0.028, 0.0185), 0],
				arm_near_show: [[...limb(NEAR, [-0.068, 0.455], 0.028, 0.022), ...book([0.045, 0.515], 6)], 38],
			}],
			head: ['head', { head: [[[-0.068, 0.814], [-0.065, 0.794], [0.007, 0.713], [0.026, 0.713], [0.044, 0.722], [0.09, 0.753], [0.122, 0.79], [0.074, 0.933], [0.048, 0.997], [0.038, 1], [-0.03, 0.991], [-0.057, 0.972]]] }],
			glasses: ['glasses', { glasses: [[...disc(0.0185, 0.8475, 0.0465), ...disc(0.1045, 0.8475, 0.0465)]] }],
		},
	},
	neighbour: {
		rest: [-0.2385, 0.82, 0.2385],
		bones: {
			hop: ['root', [0, 0]], trousers: ['root', [0, 0]], body: ['hop', [0, 0.1]], torso: ['body', [0, 0.1]], neck: ['torso', [0, 0.54]], head: ['neck', [0, 0.57]], mask: ['head', [0.045, 0.748]],
			plank: ['hop', [0.01, 0.095]],
		},
		slots: {
			trousers: ['trousers', { trousers: [rect(-0.17, 0, 0.17, 0.4)] }],
			neck: ['neck', { neck: [rect(-0.07, 0.49, 0.07, 0.6)] }],
			torso: ['torso', { torso: [[[-0.175, 0.11], [-0.235, 0.3], [-0.228, 0.42], [-0.18, 0.53], [-0.1, 0.565], [0.1, 0.565], [0.175, 0.53], [0.228, 0.42], [0.235, 0.3], [0.185, 0.11]]] }],
			head: ['head', { head: [[[0.193, 0.615], [0.182, 0.67], [0.114, 0.784], [0.083, 0.806], [0.004, 0.82], [-0.092, 0.805], [-0.128, 0.781], [-0.187, 0.679], [-0.202, 0.623], [-0.199, 0.605], [-0.182, 0.565], [0.12, 0.557], [0.175, 0.565]]] }],
			mask: ['mask', { mask: [disc(0.045, 0.748, 0.115, 0.04)] }],
			// the door, its hinges on the left, and her fingers round its edges
			plank: ['plank', { plank: [[...rect(-0.2, 0.095, 0.22, 0.515), ...rect(-0.244, 0.18, -0.2, 0.44), ...rect(0.2, 0.22, 0.24, 0.32)]] }],
		},
	},
};

/** a bone's way through a clip: [second, value], and for `translate` [second, x, y] in heights of the man */
const nodding = (turn, down) => ({ head: { rotate: [[0, 0], [0.08, turn], [0.3, 0]] }, neck: { translate: [[0, 0, 0], [0.08, 0, down], [0.3, 0, 0]] } });
/** just before a drawing changes: the bone waits, goes to the angle of the new one in one step, and stays within what §2 allows that drawing
 *  (house rule B8, preflight A17) */
const [E, STEP] = [0.01, 'stepped'];
/** the far arm comes up into the drawing that has it half way, stays, and goes down */
const raised = (from, until, end, sway = []) => ({
	bones: { arm_far: { rotate: [[0, 0], [from - E, 15, STEP], [from, 71], [from + 0.06, 91], ...sway, [until - E, 71, STEP], [until, 15], [end, 0]] } },
	slots: { arm_far: [[0, 'arm_far_down'], [from, 'arm_far_half'], [until, 'arm_far_down']] },
});
const SHOWN = { torso: {}, body: { rotate: 2 }, neck: { rotate: 9 }, head: { rotate: 9 }, arm_far: { rotate: 133 }, arm_near: { rotate: 38 } };
const hold = (pose, seconds, more = {}) => ({ ...Object.fromEntries(Object.entries(pose).map(([bone, { rotate = 0 }]) => [bone, { rotate: [[0, rotate], [seconds, rotate]] }])), ...more });
const HOST_MISS = {
	seconds: 0.8,
	bones: { neck: { translate: [[0, 0, 0], [0.2, 0, -0.045], [0.5, 0, -0.045], [0.8, 0, 0]], rotate: [[0, 0], [0.2, 6], [0.5, 6], [0.8, 0]] }, head: { rotate: [[0, 0], [0.2, -8], [0.5, -8], [0.8, 0]] }, glasses: { translate: [[0, 0, 0], [0.2, 0, -0.02], [0.6, 0, -0.02], [0.8, 0, 0]] } },
};
const CLIPS = {
	host: {
		idle: { seconds: 2.4, bones: { torso: { scale: [[0, 1], [0.6, 1.008], [1.8, 0.992], [2.4, 1]] }, head: { rotate: [[0, 0], [0.75, 1.5], [1.95, -1.5], [2.4, 0]] }, glasses: { translate: [[0, 0, 0], [2, 0, -0.01], [2.4, 0, 0]] }, arm_far: { rotate: [[0, 0], [0.6, 3], [1.8, -3], [2.4, 0]] } } },
		idle_fidget: { seconds: 2.2, bones: { head: { rotate: [[0, 0], [0.3, 8], [0.6, 0], [1, -6], [1.3, 0]] }, glasses: { translate: [[0, 0, -0.01], [0.3, 0, 0.015], [0.5, 0, 0]] }, manual: { translate: [[0, 0, 0], [1, 0.002, 0.006], [1.3, 0, 0]] } } },
		ready_in: { seconds: 0.4, bones: { neck: { translate: [[0, 0, 0], [0.4, 0, -0.045]], rotate: [[0, 0], [0.4, -4]] } } },
		ready: { seconds: 0.8, bones: { neck: { translate: [[0, 0, -0.045], [0.2, 0, -0.041], [0.6, 0, -0.049], [0.8, 0, -0.045]], rotate: [[0, -4], [0.8, -4]] } } },
		ready_up: { seconds: 0.45, bones: { neck: { translate: [[0, 0, -0.045], [0.2, 0, 0.008], [0.45, 0, 0]], rotate: [[0, -4], [0.2, 0]] } } },
		lean: { seconds: 0.3, bones: { neck: { translate: [[0, 0, 0], [0.3, 0, 0.018]], rotate: [[0, 0], [0.3, -20]] }, head: { rotate: [[0, 0], [0.3, 15]] } } },
		lean_hold: { seconds: 1.2, bones: { neck: { translate: [[0, 0, 0.018], [1.2, 0, 0.018]], rotate: [[0, -20], [1.2, -20]] }, head: { rotate: [[0, 15], [1.2, 15]] }, glasses: { translate: [[0, 0, 0], [0.3, 0, 0.003], [0.9, 0, -0.003], [1.2, 0, 0]] } } },
		gasp: { seconds: 1, slots: raised(0.24, 0.8, 1).slots, bones: { neck: { translate: [[0, 0, 0.018], [0.1, 0, 0]], rotate: [[0, -20], [0.1, 0], [0.28, 6], [0.8, 6], [1, 0]] }, head: { rotate: [[0, 15], [0.1, 6], [0.28, 8], [0.48, -8], [0.7, 8], [1, 0]] }, glasses: { translate: [[0, 0, 0], [0.1, 0, 0.03], [0.24, 0, 0]], rotate: [[0, 0], [0.1, 6], [0.24, 0]] }, ...raised(0.24, 0.8, 1).bones } },
		miss: { ...HOST_MISS, bones: { ...HOST_MISS.bones, neck: { translate: [[0, 0, 0.018], ...HOST_MISS.bones.neck.translate.slice(1)], rotate: [[0, -20], ...HOST_MISS.bones.neck.rotate.slice(1)] }, head: { rotate: [[0, 15], ...HOST_MISS.bones.head.rotate.slice(1)] } } },
		nod: { seconds: 0.42, bones: { ...nodding(-11, -0.01) } },
		jam: { seconds: 1.25, bones: { body: { rotate: [[0, 0], [0.6, 0], [0.72, 2], [1.04, 2], [1.25, 0]] }, neck: { translate: [[0, 0, 0], [0.6, 0, 0], [0.72, 0, -0.05], [1.04, 0, -0.03], [1.25, 0, 0]], rotate: [[0, 0], [0.6, 0], [0.72, 9], [1.04, 6], [1.25, 0]] }, head: { rotate: [[0, 0], [0.6, 0], [0.72, 5], [1.25, 0]] }, manual: { rotate: [[0, 0], [0.6, 0], [0.72, -6], [1.25, 0]], translate: [[0, 0, 0], [0.72, 0.002, 0.006], [1.25, 0, 0]] }, glasses: { translate: [[0, 0, 0], [0.6, 0, 0], [0.72, 0, 0.012], [1.25, 0, 0]] } } },
		cheer_s: { seconds: 0.9, slots: raised(0.1, 0.72, 0.9).slots, bones: { neck: { rotate: [[0, 0], [0.14, -6], [0.7, -6], [0.9, 0]] }, head: { rotate: [[0, 0], [0.14, 8], [0.7, 8], [0.9, 0]] }, ...raised(0.1, 0.72, 0.9, [[0.24, 74], [0.36, 88], [0.48, 74], [0.6, 88]]).bones } },
		step_back: { seconds: 0.9, bones: { hop: { translate: [[0, 0, 0], [0.25, -0.05, 0], [0.65, -0.05, 0], [0.9, 0, 0]] }, body: { rotate: [[0, 0], [0.25, 2], [0.65, 2], [0.9, 0]] }, neck: { rotate: [[0, 0], [0.25, 6], [0.65, 6], [0.9, 0]] }, head: { rotate: [[0, 0], [0.25, 10], [0.65, 10], [0.9, 0]] } } },
		feature_start: { seconds: 1.2, bones: { glasses: { translate: [[0, 0, 0], [0.1, 0, 0.03], [0.25, 0, 0]], rotate: [[0, 0], [0.1, -6], [0.25, 0]] }, neck: { translate: [[0, 0, 0], [0.15, 0, 0], [0.25, 0, -0.05], [0.55, 0, -0.05], [0.8, 0, -0.025], [1.2, 0, 0]] } } },
		win_big: {
			seconds: 1.2,
			slots: { arm_far: [[0, 'arm_far_down'], [0.26, 'arm_far_half'], [0.3, 'arm_far_up']], arm_near: [[0, 'arm_near_pocket'], [0.28, 'arm_near_show']], manual: [[0, 'manual'], [0.28, null]] },
			bones: {
				hop: { translate: [[0, 0, 0], [0.32, 0, 0], [0.42, 0, 0.06], [0.55, 0, 0]] }, torso: { scale: [[0, 1], [0.22, 0.98], [0.32, 1.01], [0.55, 0.99], [0.7, 1]] }, body: { rotate: [[0, 0], [0.3, 0], [0.42, 2], [1.2, 2]] },
				neck: { translate: [[0, 0, 0], [0.22, 0, -0.03], [0.42, 0, 0.03], [0.7, 0, 0]], rotate: [[0, 0], [0.22, 0], [0.42, 6], [1.2, 9]] }, head: { rotate: [[0, 0], [0.22, 0], [0.42, 6], [1.2, 9]] },
				arm_far: { rotate: [[0, 0], [0.26 - E, 15, STEP], [0.26, 71], [0.3 - E, 91, STEP], [0.3, 125], [0.5, 141], [0.7, 125], [0.9, 133], [1.2, 133]] }, arm_near: { rotate: [[0, 0], [0.28 - E, 5, STEP], [0.28, 32], [0.32, 38], [1.2, 38]] },
			},
		},
		win_big_loop: { seconds: 1, slots: { arm_far: [[0, 'arm_far_up']], arm_near: [[0, 'arm_near_show']], manual: [[0, null]] }, bones: hold(SHOWN, 1, { neck: { rotate: [[0, 9], [1, 9]], translate: [[0, 0, 0], [0.25, 0, 0.01], [0.75, 0, -0.01], [1, 0, 0]] }, arm_near: { rotate: [[0, 38], [0.25, 40], [0.75, 36], [1, 38]] } }) },
		win_big_end: { seconds: 0.9, slots: { arm_far: [[0, 'arm_far_up'], [0.2, 'arm_far_half'], [0.24, 'arm_far_down']], arm_near: [[0, 'arm_near_show'], [0.22, 'arm_near_pocket']], manual: [[0, null], [0.22, 'manual']] }, bones: { body: { rotate: [[0, 2], [0.6, 0]] }, neck: { rotate: [[0, 9], [0.6, 0]] }, head: { rotate: [[0, 9], [0.6, 0]] }, arm_far: { rotate: [[0, 133], [0.2 - E, 133, STEP], [0.2, 91], [0.24 - E, 71, STEP], [0.24, 15], [0.4, 0]] }, arm_near: { rotate: [[0, 38], [0.22 - E, 32, STEP], [0.22, 5], [0.4, 0]] } } },
		dud: HOST_MISS,
	},
	neighbour: {
		idle: { seconds: 3.2, bones: { torso: { scale: [[0, 1], [0.8, 1.01], [2.4, 0.98], [3.2, 1]] }, head: { translate: [[0, 0, 0], [1.9, 0, -0.02], [2.1, 0, 0]] }, plank: { translate: [[0, 0, 0], [0.8, 0, 0.003], [2.4, 0, -0.003], [3.2, 0, 0]] } } },
		doze: { seconds: 4, bones: { head: { translate: [[0, 0, -0.05], [3.6, 0, -0.06], [3.8, 0, -0.05], [4, 0, -0.05]], rotate: [[0, -7], [4, -7]] } } },
		idle_fidget: { seconds: 2.2, bones: { plank: { translate: [[0, 0, 0], [0.6, 0, -0.03], [1, 0, 0.01], [1.3, 0, 0]] }, mask: { translate: [[0, 0, 0], [1, 0, 0.012], [1.2, 0, 0]] } } },
		ready_in: { seconds: 0.4, bones: { head: { translate: [[0, 0, 0], [0.4, 0, -0.015]] } } },
		ready: { seconds: 0.8, bones: { head: { translate: [[0, 0, -0.015], [0.8, 0, -0.015]] } } },
		ready_up: { seconds: 0.45, bones: { head: { translate: [[0, 0, -0.015], [0.2, 0, 0.02], [0.45, 0, 0]] } } },
		lean: { seconds: 0.3, bones: { plank: { translate: [[0, 0, 0], [0.3, 0, 0.04]] }, head: { translate: [[0, 0, 0], [0.3, 0, -0.08]] } } },
		lean_hold: { seconds: 1.2, bones: { plank: { translate: [[0, 0, 0.04], [1.2, 0, 0.04]] }, head: { translate: [[0, 0, -0.08], [1.2, 0, -0.08]] } } },
		gasp: { seconds: 1, bones: { plank: { translate: [[0, 0, 0.04], [0.12, 0, 0], [0.4, 0, 0], [0.48, 0, 0.03], [0.56, 0, 0]] }, head: { translate: [[0, 0, -0.08], [0.12, 0, 0.02], [0.8, 0, 0.02], [1, 0, 0]] }, mask: { translate: [[0, 0, 0], [0.16, 0, 0.012], [0.3, 0, 0]] } } },
		miss: { seconds: 0.8, bones: { plank: { translate: [[0, 0, 0.04], [0.2, 0, 0]] }, head: { translate: [[0, 0, -0.08], [0.25, 0, -0.02], [0.8, 0, 0]] } } },
		nod: { seconds: 0.42, bones: { plank: { translate: [[0, 0, 0], [0.06, 0, 0.012], [0.16, 0, 0]] }, mask: { translate: [[0, 0, 0], [0.1, 0, 0.012], [0.2, 0, 0]] } } },
		jam: { seconds: 1.25, bones: { plank: { translate: [[0, 0, 0], [0.6, 0, 0.04], [1, 0, 0.04], [1.25, 0, 0]], rotate: [[0, 0], [0.6, 0], [0.75, 4], [0.85, -4], [0.95, 4], [1.1, 0]] }, head: { translate: [[0, 0, 0], [0.6, 0, -0.08], [1, 0, -0.08], [1.25, 0, 0]] }, body: { rotate: [[0, 0], [0.75, 2], [0.85, -2], [1.1, 0]] } } },
		cheer_s: { seconds: 0.9, bones: { plank: { translate: [[0, 0, 0], [0.1, 0, 0.015], [0.7, 0, 0.015], [0.9, 0, 0]], rotate: [[0, 0], [0.1, 0], [0.25, 4], [0.45, -4], [0.65, 4], [0.8, 0]] } } },
		measure: { seconds: 0.48, bones: { head: { rotate: [[0, 0], [0.12, 9], [0.3, 9], [0.48, 0]], translate: [[0, 0, 0], [0.12, 0, 0.01], [0.48, 0, 0]] } } },
		feature_start: { seconds: 1.6, bones: { plank: { translate: [[0, 0, 0], [0.8, 0, 0.04], [1, 0, 0]] }, hop: { translate: [[0, 0, 0], [0.9, 0, 0], [1, 0, -0.095], [1.3, 0, -0.095], [1.45, 0, 0]] }, mask: { translate: [[0, 0, 0], [1.05, 0, 0.012], [1.2, 0, 0]] } } },
		win_big: { seconds: 1.2, bones: { plank: { translate: [[0, 0, 0], [0.2, 0, 0.04], [0.3, 0, 0], [0.45, 0, 0.04], [0.55, 0, 0], [0.7, 0, 0.04], [0.8, 0, 0]] }, hop: { translate: [[0, 0, 0], [0.2, 0, 0], [0.3, 0, -0.095], [0.45, 0, -0.03], [0.55, 0, -0.095], [0.7, 0, -0.03], [0.8, 0, -0.095], [1.2, 0, -0.095]] }, mask: { translate: [[0, 0, 0], [0.3, 0, 0.012], [0.4, 0, -0.095], [1.2, 0, -0.095]] }, head: { translate: [[0, 0, 0], [0.3, 0, -0.03], [1.2, 0, -0.03]] } } },
		win_big_loop: { seconds: 1, bones: { hop: { translate: [[0, 0, -0.095], [1, 0, -0.095]] }, mask: { translate: [[0, 0, -0.095], [1, 0, -0.095]] }, head: { translate: [[0, 0, -0.03], [0.5, 0, -0.035], [1, 0, -0.03]] } } },
		win_big_end: { seconds: 0.9, bones: { hop: { translate: [[0, 0, -0.095], [0.5, 0, 0]] }, mask: { translate: [[0, 0, -0.095], [0.3, 0, 0.012], [0.45, 0, 0]] }, head: { translate: [[0, 0, -0.03], [0.5, 0, 0]] } } },
		dud: { seconds: 1.1, bones: { mask: { translate: [[0, 0, 0], [0.5, 0, -0.095], [1.1, 0, -0.095]] }, head: { translate: [[0, 0, 0], [0.6, 0, -0.05], [1.1, 0, -0.05]] } } },
	},
};

const units = (value) => Math.round(value * H * 100) / 100;
/** the rig as design/build_game_cast.py would write it. `change`: clips to play in place of its own (the ones that a check has to notice) */
export const standIn = (who, change = {}) => {
	const { rest, bones, slots } = FIGURES[who];
	const joint = (bone) => bones[bone]?.[1] ?? [0, 0];
	const skin = {};
	const hulls = {};
	for (const [slot, [bone, drawings]] of Object.entries(slots)) for (const [name, [points, angle = 0]] of Object.entries(drawings)) {
		const at = points.map((point) => turned(point, -angle, joint(bone))).map(([x, y]) => [x - joint(bone)[0], y - joint(bone)[1]]);
		const [xs, ys] = [at.map(([x]) => x), at.map(([, y]) => y)];
		const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
		(skin[slot] ??= {})[name] = { x: units((x0 + x1) / 2), y: units((y0 + y1) / 2), width: units(x1 - x0), height: units(y1 - y0) };
		hulls[name] = at.map(([x, y]) => [(x - x0) / (x1 - x0), (y1 - y) / (y1 - y0)]);
	}
	const animations = Object.fromEntries(Object.entries({ ...CLIPS[who], ...change }).map(([name, clip]) => [name, {
		bones: Object.fromEntries(Object.entries({ ...clip.bones, root: { rotate: [[0, 0], [clip.seconds, 0]] } }).map(([bone, lines]) => [bone, {
			...(lines.rotate && { rotate: lines.rotate.map(([time, value, curve]) => ({ time, value, ...(curve && { curve }) })) }),
			...(lines.translate && { translate: lines.translate.map(([time, x, y]) => ({ time, x: units(x), y: units(y) })) }),
			...(lines.scale && { scale: lines.scale.map(([time, y]) => ({ time, x: 1, y })) }),
		}])),
		...(clip.slots && { slots: Object.fromEntries(Object.entries(clip.slots).map(([slot, keys]) => [slot, { attachment: keys.map(([time, drawing]) => ({ time, name: drawing })) }])) }),
	}]));
	return {
		skeleton: { spine: '4.3.13', images: '' },
		bones: [{ name: 'root' }, ...Object.entries(bones).map(([name, [parent, [x, y]]]) => ({ name, parent, x: units(x - joint(parent)[0]), y: units(y - joint(parent)[1]) }))],
		slots: Object.entries(slots).map(([name, [bone, drawings]]) => ({ name, bone, attachment: Object.keys(drawings)[0] })),
		skins: [{ name: 'default', attachments: skin }],
		animations,
		box: [units(rest[0]), -units(rest[1]), units(rest[2]), 0],
		height: H,
		hulls,
	};
};
