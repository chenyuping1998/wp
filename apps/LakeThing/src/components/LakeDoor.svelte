<script lang="ts">
	import { Container, Rectangle, Sprite } from 'pixi-svelte';

	import { BLOW, DOOR, doorAt, HINGE, HINGED, HOLE, HUNG, KNOB, LEAF, PAINT, RIM, WRONG } from '../game/cabinet';
	import type { PageLayout } from '../game/pageLayout';

	/**
	 * One section's door with its knob and its hinges, as it always hangs over this reel (game/cabinet.ts). Its number is not here: that stands
	 * upright whatever the door does. One picture of a door, a knob, a leaf for all six.
	 *
	 * It is put in right, and only then goes wrong: `off` is 0 while it is shut and 1 where it has come to hang. What it hangs by changes in the
	 * first moment of that. From the back: the leaves on the body, the edge of the board under a door that has come off, the door with all that is
	 * screwed to it, the pins.
	 */
	type Props = {
		page: PageLayout;
		reel: number;
		/** the middle of the opening */
		x: number;
		y: number;
		/** TALLER THAN THE DOOR: over shorter legs it hangs higher */
		low: boolean;
		off: number;
		/** 0 to 1: a door that is shut stands open by so much of its width */
		opens: number;
		/** 0 to 1: its number has been counted; it has no part in this spin; the blow lands on it */
		lit: number;
		shade: number;
		blow: number;
	};
	const props: Props = $props();

	const RAD = Math.PI / 180;
	const cell = $derived(props.page.cell);
	const wrong = $derived(WRONG[props.reel]);
	const hung = $derived(wrong === 'shut' ? null : HUNG[wrong]);
	/** the table is written with the hinges on the left, y up and angles counter-clockwise: here they are on their side, y is down and angles clockwise */
	const side = $derived(HINGED[props.reel]);
	const at = (x: number, y: number) => ({ x: side * x * cell, y: -y * cell });
	const rimmed = ({ width, height }: { width: number; height: number }) => ({ width: (width + RIM * 2) * cell, height: (height + RIM * 2) * cell });
	const round = (radius: number) => rimmed({ width: radius * 2, height: radius * 2 });

	const loosened = $derived(hung !== null && props.off > 0);
	const loose = $derived(hung?.loose ?? []);
	/** the hinges that hold it now: over and under the middle, and where their leaf on the door is */
	const held = $derived(hung ? hung.held.map((y) => ({ y, door: y + ((hung.leaf ?? y) - y) * props.off })) : [HINGE.y, -HINGE.y].map((y) => ({ y, door: y })));
	const place = $derived.by(() => {
		const { x, y, angle, size } = doorAt(wrong, props.off, props.low);
		const grown = 1 + (loosened ? BLOW.wrong : BLOW.shut) * props.blow;
		// narrower, from the side its hinges are on
		const wide = 1 - 0.16 * props.opens;
		return { ...at(x * grown - (DOOR.width / 2) * (1 - wide), y * grown), rotation: -side * angle * RAD, scale: { x: size * grown * wide, y: size * grown } };
	});
	const between = (a: number, b: number, u: number) => [16, 8, 0].reduce((sum, shift) => sum | (Math.round(((a >> shift) & 255) + (((b >> shift) & 255) - ((a >> shift) & 255)) * u) << shift), 0);
	const board = $derived(rimmed(DOOR));
	const leaf = $derived(rimmed(HINGE.leaf));
	const knob = $derived(hung?.knob ?? KNOB);
</script>

<Container x={props.x} y={props.y}>
	{#each [...held, ...loose] as { y }, n (n)}
		<Sprite key="lkLake_hinge" anchor={0.5} {...at(LEAF.body, y)} {...leaf} />
	{/each}
	<!-- order-ok: what is wrong over a reel never changes -->
	{#each loose as { y, down, angle }, n (n)}
		<Container {...at(LEAF.loose, y - down)} scale={{ x: side, y: 1 }} visible={loosened}>
			<Sprite key="lkLake_leaf" anchor={0.5} rotation={-angle * RAD} {...rimmed(HINGE.loose)} />
		</Container>
	{/each}
	<Container {...place} y={place.y + DOOR.thick * cell * Math.min(1, props.off)} visible={loosened}>
		<Sprite key="lkLake_door_lit" anchor={0.5} {...board} tint={between(PAINT.thick, PAINT.dim, PAINT.dimBy * props.shade)} />
	</Container>
	<Container {...place}>
		<Sprite key="lkLake_door" anchor={0.5} {...board} />
		<!-- order-ok: as many as ever -->
		{#each held as { door }, n (n)}
			<Sprite key="lkLake_hinge" anchor={0.5} {...at(LEAF.door, door)} {...leaf} />
		{/each}
		<!-- order-ok: as many as ever -->
		{#each loose as { y }, n (n)}
			<Sprite key="lkLake_hinge" anchor={0.5} {...at(LEAF.door, y)} {...leaf} visible={!loosened} />
		{/each}
		<!-- order-ok: as many as ever -->
		{#each hung?.holes ?? [] as y (y)}
			<Sprite key="lkLake_holes" anchor={0.5} {...at(HOLE.x, y)} {...round(HOLE.radius)} visible={loosened} />
		{/each}
		<Sprite key="lkLake_handle" anchor={0.5} {...at(knob.x, knob.y)} {...round(KNOB.radius)} />
		<Sprite key="lkLake_door_lit" anchor={0.5} {...board} tint={PAINT.dim} alpha={PAINT.dimBy * props.shade} visible={props.shade > 0} />
		<Sprite key="lkLake_door_lit" anchor={0.5} {...board} alpha={props.lit * 0.6} visible={props.lit > 0} />
	</Container>
	{#each [...held, ...loose] as { y }, n (n)}
		{@const pin = at(HINGE.x, y)}
		<Rectangle anchor={0.5} x={pin.x} y={pin.y} width={HINGE.pin.width * cell} height={HINGE.pin.height * cell} borderRadius={HINGE.pin.width * 0.4 * cell} backgroundColor={PAINT.pin} />
	{/each}
</Container>
