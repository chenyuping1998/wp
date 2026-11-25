<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import InkNumber from './InkNumber.svelte';
	import { SYMBOL_SIZE } from '../game/constants';

	// The Prize Medallion's value stamp, shared by the reel symbol and every copy of
	// the plate the collection draws (the hop and the flight).
	//
	// Review 10-20: the stamp used to be a copper disc carrying the copper `plate`
	// digits — same colour on same colour, so no value could be read. It became a
	// code-drawn paper pill with ink digits, copper from 10×, heavier rim from 100×.
	// 11-24 (review 5.7 "Low quality assets", the pill read as a UI widget): the
	// pill is now a painted paper slip — the game's own K plaque with the brushed K
	// painted out (design/build_board_wells_1124.py) — still ink digits on a plain
	// field, and the same three tiers so a big plate is spotted before it is read:
	// paper below 10×, copper 10–99×, red from 100×. The shadow is baked in.
	type Props = { prize: number; x?: number; y?: number; scale?: number; alpha?: number };
	const props: Props = $props();

	const key = $derived(props.prize >= 100 ? 'smSlipRed' : props.prize >= 10 ? 'smSlipCopper' : 'smSlipPaper');
	const label = $derived(`${props.prize}×`);
	// slip art 314 x 201 incl. a 14 px shadow pad; the plaque itself is 300 x 187
	const w = SYMBOL_SIZE * 0.6;
	const h = (w * 201) / 314;
	const fieldW = (w * 300) / 314;
	const fieldH = (h * 187) / 201;
</script>

<Container x={props.x ?? 0} y={props.y ?? 0} scale={props.scale ?? 1} alpha={props.alpha ?? 1}>
	<Sprite {key} x={-fieldW / 2} y={-fieldH / 2} width={w} height={h} />
	<InkNumber text={label} role="count" fontSize={fieldH * 0.6} maxWidth={fieldW * 0.78} y={1} />
</Container>
