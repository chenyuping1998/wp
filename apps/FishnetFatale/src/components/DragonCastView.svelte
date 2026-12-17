<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { getContextParent } from 'pixi-svelte';
	import { Graphics, type Texture, type Ticker } from 'pixi.js';
	import { getContext } from '../game/context';
	import { createDragonCastScene } from '../game/dragonCastScene';
	import { BOARD_SIZES } from '../game/constants';
	import { medusaAnchors, publishMedusaAnchors } from '../game/medusaAnchors.svelte';
	import { castPlacement, PORTRAIT_SCALE, PORTRAIT_CLIP_Y, PORTRAIT_OVERHANG, PORTRAIT_EDGE } from '../game/castPlacement';
	const props: { mode?: 'mg' | 'fg'; portrait: boolean; action: { name: string; token: number } } = $props();
	const context = getContext(), parent = getContextParent();
	let scene = $state.raw<ReturnType<typeof createDragonCastScene>>();
	let ticker: Ticker | undefined, last = 0, disposed = false, media: MediaQueryList | undefined, removeInspection: (() => void) | undefined;
	const tick = () => {
		const now = performance.now();
		if (!last || document.hidden) { last = now; return; }
		const dt = (now - last) / 1000; last = now;
		scene?.update(dt); if (scene) publishMedusaAnchors(scene.getGazeAnchors());
	};
	$effect(() => {
		const kind = props.mode === 'fg' ? 'fg' : 'mg';
		const texture = context.stateApp.loadedAssets?.[kind === 'fg' ? 'dragonPrincessAtlas' : 'dragonKingAtlas'] as Texture | undefined;
		const app = context.stateApp.pixiApplication;
		if (disposed || scene || !texture || !app) return;
		scene = createDragonCastScene(texture, kind, { drawnTexture: (key) => context.stateApp.loadedAssets?.[key] as Texture | undefined }); parent.parent.addChild(scene.root); ticker = app.ticker; ticker.add(tick);
		if (media) scene.setReducedMotion(media.matches);
		if (import.meta.env.DEV && new URLSearchParams(location.search).has('castqa')) {
			const current = scene;
			void import('../dev/dragonCastControls').then(({ installDragonCastControls }) => { if (!disposed) removeInspection = installDragonCastControls(current, kind); });
		}
	});

	// Landscape: the figure stands in the strip right of the board, feet on the board's bottom line, sized and placed by
	// castPlacement (12-17): its idle ink REST_GAP off the frame (house rule D7 ~3%), an act reaching toward the board
	// (the kiss of a chip throw, the FG change) closing that gap but never touching the frame (cast-never-overlaps-board);
	// stateGame's boardStage reserves the same reach on the right, so both read one measurement.
	// Portrait (castPlacement PORTRAIT_*): above the board's right part, cut at the hips behind the frame.
	let clip: Graphics | undefined;
	// the screen's right edge in board units (the game box is centred on the screen; the board sits in the box)
	const screenRight = $derived.by(() => {
		const board = context.stateGameDerived.boardLayout(), main = context.stateLayoutDerived.mainLayout() as { width: number; scale?: number };
		const canvas = context.stateLayoutDerived.canvasSizes?.();
		const halfScreen = canvas && main.scale ? Math.max(main.width, canvas.width / main.scale) / 2 : main.width / 2;
		return BOARD_SIZES.width / 2 + (main.width / 2 + halfScreen - board.x) / board.scale;
	});
	$effect(() => {
		if (!scene) return;
		const rest = scene.rest;
		if (props.portrait) {
			const scale = PORTRAIT_SCALE;
			scene.root.scale.set(scale);
			const right = Math.min(BOARD_SIZES.width + PORTRAIT_OVERHANG, screenRight - PORTRAIT_EDGE);
			scene.root.position.set(right - rest.maxX * scale, PORTRAIT_CLIP_Y + scene.hipDepth * scale);
			if (!clip) { clip = new Graphics().rect(-4000, -4000, 8000, 4000 + PORTRAIT_CLIP_Y).fill(0xffffff); scene.root.parent?.addChild(clip); }
			clip.visible = true; scene.root.mask = clip;
		} else {
			const place = castPlacement(props.mode === 'fg' ? 'fg' : 'mg', rest, scene.reach);
			scene.root.scale.set(place.scale);
			scene.root.position.set(place.x, place.y);
			scene.root.mask = null; if (clip) clip.visible = false;
		}
	});
	$effect(() => { if (!scene) return; const a = props.action; if (a.name === 'rest') scene.reset(); else scene.play(a.name); });
	onMount(() => {
		media = matchMedia('(prefers-reduced-motion: reduce)');
		const changed = () => scene?.setReducedMotion(media!.matches); const visible = () => { last = 0; };
		changed(); media.addEventListener('change', changed); document.addEventListener('visibilitychange', visible);
		return () => { media?.removeEventListener('change', changed); document.removeEventListener('visibilitychange', visible); };
	});
	onDestroy(() => { disposed = true; clip?.destroy(); removeInspection?.(); ticker?.remove(tick); scene?.destroy(); scene = undefined; medusaAnchors.ready = false; });
</script>
