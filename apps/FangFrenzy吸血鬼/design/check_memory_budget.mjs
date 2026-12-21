// iPhone 12 memory budget (2026-12-19 self-review).
//
// Engine plays every game on an iPhone 12 (iOS Safari, devicePixelRatio 3) through a
// whole bought Free Spins round; iOS kills a tab that outgrows its memory. Three of
// our games were sent back for it (GoBananinja on load, TanukiTally, FjordSaga in FG).
// What fed it, each held here so a regression fails the build instead of a phone:
//
//   1. the renderer at the phone's full 3x — capped at 2 by game/renderBudget.ts,
//      imported at the top of Game.svelte before anything from pixi-svelte;
//   2. full-scene filters with MSAA — Game.svelte's background blur is antialias 'off';
//   3. decoded art: every image costs width x height x 4 bytes however small the file,
//      and pixi-svelte's AssetsLoader loads EVERY entry of assets.ts before the game
//      starts (preload: false only means "second batch", not "on demand"). So the
//      total over all of assets.ts is held to a budget set just above today's figure.
//      Dead entries (fallback win sheets, unmounted Mummy ambience) were removed
//      2026-12-19: 644 MB -> about 502 MB.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (f) => fs.readFileSync(path.join(app, f), 'utf8');
const fail = (msg) => {
	console.error(`FAIL check_memory_budget: ${msg}`);
	process.exit(1);
};

const TOTAL_BUDGET_MB = 510;
const HANDHELD_BUDGET_MB = 200;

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
const dist = fs.readFileSync(
	path.join(app, '../../packages/pixi-svelte/dist/components/InitialiseApplication.svelte'),
	'utf8',
);
if (!dist.includes('getRenderResolution(')) fail('pixi-svelte dist does not apply the resolution cap (rebuild dist)');

// 2. no antialiased full-scene filter
for (const m of game.matchAll(/new BlurFilter\(\{[^}]*\}\)/g))
	if (!/antialias:\s*'off'/.test(m[0])) fail(`Game.svelte scene filter must be antialias 'off': ${m[0]}`);

// 3. decoded art over everything AssetsLoader will load
const assetsSrc = read('src/game/assets.ts');
const urls = [...assetsSrc.matchAll(/'\.\.\/\.\.\/assets\/([^']+)'/g)].map((m) => m[1]);
let bytes = 0;
const seen = new Set();
const add = (file) => {
	if (seen.has(file)) return;
	seen.add(file);
	const [w, h] = dims(file);
	bytes += w * h * 4;
};
for (const u of urls) {
	const file = path.join(app, 'static/assets', u);
	if (!fs.existsSync(file)) fail(`assets.ts points at a missing file: ${u}`);
	if (/\.(png|webp|jpe?g)$/i.test(u)) add(file);
	else if (u.endsWith('.atlas'))
		for (const line of fs.readFileSync(file, 'utf8').split(/\r?\n/)) {
			const t = line.trim();
			if (/\.(png|webp|jpe?g)$/i.test(t)) add(path.join(path.dirname(file), t));
		}
}
const mb = bytes / 2 ** 20;
if (mb > TOTAL_BUDGET_MB)
	fail(`decoded art ${mb.toFixed(0)} MB > budget ${TOTAL_BUDGET_MB} MB (every assets.ts entry is loaded at start)`);

// 4. phones and tablets (2026-12-19 review: iPhone 12 crashed changing the bet, opening
//    Game Info, mid-play). They load the half-size set from design/build_lite_textures.py.
if (!/export default liteForHandhelds\(/.test(assetsSrc)) fail('assets.ts must be wrapped in liteForHandhelds(...)');
const liteSrc = read('src/game/liteTextureMap.ts');
const lite = JSON.parse(liteSrc.slice(liteSrc.indexOf('{'), liteSrc.lastIndexOf('}') + 1));
let liteBytes = 0;
const liteSeen = new Set();
const addLite = (file) => {
	if (liteSeen.has(file)) return;
	liteSeen.add(file);
	const [w, h] = dims(file);
	liteBytes += w * h * 4;
};
const fresh = (srcFile, liteFile) => {
	if (!fs.existsSync(liteFile)) fail(`missing phone texture ${path.relative(app, liteFile)} (run design/build_lite_textures.py)`);
	if (fs.statSync(liteFile).mtimeMs < fs.statSync(srcFile).mtimeMs)
		fail(`${path.relative(app, liteFile)} is older than its source (re-run design/build_lite_textures.py)`);
};
for (const u of urls) {
	const file = path.join(app, 'static/assets', u);
	const to = lite[u];
	if (/\.(png|webp|jpe?g)$/i.test(u)) {
		if (to) {
			fresh(file, path.join(app, 'static/assets', to));
			addLite(path.join(app, 'static/assets', to));
		} else addLite(file);
	} else if (u.endsWith('.atlas')) {
		const atlas = to ? path.join(app, 'static/assets', to) : file;
		for (const line of fs.readFileSync(atlas, 'utf8').split(/\r?\n/)) {
			const t = line.trim();
			if (!/\.(png|webp|jpe?g)$/i.test(t)) continue;
			const page = path.join(path.dirname(file), t);
			if (to && t.includes('@')) {
				const stem = path.join(path.dirname(file), t.replace(/@[\d.]+x\.webp$/, ''));
				const orig = ['.png', '.webp', '.jpg', '.jpeg'].map((e) => stem + e).find((f) => fs.existsSync(f));
				if (!orig) fail(`no source page for ${t}`);
				fresh(orig, page);
			}
			addLite(page);
		}
	}
}
const liteMb = liteBytes / 2 ** 20;
if (liteMb > HANDHELD_BUDGET_MB)
	fail(`phone decoded art ${liteMb.toFixed(0)} MB > budget ${HANDHELD_BUDGET_MB} MB`);
console.log(
	`OK check_memory_budget: cap 2x, scene blur antialias off, decoded art desktop ${mb.toFixed(0)} MB / ${TOTAL_BUDGET_MB}, phones ${liteMb.toFixed(0)} MB / ${HANDHELD_BUDGET_MB}`,
);
