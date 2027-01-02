// 2026-12-27: nothing of the games this app was copied from may ship. Every file in static/ must be asked for by the
// game (src/game/assets.ts, its phone copies, Spine atlas pages, sheet images, the audio pack, app.html), every asset
// entry must have a user, and no player-facing text may name an older theme. --list prints the files, for clearing out.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), at = (...p) => path.join(root, ...p);
const read = (p) => fs.readFileSync(at(p), 'utf8');
const walk = (d) => fs.readdirSync(at(d), { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(`${d}/${e.name}`) : [`${d}/${e.name}`]));
const problems = [], need = new Set();
const src = walk('src').filter((f) => /\.(svelte|ts)$/.test(f)), assets = read('src/game/assets.ts'), lite = read('src/game/liteTextureMap.ts');
const add = (rel) => {
	const f = `static/${rel}`;
	if (need.has(f)) return;
	need.add(f);
	if (!fs.existsSync(at(f))) return problems.push(`missing: ${f}`);
	const dir = path.posix.dirname(rel);
	if (f.endsWith('.atlas')) for (const [, page] of read(f).matchAll(/^([^\r\n:]+\.(?:png|webp))\s*$/gm)) add(`${dir}/${page}`);
	if (f.endsWith('.json')) { const img = JSON.parse(read(f)).meta?.image; if (img) add(`${dir}/${img}`); }
};
for (const [, u] of assets.matchAll(/'\.\.\/\.\.\/(assets\/[^']+)'/g)) add(u);
for (const [, u] of lite.matchAll(/: "([^"]+)"/g)) add(`assets/${u}`);
for (const [, u] of lite.matchAll(/"([^"]+)":/g)) if (!need.has(`static/assets/${u}`)) problems.push(`phone copy of an unused picture: ${u}`);
for (const [, u] of read('src/app.html').matchAll(/%sveltekit\.assets%\/([^"')]+)/g)) add(u);
for (const f of walk('static/fonts')) if (f.endsWith('-OFL.txt') && [...need].some((n) => n.startsWith(f.replace('-OFL.txt', '')))) need.add(f);
for (const f of walk('static')) if (!need.has(f) && !f.startsWith('static/assets/audio/valkiss/')) problems.push(`never used: ${f}`); // audio: check_audio.mjs
const text = src.filter((f) => !/assets\.ts$|liteTextureMap\.ts$/.test(f)).map(read).join('\n');
for (const [, k] of assets.matchAll(/^[ \t]*([A-Za-z]\w*)[ \t]*:[ \t]*\{\s*type/gm)) if (!/^fangWin(H[1-4]|L[1-5]|W|S)$/.test(k) && !new RegExp(`\\b${k}\\b`).test(text) && !(/\d$/.test(k) && text.includes('`' + k.replace(/\d+$/, '') + '${'))) problems.push(`asset entry without a user: ${k}`); // fangWinX: FangSymbolWin builds the key
// words a player could read: quoted strings with a space in them, and markup text
const old = /\b(midnight|bloom|vampires?|dracula|castle|greenhouse|potions?|vines?|moonlight|moths?|garlic|coffin|mummy|pharaoh|bananas?|jungle|fang)\b/i;
for (const f of src) {
	const body = read(f).replace(/<style[\s\S]*?<\/style>|\/\*[\s\S]*?\*\/|<!--[\s\S]*?-->|(^|[\s;{(,])\/\/[^\n]*/g, ' ');
	for (const [, , s] of body.matchAll(/(['"`])((?:(?!\1)[^\\\n]|\\.)*)\1/g)) if (/[a-z] [a-z]/i.test(s) && old.test(s) && !/[{};=<>]|^[\w -]+$/.test(s.replace(/[.,!?']/g, ''))) problems.push(`old theme in text: ${f}: ${s.slice(0, 80)}`);
	for (const [, s] of body.matchAll(/>([^<>{}=;]{3,})</g)) if (old.test(s)) problems.push(`old theme in text: ${f}: ${s.trim().slice(0, 80)}`);
}
if (process.argv.includes('--list')) { for (const p of problems) if (p.startsWith('never used: ')) console.log(p.slice(12)); process.exit(0); }
if (problems.length) { console.log(problems.slice(0, 40).join('\n')); console.log(`check_leftovers: ${problems.length} problem(s)`); process.exit(1); }
console.log(`check_leftovers: ${need.size} files, all used; no text from an older game`);
