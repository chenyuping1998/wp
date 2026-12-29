#!/usr/bin/env node
/**
 * pixi-svelte adds a child to its parent when it MOUNTS (context.svelte.ts addToParent), so a sprite inside an `{#if}`
 * that comes true later goes on TOP of every sibling written after it. A layer that comes and goes needs its own
 * `<Container>`, which is there from the start and keeps the place.
 *
 *   node design/check_layer_order.mjs            every canvas component
 *   node design/check_layer_order.mjs --self-test   proves the check can fail
 *
 * Reported: a block that may mount late, with a later sibling that draws. `order-ok: reason` in the block's comment or on
 * the line above excuses one.
 */
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { parse } from 'svelte/compiler';

const ROOT = path.resolve(import.meta.dirname, '../src/components');
const SILENT = new Set(['EnableSound', 'EnableHotkey', 'EnableGameActor', 'EnablePixiExtension', 'ResumeBet', 'Sound', 'Rectangle isMask', 'OnHotkey', 'OnPressFullScreen', 'Modals']);

const lineOf = (source, at) => source.slice(0, at).split('\n').length;
/** a component of ours whose outermost node comes and goes is as late as the block itself */
const lateRoots = new Map();
const isLateRoot = (name) => {
	if (lateRoots.has(name)) return lateRoots.get(name);
	lateRoots.set(name, false);
	const file = path.join(ROOT, `${name}.svelte`);
	if (existsSync(file)) {
		const nodes = parse(readFileSync(file, 'utf8'), { modern: true }).fragment.nodes;
		lateRoots.set(name, nodes.some((n) => n.type === 'IfBlock' || n.type === 'EachBlock' || n.type === 'KeyBlock' || (n.type === 'Component' && isLateRoot(n.name))));
	}
	return lateRoots.get(name);
};

const problemsIn = (source, name) => {
	const ast = parse(source, { modern: true });
	const out = [];
	const draws = (node) => {
		if (node.type === 'Component') return !SILENT.has(node.name) && !(node.name === 'Rectangle' && node.attributes.some((a) => a.name === 'isMask'));
		return ['IfBlock', 'EachBlock', 'KeyBlock', 'AwaitBlock', 'RenderTag'].includes(node.type);
	};
	const walk = (fragment, inHtml) => {
		if (!fragment?.nodes) return;
		const nodes = fragment.nodes.filter((n) => n.type !== 'Text' || n.data?.trim());
		nodes.forEach((node, i) => {
			const html = inHtml || node.type === 'RegularElement';
			if (!html && ((node.type === 'Component' && !SILENT.has(node.name) && isLateRoot(node.name)) || node.type === 'IfBlock' || node.type === 'KeyBlock' || (node.type === 'EachBlock' && !/^\s*(\[|\{|Array\(|[A-Z_]+ )/.test(source.slice(node.expression.start, node.expression.end))))) {
				const later = nodes.slice(i + 1).find((n) => n.type !== 'Comment' && n.type !== 'SnippetBlock' && n.type !== 'ConstTag' && draws(n));
				const above = source.slice(0, node.start).trimEnd().split('\n').at(-1);
				if (later && !/order-ok:/.test(above)) out.push(Object.assign(new String(`${name}:${lineOf(source, node.start)} ${node.name ?? node.type} may mount late, over ${later.name ?? later.type} (line ${lineOf(source, later.start)})`), { start: node.start, end: node.end, file: name }));
			}
			for (const key of ['fragment', 'consequent', 'alternate', 'body', 'fallback', 'pending', 'then', 'catch']) if (node[key]) walk(node[key], html);
		});
	};
	walk(ast.fragment, false);
	return out;
};

if (process.argv.includes('--self-test')) {
	const bad = `<script>let a = $state(false)</script>{#if a}<Sprite key="glow" />{/if}<Sprite key="plate" />`;
	const good = `<script>let a = $state(false)</script><Container>{#if a}<Sprite key="glow" />{/if}</Container><Sprite key="plate" />`;
	const [b, g] = [problemsIn(bad, 'bad'), problemsIn(good, 'good')];
	console.log('must report:', b.map(String), '\nmust pass  :', g.map(String));
	process.exit(b.length === 1 && g.length === 0 ? 0 : 1);
}

if (process.argv.includes('--wrap')) {
	// one-off helper: puts a Container round everything reported in the named files
	for (const f of process.argv.slice(process.argv.indexOf('--wrap') + 1)) {
		for (;;) {
			const source = readFileSync(path.join(ROOT, f), 'utf8');
			const [first] = problemsIn(source, f);
			if (!first) break;
			const indent = source.slice(0, first.start).split('\n').at(-1);
			const block = source.slice(first.start, first.end).split('\n').map((l, i) => (i && l ? `\t${l}` : l)).join('\n');
			writeFileSync(path.join(ROOT, f), `${source.slice(0, first.start)}<Container>\n${indent}\t${block}\n${indent}</Container>${source.slice(first.end)}`);
		}
	}
	process.exit(0);
}

const files = readdirSync(ROOT).filter((f) => f.endsWith('.svelte'));
const found = files.flatMap((f) => {
	const source = readFileSync(path.join(ROOT, f), 'utf8');
	return /from '(pixi-svelte|components-layout)'|<BoardContainer/.test(source) ? problemsIn(source, f) : [];
});
console.log(found.length ? found.join('\n') : `PASS  ${files.length} components: nothing that mounts late sits over a layer written after it`);
process.exit(found.length ? 1 : 0);
