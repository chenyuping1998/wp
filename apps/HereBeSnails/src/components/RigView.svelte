<script lang="ts">
	import { Container, type Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { loadRig } from '../game/castRigLoad.svelte';
	import { CAST_RIGS, type CastId } from '../game/castRigs';
	import { RigFigure } from '../game/castSpine43';

	/**
	 * One of the cast on (0, 0) of its parent, the floor between its feet, `scale` px to a unit of its rig. `raise` is given
	 * the figure once it is there; what it gives back is asked every frame, before the figure moves, and may say how many
	 * seconds it moves by instead of those that have gone.
	 */
	const props: { who: CastId; scale: number; raise: (rig: RigFigure) => (seconds: number) => number | void } = $props();

	const app = getContextApp();
	const root = new Container();
	getContextParent().addToParent(root);
	const FADE_IN = 0.25;

	const files = $derived(CAST_RIGS[props.who]);
	const ready = $derived(!!(app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[`${files.prefix}torso`]);
	$effect(() => {
		const pixi = app.stateApp.pixiApplication;
		const { rig, prefix } = files;
		const { raise } = props;
		if (!pixi || !ready) return;
		let gone = false;
		let stop = () => {};
		void loadRig(rig)
			.then((data) => {
				if (gone) return;
				const assets = app.stateApp.loadedAssets as unknown as Record<string, Texture | undefined>;
				const figure = new RigFigure(data, (name) => assets[prefix + name]);
				const live = raise(figure);
				figure.view.alpha = 0;
				root.addChild(figure.view);
				const tick = () => {
					const seconds = Math.min(0.1, pixi.ticker.deltaMS / 1000);
					figure.update(live(seconds) ?? seconds);
					figure.view.scale.set(props.scale);
					figure.view.alpha = Math.min(1, figure.view.alpha + seconds / FADE_IN);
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
