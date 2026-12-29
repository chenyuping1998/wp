<script module lang="ts">
	/** for design/qa_tools: every cue the leads were given, and what they were doing when it came */
	const log: string[] = [];
</script>

<script lang="ts">
	import { Sprite, type Texture } from 'pixi.js';
	import { onMount } from 'svelte';
	import { getContextApp } from 'pixi-svelte';

	import { createActs, HELD, type CastCue, type CastWho } from '../game/castActs';
	import type { RigFigure } from '../game/castSpine43';
	import { debugging } from '../game/debug';
	import { showPace } from '../game/showClock';
	import { stateGame } from '../game/stateGame.svelte';
	import RigView from './RigView.svelte';

	/** One of the two leads: it stands on (0, 0) of its parent, `scale` px to the unit. */
	const props: { who: CastWho; scale: number; /** cues of its own instead of the show's */ cue?: { kind: CastCue; seq: number } } = $props();

	const app = getContextApp();
	let acts = $state.raw<ReturnType<typeof createActs> | null>(null);
	const raise = (rig: RigFigure) => {
		const own = createActs(rig.state, props.who);
		rig.onEvent = own.heard;
		acts = own;
		// what it is about to throw is in its hand
		const thing = new Sprite();
		thing.anchor.set(0.5);
		thing.visible = false;
		rig.view.addChild(thing);
		let grown = 0;
		rig.onPosed = (seconds) => {
			const key = own.held();
			const texture = key ? (app.stateApp.loadedAssets as unknown as Record<string, Texture | undefined>)[key] : undefined;
			grown = texture ? Math.min(1, grown + seconds / 0.09) : 0;
			thing.visible = !!texture;
			if (!texture) return;
			const { x, y, turn } = rig.bone(HELD.bone);
			thing.texture = texture;
			thing.position.set(x, y);
			thing.rotation = turn;
			thing.scale.set((HELD.size / Math.max(texture.width, texture.height)) * (0.4 + 0.6 * grown));
		};
		return own.tick;
	};

	// a figure with cues of its own starts on the one it is given
	let heard = props.cue ? -1 : stateGame.castReaction.seq;
	$effect(() => {
		const cue = props.cue ?? stateGame.castReaction;
		if (!acts || cue.seq === heard) return;
		heard = cue.seq;
		const { hitIn = undefined, symbol = undefined } = 'hitIn' in cue ? (cue as typeof stateGame.castReaction) : {};
		log.push(`${props.who}: ${cue.kind}${hitIn ? `(${hitIn.toFixed(2)})` : ''} during ${acts.now()}@${acts.time().toFixed(2)}`);
		if (log.length > 200) log.shift();
		acts.cue(cue.kind, { hitIn, pace: showPace(), thing: symbol ? `maThrow_${symbol.toLowerCase()}` : null });
	});

	onMount(() => {
		if (!debugging) return;
		const probe = window as Window & { __SNAILS_CAST__?: () => { now: string | null; log: string[] } };
		probe.__SNAILS_CAST__ = () => ({ now: acts?.now() ?? null, log });
		return () => delete probe.__SNAILS_CAST__;
	});
</script>

<RigView who={props.who} scale={props.scale} {raise} />
