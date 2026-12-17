<script lang="ts">
	/**
	 * The loading page as a poster (2026-12-05, Stone: 「讀取頁設計要重做，可參考噴漆猴」), laid out the way Spray
	 * Monkey's is: the night-street plate under an indigo vignette, the shop sign (logo) and an indigo progress plate
	 * on the left, the fox shopkeeper 阿稻 large on the right in her cheer drawing, breathing; once loaded, the
	 * three features turn over one at a time under the bar. English throughout (house rule: the loading page never
	 * follows the interface language). Colours are the bar's (ui/MummyBar.svelte).
	 */
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { MainContainer } from 'components-layout';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import { getContext } from '../game/context';
	import { everyFrame } from '../game/frameLoop';
	import { GAME_FONT, NUMBER_FONT } from '../game/fonts';
	import config from '../game/config';
	import PressToContinue from './PressToContinue.svelte';

	type Props = { onloaded: () => void; onstart: () => void };
	const props: Props = $props();
	const context = getContext();

	const INDIGO = 0x1b2a47;
	const DEEP = 0x0f1a30;
	const OCHRE = 0xe8b64a;
	const PAPER = 0xf4ead2;

	let progressValue = $state(0);
	let elapsed = $state(0);
	$effect(() => {
		let last = performance.now();
		return everyFrame(() => {
			const now = performance.now();
			const dt = Math.min(0.1, (now - last) / 1000);
			last = now;
			elapsed += dt;
			// the real count of the assets loading behind the page (pixi-svelte loadingProgress), held under 98 until all are in
			const target = context.stateApp.loaded ? 100 : Math.min(98, Math.max(4, context.stateApp.loadingProgress));
			if (progressValue < target) progressValue = Math.min(target, progressValue + 90 * dt);
		});
	});

	const main = $derived(context.stateLayoutDerived.mainLayout());
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(main.height > main.width);
	const platePortrait = $derived(canvas.width / canvas.height < 0.8);
	const plate = $derived(platePortrait ? { key: 'ttBgBasePortrait', w: 1080, h: 1920 } : { key: 'ttBgBase', w: 1920, h: 1080 });
	const cover = $derived(Math.max(canvas.width / plate.w, canvas.height / plate.h));

	const TIPS = [
		{ title: 'GOLD COINS', text: `Coins land worth ${config.coinMults.min}× to ${config.coinMults.max}×` },
		{ title: 'POUCH WILD', text: 'The gold pouch WILD gathers every coin in view' },
		{ title: 'FIREWORK BONUS', text: `${config.bonusTrigger} fireworks open the BONUS` },
	];
	const tip = $derived(TIPS[Math.floor(elapsed / 3.2) % TIPS.length]);
	const tipFade = $derived(Math.min(1, ((elapsed % 3.2) / 0.35), (3.2 - (elapsed % 3.2)) / 0.35));

	const colX = $derived(main.width * (portrait ? 0.5 : 0.32));
	const logoW = $derived(Math.min(portrait ? 660 : 640, main.width * (portrait ? 0.8 : 0.46)));
	const logoY = $derived(main.height * (portrait ? 0.14 : 0.3));
	const barW = $derived(Math.min(portrait ? 600 : 520, main.width * (portrait ? 0.8 : 0.4)));
	const barY = $derived(main.height * (portrait ? 0.76 : 0.6));
	// the hero: fox-win8 (456 x 620), feet on the ground line
	const heroH = $derived(main.height * (portrait ? 0.42 : 0.78));
	const heroX = $derived(main.width * (portrait ? 0.5 : 0.78));
	const heroY = $derived(main.height * (portrait ? 0.66 : 0.97));
	const breath = $derived(0.5 - 0.5 * Math.cos((elapsed / 2.4) * Math.PI * 2));

	const caption = (size: number, fill: number) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill, letterSpacing: 2 });
	let tipW = $state(1);

	/** indigo vignette: the plate stays lit behind the fox, darkened under the sign and the bar (no flat grey scrim) */
	const drawVignette = (g: PixiGraphics) => {
		g.clear();
		const w = canvas.width;
		const h = canvas.height;
		const N = 28;
		for (let i = 0; i < N; i++) {
			const u = i / N;
			if (portrait) {
				g.rect(0, h * u, w, h / N + 1).fill({ color: DEEP, alpha: 0.12 + 0.5 * Math.abs(u - 0.45) ** 1.4 });
			} else {
				g.rect(w * u * 0.7, 0, (w * 0.7) / N + 1, h).fill({ color: DEEP, alpha: 0.62 * (1 - u) ** 1.3 });
			}
		}
		g.rect(0, 0, w, h * 0.12).fill({ color: DEEP, alpha: 0.25 });
		g.rect(0, h * 0.88, w, h * 0.12).fill({ color: DEEP, alpha: 0.35 });
	};
</script>

<Sprite key={plate.key} anchor={0.5} x={canvas.width / 2} y={canvas.height / 2} width={plate.w * cover} height={plate.h * cover} />
<Graphics draw={drawVignette} />
<MainContainer>
	<!-- the fox, a soft ground shadow under her, breathing -->
	<Graphics
		x={heroX}
		y={heroY}
		draw={(g: PixiGraphics) => {
			g.clear();
			g.ellipse(0, 0, heroH * 0.3, heroH * 0.035).fill({ color: DEEP, alpha: 0.45 });
		}}
	/>
	<Sprite
		key="tt43d_fox_win8"
		anchor={{ x: 0.5, y: 0.985 }}
		x={heroX}
		y={heroY}
		width={heroH * (456 / 620) * (1 + 0.012 * breath)}
		height={heroH * (1 + 0.026 * breath)}
	/>

	<Sprite key="ttLogo" anchor={0.5} x={colX} y={logoY} width={logoW} height={logoW * 0.375} />

	<!-- the progress plate -->
	<Container x={colX} y={barY}>
		<Graphics
			draw={(g: PixiGraphics) => {
				g.clear();
				g.roundRect(-barW / 2, -34, barW, 68, 18).fill({ color: INDIGO, alpha: 0.95 }).stroke({ width: 3, color: OCHRE });
				g.roundRect(-barW / 2 + 22, 10, barW - 44, 9, 4.5).fill({ color: DEEP });
				const w = ((barW - 44) * progressValue) / 100;
				if (w > 2) g.roundRect(-barW / 2 + 22, 10, w, 9, 4.5).fill({ color: OCHRE });
			}}
		/>
		<Text
			anchor={0.5}
			y={-11}
			text={context.stateApp.loaded ? 'READY' : `LOADING ${Math.round(progressValue)}%`}
			style={caption(portrait ? 24 : 20, PAPER)}
		/>
		<FadeContainer show={context.stateApp.loaded}>
			<Container y={70} alpha={tipFade} scale={Math.min(1, barW / tipW)}>
				<Text anchor={{ x: 0.5, y: 0 }} text={tip.title} style={caption(portrait ? 26 : 22, OCHRE)} />
				<Text
					anchor={{ x: 0.5, y: 0 }}
					y={portrait ? 36 : 31}
					text={tip.text}
					style={{ fontFamily: GAME_FONT, fontWeight: '600' as const, fontSize: portrait ? 22 : 18, fill: PAPER, stroke: { color: DEEP, width: 4, join: 'round' as const } }}
					onresize={({ width }) => (tipW = Math.max(1, width))}
				/>
			</Container>
		</FadeContainer>
	</Container>
	<!-- the number face is only for figures: keep it referenced so the font is warm by the time the bar shows -->
	<Text alpha={0} text="0" style={{ fontFamily: NUMBER_FONT, fontSize: 2 }} />
</MainContainer>
<FadeContainer show={context.stateApp.loaded}>
	<PressToContinue
		label="PRESS ANYWHERE TO CONTINUE"
		onpress={() => {
			props.onstart();
			props.onloaded();
		}}
	/>
</FadeContainer>
