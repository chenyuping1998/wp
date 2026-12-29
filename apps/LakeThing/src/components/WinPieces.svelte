<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { fullPage } from '../game/fullPage';

	/**
	 * What comes down over a big win or a feature's total. They fall over the whole page, behind whatever has an edge to go behind. `beside`: in front of it instead, and
	 * clear of the words: down the page to the left of that x, or, where the words are over it (`under`), thrown in from both sides below that y.
	 * None of them comes past the lead: half of one sticking out from behind a head is a horn, and a face among things as large as itself is not found.
	 */
	const props: { count?: number; on?: boolean; beside?: { x: number } | { under: number }; /** where the lead stands, if not where a big win has it */ past?: { x: number; height: number } } = $props();
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const unit = $derived(Math.max(canvas.width / 1920, canvas.height / 1080));
	const lead = $derived(props.past ?? fullPage(canvas).lead);
	/** half as wide as the lead can be, of its height: he with the wrench up, or she with the door */
	const ABREAST = 0.24;

	/** how many pictures there are, and seconds from top to bottom: heavier things fall faster. Loose screws and dowels */
	const KINDS = [
		{ key: 'lkFly_screw', of: 3, falls: 3.4 },
		{ key: 'lkFly_dowel', of: 3, falls: 4.2 },
	] as const;
	const hash = (n: number) => {
		const v = Math.sin(n * 127.1 + 311.7) * 43758.5453;
		return v - Math.floor(v);
	};
	const pieces = $derived(Array.from({ length: 64 }, (_, i) => {
		const kind = KINDS[i % KINDS.length];
		return {
			key: `${kind.key}${1 + Math.floor(hash(i * 3.3) * kind.of)}`,
			x: hash(i * 1.7),
			delay: hash(i * 2.9) * 2.6,
			seconds: kind.falls * (0.85 + 0.4 * hash(i * 5.1)),
			sway: 30 + 60 * hash(i * 7.7),
			turn: (hash(i * 9.1) - 0.5) * 5,
			size: 60 + 44 * hash(i * 4.3),
			phase: hash(i * 6.1) * Math.PI * 2,
			side: i % 2,
		};
	}));
	const shown = $derived(pieces.slice(0, Math.min(pieces.length, props.count ?? 28)));

	let t = $state(0);
	/** when the first one may enter, and the last: those in the air still come down */
	let startsAt = $state(Infinity);
	let stoppedAt = $state(Infinity);
	$effect(() => {
		if (props.on !== false && startsAt === Infinity) startsAt = untrack(() => t);
		if (props.on === false && startsAt < Infinity && stoppedAt === Infinity) stoppedAt = untrack(() => t);
	});
	/** where a piece is, `u` of its way, 0 to 1: it begins and ends outside the page */
	const placeOf = ({ x, sway, phase, size, side }: (typeof pieces)[number], u: number, round: number, age: number) => {
		const along = (x + round * 0.37) % 1;
		const lean = Math.sin(age * 1.8 + phase) * sway * unit;
		const { beside } = props;
		const down = (-0.08 + 1.18 * u) * canvas.height;
		const reach = size * unit * 0.6;
		const clear = lead.height * ABREAST + reach;
		/** down one side of the lead or the other: `width` without the lead in it, all of what is left used alike */
		const past = (width: number) => {
			const left = Math.max(0, lead.x - clear);
			const at = along * (left + Math.max(0, width - lead.x - clear));
			return at < left ? Math.min(at + lean, left) : Math.max(at - left + lead.x + clear + lean, lead.x + clear);
		};
		if (!beside) return { x: past(canvas.width), y: down };
		if ('x' in beside) return { x: Math.min(past(beside.x), beside.x - reach), y: down };
		// up a little, over, and down past the foot: never higher than `under`
		const room = canvas.height - beside.under;
		const lift = room * (0.06 + 0.16 * along);
		const from = beside.under + reach + lift + room * 0.12 * x;
		const over = -reach + (Math.max(reach, lead.x - clear) * (0.3 + 0.7 * along) + reach) * u;
		return { x: side ? canvas.width - over : over, y: from - lift * 4 * u * (1 - u) + (canvas.height + reach - from) * u * u };
	};
	onMount(() => {
		const start = performance.now();
		let raf = requestAnimationFrame(function tick(now) {
			t = Math.max(0, now - start) / 1000;
			raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
</script>

<Container>
	{#each shown as piece, i (i)}
		{@const age = t - startsAt - piece.delay}
		{@const seconds = piece.seconds * (props.beside && 'under' in props.beside ? 0.42 : 1)}
		{@const round = Math.floor(age / seconds)}
		{#if age > 0 && startsAt + piece.delay + round * seconds < stoppedAt}
			<Sprite key={piece.key} anchor={0.5} {...placeOf(piece, age / seconds - round, round, age)} width={piece.size * unit} height={piece.size * unit} rotation={piece.turn * age * 0.5} />
		{/if}
	{/each}
</Container>
