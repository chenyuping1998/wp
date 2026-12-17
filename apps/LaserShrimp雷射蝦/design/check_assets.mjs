// Every asset path in src/game/assets.ts must exist under static/.
// assets.ts names files two ways: art('file') → static/assets/game-art/file,
// and assetBase + '/assets/…' → static/assets/…. Both are checked, and a run
// that finds no paths at all fails, so a changed pattern cannot pass silently.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const source = fs.readFileSync(path.join(appRoot, 'src/game/assets.ts'), 'utf8');
const files = [
	...[...source.matchAll(/\bart\(\s*'([^']+)'/g)].map((m) => `static/assets/game-art/${m[1]}`),
	...[...source.matchAll(/assetBase \+ '(\/assets\/[^']+)'/g)].map((m) => `static${m[1]}`),
];
const missing = files.filter((file) => !fs.existsSync(path.join(appRoot, file)));
if (!files.length) {
	console.error('check_assets: no asset paths found in src/game/assets.ts — has the pattern changed?');
	process.exit(1);
}
if (missing.length) {
	for (const file of missing) console.error('  missing', file);
	process.exit(1);
}
console.log(`OK: all ${files.length} asset paths resolve`);
