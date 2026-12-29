<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { BOOK, CABINET, LEG, MIDDLE_LEGS, RIM, STOOL, TALL } from '../game/cabinet';
	import { riseOf, type Seat, type stoolOf } from '../game/lakeShow.svelte';
	import { buildOf, wallY, type PageLayout } from '../game/pageLayout';

	/**
	 * What stands on the wall over one reel, without its door: a stool, or one section of a cabinet.
	 *
	 * Everything goes UP from the frame's edge: what is not out yet is under it (the mask in LakeRow). A stool that turns out to
	 * be a part of a cabinet stands up straight, then the section grows from under it: its legs go behind the door, its seat is
	 * the cabinet's top board in the end. A cabinet that shoots past its height on the way up keeps its feet on the frame: its legs give.
	 */
	type Props = {
		page: PageLayout;
		seat: Seat;
		reel: number;
		/** where it is turned round, and how far: a cabinet leans in one piece, and what is right of an open joint stands that much further */
		pose: { x: number; y: number; pivot: { x: number; y: number }; rotation: number };
		/** it is up before the one on its left, and stands on the leg under their joint by itself */
		first: boolean;
		/** where its stool stands and how far that hangs over; and a share of its height it sits down by while it is paid */
		stool: ReturnType<typeof stoolOf>;
		sits: number;
		/** TALLER THAN THE DOOR: how high the cabinet is, cells; null: as high as always */
		tall: number | null;
		/** how many slices of body are laid under the door, a part of one while it comes in; and under the door that has the most */
		under: number;
		most: number;
		/** 0 to 1: a stool without a part in this spin */
		shade: number;
	};
	const props: Props = $props();

	const BODY = { none: 'mid', log: 'mid', tail: 'left', back: 'mid', head: 'right' } as const;
	const RAD = Math.PI / 180;

	const cell = $derived(props.page.cell);
	const x = $derived(props.page.lake.x + props.reel * cell);
	const floor = $derived(wallY(props.page, 0));
	const { part } = $derived(props.seat);
	const section = $derived(riseOf(props.seat, props.reel).section);
	const build = $derived(buildOf(props.tall));
	const top = $derived(wallY(props.page, build.height * section));

	// ── the cabinet, from its top ────────────────────────────────────────────────────────────────────────────────
	/** 1: this one has the right end of a cabinet, -1: the left one, which reaches out that way */
	const end = $derived(part === 'tail' ? -1 : part === 'head' ? 1 : 0);
	const sides = $derived({ x: x - (end < 0 ? CABINET.side * cell : 0), width: (1 + (end ? CABINET.side : 0)) * cell });
	const board = $derived({ x: sides.x - (end < 0 ? CABINET.over * cell : 0), width: sides.width + (end ? CABINET.over * cell : 0) });
	const frameAt = $derived(top + build.top * cell);
	const stackAt = $derived(frameAt + build.frame * cell);
	const baseAt = $derived(stackAt + build.stack * cell);
	const legsAt = $derived(baseAt + build.base * cell);
	/** as long as they are, and longer where the frame's edge would show under them */
	const under = $derived(Math.max(build.legs * cell, floor - legsAt));
	const legHigh = $derived(under + LEG.tuck * cell);
	/** an end leans outwards, round its middle; on the left of the first reel there is none */
	const booked = $derived(end < 0 && props.reel === 0);
	const legs = $derived<{ x: number; lean: number; first?: boolean }[]>([
		...(end && !booked ? [{ x: end < 0 ? LEG.end : 1 - LEG.end, lean: -end * LEG.lean }] : []),
		// this section carries the one under the joint on its right
		...(part !== 'head' && MIDDLE_LEGS.includes(props.reel + 1) ? [{ x: 1, lean: 0 }] : []),
		// ... and the one on its left only while its neighbour is not up yet
		...(part !== 'tail' && MIDDLE_LEGS.includes(props.reel) ? [{ x: 0, lean: 0, first: true }] : []),
	]);
	/** the books that lie there instead, the lowest one first: as many as are needed for these legs */
	const books = $derived.by(() => {
		const count = Math.max(1, Math.round((build.legs + BOOK.up) / BOOK.high));
		const high = (under + BOOK.up * cell) / count;
		return booked ? Array.from({ length: count }, (_, n) => ({ x: x + (BOOK.x + n * BOOK.step - RIM) * cell, y: legsAt + under - (n + 1) * high - RIM * cell, height: high + RIM * 2 * cell })) : [];
	});
	const slices = $derived.by(() => {
		const laid = Math.min(TALL.shown, props.under);
		if (laid <= 0 || build.stack <= 0) return [];
		// from the base board up, and as thick under every door: they lie in line all the way along the cabinet
		const unit = (build.stack * cell) / Math.min(TALL.shown, props.most);
		return Array.from({ length: Math.ceil(laid - 1e-6) }, (_, n) => {
			const height = Math.min(1, laid - n) * unit;
			return { y: build.stack * cell - n * unit - height, height };
		});
	});
</script>

<Container>
	<Container x={props.stool.x} y={props.stool.y} rotation={props.stool.rotation} scale={{ x: props.stool.side, y: 1 }} visible={props.stool.shown}>
		<!-- pressed back: fainter on its wall, a hair colder -->
		<Sprite key="lkLake_stool" anchor={{ x: 0.5, y: 1 }} width={cell * STOOL.width} height={cell * STOOL.height * (1 - props.sits)} alpha={1 - 0.36 * props.shade} tint={props.shade > 0.5 ? 0xe6ebf2 : 0xffffff} />
	</Container>
</Container>
<Container {...props.pose}>
	<!-- it is there from the start, and seen when it comes up -->
	<Container visible={section > 0.004}>
		<Container>
			<!-- order-ok: none of them lies on another -->
			{#each legs as leg (leg.x)}
				<Sprite key="lkLake_leg" anchor={0.5} x={x + leg.x * cell} y={legsAt + under - legHigh / 2} rotation={leg.lean * RAD} width={cell * LEG.width} height={legHigh} visible={!leg.first || props.first} />
			{/each}
			<!-- order-ok: they come and go together, the lowest first -->
			{#each books as { x, y, height }, n (n)}
				<Sprite key="lkLake_wedge" {x} {y} width={(BOOK.width + RIM * 2) * cell} {height} />
			{/each}
		</Container>
		<Sprite key="lkLake_base" x={board.x} y={top} width={board.width} height={build.top * cell} />
		<Sprite key={`lkLake_cab_${BODY[part]}`} x={sides.x} y={frameAt} width={sides.width} height={build.frame * cell} />
		<Container y={stackAt}>
			<Sprite key="lkLake_stack" x={sides.x} width={sides.width} height={build.stack * cell} visible={build.stack > 0} />
			{#each slices as slice, n (n)}
				<Sprite key="lkLake_slice" {x} y={slice.y} width={cell} height={slice.height} />
			{/each}
		</Container>
		<Sprite key="lkLake_base" x={sides.x} y={baseAt} width={sides.width} height={build.base * cell} />
	</Container>
</Container>
