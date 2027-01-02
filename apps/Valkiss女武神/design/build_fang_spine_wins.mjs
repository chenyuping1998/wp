import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';

import { atlasText, layoutAtlas } from '../../../../spine-generator/src/rig/atlasLayout.ts';
import { channel, duration, retime, scaleAmplitude, setChannel, valueAt } from '../../../../spine-generator/src/rig/anim.ts';
import { to42 } from '../../../../spine-generator/src/rig/compat42.ts';
import { addBone, addRegion, addSlot, removeBone, reorderSlots } from '../../../../spine-generator/src/rig/doc.ts';
import { makeFxTexture } from '../../../../spine-generator/src/rig/editor/fxTextures.ts';
import { attachmentKeys, colorKeys, drawOrderAtTime, drawOrderKeys, setAttachmentKey, setColorCurve, setColorKey, setDrawOrderKey } from '../../../../spine-generator/src/rig/slotAnim.ts';
import { fxList, fxTextures, newFxLayer, removeFx, setFx } from '../../../../spine-generator/src/rig/symbolFx.ts';
import { core42 } from '../../../tools/mascot-rig/lib/kit.ts';

const require = createRequire(new URL('../../../../tools/gen/package.json', import.meta.url));
const { PNG } = require('pngjs');
const kit = await core42();
const root = join(import.meta.dirname, '..');
const runtime = join(root, 'static/assets/spines/fangWins');
const art = join(root, 'static/assets/sprites');
const polished = join(art, 'fangPolished');
const write = (file, image) => writeFileSync(file, PNG.sync.write(image));

// The editor draws its procedural textures into ImageData. Supply that same
// pixel buffer in Node so the exported textures match the editor preview.
function effectImage(kind) {
	let image;
	globalThis.document = { createElement: () => ({
		getContext: () => ({
			createImageData: (width, height) => new PNG({ width, height }),
			putImageData: (pixels) => { image = pixels; },
		}),
	}) };
	try { makeFxTexture(kind); }
	finally { delete globalThis.document; }
	assert.ok(image, `No pixels rendered for ${kind}`);
	return image;
}

function readPart(dir, name) {
	const png = join(dir, `${name}.png`);
	if (existsSync(png)) return PNG.sync.read(readFileSync(png));
	return PNG.sync.read(execFileSync('python', [
		'-c', 'from PIL import Image; import sys; Image.open(sys.argv[1]).convert("RGBA").save(sys.stdout.buffer, "PNG")',
		join(dir, `${name}.webp`),
	]));
}

function whiteSilhouette(part) {
	const image = new PNG({ width: part.width, height: part.height });
	for (let i = 0; i < image.data.length; i += 4) {
		image.data.fill(255, i, i + 3);
		image.data[i + 3] = part.data[i + 3];
	}
	return image;
}

// Match the incoming and outgoing tangents at each passing pose. Stop only
// at the endpoints or a direction change, and keep each span within its poses.
function smoothKeys(keys) {
	const tangents = keys.map(({ time, value }, i) => {
		const previous = keys[i - 1], next = keys[i + 1];
		if (!previous || !next) return 0;
		const left = (value - previous.value) / (time - previous.time);
		const right = (next.value - value) / (next.time - time);
		return left * right > 0 ? 2 / (1 / left + 1 / right) : 0;
	});
	return keys.flatMap((key, i) => {
		const next = keys[i + 1];
		if (!next || next.value === key.value) return [{ time: key.time, value: key.value }];
		const span = next.time - key.time;
		const delta = next.value - key.value;
		const first = span * tangents[i] / delta;
		const last = span * tangents[i + 1] / delta;
		const b = 3 - 2 * first - last, c = first + last - 2;
		const position = (u) => ((c * u + b) * u + first) * u;
		const velocity = (u) => (3 * c * u + 2 * b) * u + first;
		// Spine flattens each Bezier into ten pieces. Subdivide long moves at
		// their original value and tangent so that the renderer samples them more closely.
		const pieces = Math.ceil(span / 0.12);
		return Array.from({ length: pieces }, (_, part) => {
			const u = part / pieces, v = (part + 1) / pieces;
			const p = position(u), q = position(v), handle = (v - u) / (3 * (q - p));
			return {
				time: key.time + span * u,
				value: key.value + delta * p,
				curve: [1 / 3, velocity(u) * handle, 2 / 3, 1 - velocity(v) * handle],
			};
		});
	});
}

function setWinMotion(json, bone, tracks, animation = 'win') {
	for (const [property, points] of Object.entries(tracks)) {
		setChannel(json, animation, bone, property, smoothKeys(points.map(([time, value]) => ({ time, value }))));
	}
}

function smoothWinMotion(json, bone, properties) {
	for (const property of properties) {
		const keys = channel(json, 'win', bone, property);
		if (keys.length > 1 && !keys.some((key) => key.curve === 'stepped')) {
			setChannel(json, 'win', bone, property, smoothKeys(keys));
		}
	}
}

function refineGlyph(json, id) {
	const win = json.animations.win;
	delete win.attachments;
	delete win.drawOrder;
	win.bones = {};
	// 2026-12-19 (user: most of play is watching the low symbols pay, so their win must be as big and fun as the
	// bat's): each letter jumps off its plate and plays its own gag. The letter and its five dark extrusion layers are
	// re-hung on a new bone `glyphAct` (identity at rest, so the baked static card is unchanged); the plate stays put.
	// fang_win_beats.mjs still lays a soft three-beat on itemBase underneath (amplitude .35; 0 for A, which the bat
	// carries). Spine y is up; FOOT anchors a squash at the letter's foot (the letters are ~146 px tall).
	const at = json.bones.findIndex((bone) => bone.name === 'itemBase');
	json.bones.splice(at + 1, 0, { name: 'glyphAct', parent: 'itemBase' });
	for (const bone of json.bones) if (bone.name === 'subject' || /^edge\d$/.test(bone.name)) bone.parent = 'glyphAct';
	const FOOT = 72;
	const foot = (scaleY) => scaleY.map(([t, v]) => [t, -(1 - v) * FOOT]);
	const add = (a, b) => a.map(([t, v], i) => [t, v + (b[i]?.[1] ?? 0)]);
	if (id !== 'l1') removeBone(json, 'bat', 'delete');

	if (id === 'l1') {
		// A (ruby): a little bat swoops in from the left, grabs the apex, hauls the A up and swings it like a
		// pendulum, lets go - the A drops onto its plate with a squash - and the bat flaps away up to the right.
		const sy = [[0, 1], [.3, 1], [.38, 1.06], [.62, 1.1], [1.0, 1.04], [1.1, 1.02], [1.16, .78], [1.26, 1.1], [1.36, .95], [1.5, 1]];
		const lift = [[0, 0], [.3, 0], [.38, 6], [.62, 48], [1.0, 44], [1.1, 30], [1.16, 0], [1.26, 0], [1.36, 0], [1.5, 0]];
		setWinMotion(json, 'glyphAct', {
			y: add(lift, foot(sy).map(([t, v]) => [t, t > 1.1 ? v : 0])),
			x: [[0, 0], [.38, 0], [.62, 4], [.76, -9], [.9, 7], [1.0, -3], [1.16, 0], [1.5, 0]],
			rotate: [[0, 0], [.38, 0], [.5, 6], [.66, -14], [.8, 11], [.92, -6], [1.04, 3], [1.16, 0], [1.26, -2], [1.5, 0]],
			scaleX: [[0, 1], [.38, 1], [.62, .96], [1.1, 1], [1.16, 1.18], [1.26, .95], [1.36, 1.03], [1.5, 1]],
			scaleY: sy,
		});
		// the bat's setup sits off the card at (-266, 28), scale .6, tilted -12: x/y here are offsets from there
		setWinMotion(json, 'bat', {
			x: [[0, 0], [.18, 150], [.34, 262], [.62, 270], [.76, 258], [.9, 276], [1.0, 264], [1.1, 270], [1.3, 420], [1.5, 560]],
			y: [[0, 0], [.18, 70], [.34, 62], [.62, 104], [1.0, 100], [1.1, 92], [1.3, 150], [1.5, 220]],
			rotate: [[0, 0], [.2, 6], [.34, 12], [.66, 2], [.8, 20], [.92, 8], [1.1, 12], [1.3, 30], [1.5, 34]],
		});
		const flap = [[0, 0]];
		for (let k = 1; k <= 14; k++) flap.push([+(k * .1).toFixed(2), k % 2 ? 30 : -24]);
		flap.push([1.5, 0]);
		setWinMotion(json, 'wingL_pivot', { rotate: flap });
		setWinMotion(json, 'wingR_pivot', { rotate: flap.map(([t, a]) => [t === 0 || t === 1.5 ? t : +(t + .02).toFixed(3), -a]) });
		// the pilot rig carried its own show/hide keys for the bat (off at 1.04 s): replace them
		for (const [slot, name] of [['wingL', 'bat_wing_l'], ['wingR', 'bat_wing_r'], ['body', 'bat_body']]) {
			if (win.slots?.[slot]) delete win.slots[slot].attachment;
			setAttachmentKey(json, 'win', slot, 0, name);
			setAttachmentKey(json, 'win', slot, 1.49, null);
		}
	}
	if (id === 'l2') {
		// K (frost): shivers with cold, crouches, springs up and spins a full turn, lands hard and shakes it off
		const sy = [[0, 1], [.3, 1], [.42, .78], [.52, 1.18], [.66, 1.06], [.86, 1.04], [.94, .76], [1.04, 1.1], [1.16, .95], [1.3, 1.02], [1.5, 1]];
		setWinMotion(json, 'glyphAct', {
			x: [[0, 0], [.04, -6], [.08, 6], [.12, -6], [.16, 5], [.2, -5], [.24, 4], [.28, -2], [.32, 0], [1.5, 0]],
			y: add([[0, 0], [.3, 0], [.42, 0], [.52, 30], [.66, 74], [.86, 30], [.94, 0], [1.04, 0], [1.16, 0], [1.3, 0], [1.5, 0]], foot(sy)),
			rotate: [[0, 0], [.46, 0], [.56, -60], [.66, -180], [.78, -300], [.9, -360], [1.04, -366], [1.18, -357], [1.5, -360]],
			scaleX: [[0, 1], [.3, 1], [.42, 1.16], [.52, .88], [.66, .97], [.86, .98], [.94, 1.2], [1.04, .94], [1.16, 1.04], [1.5, 1]],
			scaleY: sy,
		});
	}
	if (id === 'l3') {
		// Q (amethyst): tips over and rolls off to the right, teeters at the plate's edge, rolls back past home and
		// ends wobbling, dizzy
		setWinMotion(json, 'glyphAct', {
			x: [[0, 0], [.14, -6], [.48, 52], [.6, 58], [.72, 54], [.84, 57], [1.12, -8], [1.24, 3], [1.5, 0]],
			y: [[0, 0], [.14, -3], [.48, 4], [.66, 6], [.84, 4], [1.12, 0], [1.5, 0]],
			rotate: [[0, 0], [.14, 6], [.48, -46], [.6, -40], [.72, -50], [.84, -44], [1.12, 8], [1.24, -6], [1.34, 4.5], [1.42, -2.5], [1.5, 0]],
			scaleX: [[0, 1], [.14, 1.06], [.3, .97], [.6, 1], [1.12, 1.05], [1.24, .98], [1.5, 1]],
			scaleY: [[0, 1], [.14, .92], [.3, 1.04], [.6, 1], [1.12, .94], [1.24, 1.03], [1.5, 1]],
			shearX: [[0, 0], [1.12, 0], [1.2, 9], [1.28, -7], [1.36, 4], [1.44, -2], [1.5, 0]],
		});
	}
	if (id === 'l4') {
		// J (moon gold): a pogo on its hook - two hops, each higher, leaning, then a backflip on the third
		const sy = [[0, 1], [.08, .8], [.2, 1.14], [.3, 1.02], [.38, .78], [.5, 1.16], [.62, 1.03], [.72, .74], [.84, 1.2], [.98, 1.04], [1.12, .74], [1.22, 1.1], [1.34, .96], [1.5, 1]];
		setWinMotion(json, 'glyphAct', {
			y: add([[0, 0], [.08, 0], [.2, 28], [.3, 30], [.38, 0], [.5, 44], [.62, 46], [.72, 0], [.84, 80], [.98, 92], [1.12, 0], [1.22, 0], [1.34, 0], [1.5, 0]], foot(sy)),
			x: [[0, 0], [.24, -10], [.38, -6], [.56, 10], [.72, 4], [1.0, 0], [1.5, 0]],
			rotate: [[0, 0], [.08, 0], [.22, 10], [.38, 2], [.56, -12], [.72, 0], [.8, 40], [.92, 200], [1.06, 350], [1.12, 360], [1.24, 364], [1.5, 360]],
			scaleX: [[0, 1], [.08, 1.18], [.2, .9], [.38, 1.2], [.5, .9], [.72, 1.24], [.84, .88], [1.12, 1.24], [1.22, .94], [1.34, 1.03], [1.5, 1]],
			scaleY: sy,
		});
	}
	if (id === 'l5') {
		// 10 (garlic green): a jelly - squashed flat, it springs up tall and wobbles side to side like set jelly,
		// smaller each time, with a little hop in the middle
		const sy = [[0, 1], [.12, .68], [.28, 1.32], [.42, .82], [.56, 1.18], [.7, .9], [.84, 1.07], [1.0, .96], [1.18, 1.02], [1.5, 1]];
		setWinMotion(json, 'glyphAct', {
			y: add([[0, 0], [.12, 0], [.28, 30], [.42, 0], [.56, 10], [.7, 0], [.84, 0], [1.0, 0], [1.18, 0], [1.5, 0]], foot(sy)),
			scaleY: sy,
			scaleX: [[0, 1], [.12, 1.3], [.28, .8], [.42, 1.18], [.56, .88], [.7, 1.1], [.84, .95], [1.0, 1.04], [1.18, .99], [1.5, 1]],
			shearX: [[0, 0], [.2, 16], [.36, -14], [.52, 11], [.68, -8], [.84, 5], [1.0, -3], [1.16, 1.5], [1.5, 0]],
			rotate: [[0, 0], [.28, -4], [.56, 3], [.84, -1.5], [1.5, 0]],
		});
	}
}

function refineCoffin(json) {
	// The heavy base recoils when the lid opens, then lands with a short second beat.
	setWinMotion(json, 'itemBase', {
		x: [[0, 0], [.17, -9], [.33, 9], [.53, -8], [.72, -13], [1.02, 6], [1.23, -3], [1.5, 0]],
		y: [[0, 0], [.18, -8], [.42, 15], [.62, 35], [.79, 29], [1.04, -7], [1.2, 6], [1.5, 0]],
		rotate: [[0, 0], [.19, 6], [.38, -4], [.66, 10], [.86, 4], [1.06, -4], [1.5, 0]],
		scaleX: [[0, 1], [.18, .97], [.47, 1.13], [.66, 1.14], [1.05, 1.1], [1.5, 1]],
		scaleY: [[0, 1], [.18, .93], [.54, 1.15], [.73, 1.11], [1.05, .93], [1.5, 1]],
	});
	smoothWinMotion(json, 'lid_pivot', ['rotate']);
}

function refineBat(json) {
	const win = json.animations.win;
	win.bones = {};
	delete win.drawOrder;
	setWinMotion(json, 'bat', {
		x: [[0, 0], [.16, -13], [.44, 64], [.60, 38], [.89, -57], [1.09, -35], [1.32, 6], [1.5, 0]],
		y: [[0, 0], [.14, -9], [.35, 43], [.51, 56], [.67, 22], [.87, -16], [1.03, 17], [1.24, 6], [1.5, 0]],
		rotate: [[0, 0], [.15, -10], [.35, -23], [.51, 6], [.76, 31], [.96, 13], [1.18, -9], [1.5, 0]],
		scaleX: [[0, 1], [.15, .94], [.38, 1.15], [.64, .78], [.95, 1.09], [1.5, 1]],
		scaleY: [[0, 1], [.15, .90], [.38, 1.15], [.64, .88], [.95, 1.08], [1.5, 1]],
	});
	const flap = [[0, 0], [.1, -19], [.24, 37], [.41, -27], [.54, 29], [.72, -23], [.86, 31], [1.01, -17], [1.17, 15], [1.34, -6], [1.5, 0]];
	setWinMotion(json, 'wingL_pivot', {
		rotate: flap,
		scaleX: [[0, 1], [.24, .87], [.42, 1], [.74, .88], [1.01, .98], [1.5, 1]],
	});
	setWinMotion(json, 'wingR_pivot', {
		rotate: flap.map(([time, angle]) => [time === 0 || time === 1.5 ? time : time + .024, -.9 * angle]),
		scaleX: [[0, 1], [.26, .9], [.44, 1], [.76, .92], [1.03, 1], [1.5, 1]],
	});
}

function refineGoblet(json) {
	setWinMotion(json, 'itemBase', {
		x: [[0, 0], [.16, -8], [.35, 16], [.61, -12], [.92, 6], [1.2, -3], [1.5, 0]],
		y: [[0, 0], [.16, -6], [.40, 28], [.62, 19], [.83, 13], [1.08, -5], [1.23, 5], [1.5, 0]],
		rotate: [[0, 0], [.16, -7], [.38, 12], [.64, -9], [.91, 4], [1.18, -2], [1.5, 0]],
		scaleX: [[0, 1], [.16, .98], [.43, 1.12], [.74, 1.1], [1.08, 1.06], [1.5, 1]],
		scaleY: [[0, 1], [.16, .95], [.43, 1.13], [.74, 1.09], [1.08, .96], [1.5, 1]],
	});
	// The umbrella settles on 360 degrees, matching the setup orientation
	// without winding backwards through a complete turn on the last frame.
	setWinMotion(json, 'umbrella_pivot', {
		x: [[0, 0], [.27, -2], [.49, 10], [.7, 17], [.84, 12], [1.12, 0], [1.24, -1], [1.5, 0]],
		y: [[0, 0], [.29, -3], [.48, 58], [.71, 94], [.86, 74], [1.12, 1], [1.19, 6], [1.33, -.6], [1.5, 0]],
		rotate: [[0, 0], [.25, -18], [.34, -14], [.54, 108], [.75, 236], [.97, 327], [1.14, 362], [1.25, 356], [1.5, 360]],
	});
	smoothWinMotion(json, 'liquid_pivot', ['rotate']);
	smoothWinMotion(json, 'straw_pivot', ['rotate']);
}

function refineGarlic(json, textures) {
	scaleAmplitude(json, 'win', 0.59, ['cloveL_pivot', 'cloveR_pivot']);
	setWinMotion(json, 'itemBase', {
		y: [[0, 0], [.10, -11], [.34, 52], [.45, 40], [.64, -9], [.81, 18], [.99, -3], [1.16, 4], [1.5, 0]],
		rotate: [[0, 0], [.1, -4], [.34, 7], [.62, -6], [.84, 4], [1.11, -2], [1.5, 0]],
		scaleX: [[0, 1], [.10, 1.15], [.33, 1.03], [.62, 1.18], [.84, 1.02], [1.5, 1]],
		scaleY: [[0, 1], [.10, .85], [.33, 1.19], [.62, .87], [.84, 1.09], [1.5, 1]],
	});
	setWinMotion(json, 'sprout_pivot', {
		rotate: [[0, 0], [.19, -12], [.35, 20], [.51, -15], [.65, 10], [.8, -6], [.96, 3.5], [1.14, -1.4], [1.5, 0]],
	});
	textures.set('garlic_blink', readPart(polished, 'garlic_blink'));
	addRegion(json, { slot: 'subject', name: 'garlic_blink', width: 256, height: 256 });
	for (const [time, name] of [[0, 'garlic_body'], [.07, 'garlic_blink'], [.134, 'garlic_body'], [1.11, 'garlic_blink'], [1.184, 'garlic_body']]) {
		setAttachmentKey(json, 'win', 'subject', time, name);
	}
}

function refineWild(json, textures) {
	for (const bone of ['subject', 'laugh', 'bat.002', 'bat.004', 'bat.006']) removeBone(json, bone, 'delete');
	for (const bone of ['bat', 'bat.001', 'bat.003', 'bat.005']) smoothWinMotion(json, bone, ['x', 'y']);

	// Draw the original layers at their original coordinates with the chest
	// and neck as pivots. The existing flight and draw-order keys remain editable.
	addBone(json, { name: 'wildChest', parent: 'itemBase', y: -61, length: 41 });
	addBone(json, { name: 'wildHead', parent: 'wildChest', y: 41, length: 64 });
	addSlot(json, { name: 'wildCostume', bone: 'wildChest' });
	addSlot(json, { name: 'subject', bone: 'wildHead' });
	const parts = [
		['wildCostume', 'wild_body', 61],
		['subject', 'wild_head', 20],
		['subject', 'wild_head_blink', 20],
		['subject', 'wild_head_laugh', 20],
	];
	for (const [slot, name, y] of parts) {
		textures.set(name, readPart(polished, name));
		addRegion(json, { slot, name, y, width: 256, height: 256 });
	}
	const front = ['wildCostume', 'subject'];
	reorderSlots(json, [...front, ...json.slots.map((slot) => slot.name).filter((name) => !front.includes(name))]);
	setWinMotion(json, 'itemBase', {
		y: [[0, 0], [.17, -9], [.40, 42], [.67, 32], [.89, 36], [1.13, -5], [1.29, 7], [1.5, 0]],
		scaleX: [[0, 1], [.17, .96], [.41, 1.18], [.74, 1.12], [1.14, 1.08], [1.5, 1]],
		scaleY: [[0, 1], [.17, .9], [.41, 1.19], [.74, 1.13], [1.14, .95], [1.5, 1]],
	});
	setWinMotion(json, 'wildChest', {
		rotate: [[0, 0], [.19, -6], [.39, 9], [.56, -4], [.74, 6], [.9, -2], [1.15, 1.8], [1.5, 0]],
	});
	setWinMotion(json, 'wildHead', {
		rotate: [[0, 0], [.16, -11], [.31, 13], [.47, 2], [.62, 9], [.81, 3], [.98, 6], [1.19, -2], [1.5, 0]],
		y: [[0, 0], [.16, -3], [.31, 3], [.54, .3], [.68, 2.1], [.86, .4], [1.5, 0]],
	});
	for (const [time, name] of [[0, 'wild_head'], [.149, 'wild_head_blink'], [.228, 'wild_head'], [.33, 'wild_head_laugh'], [1.055, 'wild_head_blink'], [1.134, 'wild_head']]) {
		setAttachmentKey(json, 'win', 'subject', time, name);
	}
	setWinMotion(json, 'wildHead', { rotate: [[0, 0], [.24, -3.5], [.53, 3], [.78, -.8], [1, 0]] }, 'idle');
	for (const [time, name] of [[0, 'wild_head'], [.38, 'wild_head_blink'], [.49, 'wild_head']]) {
		setAttachmentKey(json, 'idle', 'subject', time, name);
	}
}

function refineScatter(json, textures) {
	removeBone(json, 'subject', 'delete');
	textures.set('scatter_wing', readPart(polished, 'wing_left_v1'));
	textures.set('scatter_moon', readPart(polished, 'moon_body_v1'));

	// These canvas-space placements match the game's original static badge.
	for (const [slot, bone, x, centerX, mirror] of [
		['leftWing', 'leftWingHinge', -12, -63, 1],
		['rightWing', 'rightWingHinge', 12, 63, -1],
	]) {
		addBone(json, { name: bone, parent: 'itemBase', x, y: 6, length: 52 });
		addSlot(json, { name: slot, bone });
		addRegion(json, { slot, name: 'scatter_wing', x: centerX - x, y: 10, width: 128, height: 128, scaleX: mirror });
	}
	addBone(json, { name: 'moonMedallion', parent: 'itemBase', y: 5, length: 48 });
	addSlot(json, { name: 'subject', bone: 'moonMedallion' });
	addRegion(json, { slot: 'subject', name: 'scatter_moon', width: 162, height: 190 });

	setWinMotion(json, 'itemBase', {
		y: [[0, 0], [.14, -10], [.46, 48], [.67, 41], [.86, 26], [1.12, -4], [1.3, 6], [1.5, 0]],
		rotate: [[0, 0], [.23, -6], [.57, 6], [.91, -3], [1.5, 0]],
		scaleX: [[0, 1], [.16, .97], [.48, 1.11], [1.5, 1]],
		scaleY: [[0, 1], [.16, .92], [.48, 1.13], [1.14, .95], [1.5, 1]],
	});
	setWinMotion(json, 'moonMedallion', {
		rotate: [[0, 0], [.18, -4], [.48, 5.5], [.75, -2], [1.04, 1.6], [1.5, 0]],
		scaleX: [[0, 1], [.29, .91], [.57, 1.055], [.83, .98], [1.5, 1]],
	});
	const winFlaps = [[0, 0], [.17, 26], [.40, -35], [.62, 18], [.82, -21], [1.03, 12], [1.24, -5], [1.5, 0]];
	const landFlaps = [[0, 0], [.10, 19], [.27, -13], [.44, 6], [.6, -2.5], [.75, 0]];
	const idleFlaps = [[0, 0], [.20, -6], [.42, 8], [.63, -3.5], [1, 0]];
	for (const [bone, direction, lag] of [['leftWingHinge', 1, 0], ['rightWingHinge', -1, .028]]) {
		const tracks = (keys) => ({ rotate: keys.map(([time, angle], i) => [
			i === 0 || i === keys.length - 1 ? time : time + lag, angle * direction,
		]) });
		setWinMotion(json, bone, tracks(winFlaps));
		setWinMotion(json, bone, tracks(landFlaps), 'land');
		setWinMotion(json, bone, tracks(idleFlaps), 'idle');
	}
	setWinMotion(json, 'itemBase', {
		y: [[0, 0], [.10, -8], [.25, 10], [.40, -3], [.55, 2], [.75, 0]],
		scaleX: [[0, 1], [.10, 1.045], [.25, .99], [.75, 1]],
		scaleY: [[0, 1], [.10, .935], [.25, 1.025], [.75, 1]],
	}, 'land');
	setWinMotion(json, 'itemBase', { y: [[0, 0], [.36, 6], [.64, 4], [1, 0]] }, 'idle');
}

// 2026-12-19 (user: even on a stop with no win, the symbols must move): every symbol gets its own landing, 0.6 s,
// played on every reel stop (Symbol.svelte). All of them share the drop: a squash on contact, a small rebound,
// settled by .6 - and then each does one thing of its own, much smaller than its win so the win still reads as
// the big moment. Every channel starts and ends at rest, so the baked static card takes over without a jump.
function landClip(json, id) {
	// 2026-12-19 round 2 (user: "I don't see any motion on a no-win stop"): the first version moved 7-9 rig units,
	// and the rig (256 units) is drawn at a 118 px cell, so that was ~4 px, played under the reel's own bounce. Now:
	// the impact squash rides the reel stop (0-.1 s), then each symbol does a clear little act of its own AFTER the
	// reel has settled - a hop of ~30 units (~14 px), tilt 6-8 deg, its parts moving 2-3x more than before. Still well
	// under the win (which leaves the cell). Starts and ends exactly on the rest pose, 0.7 s.
	const L = 'land';
	const T = .7;
	const body = (k = 1, tilt = 0) => setWinMotion(json, 'itemBase', {
		y: [[0, 0], [.06, -6 * k], [.13, 0], [.24, 30 * k], [.36, 0], [.42, -5 * k], [.5, 4 * k], [.59, -1 * k], [T, 0]],
		rotate: [[0, 0], [.13, 0], [.24, 7 * tilt], [.36, -2 * tilt], [.47, 3 * tilt], [.58, -1 * tilt], [T, 0]],
		scaleX: [[0, 1], [.06, 1 + .12 * k], [.13, 1 - .05 * k], [.24, 1 - .06 * k], [.36, 1 + .13 * k], [.43, 1 - .04 * k], [.52, 1 + .02 * k], [T, 1]],
		scaleY: [[0, 1], [.06, 1 - .14 * k], [.13, 1 + .07 * k], [.24, 1 + .09 * k], [.36, 1 - .15 * k], [.43, 1 + .05 * k], [.52, 1 - .02 * k], [T, 1]],
	}, L);
	if (id.startsWith('l')) {
		// the plate gives a smaller bounce; the letter itself pops off it and lands crooked, each letter its own way
		const n = Number(id[1]);
		const side = n % 2 ? 1 : -1;
		body(.45, side * .6);
		if (json.bones.some(bone => bone.name === 'glyphAct')) {
			const spin = 0; // no full turns on a landing: that is the win's job
			setWinMotion(json, 'glyphAct', {
				y: [[0, 0], [.12, 0], [.26, 34], [.4, 0], [.47, 6], [.55, 0], [T, 0]],
				x: [[0, 0], [.12, 0], [.26, 6 * side], [.4, 0], [T, 0]],
				rotate: [[0, 0], [.12, 0], ...(spin ? [[.4, spin], [T, spin]] : [[.26, 14 * side], [.4, -6 * side], [.5, 4 * side], [.6, -1.5 * side], [T, 0]])],
				scaleX: [[0, 1], [.12, 1], [.18, 1 - .1], [.26, 1 + .04], [.4, 1 + .16], [.47, 1 - .05], [.56, 1 + .02], [T, 1]],
				scaleY: [[0, 1], [.12, 1], [.18, 1 + .14], [.26, 1 + .05], [.4, 1 - .18], [.47, 1 + .06], [.56, 1 - .02], [T, 1]],
				...(n === 5 ? { shearX: [[0, 0], [.4, 0], [.46, 10], [.53, -7], [.6, 3], [T, 0]] } : {}),
			}, L);
		}
		return;
	}
	if (id === 'h1') {
		// the coffin: lands, then the lid pops open a crack and slams shut twice
		body(.8, .5);
		setWinMotion(json, 'lid_pivot', {
			rotate: [[0, 0], [.14, 0], [.24, -16], [.34, 1], [.42, -9], [.5, 1.5], [.58, 0], [T, 0]],
			shearY: [[0, 0], [.14, 0], [.24, 12], [.34, -1], [.42, 7], [.5, -1], [.58, 0], [T, 0]],
			y: [[0, 0], [.14, 0], [.24, 9], [.34, 0], [.42, 5], [.5, 0], [T, 0]],
		}, L);
	}
	if (id === 'h2') {
		// the goblet: a hop, the wine sloshes hard one way and back, the straw whips after it
		body(.9, -.7);
		setWinMotion(json, 'liquid_pivot', { rotate: [[0, 0], [.12, 0], [.24, -20], [.38, 22], [.5, -11], [.6, 4], [T, 0]] }, L);
		setWinMotion(json, 'straw_pivot', { rotate: [[0, 0], [.14, 0], [.28, -18], [.42, 17], [.54, -7], [.63, 2], [T, 0]] }, L);
	}
	if (id === 'h3') {
		// the garlic: the fattest squash, the sprout whips, a blink at the top of the hop
		body(1.15, .5);
		setWinMotion(json, 'sprout_pivot', { rotate: [[0, 0], [.1, 0], [.2, -26], [.32, 24], [.44, -12], [.55, 5], [T, 0]] }, L);
		setWinMotion(json, 'cloveL_pivot', { rotate: [[0, 0], [.12, -5], [.26, 4], [.4, -2], [T, 0]] }, L);
		setWinMotion(json, 'cloveR_pivot', { rotate: [[0, 0], [.12, 5], [.26, -4], [.4, 2], [T, 0]] }, L);
		for (const [time, name] of [[0, 'garlic_body'], [.2, 'garlic_blink'], [.3, 'garlic_body']]) setAttachmentKey(json, L, 'subject', time, name);
	}
	if (id === 'h4') {
		// the bat: shaken by the stop, it beats its wings three times and lifts off its perch a little
		body(.4, 0);
		setWinMotion(json, 'bat', {
			y: [[0, 0], [.1, -4], [.24, 22], [.38, 14], [.5, 18], [.62, 3], [T, 0]],
			rotate: [[0, 0], [.14, 6], [.3, -5], [.46, 3], [T, 0]],
		}, L);
		const flap = [[0, 0], [.06, -20], [.15, 34], [.25, -24], [.35, 32], [.45, -20], [.55, 18], [.63, -5], [T, 0]];
		setWinMotion(json, 'wingL_pivot', { rotate: flap }, L);
		setWinMotion(json, 'wingR_pivot', { rotate: flap.map(([t, a]) => [t === 0 || t === T ? t : t + .02, -.9 * a]) }, L);
	}
	if (id === 'w') {
		// the Count: startled by the stop - he jolts, snaps his head to look, blinks, and settles
		body(.75, 0);
		setWinMotion(json, 'wildChest', { rotate: [[0, 0], [.08, 5], [.24, -8], [.4, 3], [.55, -1], [T, 0]] }, L);
		setWinMotion(json, 'wildHead', {
			rotate: [[0, 0], [.1, 12], [.28, -14], [.44, 4], [.56, -1.5], [T, 0]],
			y: [[0, 0], [.08, -4], [.22, 6], [.4, 0], [T, 0]],
		}, L);
		for (const [time, name] of [[0, 'wild_head'], [.3, 'wild_head_blink'], [.4, 'wild_head']]) setAttachmentKey(json, L, 'subject', time, name);
	}
}

function setWinOpacity(json, slot, color, keys) {
	const win = json.animations.win;
	if (win.slots?.[slot]) delete win.slots[slot].rgba;
	const frames = smoothKeys(keys);
	for (const { time, value } of frames) {
		const alpha = Math.max(0, Math.min(255, Math.round(value))).toString(16).padStart(2, '0');
		setColorKey(json, 'win', slot, time, `${color}${alpha}`);
	}
	for (const { time, curve } of frames) {
		if (curve) setColorCurve(json, 'win', slot, time, curve);
	}
}

// Generate each effect with the editor's own tools, then place its keys at the
// action it belongs to. The separate slots and poses stay editable in Spine.
function addWinEffect(json, kind, start, end, { y = 0, follow, ...style }) {
	const layer = { ...newFxLayer(json, kind), anims: kind === 'backGlow' ? ['win', 'win_loop'] : ['win'], ...style };
	const length = duration(json, 'win');
	assert.ok(start >= 0 && start < end && end <= length + 0.0001, `Invalid ${kind} timing`);
	setFx(json, layer);
	const effect = `fx_${layer.id}`;
	const belongs = (name) => name === effect || name.startsWith(`${effect}_`);
	const win = json.animations.win;
	const mapTime = (t) => start + (end - start) * t / length;
	retime(json, 'win', mapTime, Object.keys(win.bones ?? {}).filter(belongs));

	for (const slot of Object.keys(win.slots).filter(belongs)) {
		const keys = colorKeys(json, 'win', slot).map(({ time, color }) => {
			const mapped = mapTime(time);
			const fade = Math.min(1, Math.max(0, (end - mapped) / 0.19));
			return { time: mapped, value: parseInt(color.slice(6), 16) * fade };
		});
		if (keys.at(-1).time < end - 0.0001) keys.push({ time: end, value: 0 });
		setWinOpacity(json, slot, layer.color, [{ time: 0, value: 0 }, ...keys]);
	}
	const anchor = json.bones.find((bone) => bone.name === effect);
	if (anchor && y) anchor.y = (anchor.y ?? 0) + y;
	if (follow) {
		for (const axis of ['x', 'y']) {
			const source = channel(json, 'win', follow, axis);
			setChannel(json, 'win', effect, axis, smoothKeys(Array.from({ length: 25 }, (_, i) => {
				const time = start + (end - start) * i / 24;
				return { time, value: valueAt(source, Math.max(0, time - 0.07), axis) * 0.9 };
			})));
		}
	}
}

function fadeFlyingBats(json) {
	for (const slot of json.slots) {
		if (!/^(?:wing[LR]|body)(?:\.\d+)?$/.test(slot.name)) continue;
		const keys = attachmentKeys(json, 'win', slot.name);
		const on = keys.find((key) => key.name);
		const off = keys.find((key) => on && key.time > on.time && !key.name);
		if (!on || !off) continue;
		setWinOpacity(json, slot.name, 'ffffff', [
			{ time: on.time, value: 0 },
			{ time: on.time + .06, value: 255 },
			{ time: off.time - .15, value: 255 },
			{ time: off.time, value: 0 },
		]);
	}
}

function placeBacklightsBehindArt(json) {
	// For multi-part symbols the editor's default placement directly behind
	// the main subject would still paint over the costume or wings underneath.
	const setup = json.slots.map((slot) => slot.name);
	const backlightNames = fxList(json).filter((layer) => !layer.front).map((layer) => `fx_${layer.id}`);
	const isBacklight = (name) => backlightNames.some((prefix) => name === prefix || name.startsWith(`${prefix}_`));
	const place = (order) => [
		...order.filter(isBacklight),
		...order.filter((name) => !isBacklight(name)),
	];
	const orderKeys = Object.keys(json.animations).flatMap((name) =>
		drawOrderKeys(json, name).map(({ time }) => ({ name, time, order: place(drawOrderAtTime(json, name, time)) })),
	);
	reorderSlots(json, place(setup));
	for (const { name, time, order } of orderKeys) setDrawOrderKey(json, name, time, order);
}

const performances = {
	// The lid opens before the ring and sparks, and the escaping bat carries the motion out.
	h1: { length: 1.62, effects: [
		['backGlow', .12, 1.35, { color: 'd686ef', strength: .97, size: 1.05, speed: .36 }],
		['ring', .48, 1.13, { color: 'ffd19b', strength: .68, size: .73, speed: .36 }],
		['motes', .53, 1.45, { color: 'ffcd94', strength: .98, size: .86, speed: .57, count: 6, spread: .82 }],
	] },
	// The drink catches amber light before the umbrella takes the brighter beat in the air.
	h2: { length: 1.68, effects: [
		['backGlow', .13, 1.46, { color: 'ff9877', strength: .87, size: 1.0, speed: .39, y: 28 }],
		['motes', .43, 1.42, { color: 'ffe1a7', strength: .93, size: .93, speed: .55, count: 7, spread: .86, y: 28 }],
		['flash', 1.12, 1.60, { color: 'ffca8d', strength: .25, speed: .44 }],
	] },
	// A spring from the body sends mint mist outward. The sprout follows as it settles.
	h3: { length: 1.58, effects: [
		['backGlow', .12, 1.37, { color: 'a2e9b8', strength: .86, size: .94, speed: .43 }],
		['smoke', .26, 1.39, { color: 'bbeace', strength: .92, size: .84, speed: .56, count: 5, spread: .78, y: -15 }],
	] },
	// Cool light follows the bank with a lag, then violet dust lingers behind it.
	h4: { length: 1.60, effects: [
		['backGlow', .08, 1.39, { color: 'af99ff', strength: 1.16, size: 1.02, speed: .48, follow: 'bat' }],
		['motes', .30, 1.44, { color: 'e2c4ff', strength: .92, size: .88, speed: .58, count: 6, spread: .9, follow: 'bat' }],
	] },
	// The Count laughs before releasing two staggered pairs of bats.
	w: { length: 1.72, effects: [
		['backGlow', .18, 1.49, { color: 'b35cff', strength: 1.03, size: 1.17, speed: .41 }],
		['rays', .40, 1.52, { color: 'db9dff', strength: .76, size: .94, speed: .57 }],
		['ring', .52, 1.28, { color: 'ffb5d7', strength: .46, size: .81, speed: .36 }],
	] },
	// The moon rises into an icy halo, then sends a warm ring through it.
	s: { length: 1.72, effects: [
		['backGlow', .10, 1.48, { color: 'a4dfff', strength: .91, size: .96, speed: .39, anims: ['win', 'win_loop', 'land'] }],
		['rays', .32, 1.55, { color: 'b7eaff', strength: .72, size: .93, speed: .56 }],
		['ring', .58, 1.40, { color: 'ffda9b', strength: .74, size: .82, speed: .40 }],
	] },
};

const glyphColors = { l1: 'f1ce87', l2: 'd8c6fa', l3: 'f3b391', l4: 'd5da9d', l5: 'fae1b8' };
for (const [id, color] of Object.entries(glyphColors)) {
	performances[id] = { length: 1.5, effects: [
		['backGlow', .17, 1.21, { color, strength: .56, size: .77, speed: .4 }],
		['flash', .34, .88, { color, strength: .5, speed: .42 }],
	] };
}

for (const [id, { length, effects }] of Object.entries(performances)) {
	const pilot = join(root, 'design/spine-pilot', id);
	const images = join(pilot, 'images');
	const regionArt = (region) => readPart(existsSync(join(polished, region + '.png')) ? polished : images, region);
	const json = JSON.parse(readFileSync(join(pilot, `${id}.json`), 'utf8'));
	const textures = new Map();
	for (const layer of fxList(json)) removeFx(json, layer.id);
	if (id.startsWith('l')) refineGlyph(json, id);
	if (id === 'h1') refineCoffin(json);
	if (id === 'h2') refineGoblet(json);
	if (id === 'h3') refineGarlic(json, textures);
	if (id === 'h4') refineBat(json);
	if (id === 'w') refineWild(json, textures);
	if (id === 's') refineScatter(json, textures);
	else landClip(json, id);
	const sourceLength = duration(json, 'win');
	if (length !== sourceLength) retime(json, 'win', (time) => time * length / sourceLength);
	if (id === 'h1' || id === 'w') fadeFlyingBats(json);
	for (const effect of effects) addWinEffect(json, ...effect);
	if (id === 'w' || id === 's') placeBacklightsBehindArt(json);
	for (const { path, kind, from } of fxTextures(json)) {
		textures.set(path, from ? whiteSilhouette(textures.get(from) ?? regionArt(from)) : effectImage(kind));
	}
	for (const skin of json.skins) {
		for (const attachments of Object.values(skin.attachments)) {
			for (const [name, attachment] of Object.entries(attachments)) {
				const region = attachment.path ?? name;
				if (!textures.has(region)) textures.set(region, regionArt(region));
			}
		}
	}
	const layout = layoutAtlas([...textures].map(([path, { width, height }]) => ({
		path, w: width, h: height, ow: width, oh: height, left: 0, top: 0,
	})));
	const pages = layout.pages.map((_, index) => `${id}${index || ''}.png`);
	const atlas = atlasText(layout, pages);
	const skeleton = to42(json, { version42: '4.2.74' });
	const data = new kit.SkeletonJson(new kit.AtlasAttachmentLoader(new kit.TextureAtlas(atlas))).readSkeletonData(skeleton);
	assert.ok(Math.abs((data.findAnimation('win')?.duration ?? 0) - length) < 0.001, `Unexpected win duration for ${id}`);
	if (id === 's') assert.equal(data.findAnimation('land')?.duration, 0.75, 'Scatter landing duration');
	else assert.ok(Math.abs((data.findAnimation('land')?.duration ?? 0) - 0.7) < 0.001, `${id} landing duration`);
	if (id === 'w' || id === 's') assert.equal(data.findAnimation('idle')?.duration, 1, `${id} idle duration`);

	const destination = join(runtime, id);
	mkdirSync(destination, { recursive: true });
	writeFileSync(join(destination, `${id}.json`), JSON.stringify(skeleton));
	writeFileSync(join(destination, `${id}.atlas`), atlas);
	layout.pages.forEach(({ w, h }, index) => {
		const page = new PNG({ width: w, height: h });
		for (const part of layout.placed.filter((item) => item.page === index)) {
			PNG.bitblt(textures.get(part.path), page, 0, 0, part.w, part.h, part.x, part.y);
		}
		write(join(destination, pages[index]), page);
	});
	console.log(`${id.toUpperCase()}: ${textures.size} regions, ${Object.keys(skeleton.animations).length} animations`);
}

write(join(root, 'static/assets/sprites/fangBackground/haze.png'), effectImage('fx_smoke'));

// 12-12: the three-beat whole-card win on top of every rig (design/fang_win_beats.mjs)
await import("./fang_win_beats.mjs");
