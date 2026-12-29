// Guard for the spin-start hitch fix (review-1211, qa/review-1211/jank/): the ~100 ms frame as the reels reach full
// speed was BoardBase's UNKEYED symbol list handing every cell on screen to another list slot at each strip exchange,
// so 50-55 symbol subtrees were torn down and mounted again in one frame. The fix has two halves and both must stay:
//   1. BoardBase keys the list by the cell's id:  {#each reel.reelState.symbols as reelSymbol (reelSymbol.id)}
//   2. createBountyReel does the exchange and the new strip position in one synchronous step (addPadding) and gives a
//      stopped board fresh ids when it starts moving (renewKeysAtRest).
// A template port or a "tidy-up" that drops either brings the hitch back without any test noticing. Exit 1 if so.
import { readFileSync } from 'node:fs';

const fail = [];
const board = readFileSync(new URL('../src/components/BoardBase.svelte', import.meta.url), 'utf8');
if (!/\{#each\s+reel\.reelState\.symbols\s+as\s+reelSymbol\s+\(\s*reelSymbol\.id\s*\)\s*\}/.test(board))
	fail.push('BoardBase.svelte: the reel symbol list is not keyed by (reelSymbol.id)');
const reel = readFileSync(new URL('../src/game/createBountyReel.svelte.ts', import.meta.url), 'utf8');
const code = reel.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, ''); // the names also appear in comments
for (const [name, re] of [
	['renewKeysAtRest (defined and called)', /const renewKeysAtRest\s*=[\s\S]*renewKeysAtRest\(\)/],
	['addPadding', /const addPadding\s*=/],
])
	if (!re.test(code)) fail.push(`createBountyReel.svelte.ts: ${name} is gone (the keyed list needs it)`);

if (fail.length) {
	for (const f of fail) console.log('  !! ' + f);
	console.log('spin-start hitch guard FAILED (see qa/review-1211/jank/)');
	process.exit(1);
}
console.log('OK: board list keyed by id, strip exchange in one step (spin-start hitch guard)');
