/**
 * Draw order of what is mounted late.
 *
 * A pixi-svelte node goes to the END of its parent when it mounts, wherever it stands in the template. So a block that
 * can open later ({#if}, {#each}, {#key}) and has drawn siblings after it in the template comes out on top of them.
 * 12-25: a cell that had held the dashing knight or a scatter (neither has a card) got its next symbol's card over the
 * symbol, and stood there as an empty cell after the free games. What helps: a <Container> round the block, or a node
 * that is always there and only hidden.
 *
 * Lists every such block, and every use of a component whose outermost node is one, that is not in ALLOWED. An entry
 * there says why the order cannot go wrong, or does not matter.
 *   node design/check_late_mount.mjs [--src <another src/components folder, over this one>]
 */
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const { parse } = createRequire(path.join(root, 'package.json'))('svelte/compiler');
const over = process.argv.includes('--src') ? process.argv[process.argv.indexOf('--src') + 1] : '';

/** file -> [start of the block, why it may stay] */
const ALLOWED = {
	'Anticipations.svelte': [['{#if teasing}', 'sounds only, nothing drawn']],
	'FxBurst.svelte': [['{#if t < FLASH_MS', 'there from the start']],
	'Game.svelte': [
		['<EnableGameActor', 'nothing drawn'],
		['<Board', 'never hidden: nobody sends boardHide'],
		['<Anticipations', 'nothing of its outermost block is drawn'],
		['<EntryReveal', 'there from the start'],
		['<Win', 'meant to be over everything'],
		['<FreeSpinIntro', 'meant to be over everything'],
		['<FreeSpinOutro', 'meant to be over everything; the transition comes after it'],
		['{#if stateReplay.waiting}', 'HTML'],
	],
	'LoadingScreen.svelte': [
		["<FadeContainer show={loadingType === 'start'}>", 'there from the start'],
		["<FadeContainer show={loadingType === 'start' && ", 'gone before the transition after it starts'],
		['{#if boss}', 'the two figures stand at opposite edges'],
		['{#if !context.stateApp.loaded}', 'there from the start'],
	],
	'PixelFigure.svelte': [['{#each fxPlays', 'dust at the feet, the trail at the blade: they do not meet']],
	'PressToContinue.svelte': [['{#if props.showLabel', 'fixed where it is used']],
	'ReelSymbol.svelte': [['{#if shadowWindow}', 'a mask, not drawn']],
	'SlashMeter.svelte': [
		['{#each Array.from({ length: STEP }', 'always ten'],
		['{#if fireLine > 0}', 'starts when the panel after it has gone'],
	],
	'TransitionAnimation.svelte': [['{#each [-1, 1]', 'always two']],
	'SymbolWinAnim.svelte': [['<SymbolArt', 'normal or overlay, fixed where it is used']],
	'Win.svelte': [
		['{#if boardShow}', 'over before the screen after it opens'],
		['{#if levelFlash > 0}', 'a flash over everything'],
	],
};

const BLOCKS = new Set(['IfBlock', 'EachBlock', 'KeyBlock', 'AwaitBlock']);
const inner = (node) =>
	node.type === 'IfBlock' ? [node.consequent, node.alternate].filter(Boolean)
	: node.type === 'EachBlock' ? [node.body, node.fallback].filter(Boolean)
	: node.type === 'AwaitBlock' ? [node.pending, node.then, node.catch].filter(Boolean)
	: [node.fragment].filter(Boolean);
/** does this node put something on the stage (a component; a block that holds one)? */
const draws = (node) =>
	node.type === 'Component' || node.type === 'SvelteComponent' || node.type === 'RenderTag' ||
	(BLOCKS.has(node.type) && inner(node).some((f) => f.nodes.some(draws)));

// (styles may be SCSS, which this parser does not read)
const tree = (source) => parse(source.replace(/<style[\s\S]*?<\/style>/g, ''), { modern: true }).fragment;
// this game's components, and under them the shared ones it uses (pixi-svelte's own are plain nodes)
const trees = {};
const packages = path.resolve(root, '../../packages');
for (const pack of ['components-pixi', 'components-layout', 'components-shared', 'components-ui-pixi']) {
	const dir = path.join(packages, pack, 'src/components');
	if (existsSync(dir)) for (const f of readdirSync(dir)) if (f.endsWith('.svelte')) trees[f] = tree(readFileSync(path.join(dir, f), 'utf8'));
}
const sources = {};
for (const dir of [path.join(root, 'src/components'), over].filter(Boolean))
	for (const f of readdirSync(dir)) if (f.endsWith('.svelte')) sources[f] = readFileSync(path.join(dir, f), 'utf8');
for (const [f, source] of Object.entries(sources)) trees[f] = tree(source);

/** a block, or a component whose outermost node is one: using it is the same as writing the block */
const late = (node, seen = []) => {
	if (BLOCKS.has(node.type)) return draws(node);
	const file = `${node.name}.svelte`;
	if (node.type !== 'Component' || !trees[file] || seen.includes(file)) return false;
	return trees[file].nodes.some((n) => late(n, [...seen, file]));
};

const open = [];
const used = new Set();
let blocks = 0;
for (const file of Object.keys(sources).sort()) {
	const source = sources[file];
	const visit = (fragment, parent) => {
		const nodes = fragment.nodes.filter((n) => n.type !== 'Text' && n.type !== 'Comment');
		const sorted = parent?.attributes?.some((a) => a.name === 'sortableChildren');
		nodes.forEach((node, i) => {
			if (late(node) && !sorted && nodes.slice(i + 1).some(draws)) {
				blocks++;
				const text = source.slice(node.start, node.start + 60).replace(/\s+/g, ' ');
				const reason = (ALLOWED[file] ?? []).find(([start]) => text.startsWith(start));
				if (reason) used.add(reason);
				else open.push(`${file}:${source.slice(0, node.start).split('\n').length}  ${text}`);
			}
			if (BLOCKS.has(node.type)) inner(node).forEach((f) => visit(f, parent));
			else if (node.fragment) visit(node.fragment, node);
		});
	};
	visit(trees[file], null);
}
// an entry that matches nothing is out of date
if (!over) for (const [file, entries] of Object.entries(ALLOWED)) for (const e of entries) if (!used.has(e)) open.push(`${file}  ALLOWED entry matches nothing: ${e[0]}`);
for (const line of open) console.log(line);
console.log(open.length ? `FAIL ${open.length}` : `PASS ${blocks} blocks that may open later, each with its reason`);
process.exit(open.length ? 1 : 0);
