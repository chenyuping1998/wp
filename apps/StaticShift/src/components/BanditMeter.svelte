<script lang="ts" module>
	export type EmitterEventBanditMeter = {
		type: 'banditLevelUp';
		level: number;
		mult: number;
		spinsAdded: number;
	};
</script>

<script lang="ts">
	// The rung-up moment in free spins: the meter crossed a threshold, so the
	// feature just got longer AND every later collection got bigger. That is the
	// best news the feature can give short of a big collection, so it gets the
	// screen: a paper poster slams onto the board with "+10 EXTRA SPINS" and the
	// new "COLLECT ×N", holds, and lifts away. The ticket (FreeSpinCounter)
	// updates underneath it.
	//
	// One rAF clock, no setInterval; the handler awaits the whole beat.
	import { onDestroy } from 'svelte';
	import { MainContainer } from 'components-layout';
	import { Container, Rectangle, Sprite, Text } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { GAME_FONT, GAME_FONT_WEIGHT, NUMBER_FONT, spaced } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import { SYMBOL_SIZE } from '../game/constants';

	const context = getContext();

	const RED = 0xe7aa53;
	const GREEN = 0x535e88;
	const INK = 0x15191f;
	const YELLOW = 0xf4c21b;

	const IN_MS = 240;
	const HOLD_MS = 1050;
	const TOP_HOLD_MS = 1300;
	const OUT_MS = 210;
	const CONTACT_MS = IN_MS * 0.72;
	const LAMP_GAP_MS = 95;

	let active = $state(false);
	let t = $state(0);
	let mult = $state(1);
	let spins = $state(0);
	let level = $state(1);
	const topRung = $derived(level >= 3);
	const holdMs = $derived(topRung ? TOP_HOLD_MS : HOLD_MS);
	const lamps = [1, 2, 3];
	let raf = 0;
	let finish: (() => void) | undefined;

	// the same radio faceplate (fs_plate, 920×720) as the free-spins intro and
	// the opening cards, so the feature's news reads as one family of plaques;
	// its paper sits at x .18–.87 / y .09–.92, so text centres on (.525, .505)
	const W = SYMBOL_SIZE * 4.6;
	const H = (W * 720) / 920;
	const PX = W * 0.025;
	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const peakScale = $derived(Math.max(1, Math.min(1.7, layout.width * 0.92 / W)));
	const fit = (text: string, size: number, width: number) => Math.min(size, width / (text.length * 0.62));

	const pose = $derived.by(() => {
		if (t < IN_MS) {
			const k = t / IN_MS;
			const scale = 1 + (peakScale - 1) * (1 - Math.min(1, k / .72)) ** 2;
			return { scale, alpha: Math.min(1, k * 2), rot: -0.12 * (1 - k), scrim: k };
		}
		if (t < IN_MS + holdMs) return { scale: 1, alpha: 1, rot: 0, scrim: 1 };
		const k = Math.min(1, (t - IN_MS - holdMs) / OUT_MS);
		return { scale: 1 - 0.1 * k, alpha: 1 - k, rot: 0.06 * k, scrim: 1 - k };
	});

	const stop = () => {
		cancelAnimationFrame(raf);
		active = false;
		finish?.();
		finish = undefined;
	};
	onDestroy(stop);

	context.eventEmitter.subscribeOnMount({
		banditLevelUp: async (event) => {
			await context.eventEmitter.broadcastAsync({ type: 'winCardExit' });
			await new Promise<void>((resolve) => {
				stop();
				finish = resolve;
				mult = event.mult;
				spins = event.spinsAdded;
				level = event.level;
				t = 0;
				active = true;
				const start = performance.now();
				const duration = IN_MS + (event.level >= 3 ? TOP_HOLD_MS : HOLD_MS) + OUT_MS;
				let hit = false;
				const step = (now: number) => {
					t = Math.max(0, now - start);
					if (!hit && t >= CONTACT_MS) {
						hit = true;
						context.eventEmitter.broadcast({ type: 'soundLadderUp', level: event.level });
						context.eventEmitter.broadcast({ type: 'boardFrameImpact', kind: 'upgrade', strength: 0.8 + 0.26 * event.level });
						performance.mark('staticshift:upgrade-contact');
					}
					if (t < duration) raf = requestAnimationFrame(step);
					else stop();
				};
				raf = requestAnimationFrame(step);
			});
		},
	});
</script>

{#if active}
	<MainContainer>
		<Rectangle
			width={layout.width}
			height={layout.height}
			backgroundColor={INK}
			alpha={0.45 * pose.scrim}
		/>
		<Container x={layout.width / 2} y={layout.height * 0.45} scale={pose.scale} rotation={pose.rot} alpha={pose.alpha}>
			<Sprite key="gbFsSign" anchor={0.5} width={W} height={H} />
			{#each lamps as lamp (lamp)}
				{@const since = t - CONTACT_MS - (lamp - 1) * LAMP_GAP_MS}
				{@const lit = lamp <= level && since >= 0}
				{@const pulse = lit ? Math.max(0, 1 - since / 220) : 0}
				{@const x = PX + (lamp - 2) * W * 0.08}
				<Rectangle
					x={x - W * 0.025}
					y={H * 0.38}
					width={W * 0.05}
					height={H * 0.024}
					backgroundColor={lit ? YELLOW : INK}
					alpha={lit ? 0.95 : 0.72}
				/>
				{#if pulse > 0}
					<Sprite key="fxGlow" anchor={0.5} {x} y={H * 0.392} width={W * 0.14} height={H * 0.11} tint={YELLOW} blendMode="add" alpha={pulse * 0.66} />
				{/if}
			{/each}
			<Text
				anchor={0.5}
				x={PX}
				y={-H * 0.22}
				text={`+${spins} ${gameText('extraSpins')}`}
				style={{ fontFamily: GAME_FONT, fontSize: fit(`+${spins} ${gameText('extraSpins')}`, W * 0.075, W * 0.62), fontWeight: GAME_FONT_WEIGHT, letterSpacing: spaced(2), fill: GREEN }}
			/>
			<Text
				anchor={0.5}
				x={PX}
				y={H * 0.02}
				text={gameText('collect')}
				style={{ fontFamily: GAME_FONT, fontSize: fit(gameText('collect'), W * 0.065, W * 0.62), fontWeight: GAME_FONT_WEIGHT, letterSpacing: spaced(2), fill: INK }}
			/>
			<Text
				anchor={0.5}
				x={PX}
				y={H * 0.23}
				text={`×${mult}`}
				style={{ fontFamily: NUMBER_FONT, fontSize: W * 0.17, fontWeight: '400', letterSpacing: spaced(2), fill: topRung ? YELLOW : RED, stroke: { color: INK, width: 5 } }}
			/>
		</Container>
	</MainContainer>
{/if}
