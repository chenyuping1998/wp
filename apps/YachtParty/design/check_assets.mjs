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

// HTML rule/buy surfaces also load art directly from static/assets/yacht (art('ypX') /
// assets/yacht/ypX.png), outside the Pixi registry: every such file must exist. (The source's
// static/assets/tunnel folder is gone since 12-06; a reference to it fails the path check below.)
const srcRoot = path.join(appRoot, 'src');
const scan = (dir) => fs.readdirSync(dir, {withFileTypes:true}).flatMap(e =>
	e.isDirectory() ? scan(path.join(dir,e.name)) : /\.svelte$/.test(e.name) ? [path.join(dir,e.name)] : []);
for (const file of scan(srcRoot)) {
	const text = fs.readFileSync(file,'utf8');
	for (const [dir, pre] of [['yacht', 'yp']]) {
		if (!text.includes(`assets/${dir}`)) continue;
		for (const m of text.matchAll(new RegExp(`art\\(\\s*'(${pre}[A-Za-z0-9]+)'\\s*\\)|['"](${pre}[A-Z][A-Za-z0-9]*)['"]`, 'g'))) {
			const key = m[1] ?? m[2];
			checked++;
			if (fs.existsSync(path.join(appRoot, `static/assets/${dir}`, `${key}.png`))) continue;
			console.log(`  !! missing HTML art: ${path.relative(appRoot,file)} -> static/assets/${dir}/${key}.png`);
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

console.log(
	missing === 0
		? `OK: all ${checked} asset paths resolve`
		: `${missing} of ${checked} asset path(s) missing`,
);
if (badTypes > 0) console.log(`${badTypes} asset(s) declare an unknown type`);
process.exit(missing === 0 && badTypes === 0 ? 0 : 1);
