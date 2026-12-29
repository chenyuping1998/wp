<script lang="ts">
	import { Container, type Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { loadRig } from '../game/castRigLoad.svelte';
	import { CAST_RIGS, type CastId } from '../game/castRigs';
	import { RigFigure } from '../game/castSpine43';
	import type { Stride } from '../game/castStride';
	import type { Travel } from '../game/pageLayout';

	/**
	 * One of the cast on (0, 0) of its parent, the floor between its feet, `scale` px to a unit of its rig. `raise` is given
	 * the figure once it is there; what it gives back is asked every frame, before the figure moves, and may say how many
	 * seconds it moves by instead of those that have gone.
	 */
	const props: { who: CastId; scale: number; /** how much of its leaps and steps there is room for; left out: all */ travel?: Travel; /** it walks: where its feet are */ stride?: Stride | null; raise: (rig: RigFigure) => (seconds: number) => number | void; /** out of sight: it stands still, once it has come down to rest */ asleep?: boolean } = $props();

	const app = getContextApp();
	const root = new Container();
	getContextParent().addToParent(root);
	const COMES_DOWN = 0.6;

	const files = $derived(CAST_RIGS[props.who]);
	const ready = $derived(!!files && !!(app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[`${files.prefix}torso`]);
	$effect(() => {
		const pixi = app.stateApp.pixiApplication;
		const { raise } = props;
		if (!pixi || !ready || !files) return;
		const { rig, prefix } = files;
		let gone = false;
		let stop = () => {};
		void loadRig(rig)
			.then((data) => {
				if (gone) return;
				const assets = app.stateApp.loadedAssets as unknown as Record<string, Texture | undefined>;
				const figure = new RigFigure(data, (name) => assets[prefix + name]);
				const live = raise(figure);
				// there from its first frame, all of it: a figure is many drawings one over the other, and half-way through a fade each of them would be seen through the next
				figure.view.scale.set(props.scale);
				root.addChild(figure.view);
				let slept = 0;
				const tick = () => {
					const seconds = Math.min(0.1, pixi.ticker.deltaMS / 1000);
					slept = props.asleep ? slept + seconds : 0;
					if (slept > COMES_DOWN) return;
					if (props.travel) figure.travel = props.travel;
					figure.stride = props.stride ?? null;
					figure.update(live(seconds) ?? seconds);
					figure.view.scale.set(props.scale);
				};
				pixi.ticker.add(tick);
				stop = () => {
					pixi.ticker?.remove(tick);
					if (!root.destroyed) figure.destroy();
				};
			})
			.catch((error) => console.error(error));
		return () => {
			gone = true;
			stop();
		};
	});
</script>
