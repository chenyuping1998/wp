// iPhone 12 memory budget (2026-12-22; Engine review 12-18: crashed during Free Spins). Each thing that fixed it is
// held here, so a regression fails the build instead of a phone:
//   1. renderer capped at 2x (game/renderBudget.ts), imported in Game.svelte before anything from pixi;
//   2. only the picked hero's body sheets are loaded (HeroBodySheets.svelte), never through the asset registry;
//   3. unloading them must not kill the renderer: the BindGroup guard in renderBudget.ts, run here on real pixi;
//   4. decoded art (width x height x 4 however small the file) stays under a budget just above today's figure:
//      measured on build/, so it runs last; everything resident at once = all art minus the two heroes that are not picked.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (f) => fs.readFileSync(path.join(app, f), 'utf8');
const fail = (msg) => {
	console.error(`FAIL check_memory_budget: ${msg}`);
	process.exit(1);
};
const RESIDENT_BUDGET_MB = 150;
const MAX_SIDE = 2560;

// 1
const budget = read('src/game/renderBudget.ts');
if (!/^setMaxResolution\(2\);/m.test(budget)) fail('renderBudget.ts no longer caps the renderer at 2x');
const game = read('src/components/Game.svelte');
const iBudget = game.indexOf("import '../game/renderBudget'");
const iFirst = game.search(/^\s*import (?!'\.\.\/game\/renderBudget')/m);
if (iBudget < 0 || iBudget > iFirst) fail('Game.svelte must import game/renderBudget first');
const dist = fs.readFileSync(path.join(app, '../../packages/pixi-svelte/dist/components/InitialiseApplication.svelte'), 'utf8');
if (!dist.includes('getRenderResolution(')) fail('pixi-svelte dist does not apply the resolution cap (rebuild dist)');

// 2
if (!/PIXI\.Assets\.unload\(src\)/.test(read('src/components/HeroBodySheets.svelte'))) fail('HeroBodySheets.svelte no longer unloads the other heroes');
const assets = read('src/game/assets.ts');
const cut = assets.indexOf('export const HERO_BODY_SHEETS');
if (cut < 0) fail('HERO_BODY_SHEETS is gone from assets.ts');
const body = [...assets.slice(cut).matchAll(/castbig\/((knight|mage|archer)_\w+)\.json/g)];
const registry = assets.slice(0, cut) + read('src/game/assetsBounty.ts');
for (const [, name] of body) if (registry.includes(`castbig/${name}.json`)) fail(`${name} is also in the asset registry: it would stay in memory for all three heroes`);

// 3
const pixi = path.dirname(createRequire(path.join(app, 'package.json')).resolve('pixi.js'));
const load = (f) => import(pathToFileURL(path.join(pixi, 'rendering/renderers', f)).href);
const { BindGroup } = await load('gpu/shader/BindGroup.mjs');
const { TextureSource } = await load('shared/texture/sources/TextureSource.mjs');
const freeThenCollect = () => {
	const make = () => new TextureSource({ resource: { width: 4, height: 4 }, width: 4, height: 4 });
	const [gone, kept] = [make(), make()];
	new BindGroup({ 0: gone, 1: gone.style, 2: kept, 3: kept.style });
	gone.destroy();
	kept.unload(); // what TextureGC does to an idle texture
};
const guard = budget.match(/_updateKey = function \(this: BindGroupInternals\) (\{[\s\S]*?\n\});/);
if (!guard) fail('renderBudget.ts lost the BindGroup guard: a hero change can freeze the game');
BindGroup.prototype._updateKey = new Function(guard[1].slice(1, -1).replace(': number[]', ''));
try {
	freeThenCollect();
} catch (error) {
	fail(`the BindGroup guard does not hold: ${error.message}`);
}

// 4
const dims = (file) => {
	const b = fs.readFileSync(file);
	if (b.readUInt32BE(0) === 0x89504e47) return [b.readUInt32BE(16), b.readUInt32BE(20)];
	if (b.toString('ascii', 0, 4) === 'RIFF' && b.toString('ascii', 8, 12) === 'WEBP') {
		const kind = b.toString('ascii', 12, 16);
		if (kind === 'VP8X') return [1 + b.readUIntLE(24, 3), 1 + b.readUIntLE(27, 3)];
		if (kind === 'VP8L') {
			const v = b.readUInt32LE(21);
			return [1 + (v & 0x3fff), 1 + ((v >> 14) & 0x3fff)];
		}
		if (kind === 'VP8 ') return [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff];
	}
	if (b[0] === 0xff && b[1] === 0xd8)
		for (let i = 2; i < b.length; i += 2 + b.readUInt16BE(i + 2))
			if (b[i + 1] >= 0xc0 && b[i + 1] <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(b[i + 1])) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
	return fail(`cannot read image size: ${file}`);
};
const hero = { knight: 0, mage: 0, archer: 0 };
const bodyOf = new Map(body.map(([, name, who]) => [name, who]));
let common = 0;
const walk = (dir) => {
	for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
		const p = path.join(dir, e.name);
		if (e.isDirectory()) walk(p);
		else if (/\.(png|jpe?g|webp)$/i.test(e.name)) {
			const [w, h] = dims(p);
			if (Math.max(w, h) > MAX_SIDE) fail(`${path.relative(app, p)} is ${w}x${h}, over ${MAX_SIDE} px`);
			const who = path.basename(dir) === 'castbig' ? bodyOf.get(path.parse(e.name).name) : undefined;
			if (who) hero[who] += w * h * 4;
			else common += w * h * 4;
		}
	}
};
// the packed build, not static/: prune_build drops leftovers and pack_pixel_1x shrinks the pixel art
walk(path.join(app, 'build/assets'));
if (Object.values(hero).some((v) => !v)) fail('a hero has no body sheets on disk');
const mb = (common + Math.max(...Object.values(hero))) / 2 ** 20;
if (mb > RESIDENT_BUDGET_MB) fail(`art in memory decodes to ${mb.toFixed(0)} MB, over the ${RESIDENT_BUDGET_MB} MB budget`);
console.log(`OK check_memory_budget: 2x cap, one hero's sheets, BindGroup guard holds, art ${mb.toFixed(0)} MB decoded (budget ${RESIDENT_BUDGET_MB})`);
