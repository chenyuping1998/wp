<script lang="ts">
	import { CAST_RIGS, type CastId } from '../game/castRigs';
	import type { RigFigure } from '../game/castSpine43';
	import RigView from './RigView.svelte';

	/** A beast in one of the feature cards' little scenes, `size` px high on (0, 0): it plays the last of its `steps` whose share `v` of the round has begun. */
	export type SketchStep = { from: number; clip: string; look: string; loops?: boolean };
	const props: { who: CastId; size: number; v: number; steps: readonly SketchStep[] } = $props();

	const raise = (rig: RigFigure) => {
		let now: SketchStep | null = null;
		return () => {
			const step = props.steps.findLast(({ from }) => props.v >= from) ?? props.steps[0];
			if (step === now) return;
			// the scene begins again
			rig.blend = now && step !== props.steps[0] ? 0.1 : 0;
			now = step;
			rig.dress = CAST_RIGS[props.who].looks?.[step.look] ?? {};
			rig.state.setAnimation(0, step.clip, !!step.loops);
		};
	};
</script>

<RigView who={props.who} scale={props.size / 960} {raise} />
