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
	// Keep the stone tile fixed and the glyph front-facing, even at the top of its lift.
	removeBone(json, 'bat', 'delete');
	delete win.attachments;
	delete win.drawOrder;
	win.bones = {};
	const tilt = Number(id[1]) % 2 ? -1 : 1;
	setWinMotion(json, 'itemBase', {
		y: [[0, 0], [.14, -5], [.39, 31], [.58, 27], [.94, -4], [1.13, 7], [1.5, 0]],
		rotate: [[0, 0], [.14, 2 * tilt], [.4, -8 * tilt], [.65, -3.5 * tilt], [.97, 3 * tilt], [1.5, 0]],
		scaleX: [[0, 1], [.14, 1.04], [.39, 1.14], [.62, 1.08], [.97, 1.04], [1.5, 1]],
		scaleY: [[0, 1], [.14, .94], [.39, 1.16], [.62, 1.08], [.97, .94], [1.15, 1.03], [1.5, 1]],
	});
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
