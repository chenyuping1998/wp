<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { Graphics } from 'pixi.js';
	import { Container, Graphics as Drawing, Rectangle, Sprite } from 'pixi-svelte';

	import { easeInOut, easeOut, overshoot } from '../game/animate';
	import { SHEET_ART } from '../game/artMetrics';
	import { foldLight, INK_DEEP, SHEET } from '../game/palette';
	import { FLAT } from '../game/showTiming';
	import { getContext } from '../game/context';
	import type { WinLevelAlias } from '../game/winLevelMap';
	import type { TitlePlates } from '../game/winTitle';
	import NineSlice from './NineSlice.svelte';

	/**
	 * The page behind a big win: the first page of the instructions, unfolded. Over the crease the printed cabinet, under it
	 * clean paper for the title and the amount, down to the green band at its foot (all of that is in the pictures: design/slots/win_sheet.py).
	 * It opens once; every title after that changes what is printed:
	 *
	 *   BIG     the picture is upside down
	 *   SUPER   the right way up, and one section is missing
	 *   MEGA    all of it, and the table under it is another colour: it goes out over the first one from under the sheet, fold by fold, as the
	 *           paper does after it
	 *   EPIC    the sheet goes on unfolding past the edges of the page, and so does the cabinet. On the way to
	 *           MAX WIN the pages go by, faster and faster, and stop dead with the amount. Beyond the sheet there is only paper:
	 *           no print but the cabinet, no band
	 */
	const props: { place: TitlePlates; alias: WinLevelAlias; t: number; since: number; /** seconds a fold takes; all that are left go at once */ fold: number; together: boolean; /** how many pages of the endless print have gone by */ pages: number; /** how many folds of MEGA WIN's table lie, and a share of the next one */ laid: number; /** what comes down behind the sheet: the folds beside it go over that too */ behind: Snippet; /** ... and in front of it, clear of the title and the amount: once the page is all paper there is no edge to go behind */ before: Snippet } = $props();
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const scale = $derived(Math.max(canvas.width / 1920, canvas.height / 1080));

	const STEP: Record<WinLevelAlias, number> = { zero: 0, big: 0, superwin: 1, mega: 2, epic: 3, max: 4 };
	const step = $derived(STEP[props.alias]);
	const paper = $derived(props.place.paper);
	const print = $derived(props.place.print);
	const half = $derived(paper.height / 2);
	const land = overshoot(1.3);

	/** seconds: the lower half comes in, the upper one turns up over it */
	const flat = $derived(props.fold * FLAT);
	const OPEN = 0.36;
	const lower = $derived(easeOut(Math.min(1, props.t / (flat * OPEN))));
	const upper = $derived(land(Math.min(1, Math.max(0, (props.t - flat * OPEN) / (flat * (1 - OPEN))))));
	/** the turn of the picture, its last piece: the title comes down as it lies flat */
	const u = $derived(easeInOut(Math.min(1, props.since / flat)));
	const turn = $derived(step === 0 ? Math.PI : step === 1 ? Math.PI * (1 - u) : 0);
	/** as large as there is room for as it goes round: never higher than when it lies */
	const fit = $derived(1 / (SHEET_ART.print * Math.abs(Math.sin(turn)) + Math.abs(Math.cos(turn))));

	/** one fold after the other: to both sides until the page is full, then up and down */
	const more = $derived(step === 3 || (step === 4 && props.together) ? props.since / props.fold : step === 4 ? Infinity : -1);
	const foldAt = (n: number) => easeInOut(Math.max(0, Math.min(1, props.together ? more : more - n)));
	/** each begins under the one before it, that much: their edges are painted, and nothing shows between them */
	const lap = $derived(half * 0.06);
	/** what goes out from the sheet on both sides, `at` says how far the n-th fold has come; after the last of them one up and one down, over the edges of the others */
	const goOut = (at: (n: number) => number) => {
		const width = paper.width / 2;
		const [left, right] = [paper.x, canvas.width - paper.x - paper.width].map((room) => Math.ceil(room / (width - lap)));
		const sides: { id: string; x: number; anchor: number; width: number; v: number }[] = [];
		// each begins where the one before it ends, however far that has come
		for (const [id, count, dir] of [['l', left, -1], ['r', right, 1]] as const) {
			let end = dir < 0 ? paper.x : paper.x + paper.width;
			for (let n = 0; n < count; n++) {
				const v = at(n);
				const x = end - dir * lap;
				sides.push({ id: `${id}${n}`, x, anchor: dir < 0 ? 1 : 0, width: width * v, v });
				end = v > 0 ? x + dir * width * v : end;
			}
		}
		const last = at(Math.max(left, right));
		const ends = [paper.y + lap, canvas.height - paper.y - paper.height + lap].map((high, foot) => ({ y: foot ? canvas.height - high : high * (1 - last), height: high * last }));
		/** the front edges of the folds that are on their way, one to a direction: paper to the left of the picture, turned to where the fold goes */
		const { wide } = SHEET_ART.edge;
		const going = (anchor: number) => sides.findLast((fold) => fold.anchor === anchor && fold.v > 0 && fold.v < 1) ?? null;
		const [toLeft, toRight] = [going(1), going(0)];
		const [middle, far] = [paper.y + half, canvas.width * 1.02];
		const ending = last > 0 && last < 1;
		const edges = [
			{ x: toLeft ? toLeft.x - toLeft.width : 0, y: middle, long: paper.height, rotation: Math.PI, on: toLeft !== null },
			{ x: toRight ? toRight.x + toRight.width : 0, y: middle, long: paper.height, rotation: 0, on: toRight !== null },
			{ x: canvas.width / 2, y: ends[0].y, long: far, rotation: -Math.PI / 2, on: ending },
			{ x: canvas.width / 2, y: ends[1].y + ends[1].height, long: far, rotation: Math.PI / 2, on: ending },
		].map((edge) => ({ ...edge, thick: wide * paper.height }));
		return { sides, last, ends, edges };
	};
	const folds = $derived(goOut(foldAt));
	/** how far the paper reaches: the cabinet is printed on all of it, up to the lip of the fold that is on its way */
	const open = $derived(folds.sides.filter(({ v }) => v > 0));
	const lip = $derived(SHEET_ART.edge.lip * paper.height * 0.6);
	const reach = $derived({ left: Math.min(paper.x, ...open.map(({ x, width, anchor }) => x - anchor * width + (anchor ? lip : 0))), right: Math.max(paper.x + paper.width, ...open.map(({ x, width, anchor }) => x + (1 - anchor) * (width - lip))) });

	/** the table of MEGA WIN: one picture in the place of the first, seen as far as its folds have come; those on their way are in the shade */
	const table = $derived(goOut((n) => easeInOut(Math.max(0, Math.min(1, props.laid - n)))));
	const cloth = $derived([
		...table.sides.map(({ x, anchor, width, v }) => ({ x: x - anchor * width, y: paper.y, width, height: paper.height, v })),
		...table.ends.map(({ y, height }) => ({ x: 0, y, width: canvas.width, height, v: table.last })),
	]);
	const drawCloth = (graphics: Graphics) => {
		// what lies under the sheet itself is never seen
		for (const { x, y, width, height, v } of cloth) if (v > 0) graphics.rect(x, y, width, height);
		graphics.fill(0xffffff);
	};
	const row = $derived.by(() => {
		const middle = print.x + print.width / 2;
		const side = Math.ceil((Math.max(middle, canvas.width - middle) - print.width / 2) / print.width);
		// ... and one more on the side they come from
		return Array.from({ length: side * 2 + 2 }, (_, n) => middle + (n - side - 1 + (props.pages % 1)) * print.width);
	});
</script>

<Sprite key="lkWin_room" anchor={{ x: 0.5, y: 1 }} x={canvas.width / 2} y={canvas.height} width={1920 * scale} height={1080 * scale} />
<Container visible={props.laid > 0}>
	<Container>
		<Drawing isMask draw={drawCloth} />
		<Sprite key="lkWin_room_mega" anchor={{ x: 0.5, y: 1 }} x={canvas.width / 2} y={canvas.height} width={1920 * scale} height={1080 * scale} />
	</Container>
	<!-- order-ok: as many as there are folds, there from the first frame -->
	{#each cloth as { x, y, width, height, v }, n (n)}
		<Rectangle {x} {y} width={Math.max(1, width)} height={Math.max(1, height)} backgroundColor={INK_DEEP} alpha={0.36 * (1 - v)} visible={v > 0 && v < 1} />
	{/each}
	<!-- order-ok: four of them, there from the first frame -->
	{#each table.edges as { x, y, long, thick, rotation, on }, n (n)}
		<Sprite key="lkWin_edge" anchor={{ x: SHEET_ART.edge.at / SHEET_ART.edge.wide, y: 0.5 }} {x} {y} width={thick} height={long} {rotation} visible={on} tint={SHEET.table} />
	{/each}
</Container>
<Container>
	<!-- none of them hangs out under the page as it comes and goes -->
	<Rectangle isMask width={canvas.width} height={canvas.height} />
	{@render props.behind()}
</Container>
<Container>
	{#each folds.sides as fold (fold.id)}
		<Sprite key="lkWin_more" x={fold.x} y={paper.y} anchor={{ x: fold.anchor, y: 0 }} width={Math.max(1, fold.width)} height={paper.height} visible={fold.v > 0} tint={foldLight(fold.v)} />
	{/each}
</Container>
<Container visible={folds.last > 0}>
	<!-- order-ok: two of them, there from the first frame -->
	{#each folds.ends as { y, height }, n (n)}
		<Rectangle x={0} {y} width={canvas.width} {height} backgroundColor={SHEET.beyond} tint={foldLight(folds.last)} />
	{/each}
</Container>
<Container x={paper.x} y={paper.y + half} scale={{ x: 1, y: Math.max(0.001, lower) }}>
	<NineSlice key="lkWin_lower" x={0} y={0} width={paper.width} height={half} slice={48} k={half / 480} />
</Container>
<Container x={paper.x} y={paper.y + half} scale={{ x: 1, y: Math.max(0.001, upper) }}>
	<NineSlice key="lkWin_upper" x={0} y={-half} width={paper.width} height={half} slice={48} k={half / 480} tint={foldLight(upper)} />
	<Container x={print.x - paper.x + print.width / 2} y={print.y + print.height / 2 - paper.y - half} rotation={turn} scale={fit}>
		<Sprite key="lkWin_print_gap" visible={step === 1 || (step === 2 && u < 1)} anchor={0.5} width={print.width} height={print.height} />
		<Sprite key="lkWin_print_full" visible={step === 0 || step === 2} alpha={step === 2 ? u : 1} anchor={0.5} width={print.width} height={print.height} />
	</Container>
</Container>
<Container visible={step >= 3}>
	<Rectangle isMask x={reach.left} y={print.y} width={reach.right - reach.left} height={print.height} />
	{#each row as x, n (n)}
		<Sprite key="lkWin_print_endless" anchor={0.5} {x} y={print.y + print.height / 2} width={print.width + 1} height={print.height} />
	{/each}
</Container>
<Container visible={step >= 3}>
	<!-- order-ok: four of them, there from the first frame -->
	{#each folds.edges as { x, y, long, thick, rotation, on }, n (n)}
		<Sprite key="lkWin_edge" anchor={{ x: SHEET_ART.edge.at / SHEET_ART.edge.wide, y: 0.5 }} {x} {y} width={thick} height={long} {rotation} visible={on} />
	{/each}
</Container>
<Container>
	<Rectangle isMask width={canvas.width} height={canvas.height} />
	{@render props.before()}
</Container>
