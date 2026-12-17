<script lang="ts">
	import type { Snippet } from 'svelte';
	import { onMount } from 'svelte';

	import { Container, Graphics, type Sizes } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { MainContainer } from 'components-layout';
	import { Tween } from 'svelte/motion';
	import { backOut, cubicOut } from 'svelte/easing';

	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';
	import { SIGN } from '../game/meshWin';
	import { SIGN_CANVAS, signTextOffset, type SignEnv } from '../game/meshWin/fsSign';
	import type { Pose, Rig } from '../game/meshWin/meshRig';
	import PropMesh from './PropMesh.svelte';

	// A heavy laboratory display lifts into position and powers up its two rails.
	type Props = {
		children: Snippet<[{ sizes: Sizes }]>;
	};

	const props: Props = $props();

	const context = getContext();
	const SIGN_RATIO = 920 / 720;
	const SIGN_WIDTH = SYMBOL_SIZE * BOARD_DIMENSIONS.x * 0.98;
	const SIGN_SIZES = { width: SIGN_WIDTH, height: SIGN_WIDTH / SIGN_RATIO };
	// THE DARK WINDOW of the display, measured on fs_sign.webp: x 10.2-89.6 %, y 34.3-65.2 %. Text is laid out
	// inside it, so nothing touches the copper frame (it used to be given 78 % x 75 % of the whole sign, which
	// put the titles on the top rail and the total on the bottom one).
	const WINDOW = { x0: 0.102, x1: 0.896, y0: 0.343, y1: 0.652 };
	const TEXT_AREA = {
		width: SIGN_SIZES.width * (WINDOW.x1 - WINDOW.x0),
		height: SIGN_SIZES.height * (WINDOW.y1 - WINDOW.y0),
	};
	const WINDOW_CENTRE = { x: SIGN_SIZES.width * ((WINDOW.x0 + WINDOW.x1) / 2 - 0.5), y: SIGN_SIZES.height * ((WINDOW.y0 + WINDOW.y1) / 2 - 0.5) };

	const dropY = new Tween(SIGN_SIZES.height * .38);
	const liftScale = new Tween(.84);
	const liftAlpha = new Tween(0);
	const swing = new Tween(0);

	// The sign's MESH (game/meshWin/fsSign.ts): it lands — the board squashes,
	// the planks rattle top to bottom — then breathes. Its clock starts with
	// the drop, which fsSign.SIGN_LAND_MS is timed against. setInterval, not
	// the frame loop, like the other meshes: it keeps time in a hidden tab.
	let signEnv = $state<SignEnv>({ t: 0 });
	// the text rides the middle plank
	let textOffset = $state({ x: 0, y: 0 });
	const UNIT = SIGN_SIZES.width / SIGN_CANVAS[0];
	const onpose = (rig: Rig, pose: Pose) => {
		const [x, y] = signTextOffset(rig, pose);
		textOffset = { x: x * UNIT, y: y * UNIT };
	};

	onMount(() => {
		let alive = true;
		const started = Date.now();
		const clock = setInterval(() => (signEnv = { t: Date.now() - started }), 16);
		dropY.set(0, { duration: 440, easing: backOut });
		liftAlpha.set(1, { duration: 180, easing: cubicOut });
		(async () => {
			await liftScale.set(1.055, { duration: 280, easing: cubicOut });
			if (alive) await liftScale.set(1, { duration: 260, easing: cubicOut });
		})();
		(async () => {
			await swing.set(.012, { duration: 140, easing: cubicOut, delay: 220 });
			if (alive) await swing.set(-.008, { duration: 170, easing: cubicOut });
			if (alive) await swing.set(0, { duration: 240, easing: cubicOut });
		})();
		return () => { alive = false; clearInterval(clock); };
	});
	const drawPower = (g: PixiGraphics) => {
		g.clear(); const k=SIGN_SIZES.width/600,t=signEnv.t;
		for(const side of [-1,1]){
			const x=side*SIGN_SIZES.width*.39;
			g.roundRect(x-5*k,-38*k,10*k,76*k,4*k).fill({color:0x10242c}).stroke({color:0xc47a3a,width:1.5*k});
			for(let i=0;i<3;i++)g.roundRect(x-2.4*k,-29*k+i*23*k,4.8*k,13*k,2*k).fill({color:t>170+i*110?0x4ff0c8:0x1b4045,alpha:t<650?1:.65+.15*Math.sin(t/550+i)});
		}
	};
</script>

<MainContainer>
	<Container
		x={context.stateGameDerived.boardLayout().x}
		y={context.stateGameDerived.boardLayout().y + dropY.current}
		rotation={swing.current}
		scale={liftScale.current}
		alpha={liftAlpha.current}
	>
		<!-- drawn through its mesh (game/meshWin/fsSign.ts), same box -->
		<PropMesh spec={SIGN} env={signEnv} anchor={0.5} {...SIGN_SIZES} {onpose} />
		<Graphics label="Volt powered feature display" draw={drawPower} />
		<!-- children sit centred on the dark window, riding the plate as it rattles -->
		<Container x={WINDOW_CENTRE.x + textOffset.x} y={WINDOW_CENTRE.y + textOffset.y}>
			{@render props.children({ sizes: TEXT_AREA })}
		</Container>
	</Container>
</MainContainer>
