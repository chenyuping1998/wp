// Guard for the 12-29 reel fixes (new-games/tan-lines/qa/1229-smooth): exit 1 when one of them is gone.
//   1. ReelStrip mounts only the cells near the window, keyed by the cell's id, and draws the cards past both ends;
//   2. createAlchemyReel exchanges the strip and its position in one synchronous step, and a settled board keeps its ids;
//   4. every mesh that changes its grid is batched at every size: pixi 8.8.1 throws and stops drawing otherwise (qa/1229-smooth/crash.mjs);
//   3. SymbolWrap culls on a tile's edges, not its centre (bare rows at the start of a spin).
import { readFileSync } from 'node:fs';
const read = (p) => readFileSync(new URL('../src/' + p, import.meta.url), 'utf8').replace(/\/\*[\s\S]*?\*\/|<!--[\s\S]*?-->/g, '').replace(/\/\/.*$/gm, '');
const want = [
	['components/BoardBase.svelte', 'the board draws its reels with ReelStrip', /<ReelStrip\s/],
	['components/ReelStrip.svelte', 'cells keyed by id', /\{#each\s+inView\s+as\s+reelSymbol\s+\(reelSymbol\.id\)\}/],
	['components/ReelStrip.svelte', 'only the cells near the window', /symbols\.slice\(first,\s*last \+ 1\)/],
	['components/ReelStrip.svelte', 'the cards past both ends', /low && reelState\.above[\s\S]*high && reelState\.below/],
	['game/createAlchemyReel.svelte.ts', 'strip and position in one step', /const addPadding[\s\S]*?reelY\.set\(topY, \{ duration: 0 \}\)[\s\S]*?return topY/],
	['game/createAlchemyReel.svelte.ts', 'a settled board keeps its ids', /symbol\.id = reelState\.symbols\[index\]\.id/],
	['components/SymbolWrap.svelte', 'edge cull', /props\.y > -SYMBOL_SIZE[\s\S]*!parked\(props\.y\)/],
	['game/drawnMesh.ts', "the cast's drawing keeps one way of drawing (black screen)", /geometry\.batchMode = 'batch'/],
	['game/drawnMesh.ts', 'a change of its mesh rebuilds the draw list', /this\.geometry = geo;\s*const group = this\.parentRenderGroup;\s*if \(group\) group\.structureDidChange = true;/],
	['components/WarpSprite.svelte', "a symbol's drawing keeps one way of drawing (black screen)", /geometry\.batchMode = 'batch'/],
];
const gone = want.filter(([file, , re]) => !re.test(read(file)));
for (const [file, what] of gone) console.log(`  !! ${file}: ${what} is gone`);
if (gone.length) { console.log('reel smoothness guard FAILED (qa/1229-smooth)'); process.exit(1); }
console.log('OK: visible cells only, kept through strip exchanges, no bare rows (reel smoothness guard)');
