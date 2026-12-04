<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { getContextParent } from 'pixi-svelte';
	import type { Texture, Ticker } from 'pixi.js';
	import { getContext } from '../game/context';
	import { BACKGROUND_KEYS } from '../game/backgroundMotion';
	import { createBackgroundScene } from '../game/backgroundScene';
	import { propsGround } from '../game/propsRow';
	import {BOARD_SIZES} from '../game/constants';
	import {uiTheme} from 'components-ui-pixi';
	import {barFootprint} from '../game/barFootprint.svelte';
	import { boardShake } from '../game/boardShake.svelte';
	import { symbolIdleClock } from '../game/symbolIdleClock.svelte';
	const context = getContext();
	const parent = getContextParent();
	let scene = $state.raw<ReturnType<typeof createBackgroundScene>>();
	let reduced = $state(false);
	let ticker: Ticker | undefined;
	let last = 0, accumulated = 0, disposed = false, handledWin = false;
	const tick = () => {
		const now = performance.now();
		if (!last || document.hidden || context.stateLayout.showLoadingScreen) { last = now; accumulated = 0; return; }
		accumulated += now - last; last = now;
		if (accumulated >= 1000 / 60) { scene?.update(accumulated / 1000); accumulated = 0; }
	};
	$effect(() => {
		const loaded = context.stateApp.loadedAssets;
		const application = context.stateApp.pixiApplication;
		if (disposed || scene || !application || !BACKGROUND_KEYS.every(key => loaded?.[key])) return;
		scene = createBackgroundScene(Object.fromEntries(BACKGROUND_KEYS.map(key => [key, loaded![key] as Texture])));
		// addToParent registers onMount and must only be called synchronously
		// during component setup. Assets can arrive after mount, so attach this
		// late-created, app-owned scene directly and dispose it below.
		scene.root.zIndex = -3;
		parent.parent.addChild(scene.root); parent.parent.sortChildren();
		ticker = application.ticker; ticker.add(tick);
	});
	$effect(() => {
		const {width,height}=context.stateLayoutDerived.canvasSizes();const main=context.stateLayoutDerived.mainLayout();const standard=context.stateLayoutDerived.mainLayoutStandard();const board=context.stateGameDerived.boardLayoutBase();
		// the props keep their pre-bar size, whatever the stage layout does to the board (stageLayout.ts)
		const medusaHeight=BOARD_SIZES.height*.98*board.scale*main.scale;
		const groundY=barFootprint.ground>0?barFootprint.ground:propsGround(height,standard,uiTheme.barHeight);
		// the bar says where the props' row stands (game/barFootprint)
		scene?.setBounds(width,height,medusaHeight,groundY,barFootprint.left);
	});
	// the x100 jolt moves the whole stage (boardShake.joltScene); the backdrop stays where it is,
	// so the canvas edge is never uncovered
	$effect(() => {
		const { stageX, stageY } = boardShake;
		context.stateLayoutDerived.canvasSizes();
		if (scene) scene.root.pivot.set(stageX / (scene.root.scale.x || 1), stageY / (scene.root.scale.y || 1));
	});
	$effect(() => scene?.setNight(context.stateGame.gameType === 'freegame'));
	$effect(() => scene?.setReducedMotion(reduced));
	// The watch, TOTAL readout and win plaque get the visual focus. Idle props
	// ease down while their numbers are being read, then return without a jump.
	$effect(() => scene?.setFocus(symbolIdleClock.focusPaused || symbolIdleClock.bannerPaused));
	onMount(() => {
		const media = window.matchMedia('(prefers-reduced-motion: reduce)');
		const preference = () => (reduced = media.matches);
		const visibility = () => { last = 0; accumulated = 0; };
		preference(); media.addEventListener('change', preference); document.addEventListener('visibilitychange', visibility);
		return () => { media.removeEventListener('change', preference); document.removeEventListener('visibilitychange', visibility); };
	});
	context.eventEmitter.subscribeOnMount({
		scatterWinsShow: () => scene?.accent(.25 + Math.min(3, context.stateGame.tumbleChain - 1) * .12),
		hypnoWatchReveal: () => scene?.accent(.55),
		hypnoWatchDrop: ({ drops }) => scene?.accent(drops.some(drop => drop.value >= 100) ? 1 : .55),
		winShow: () => (handledWin = false),
		winUpdate: ({ winLevelData }) => {
			if (handledWin || winLevelData.type !== 'big' || document.hidden || context.stateLayout.showLoadingScreen) return;
			handledWin = true;
			scene?.burstProps();
		},
	});
	onDestroy(() => { disposed = true; ticker?.remove(tick); scene?.destroy(); scene = undefined; });
</script>
