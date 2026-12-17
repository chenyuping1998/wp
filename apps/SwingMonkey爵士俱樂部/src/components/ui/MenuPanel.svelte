<script lang="ts">
	// 12-11 選單面板（參考 Remote Play《Gumbo Gusher》：選單鈕正上方的一塊深色小面板，
	// 標題 ▶ MENU＋關閉、SOUND 開關、MUSIC／EFFECTS 兩條滑桿、▶ GAME INFO 按鈕）。
	// 共用 bar 的 uiTheme.customMenu 掛點會在 stateUi.menuOpen 時畫它，取代一排圓鈕。
	// 顏色每次都從 uiTheme 讀（各 skin 自動跟著變）；這款自己的造型在 LOOK。
	// 原本選單裡的 SETTINGS 只有三條音量滑桿，現在直接放在面板上，所以不再列出。
	import { onMount } from 'svelte';
	import { stateModal, stateSound } from 'state-shared';
	import { Container, Graphics, Rectangle, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { uiTheme, i18nDerived } from 'components-ui-pixi';
	import { gameText } from '../../game/i18nText';
	import { eventEmitter } from '../../game/eventEmitter';

	type Props = { x: number; bottom: number; close: () => void };
	const props: Props = $props();

	// ── LOOK（爵士俱樂部）：裝飾藝術牌——削角、雙框線（外框主色、內框邊色）；
	//    標題前是一個八分音符，按鈕也削角 ─────────────────────────────────
	type Theme = { panel: number; edge: number; accent: number; on: number; text: number; dim: number };
	const chamfer = (g: PixiGraphics, x: number, y: number, w: number, h: number, c: number) =>
		g.poly([x + c, y, x + w - c, y, x + w, y + c, x + w, y + h - c, x + w - c, y + h, x + c, y + h, x, y + h - c, x, y + c]);
	const drawPanel = (g: PixiGraphics, w: number, h: number, t: Theme) => {
		g.clear();
		chamfer(g, 0, 6, w, h, 16);
		g.fill({ color: 0x000000, alpha: 0.4 });
		chamfer(g, 0, 0, w, h, 16);
		g.fill({ color: t.panel });
		g.stroke({ width: 2.5, color: t.accent });
		chamfer(g, 6, 6, w - 12, h - 12, 12);
		g.stroke({ width: 1.5, color: t.edge === t.panel ? t.text : t.edge, alpha: 0.6 });
	};
	const drawMarker = (g: PixiGraphics, c: number) => {
		g.clear();
		g.ellipse(7, 8, 7, 5);
		g.fill({ color: c });
		g.rect(12, -13, 2.5, 21);
		g.fill({ color: c });
		g.poly([14.5, -13, 22, -6, 20, -3, 14.5, -8]);
		g.fill({ color: c });
	};
	const drawButton = (g: PixiGraphics, w: number, h: number, t: Theme, on: boolean) => {
		g.clear();
		chamfer(g, 0, 0, w, h, 10);
		g.fill({ color: on ? t.accent : t.panel });
		g.stroke({ width: 2.5, color: t.accent });
	};

	const W = 380;
	const PAD = 22;
	const ROW = 58;
	const BTN = 62;
	const HEAD = 62;
	const rows = $derived([
		{ k: 'gameRules' as const, label: gameText('menuGameInfo') },
		{ k: 'payTable' as const, label: i18nDerived.payTable() },
	]);
	const H = $derived(HEAD + ROW * 3 + 14 + rows.length * (BTN + 12) + PAD - 12);
	const left = $derived(Math.max(16, props.x - 56));
	const top = $derived(props.bottom - 18 - H);

	const theme = $derived({
		panel: uiTheme.barFill ?? uiTheme.panelFill,
		edge: uiTheme.panelBorder,
		accent: uiTheme.buttonFillLight,
		on: uiTheme.buttonFillActive ?? uiTheme.buttonFillLight,
		text: uiTheme.labelFill,
		dim: uiTheme.buttonFillDisabled,
		font: uiTheme.fontFamily,
	});
	const txt = (size: number, fill: number, spacing = 1) => ({
		fontFamily: theme.font,
		fontWeight: '400' as const,
		fontSize: size,
		fill,
		letterSpacing: spacing,
	});

	// pop: rises 14 and fades in over 170ms (the competitor's panel pops out of the button)
	let pop = $state(0);
	onMount(() => {
		const t0 = performance.now();
		let raf = 0;
		const tick = () => {
			pop = Math.min(1, (performance.now() - t0) / 170);
			if (pop < 1) raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
	const ease = $derived(1 - (1 - pop) ** 3);

	const press = () => eventEmitter.broadcast({ type: 'soundPressGeneral' } as never);

	// SOUND: the master switch, remembering its level
	let lastMaster = stateSound.volumeValueMaster || 50;
	const soundOn = $derived(stateSound.volumeValueMaster > 0);
	const toggleSound = () => {
		press();
		if (soundOn) {
			lastMaster = stateSound.volumeValueMaster;
			stateSound.volumeValueMaster = 0;
		} else stateSound.volumeValueMaster = lastMaster || 50;
	};

	// MUSIC / EFFECTS: drag anywhere once grabbed; the bottom 4% snaps to a true 0
	// (Stake review 11-19: a quick flick must reach silence)
	const TRACK = { x0: 168, x1: W - PAD - 10 };
	let dragging = $state<null | 'music' | 'sfx'>(null);
	const setLevel = (k: 'music' | 'sfx', localX: number) => {
		const v = Math.round(Math.max(0, Math.min(1, (localX - TRACK.x0) / (TRACK.x1 - TRACK.x0))) * 100);
		const level = v <= 4 ? 0 : v;
		if (k === 'music') stateSound.volumeValueMusic = level;
		else stateSound.volumeValueSoundEffect = level;
	};
	const sliders = $derived([
		{ k: 'music' as const, label: gameText('menuMusic'), value: stateSound.volumeValueMusic },
		{ k: 'sfx' as const, label: gameText('menuEffects'), value: stateSound.volumeValueSoundEffect },
	]);

	let hover = $state<string | null>(null);
	const open = (k: 'gameRules' | 'payTable') => {
		press();
		stateModal.modal = { name: k };
		props.close();
	};
</script>

<Container x={left} y={top + 14 * (1 - ease)} alpha={ease} eventMode="static">
	<!-- panel -->
	<Graphics draw={(g: PixiGraphics) => drawPanel(g, W, H, theme)} />

	<!-- head: marker + MENU, close -->
	<Container x={PAD} y={HEAD / 2 + 4}>
		<Graphics draw={(g: PixiGraphics) => drawMarker(g, theme.accent)} />
		<Text x={30} anchor={{ x: 0, y: 0.5 }} text={i18nDerived.menu()} style={txt(28, theme.text, 2)} />
	</Container>
	<Container
		x={W - PAD - 16}
		y={HEAD / 2 + 4}
		eventMode="static"
		cursor="pointer"
		onpointerover={() => (hover = 'x')}
		onpointerout={() => (hover = null)}
		onpointerup={() => {
			press();
			props.close();
		}}
	>
		<Rectangle anchor={0.5} width={40} height={40} alpha={0.001} backgroundColor={0x000000} />
		<Graphics
			draw={(g: PixiGraphics) => {
				g.clear();
				const r = 10;
				g.moveTo(-r, -r).lineTo(r, r).moveTo(r, -r).lineTo(-r, r);
				g.stroke({ width: 3.5, color: hover === 'x' ? theme.accent : theme.text, cap: 'round' });
			}}
		/>
	</Container>
	<Graphics
		draw={(g: PixiGraphics) => {
			g.clear();
			g.rect(PAD, HEAD + 2, W - PAD * 2, 2);
			g.fill({ color: theme.edge, alpha: 0.9 });
		}}
	/>

	<!-- SOUND toggle -->
	<Container y={HEAD + 6} eventMode="static" cursor="pointer" onpointerup={toggleSound}>
		<Rectangle width={W} height={ROW} alpha={0.001} backgroundColor={0x000000} />
		<Text x={PAD} y={ROW / 2} anchor={{ x: 0, y: 0.5 }} text={gameText('menuSound')} style={txt(20, theme.text)} />
		<Text
			x={W - PAD - 74}
			y={ROW / 2}
			anchor={{ x: 1, y: 0.5 }}
			text={soundOn ? gameText('menuOn') : gameText('menuOff')}
			style={txt(18, soundOn ? theme.text : theme.dim)}
		/>
		<Graphics
			draw={(g: PixiGraphics) => {
				g.clear();
				const w = 62;
				const h = 30;
				const x = W - PAD - w;
				const y = ROW / 2 - h / 2;
				g.roundRect(x, y, w, h, h / 2);
				g.fill({ color: soundOn ? theme.on : theme.dim });
				g.circle(soundOn ? x + w - h / 2 : x + h / 2, ROW / 2, h / 2 - 4);
				g.fill({ color: theme.text });
			}}
		/>
	</Container>

	<!-- MUSIC / EFFECTS -->
	{#each sliders as sl, j (sl.k)}
		<Container
			y={HEAD + 6 + ROW * (j + 1)}
			eventMode="static"
			cursor="pointer"
			onpointerdown={(e) => {
				dragging = sl.k;
				setLevel(sl.k, e.getLocalPosition(e.currentTarget).x);
			}}
			onglobalpointermove={(e) => {
				if (dragging === sl.k) setLevel(sl.k, e.getLocalPosition(e.currentTarget).x);
			}}
			onpointerup={() => (dragging = null)}
			onpointerupoutside={() => (dragging = null)}
		>
			<Rectangle width={W} height={ROW} alpha={0.001} backgroundColor={0x000000} />
			<Text x={PAD} y={ROW / 2} anchor={{ x: 0, y: 0.5 }} text={sl.label} style={txt(20, sl.value > 0 ? theme.text : theme.dim)} />
			<Graphics
				draw={(g: PixiGraphics) => {
					g.clear();
					const y = ROW / 2;
					g.roundRect(TRACK.x0, y - 3, TRACK.x1 - TRACK.x0, 6, 3);
					g.fill({ color: theme.dim });
					const x = TRACK.x0 + ((TRACK.x1 - TRACK.x0) * sl.value) / 100;
					if (x > TRACK.x0) {
						g.roundRect(TRACK.x0, y - 3, x - TRACK.x0, 6, 3);
						g.fill({ color: theme.accent });
					}
					g.circle(x, y, dragging === sl.k ? 13 : 11);
					g.fill({ color: theme.text });
					g.stroke({ width: 3, color: theme.accent });
				}}
			/>
		</Container>
	{/each}

	<!-- ▶ GAME INFO / ▶ PAY TABLE -->
	{#each rows as row, i (row.k)}
		<Container
			x={PAD}
			y={HEAD + 6 + ROW * 3 + 14 + i * (BTN + 12)}
			eventMode="static"
			cursor="pointer"
			onpointerover={() => (hover = row.k)}
			onpointerout={() => (hover = null)}
			onpointerup={() => open(row.k)}
		>
			<Graphics draw={(g: PixiGraphics) => drawButton(g, W - PAD * 2, BTN, theme, hover === row.k)} />
			<Graphics
				draw={(g: PixiGraphics) => {
					g.clear();
					g.poly([22, BTN / 2 - 9, 36, BTN / 2, 22, BTN / 2 + 9]);
					g.fill({ color: hover === row.k ? theme.panel : theme.accent });
				}}
			/>
			<Text x={50} y={BTN / 2} anchor={{ x: 0, y: 0.5 }} text={row.label} style={txt(22, hover === row.k ? theme.panel : theme.text, 1.5)} />
		</Container>
	{/each}
</Container>
