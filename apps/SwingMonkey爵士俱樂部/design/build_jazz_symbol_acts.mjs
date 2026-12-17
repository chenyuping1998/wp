// Editable Spine 4.2 acting and ink accents on the original reel paintings.
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { addAnimation, setChannel } from '../../../../spine-generator/src/rig/anim.ts';
import { atlasText } from '../../../../spine-generator/src/rig/atlasLayout.ts';
import { to42 } from '../../../../spine-generator/src/rig/compat42.ts';
import { addBone, addRegion, addSlot, removeSlot } from '../../../../spine-generator/src/rig/doc.ts';
import { setColorKey } from '../../../../spine-generator/src/rig/slotAnim.ts';
import { buildLayeredSymbol } from '../../../../spine-generator/src/rig/symbol.ts';
import { imageSize } from '../../../../spine-generator/src/rig/symbolCli.ts';
import { JAZZ_HITS } from '../src/game/meshWin/phrase.ts';
import { motionSegments } from '../src/game/motionCurve.ts';
import { smoothPoseKeys } from './spinePoseKeys.mjs';

const source = new URL('../static/assets/sprites/sushiSymbols/', import.meta.url);
const { Resvg } = createRequire(new URL('../../../../tools/gen/package.json', import.meta.url))('@resvg/resvg-js');
const inkPage = 'swing_marks.png';
const tile = 64;
const inkShapes = {
	note: '<path d="M26 47V13l21 8v11c-7 0-12-4-15-8v22c0 8-13 13-18 6-4-6 4-11 12-10z"/>',
	chord: '<path d="M20 43V18l28-7v30c0 7-12 12-16 6-4-5 4-10 10-9V23l-16 4v19c0 7-12 12-16 6-4-6 4-10 10-9z"/>',
	glint: '<path d="M32 8q3 20 23 24-20 4-23 24-4-20-24-24 20-4 24-24z"/><circle cx="51" cy="12" r="3"/>',
	drum: '<path d="m13 33 13-5-8 13zM26 24l5-13 4 14zM40 31l14 1-11 8z"/>',
	wave: '<path d="M13 29q19-16 38-4l3 6q-22-10-42 4zm7 12q15-8 28-3l-1 5q-14-3-26 4z"/>',
};
const inkNames = Object.keys(inkShapes);
const inkWidth = tile * inkNames.length;
const inkSvg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + inkWidth + '" height="' + tile + '">' +
	inkNames.map((name, i) => '<g transform="translate(' + (i * tile) + ' 0)" fill="#fff" stroke="#fff" stroke-width="3" stroke-linejoin="round">' +
		inkShapes[name] + '</g>').join('') + '</svg>';
writeFileSync(new URL(inkPage, source), new Resvg(inkSvg).render().asPng());

// A visible preparatory pose, accented downbeat and smaller offbeat answer.
// The marks use the art's 256px reference coordinates, shared with its win mesh.
const profiles = {
	//             pivots                 lift  lean  flex   tip  weight  beats
	h1: { joints: [-0.37, -0.11, 0.20], lift: 18, lean:  7, flex:  3, tip: -6, mass: 1.00, beat: [0.42, 0.84],
		marks: [['note', 193, 79, 62, -19, 43], ['chord', 221, 101, 54, 29, 52]], color: 'ab493e' },
	h2: { joints: [-0.43, -0.07, 0.27], lift:  4, lean: -8, flex: -2, tip:  5, mass: 1.20, beat: [0.38, 0.79],
		marks: [['wave', 157, 142, 70, 26, 9], ['wave', 151, 151, 64, 23, -3]], color: 'f0ca83' },
	h3: { joints: [-0.33,  0.02, 0.27], lift:  8, lean:  2, flex:  1, tip:  7, mass: 1.23, beat: [0.35, 0.65],
		marks: [['drum', 131, 128, 60, -5, 18], ['drum', 179, 113, 68, 8, 21]], color: 'd36540' },
	h4: { joints: [-0.37, -0.11, 0.20], lift: 16, lean: -6, flex:  2, tip:  6, mass: 0.94, beat: [0.40, 0.73],
		marks: [['wave', 130, 156, 76, -28, -20], ['chord', 153, 104, 52, -27, 38]], color: 'edb967' },
	w:  { joints: [-0.38,  0.08, 0.31], lift: 13, lean: -7, flex:  2, tip:  6, mass: 1.10, beat: [0.39, 0.80],
		marks: [['glint', 77, 55, 54, -16, 21], ['glint', 178, 59, 48, 22, 18]], color: 'ffd788' },
	s:  { joints: [-0.41, -0.02, 0.22], lift: 14, lean:  8, flex: -3, tip:  5, mass: 1.16, beat: [0.43, 0.86],
		marks: [['chord', 196, 63, 61, 29, 37], ['note', 74, 52, 53, -30, 37]], color: 'cd763c' },
};

for (const [name, { joints, lift, lean, flex, tip, mass, beat, marks, color }] of Object.entries(profiles)) {
	const page = `${name}.png`;
	const { width, height } = imageSize(readFileSync(new URL(page, source)), page);
	const rig = buildLayeredSymbol({ name, layers: { plate: name, subject: name }, width, height, joints, anims: [] });
	removeSlot(rig, 'plate');
	delete rig.skeleton.images;
	addAnimation(rig, 'land');
	addAnimation(rig, 'idle');
	addAnimation(rig, 'win');
	const write = (clip, bone, channel, poses) => {
		setChannel(rig, clip, bone, channel, smoothPoseKeys(poses));
	};
	// A planted downstroke, recoil and delayed answer from the end of the prop.
	write('land', 'itemBase', 'x', [[0, 0], [0.055, -12 * mass], [0.128, 8], [0.197, -2.5], [0.26, 0]]);
	write('land', 'itemBase', 'scaleX', [[0, 1], [0.057, 1 - 0.135 * mass], [0.131, 1.055], [0.203, 0.985], [0.26, 1]]);
	write('land', 'itemBase', 'scaleY', [[0, 1], [0.057, 1 + 0.10 * mass], [0.131, 0.955], [0.26, 1]]);
	write('land', 'itemBase', 'rotate', [[0, 0], [0.065, -lean * 0.25], [0.134, lean * 0.42], [0.26, 0]]);
	write('land', 'itemMid', 'rotate', [[0, 0], [0.077, flex], [0.16, -0.45 * flex], [0.26, 0]]);
	write('land', 'itemTop', 'rotate', [[0, 0], [0.052, 0], [0.104, tip * 0.7], [0.174, -tip * 0.38], [0.26, 0]]);
	const [main, off] = beat;
	const idleEnd = 1.32;
	write('idle', 'itemBase', 'x', [[0, 0], [main - 0.16, -lift * 0.4], [main, lift], [off - 0.09, -lift * 0.24], [off, lift * 0.58], [idleEnd, 0]]);
	write('idle', 'itemBase', 'rotate', [[0, 0], [main - 0.16, -lean * 0.42], [main, lean], [off - 0.1, 0], [off, -lean * 0.78], [idleEnd, 0]]);
	write('idle', 'itemBase', 'scaleX', [[0, 1], [main - 0.13, 1 - 0.055 * mass], [main, 1.025], [off - 0.07, 0.974], [off, 1.016], [idleEnd, 1]]);
	write('idle', 'itemMid', 'rotate', [[0, 0], [main - 0.12, -flex * 0.45], [main + 0.06, flex], [off + 0.03, -flex * 0.7], [idleEnd, 0]]);
	const answers = name === 'h3'
		? [[0, 0], [main - 0.12, -tip], [main, tip], [off - 0.09, -tip * 0.6], [off, tip * 0.85], [off + 0.11, -tip * 0.4], [idleEnd, 0]]
		: [[0, 0], [main - 0.07, -tip * 0.4], [main + 0.07, tip], [off + 0.08, -tip * 0.63], [idleEnd, 0]];
	write('idle', 'itemTop', 'rotate', answers);

	// Each accent has its own bone and alpha keys for editing on screen or
	// scrubbing in the Spine editor. The win plays on the game's swung clock.
	const mark = (clip, at, end, index, home, scale) => {
		const [image, x, y, size, dx, dy] = marks[index % marks.length];
		const slot = clip + '_' + image + '_' + (index + 1);
		addBone(rig, { name: slot, parent: 'root', x: (x - 128) * 2, y: (128 - y) * 2 });
		addSlot(rig, { name: slot, bone: slot, color: color + '00' });
		addRegion(rig, { slot, name: slot, path: image, width: size * scale, height: size * scale });
		const attack = at + Math.min(0.045, (end - at) * 0.23);
		const peak = at + (end - at) * 0.44;
		const fades = [[0, 0], [at, 0], [attack, clip === 'land' ? 0xa3 : 0xff], [peak, 0xbd], [end, 0]];
		for (const [time, alpha] of fades) setColorKey(rig, clip, slot, time, color + alpha.toString(16).padStart(2, '0'));
		const rgb = [0, 2, 4].map(i => parseInt(color.slice(i, i + 2), 16));
		const fadesJson = rig.animations[clip].slots[slot].rgba;
		for (const [i, segment] of motionSegments(fades, true).entries()) {
			if (segment.start[1] === segment.end[1]) continue;
			const step = (segment.end[0] - segment.start[0]) / 3;
			const left = segment.start[0] + step;
			const right = segment.end[0] - step;
			fadesJson[i].curve = [...rgb.map(c => [c, c]), segment.controls]
				.flatMap(([a, b]) => [left, a / 255, right, b / 255]);
		}
		const pace = (channel, start, travel) => write(clip, slot, channel, [[0, start], [at, start], [peak, start + travel * 0.62], [end, start + travel]]);
		pace('x', 0, dx * scale * 2);
		pace('y', 0, dy * scale * 2);
		pace('rotate', -dx * 0.32, dx * 0.47);
		for (const channel of ['scaleX', 'scaleY']) {
			write(clip, slot, channel, [[0, 0.52], [at, 0.52], [attack, 0.96], [peak, 1.12], [end, 0.92], [home, 0.92]]);
		}
	};
	mark('idle', main, main + 0.3, 0, idleEnd, 0.85);
	mark('idle', off, off + 0.28, 1, idleEnd, 0.72);
	if (name === 'h3' || name === 'w' || name === 's') mark('land', 0.062, 0.235, 0, 0.26, 0.60);
	JAZZ_HITS[name.toUpperCase()].forEach((ms, i) => {
		const at = ms / 1000;
		mark('win', at, Math.min(at + (name === 'h3' ? 0.24 : 0.39), 1.4), i, 1.44, i % 2 ? 0.93 : 1.10);
	});

	const stem = new URL(`${name}_acts`, source).href;
	writeFileSync(new URL(`${stem}.json`), `${JSON.stringify(to42(rig, { version42: '4.2.74' }))}\n`);
	const atlas = {
		pages: [{ w: width, h: height }, { w: inkWidth, h: tile }],
		placed: [
			{ path: name, page: 0, x: 0, y: 0, w: width, h: height, ow: width, oh: height, left: 0, top: 0 },
			...inkNames.map((path, i) => ({ path, page: 1, x: i * tile, y: 0, w: tile, h: tile, ow: tile, oh: tile, left: 0, top: 0 })),
		],
	};
	writeFileSync(new URL(stem + '.atlas'), atlasText(atlas, [page, inkPage]));
}
