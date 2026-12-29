// Every sprite key the game names must be in the asset registry.
//
// Pixi draws NOTHING for a key that is not loaded (it logs once and moves on),
// and the build stays green — stake-submission-rules trap 1. The old gate only
// read literal key="..." attributes; this game draws almost everything with a
// dynamic key (SYMBOL_KEY, UPPER_KEY, `ypWinTier${n}` ...), so this reads every
// 'tt...' / 'yp...' string literal in src/ (the source's prefix and this game's, 2026-12-06) and every
// template-literal family, and checks
// each against src/game/assets.ts.
// Usage: node design/check_sprite_keys.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const registry = fs.readFileSync(path.join(appRoot, 'src/game/assets.ts'), 'utf8');
const keys = new Set([...registry.matchAll(/^\t(\w+):\s*\{\s*type:/gm)].map((m) => m[1]));
const scan = (dir) =>
	fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
		e.isDirectory() ? scan(path.join(dir, e.name)) : /\.(svelte|ts)$/.test(e.name) ? [path.join(dir, e.name)] : [],
	);
let problems = 0;
let checked = 0;
for (const file of scan(path.join(appRoot, 'src'))) {
	if (file.endsWith(path.join('game', 'assets.ts'))) continue;
	const text = fs.readFileSync(file, 'utf8');
	for (const m of text.matchAll(/['"`]((?:tt|yp)[A-Z][A-Za-z0-9]*)['"`]/g)) {
		checked++;
		if (keys.has(m[1])) continue;
		console.log(`  !! ${path.relative(appRoot, file)}: sprite key '${m[1]}' is not in assets.ts`);
		problems++;
	}
	// `ttWinTier${...}`-style families: every member the code can produce must exist
	for (const m of text.matchAll(/`((?:tt|yp)[A-Z][A-Za-z]*)\$\{/g)) {
		const family = [...keys].filter((k) => k.startsWith(m[1]));
		checked++;
		if (family.length === 0) {
			console.log(`  !! ${path.relative(appRoot, file)}: no asset starts with '${m[1]}'`);
			problems++;
		}
	}
	// a literal <Sprite key="..."> that is not a registered key is an inherited name that
	// draws nothing (UiSprite keys are uiTheme.sprites slots, checked above)
	for (const m of text.matchAll(/<Sprite\b[^>]*?\bkey="([A-Za-z][A-Za-z0-9_]*)"/gs)) {
		checked++;
		if (keys.has(m[1])) continue;
		console.log(`  !! ${path.relative(appRoot, file)}: key="${m[1]}" is not in assets.ts`);
		problems++;
	}
}
for (const tier of [2, 3, 4, 5]) if (!keys.has(`ypWinTier${tier}`)) (problems++, console.log(`  !! ypWinTier${tier} missing`));
console.log(problems ? `${problems} sprite key problem(s)` : `OK: ${checked} sprite key references, all in assets.ts (${keys.size} keys)`);
process.exit(problems ? 1 : 0);
