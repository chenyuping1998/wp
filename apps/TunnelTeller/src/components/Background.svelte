<script lang="ts">
	import { Container, Rectangle, Sprite, Graphics } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { getContext } from '../game/context';
	import { clock } from '../game/clock.svelte';
	import { BONUS, BOARD_SIZES, GREY } from '../game/constants';
	import { FRAME_SCALE } from '../game/stageLayout';

	const context = getContext();
	const t = $derived(clock.now / 1000);
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.width / canvas.height < 0.8);
	const bonus = $derived(context.stateGame.scene === 'freegame');
	const plate = $derived(portrait ? [1080, 1920] : [1920, 1080]);
	const cover = $derived.by(() => {
		const s = Math.max(canvas.width / plate[0], canvas.height / plate[1]);
		return { width: plate[0] * s, height: plate[1] * s, x: (canvas.width - plate[0] * s) / 2, y: (canvas.height - plate[1] * s) / 2 };
	});
	// Keep the moving scenery in the left gutter, clear of the cast's full reach.
	// Portrait uses a vertical column outside the collecting hand's sweep.
	const props = $derived.by(() => {
		if (portrait) return { x: canvas.width * 0.06, y: canvas.height * 0.15, size: Math.min(32, canvas.width * 0.075), column: true };
		const main = context.stateLayoutDerived.mainLayout();
		const b = bonus ? context.stateGameDerived.bonusLayout() : context.stateGameDerived.boardLayout();
		const width = bonus ? BONUS.width : BOARD_SIZES.width * FRAME_SCALE;
		const room = canvas.width / 2 + (b.x - width * b.scale / 2 - main.width / 2) * main.scale;
		return { x: room * 0.17, y: canvas.height * 0.10, size: Math.max(12, Math.min(45, room * 0.23)), column: false };
	});
	const dust = Array.from({ length: 12 }, (_, i) => ({ x: (i * 0.618) % 1, y: (i * 0.377) % 1, r: 1 + i % 3 }));
</script>

<Rectangle {...canvas} backgroundColor={GREY.paper} zIndex={-3} />
<FadeContainer show={!bonus} duration={600} zIndex={-2}>
	<Sprite key={portrait ? 'ttBgBasePortrait' : 'ttBgBase'} {...cover} />
</FadeContainer>
<FadeContainer show={bonus} duration={600} zIndex={-1}>
	<Sprite key={portrait ? 'ttBgBonusPortrait' : 'ttBgBonus'} {...cover} />
</FadeContainer>

<Container x={props.x} y={props.y}>
	<Container rotation={Math.sin(t * (bonus ? 0.7 : 0.95)) * 0.075}>
		<Sprite key={bonus ? 'ttObjLamp' : 'ttObjLantern'} anchor={{ x: 0.5, y: 0 }} width={props.size} height={props.size * 1.3} />
		<Graphics y={props.size * 0.84} draw={(g) => {
			g.clear();
			g.ellipse(0, 0, props.size * 0.045, props.size * (0.1 + 0.025 * Math.sin(t * 11))).fill({ color: GREY.glow, alpha: 0.65 + 0.2 * Math.sin(t * 9) });
		}} />
	</Container>
	<Container x={props.column ? 0 : props.size * 1.15} y={props.size * (props.column ? 1.8 : 0.65)}>
		{#if bonus}
			<Sprite key="ttObjClock" anchor={0.5} width={props.size} height={props.size} />
			<Sprite key="ttObjHourHand" anchor={{ x: 0.12, y: 0.5 }} width={props.size * 0.33} height={props.size * 0.12} rotation={t * 0.045 - 1.3} />
			<Sprite key="ttObjMinuteHand" anchor={{ x: 0.08, y: 0.5 }} width={props.size * 0.43} height={props.size * 0.08} rotation={t * 0.2 - 1.3} />
		{:else}
			<Sprite key="ttObjWheel" anchor={0.5} width={props.size * 0.78} height={props.size * 0.78} rotation={t * 0.22} />
		{/if}
	</Container>
	<Container y={props.size * (props.column ? 3.6 : 0.65)} x={(props.column ? 0 : props.size * 2.4) + Math.sin(t * 0.65) * props.size * 0.1} rotation={bonus ? Math.sin(t * 0.8 + 2) * 0.055 : Math.sin(t * 1.4) * 0.018}>
		<Sprite key={bonus ? 'ttObjLantern' : 'ttObjCart'} anchor={0.5} width={props.size * 1.1} height={props.size * (bonus ? 1.2 : 0.7)} />
	</Container>
</Container>

<Graphics draw={(g) => {
	g.clear();
	for (const m of dust) {
		const y = ((m.y - t * 0.008) % 1 + 1) % 1;
		g.circle((m.x + Math.sin(t * 0.4 + m.y * 9) * 0.01) * canvas.width, y * canvas.height, m.r);
		g.fill({ color: GREY.light, alpha: 0.2 });
	}
}} />
