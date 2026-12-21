// iPhone 12 memory budget (2026-12-19).
//
// Engine review 2026-12-18: "the game repeatedly crashed during Free Spins rounds"
// on an iPhone 12 — iOS kills a tab that outgrows its memory. What fed it, each
// held here so a regression fails the build instead of a phone:
//
//   1. the renderer at the phone's full 3x — capped at 2 by game/renderBudget.ts,
//      imported at the top of Game.svelte before anything from pixi-svelte;
//   2. the base and FG backdrops both held in FG — SceneLife.svelte unloads a
//      scene's textures when it unmounts;
//   3. backdrop layers exported as 1024² canvases around small objects —
//      design/crop_scene_layers.py cuts them to content (re-run after a re-export);
//   4. decoded art: every image costs width x height x 4 bytes however small the
//      file is. The total of everything under static/assets is held to a budget
//      set just above today's figure.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (f) => fs.readFileSync(path.join(app, f), 'utf8');
const fail = (msg) => {
	console.error(`FAIL check_memory_budget: ${msg}`);
	process.exit(1);
};

const TOTAL_BUDGET_MB = 445;
const LAYER_FILL = 0.9; // a backdrop layer's padded content must fill this much of its canvas

const dims = (file) => {
	const b = fs.readFileSync(file);
	if (b.readUInt32BE(0) === 0x89504e47) return [b.readUInt32BE(16), b.readUInt32BE(20)];
	if (b[0] === 0xff && b[1] === 0xd8) {
		for (let i = 2; i < b.length; ) {
			const marker = b[i + 1];
			const len = b.readUInt16BE(i + 2);
			if (marker >= 0xc0 && marker <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(marker))
				return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
			i += 2 + len;
		}
	}
	if (b.toString('ascii', 0, 4) === 'RIFF' && b.toString('ascii', 8, 12) === 'WEBP') {
		const kind = b.toString('ascii', 12, 16);
		if (kind === 'VP8X') return [1 + b.readUIntLE(24, 3), 1 + b.readUIntLE(27, 3)];
		if (kind === 'VP8L') {
			const v = b.readUInt32LE(21);
			return [1 + (v & 0x3fff), 1 + ((v >> 14) & 0x3fff)];
		}
		if (kind === 'VP8 ') return [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff];
	}
	fail(`cannot read image size: ${file}`);
};

// 1. resolution cap, imported ahead of the App
const budget = read('src/game/renderBudget.ts');
if (!/setMaxResolution\(2\)/.test(budget)) fail('renderBudget.ts no longer caps the renderer at 2x');
const game = read('src/components/Game.svelte');
const iBudget = game.indexOf("import '../game/renderBudget'");
const iPixi = game.indexOf("from 'pixi-svelte'");
const iFonts = game.indexOf("from '../game/fonts'");
if (iBudget < 0 || (iPixi >= 0 && iBudget > iPixi) || (iFonts >= 0 && iBudget > iFonts))
	fail('Game.svelte must import game/renderBudget first, before pixi-svelte');
const dist = fs.readFileSync(path.join(app, '../../packages/pixi-svelte/dist/components/InitialiseApplication.svelte'), 'utf8');
if (!dist.includes('getRenderResolution(')) fail('pixi-svelte dist does not apply the resolution cap (rebuild dist)');

// 2. a scene unloads what it loaded
const life = read('src/components/SceneLife.svelte');
if (!/release\(held\)/.test(life)) fail('SceneLife.svelte no longer releases its scene textures on unmount');
const st = read('src/game/sceneTextures.ts');
if (!/RELEASE_MS\s*=\s*[1-9]\d{3}/.test(st) || !/holds\.has\(url\)/.test(st))
	fail('sceneTextures.ts must unload only after a delay with no holder (an immediate unload black-screened the open)');

// 3. backdrop layers cropped to content (alpha needs decoding: the crop script owns that test;
//    here a layer still on a raw export canvas size is caught by its size alone)
for (const scene of ['mg', 'fg']) {
	const meta = JSON.parse(read(`static/assets/artBriefMotion/${scene}/scene.json`));
	for (const m of meta.meshes) {
		if (!m.image.endsWith('.png') || m.repeat || /wall_shield_\d|aurora_\d/.test(m.image)) continue;
		const [w, h] = dims(path.join(app, 'static/assets/artBriefMotion', scene, m.image));
		const us = m.uv.filter((_, i) => i % 2 === 0);
		// an uncropped layer still maps its quad exactly onto 0..1
		if ((w === 1024 && (h === 1024 || h === 1280)) && Math.min(...us) === 0 && Math.max(...us) === 1)
			fail(`${scene}/${m.image} is an uncropped ${w}x${h} export canvas: run python design/crop_scene_layers.py`);
	}
}

// 4. decoded size of all art
let bytes = 0;
let count = 0;
const walk = (dir) => {
	for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
		const p = path.join(dir, e.name);
		if (e.isDirectory()) walk(p);
		else if (/\.(png|jpe?g|webp)$/i.test(e.name)) {
			const [w, h] = dims(p);
			bytes += w * h * 4;
			count++;
		}
	}
};
walk(path.join(app, 'static/assets'));
const mb = bytes / 2 ** 20;
if (mb > TOTAL_BUDGET_MB) fail(`art decodes to ${mb.toFixed(0)} MB, over the ${TOTAL_BUDGET_MB} MB budget`);
console.log(
	`OK check_memory_budget: renderer capped at 2x, scenes unload on exit, layers cropped, art ${mb.toFixed(0)} MB decoded (${count} images, budget ${TOTAL_BUDGET_MB})`,
);
