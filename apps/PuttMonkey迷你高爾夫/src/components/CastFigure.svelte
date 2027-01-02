<script lang="ts">
	/**
	 * One of the two figures, performed live (2026-12-26). Sits inside a
	 * SpineProvider and drives its skeleton itself: game/castActor.ts plays the
	 * moves, carries the speed of the last one over into the next, and keeps the
	 * breath, the eyes and whatever hangs off him going. Spine's own
	 * AnimationState has no track here, so nothing else writes to the bones.
	 */
	import { onDestroy, untrack } from 'svelte';
	import { Ticker } from 'pixi.js';
	import { getContextSpine } from 'pixi-svelte';

	import { createCastActor, type ActorSkeleton, type CastActor, type Figure } from '../game/castActor';
	import { barPhase, musicBpm } from '../game/musicClock';

	type Props = {
		figure: Figure;
		animationName: string;
		/** the move's hit should land this many seconds from now (castActor PlayOptions) */
		hitIn?: number;
		oncomplete?: (move: string) => void;
		/** hands out the actor, for where he looks and the small dips */
		onready?: (actor: CastActor | null) => void;
	};
	const props: Props = $props();
	const spine = getContextSpine();
	const actor = createCastActor(spine.skeleton as unknown as ActorSkeleton, untrack(() => props.figure), {
		complete: (move) => props.oncomplete?.(move),
	});

	// Drawn at 1.4 texture pixels to a unit and shown at about 0.5: without
	// smaller copies of the page the ink lines crawl as he moves. The nearest
	// copy, not a blend of two, or he goes soft.
	for (const slot of spine.skeleton.slots) {
		const region = (slot.getAttachment() as { region?: { texture?: { texture?: { source?: import('pixi.js').TextureSource } } } } | null)?.region;
		const source = region?.texture?.texture?.source;
		if (!source || source.autoGenerateMipmaps) continue;
		source.autoGenerateMipmaps = true;
		source.style.mipmapFilter = 'nearest';
	}

	$effect(() => {
		const name = props.animationName;
		untrack(() => {
			if (name === actor.move) return;
			const bar = barPhase();
			// the groove joins the bar that is playing
			const at = name === 'dance' && bar >= 0 ? (bar * 4 * 60) / props.figure.bpm : undefined;
			actor.play(name, { hitIn: props.hitIn, at });
		});
	});

	spine.beforeUpdateWorldTransforms = () => {
		let dt = Math.min(100, Ticker.shared.deltaMS) / 1000;
		if (actor.move === 'dance') {
			// in the music's tempo, and held to its bar: a frame dropped here and
			// there would leave him a little further behind every bar
			const bar = (4 * 60) / props.figure.bpm, phase = barPhase();
			if (phase >= 0) {
				dt *= musicBpm() / props.figure.bpm;
				let late = (phase * bar - actor.time) % bar;
				if (late > bar / 2) late -= bar;
				if (late < -bar / 2) late += bar;
				dt *= 1 + Math.max(-0.08, Math.min(0.08, late));
			}
		}
		if (actor.step(dt)) spine.spineAttachmentsDirty = true;
	};
	props.onready?.(actor);
	onDestroy(() => {
		spine.beforeUpdateWorldTransforms = () => {};
		props.onready?.(null);
	});
</script>
