// Guard for the spin-start hitch fix (ported 12-13 from Hairpin Heat review-1211, new-games/hairpin-heat/qa/
// review-1211/jank/): BoardBase's UNKEYED symbol list handed every cell on screen to another list slot at each strip
// exchange of a spin, so the symbol subtrees were torn down and mounted again for cells that did not move. The fix
// has three parts and all must stay:
//   1. BoardBase keys the list by the cell's id:  {#each reel.reelState.symbols as reelSymbol (reelSymbol.id)}
//   2. stateGame passes keepCellsMounted: true to createReelForSpinning
//   3. this game's own reel copy (src/game/reelForSpinning.svelte.ts, forked from packages/utils-slots) honours keepCellsMounted: strip + position in one step, fresh
//      ids for a stopped board (renewKeysAtRest)
// A template port or a "tidy-up" that drops any of them brings the hitch back without any test noticing. Exit 1 if so.
import { readFileSync } from 'node:fs';

const strip = (s) => s.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '').replace(/<!--[\s\S]*?-->/g, '');
const fail = [];
const board = strip(readFileSync(new URL('../src/components/BoardBase.svelte', import.meta.url), 'utf8'));
if (!/\{#each\s+reel\.reelState\.symbols\s+as\s+reelSymbol\s+\(\s*reelSymbol\.id\s*\)\s*\}/.test(board))
	fail.push('BoardBase.svelte: the reel symbol list is not keyed by (reelSymbol.id)');
const game = strip(readFileSync(new URL('../src/game/stateGame.svelte.ts', import.meta.url), 'utf8'));
if (!/keepCellsMounted:\s*true/.test(game)) fail.push('stateGame.svelte.ts: createReelForSpinning without keepCellsMounted: true');
const reel = strip(readFileSync(new URL('../src/game/reelForSpinning.svelte.ts', import.meta.url), 'utf8'));
for (const [name, re] of [
	['renewKeysAtRest (defined and called)', /const renewKeysAtRest\s*=[\s\S]*renewKeysAtRest\(\)/],
	['addPadding placing the strip in the same step', /if \(keepCellsMounted\) reelY\.set\(topY, \{ duration: 0 \}\)/],
])
	if (!re.test(reel)) fail.push(`src/game/reelForSpinning.svelte.ts: ${name} is gone (the keyed list needs it)`);

if (fail.length) {
	for (const f of fail) console.log('  !! ' + f);
	console.log('spin-start hitch guard FAILED (see new-games/hairpin-heat/qa/review-1211/)');
	process.exit(1);
}
console.log('OK: board list keyed by id, cells kept mounted through strip exchanges (spin-start hitch guard)');
