<script lang="ts">
	import { Container } from 'pixi-svelte';

	import { createBeastActs } from '../game/beastActs';
	import type { BeastPlace } from '../game/beastPlace';
	import { beastLook, beastSays, beastShow, isLying, type BeastName } from '../game/beastShow.svelte';
	import { CAST_RIGS } from '../game/castRigs';
	import type { RigFigure } from '../game/castSpine43';
	import { marginHeld, marginTime, progress } from '../game/marginClock.svelte';
	import RigView from './RigView.svelte';

	/** One of the six on the floor of its place. What it does is `act` of its seat, what it wears is read from its health. */
	const props: { who: number; name: BeastName; body: BeastPlace['body']; /** how much larger it is a step nearer (marginLayout.ts nearOf) */ near: number } = $props();

	/** the one it is about steps forward: from the light on its symbol until the blow, which throws it back: what it has lost is
	 *  read over its head where it always stands. How fast it comes and goes, 1/s */
	const PACE = 13;
	let near = $state(0);

	const raise = (rig: RigFigure) => {
		const acts = createBeastActs(rig, CAST_RIGS[props.name].looks);
		rig.onEvent = (event) => {
			acts.heard(event);
			beastSays(props.who, event);
		};
		return (seconds: number) => {
			const { act, afraid, coming, hp, maxHp } = beastShow.seats[props.who];
			acts.follow({ act, begun: !!act && marginTime.t >= act.at, look: beastLook(props.who, coming ? maxHp : hp, maxHp), lying: isLying(props.who) });
			if (marginHeld()) return 0;
			const called = afraid !== null || (act?.clip === 'hit' && marginTime.t < act.at + act.seconds * 0.2);
			const next = near + ((called ? 1 : 0) - near) * (1 - Math.exp(-PACE * seconds));
			near = !called && next < 0.004 ? 0 : next;
			return seconds;
		};
	};

	/** knocked about where it is: sideways along the floor, dying away */
	const push = $derived.by(() => {
		const { at, seconds } = beastShow.seats[props.who].knock;
		const u = progress(at, seconds);
		return u > 0 && u < 1 ? Math.sin(u * 22) * (1 - u) ** 2 * props.body.size * 0.05 : 0;
	});
</script>

<Container x={props.body.x + push} y={props.body.foot}>
	<RigView who={props.name} scale={props.body.k * (1 + (props.near - 1) * near)} {raise} />
</Container>
