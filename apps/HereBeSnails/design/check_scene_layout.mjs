#!/usr/bin/env node
/**
 * Gate: what stands and flies in the margins (src/game/sceneLayout.ts) at every window shape and in every scene. Its whole
 * reach, not only its resting place, stays on the page and off the clock, the logo, the plates, the lead, the beasts, the
 * board and the bar; and every page of an ordinary window has something that moves.
 *
 *   node design/check_scene_layout.mjs [--report]
 */
import { registerHooks } from 'node:module';
import path from 'node:path';

registerHooks({
	resolve: (specifier, context, next) => {
		try {
			return next(specifier, context);
		} catch (error) {
			if (!specifier.startsWith('.')) throw error;
			return next(`${specifier}.ts`, context);
		}
	},
});
const src = path.resolve(import.meta.dirname, '../src');
const { pageLayout } = await import(path.join(src, 'game/marginLayout.ts'));
const { actorsOf, reachOf, takenBy } = await import(path.join(src, 'game/sceneLayout.ts'));
const { barBoost, featureBarLeft } = await import(path.join(src, 'components/ui/mummyBarGeometry.ts'));

const SIZES = [
	[1920, 1080], [1440, 900], [1280, 720], [1366, 768], [1024, 768], [1180, 820], [1112, 834], [2560, 1080], [3440, 1440], [1000, 452], [932, 430], [844, 390], [740, 360], [667, 375], [400, 225],
	[390, 844], [430, 932], [412, 915], [393, 852], [360, 740], [360, 640], [375, 667], [320, 568], [768, 1024], [820, 1180], [600, 960],
];
/** the plates fill the whole strip here: only the specks of light are left */
const FULL = new Set(['600x960 headcount']);
const problems = [];
for (const [width, height] of SIZES) for (const scene of ['mg', 'headcount', 'gilt']) {
	const canvas = { width, height };
	const wide = width >= height;
	const [boxW, boxH] = width / height > 1.3 ? [1920, 1080] : wide ? [1920, 1920] : [1080, 1920];
	const boost = barBoost(canvas);
	const page = pageLayout(canvas, scene, boost);
	const barLeft = featureBarLeft(canvas, { width: boxW, height: boxH, scale: Math.min(width / boxW, height / boxH) });
	const actors = actorsOf({ scene, page, canvas, barLeft });
	const barTop = wide ? height - 180 * Math.min(width / 1920, height / 1080) * boost : height;
	const taken = { ...takenBy(page), ...(wide ? { bar: { x: scene === 'mg' ? 0 : barLeft, y: barTop, width, height: height - barTop } } : {}) };
	const where = `${width}x${height} ${scene}`;
	for (const actor of actors) {
		const reach = reachOf(actor);
		const name = actor.keys[0].replace('maPiece_', '');
		// a vine hangs in from over the edge; the page's foot may cut a hair of what stands on it
		if (reach.x < -1 || reach.x + reach.width > width + 1 || (reach.y < -1 && actor.ay) || reach.y + reach.height > height + 1) problems.push(`${where}: ${name} leaves the page`);
		for (const [thing, box] of Object.entries(taken)) {
			// ivy grows from behind the frame: the frame is drawn over it
			if (thing === 'frame' && actor.tucked) continue;
			const w = Math.min(reach.x + reach.width, box.x + box.width) - Math.max(reach.x, box.x);
			const h = Math.min(reach.y + reach.height, box.y + box.height) - Math.max(reach.y, box.y);
			if (w > 1 && h > 1) problems.push(`${where}: ${name} reaches ${w.toFixed(0)}x${h.toFixed(0)} px into the ${thing}`);
		}
	}
	const moving = actors.filter((actor) => actor.kind !== 'still');
	if (Math.min(width, height) >= 320 && !moving.length && !FULL.has(where)) problems.push(`${where}: nothing moves in the margins`);
	if (process.argv.includes('--report')) console.log(`${where.padEnd(22)} ${actors.map((actor) => `${actor.keys[0].replace('maPiece_', '')} ${actor.h.toFixed(0)}`).join(', ')}`);
}
if (problems.length) {
	console.error(`check_scene_layout: ${problems.length} problem(s)\n  ${problems.slice(0, 40).join('\n  ')}`);
	process.exit(1);
}
console.log(`OK: ${SIZES.length} window sizes, three scenes each: the margins' own life touches nothing`);
