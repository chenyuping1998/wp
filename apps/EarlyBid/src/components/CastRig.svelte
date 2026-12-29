<script lang="ts" module>
	import { CAST_RIGS } from '../game/castRigs';
	import { measureClip, readRig, type RigJson } from '../game/castSpine43';
	import type { SkeletonData } from '../vendor/spine-core-4.3.13/index.js';

	/** parsed once per figure; `reach` = how far each clip goes towards the board, in rig units */
	const rigs = new Map<string, Promise<{ data: SkeletonData; reach: Map<string, number> }>>();
	/** the waits before a file is asked for again, as for the pictures (AssetsLoader) */
	const RETRY_MS = [500, 1500, 4000];
	const fetchRig = async (url: string) => {
		for (let attempt = 0; ; attempt++) {
			try {
				const response = await fetch(url);
				if (!response.ok) throw new Error(`cast rig: ${response.status}`);
				return (await response.json()) as RigJson;
			} catch (error) {
				if (attempt >= RETRY_MS.length) throw error;
				await new Promise((resolve) => setTimeout(resolve, RETRY_MS[attempt]));
			}
		}
	};
	const loadRig = (url: string) => {
		let pending = rigs.get(url);
		if (!pending) {
			pending = fetchRig(url).then((json) => {
				const data = readRig(json);
				return { data, reach: new Map(data.animations.map((clip) => [clip.name, -measureClip(data, clip.name).minX])) };
			});
			pending.catch(() => rigs.delete(url));
			rigs.set(url, pending);
		}
		return pending;
	};

	/** `settled`: both figures are here (or were given up), so neither arrives after the hall is shown */
	export const castRigs = $state({ settled: false });
	export const preloadCastRigs = async () => {
		await Promise.allSettled(Object.values(CAST_RIGS).map((files) => files && loadRig(files.rig)));
		castRigs.settled = true;
	};
</script>

<script lang="ts">
	import { Container, type Texture } from 'pixi.js';
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { createActs, type CastCue, type CastWho } from '../game/castActs';
	import type { CastFiles } from '../game/castRigs';
	import { RigFigure } from '../game/castSpine43';
	import { showPace } from '../game/showClock';
	import { stateGame } from '../game/stateGame.svelte';

	/**
	 * One figure of the cast as its rig. It stands on (0, 0) of its parent, `scale` px to the unit. A clip that would reach
	 * over the board (the open wings, the gavel) moves the whole figure back by as much as it lacks: `room` = the units
	 * free on the board's side.
	 */
	const props: { who: CastWho; files: CastFiles; scale: number; room: number; tint?: number; /** cues of its own (Host.svelte) instead of the show's */ cue?: { kind: CastCue; seq: number; hitIn?: number } } = $props();

	const app = getContextApp();
	const parent = getContextParent();
	const root = new Container();
	root.label = 'cast';
	parent.addToParent(root);

	const FADE_IN = 0.25;
	/** seconds the step back takes; the clips reach their widest after 0.25 s or later */
	const STEP = 0.14;

	let acts = $state.raw<ReturnType<typeof createActs> | null>(null);
	const ready = $derived(!!(app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[`${props.files.prefix}torso`]);

	$effect(() => {
		const pixi = app.stateApp.pixiApplication;
		const { who, files } = props;
		if (!pixi || !ready) return;
		let gone = false;
		let stop = () => {};
		void loadRig(files.rig)
			.then(({ data, reach }) => {
				if (gone) return;
				const assets = app.stateApp.loadedAssets as unknown as Record<string, Texture | undefined>;
				const figure = new RigFigure(data, (name) => assets[files.prefix + name]);
				const own = createActs(figure.state, who);
				figure.view.alpha = 0;
				root.addChild(figure.view);
				acts = own;
				let back = 0;
				const tick = () => {
					const seconds = Math.min(0.1, pixi.ticker.deltaMS / 1000);
					own.tick(seconds);
					figure.update(seconds);
					const { scale, room, tint = 0xffffff } = props;
					const lack = Math.max(0, (reach.get(own.now() ?? 'idle') ?? 0) - room);
					back += (lack - back) * Math.min(1, seconds / (STEP / 3));
					figure.view.scale.set(scale);
					figure.view.x = back * scale;
					figure.view.tint = tint;
					figure.view.alpha = Math.min(1, figure.view.alpha + seconds / FADE_IN);
				};
				pixi.ticker.add(tick);
				stop = () => {
					pixi.ticker?.remove(tick);
					if (acts === own) acts = null;
					if (!root.destroyed) figure.destroy();
				};
			})
			.catch((error) => console.error(error));
		return () => {
			gone = true;
			stop();
		};
	});

	// a figure with cues of its own starts on the one it is given
	let heard = props.cue ? -1 : stateGame.castReaction.seq;
	$effect(() => {
		const { kind, seq, hitIn } = props.cue ?? stateGame.castReaction;
		if (!acts || seq === heard) return;
		heard = seq;
		log.push(`${kind}${hitIn ? `(${hitIn.toFixed(2)})` : ''} during ${acts.now()}@${acts.time().toFixed(2)}`);
		if (log.length > 80) log.shift();
		acts.cue(kind, { hitIn, pace: showPace() });
	});

	const log: string[] = [];
	onMount(() => {
		// for design/qa_tools: what the figure is doing, and what it was doing when each cue came
		const probe = window as Window & { __SWAN_CAST__?: () => { now: string | null; log: string[] } };
		probe.__SWAN_CAST__ = () => ({ now: acts?.now() ?? null, log });
		return () => delete probe.__SWAN_CAST__;
	});
</script>
