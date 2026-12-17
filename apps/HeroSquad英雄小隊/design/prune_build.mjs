// Hero Squad 2026-12-11: after `vite build`, drop the inherited art the game never loads from the upload.
// static/ still carries Hairpin Heat's and Loot Knight's folders (about 30 MB the code no longer references);
// the files stay in static/, only build/ loses them. A file is kept when the built JS / CSS / HTML names its
// path, or a kept JSON / atlas names it (sprite sheets' meta.image, pages, Spine atlases). Only build/assets/
// sprites and build/assets/cast43 are pruned (audio and _app are left alone; fonts and favicon.svg added 12-12).
// node design/prune_build.mjs [--dry]
import { readFileSync, readdirSync, statSync, unlinkSync, rmdirSync, existsSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const build = path.join(app, 'build');
const dry = process.argv.includes('--dry');
const PRUNE = ['assets/sprites', 'assets/cast43', 'fonts'];
// root files static/ carries from older games (12-12: favicon.svg; app.html links heroSquad/symbols/H1.png)
const PRUNE_FILES = ['favicon.svg'];

const walk = (dir) =>
	readdirSync(dir).flatMap((n) => {
		const p = path.join(dir, n);
		return statSync(p).isDirectory() ? walk(p) : [p];
	});
const rel = (p) => path.relative(build, p).split(path.sep).join('/');

if (!existsSync(path.join(build, 'index.html'))) {
	console.error('prune_build: no build/index.html (run vite build first)');
	process.exit(1);
}

// the code's text: every path it can load is a literal in here (assets registries use literal new URL paths)
const code = walk(build)
	.filter((p) => /\.(js|css|html)$/.test(p) && !rel(p).startsWith('assets/'))
	.map((p) => readFileSync(p, 'utf8'))
	.join('\n');

const candidates = [
	...PRUNE.flatMap((d) => (existsSync(path.join(build, d)) ? walk(path.join(build, d)) : [])),
	...PRUNE_FILES.map((f) => path.join(build, f)).filter((p) => existsSync(p)),
].filter((p) => !p.endsWith('.txt')); // font licences (Saira-OFL.txt) ship with the fonts
const keep = new Set();
const queue = [];
const mark = (p) => {
	if (!keep.has(p)) {
		keep.add(p);
		queue.push(p);
	}
};
for (const p of candidates) {
	const r = rel(p);
	// built code names it from the app root ('assets/sprites/...'), percent-encoded or not
	if (code.includes(r) || code.includes(encodeURI(r))) mark(p);
}
// a kept JSON / atlas keeps whatever sibling files it names (sheet image, Spine pages, multipacks)
while (queue.length) {
	const p = queue.pop();
	if (!/\.(json|atlas)$/.test(p)) continue;
	const text = readFileSync(p, 'utf8');
	const dir = path.dirname(p);
	for (const m of text.matchAll(/["\s]([^"\s:]+\.(?:png|webp|jpg|json|atlas|skel))["\s]/g)) {
		const q = path.resolve(dir, m[1]);
		if (existsSync(q) && candidates.includes(q)) mark(q);
	}
}

let bytes = 0;
let files = 0;
for (const p of candidates) {
	if (keep.has(p)) continue;
	bytes += statSync(p).size;
	files++;
	if (!dry) unlinkSync(p);
}
// 12-12: sheet JSON keeps a production note (meta.source) that names the brief it came from, some of them
// another game's; the game never reads it, so the uploaded copies drop it
let notes = 0;
if (!dry)
	for (const p of keep) {
		if (!p.endsWith('.json')) continue;
		const doc = JSON.parse(readFileSync(p, 'utf8'));
		if (doc && typeof doc === 'object' && doc.meta && typeof doc.meta === 'object' && 'source' in doc.meta) {
			delete doc.meta.source;
			writeFileSync(p, JSON.stringify(doc));
			notes++;
		}
	}
// empty folders go too
if (!dry) {
	const prune = (dir) => {
		for (const n of readdirSync(dir)) {
			const p = path.join(dir, n);
			if (statSync(p).isDirectory()) prune(p);
		}
		if (readdirSync(dir).length === 0) rmdirSync(dir);
	};
	for (const d of PRUNE) if (existsSync(path.join(build, d))) prune(path.join(build, d));
}
console.log(`prune_build${dry ? ' (dry)' : ''}: kept ${keep.size} files, ${dry ? 'would drop' : 'dropped'} ${files} (${(bytes / 1e6).toFixed(1)} MB), ${notes} sheet notes dropped`);
