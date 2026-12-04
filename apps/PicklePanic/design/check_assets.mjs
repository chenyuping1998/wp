// Every asset path in src/game/assets.ts must exist in the build output.
// A missing one 404s at load time and — because the preloader waits on the
// whole batch — can leave the game stuck on the loading screen.
// Usage: node design/check_assets.mjs
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const source = fs.readFileSync(path.join(appRoot, 'src/game/assets.ts'), 'utf8');

let missing = 0;
let checked = 0;
let badTypes = 0;

// HTML rule/buy surfaces also load media directly, outside the Pixi registry.
// A converted file must not leave a literal stale filename in one of them.
const srcRoot = path.join(appRoot, 'src');
const scan = (dir) => fs.readdirSync(dir, {withFileTypes:true}).flatMap(e =>
	e.isDirectory() ? scan(path.join(dir,e.name)) : /\.(svelte|ts)$/.test(e.name) ? [path.join(dir,e.name)] : []);
for (const file of scan(srcRoot)) {
	if (file.endsWith('assets.ts')) continue;
	const text = fs.readFileSync(file,'utf8');
	for (const m of text.matchAll(/(?:\/|['"])([\w-]+\.(?:png|webp))(?=['"`])/g)) {
		const png = path.join(appRoot,'static/assets/pickle',m[1]);
		const original = path.join(appRoot,'design/delivery_originals_1126/assets/pickle',m[1]);
		if (!fs.existsSync(png) && fs.existsSync(original)) {
			console.log(`  !! stale HTML asset: ${path.relative(appRoot,file)} -> ${m[1]}`);
			missing++;
		}
	}
}

// Every `type:` must be one of pixi-svelte's RawType values. An unknown one is
// not a build error — assets.ts is a plain object literal and vite does not
// type-check — so the asset simply never loads, and the first component to ask
// for its texture throws inside an effect. Svelte 5 aborts the whole effect
// flush at that point, so the symptom is the GAME FREEZING rather than one
// missing picture.
//
// This is here because 'spritesheet' was written for 'spriteSheet' and cost a
// hang mid-free-game that looked like an animation deadlock.
const RAW_TYPES = ['spine', 'sprite', 'sprites', 'spriteSheet', 'font', 'audio'];
for (const m of source.matchAll(/type:\s*['"`]([^'"`]+)['"`]/g)) {
	if (RAW_TYPES.includes(m[1])) continue;
	console.log(`  !! unknown asset type: '${m[1]}'  (expected one of ${RAW_TYPES.join(', ')})`);
	badTypes++;
}

// new URL('../../assets/…', import.meta.url) is resolved at RUNTIME against the
// served bundle URL (_app/immutable/…), so it lands on /assets/… — i.e. static/.
// It is not a build-time import, which is exactly why a typo here fails as a
// silent 404 instead of breaking the build.
for (const m of source.matchAll(/new URL\(\s*['"`]([^'"`]+)['"`]\s*,\s*import\.meta\.url/g)) {
	checked++;
	const rel = m[1].replace(/^(?:\.\.\/)+/, '');
	if (fs.existsSync(path.join(appRoot, 'static', rel))) continue;
	console.log(`  !! missing: ${m[1]}  →  static/${rel}`);
	missing++;
}

for (const m of source.matchAll(/src:\s*['"`](\/[^'"`\s]+)['"`]/g)) {
	checked++;
	if (fs.existsSync(path.join(appRoot, 'static', m[1].replace(/^\//, '')))) continue;
	console.log(`  !! missing (static): ${m[1]}`);
	missing++;
}

// Drawn digit glyphs: InkNumber.svelte draws every glyph at height = fontSize
// against the width in v8Digits.ts, so each PNG must be exactly <width> x 256.
// A 512x512 delivery renders at half size (the FS counter's "9 / 10" on
// 2026-10-06). Fix with design/normalize_v8_digits.py.
const digitTable = path.join(appRoot, 'src/game/v8Digits.ts');
if (fs.existsSync(digitTable)) {
	const table = fs.readFileSync(digitTable, 'utf8');
	for (const m of table.matchAll(/"key": "v8Digit([a-z]+)(\d+)",\s*"width": (\d+)/g)) {
		const file = path.join(appRoot, 'static/assets/sprites/sushiV8', `digit_${m[1]}_${m[2]}.png`);
		if (!fs.existsSync(file)) continue;
		const png = fs.readFileSync(file);
		const w = png.readUInt32BE(16);
		const h = png.readUInt32BE(20);
		if (w === Number(m[3]) && h === 256) continue;
		console.log(`  !! digit glyph digit_${m[1]}_${m[2]}.png is ${w}x${h}, table expects ${m[3]}x256`);
		missing++;
	}
}

console.log(
	missing === 0
		? `OK: all ${checked} asset paths resolve`
		: `${missing} of ${checked} asset path(s) missing`,
);
if (badTypes > 0) console.log(`${badTypes} asset(s) declare an unknown type`);
process.exit(missing === 0 && badTypes === 0 ? 0 : 1);
