<script lang="ts" module>
	export type EmitterEventWin =
		| { type: 'boardNumber'; amount: number; to: number; hold: boolean }
		| { type: 'bigWinShow'; amount: number }
		| { type: 'wincapShow'; amount: number };
</script>

<script lang="ts">
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { stateBet } from 'state-shared';

	import GoldText from './GoldText.svelte';
	import WinCoins from './WinCoins.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import { getContext } from '../game/context';
	import { REF_TIMING } from '../game/refTiming';
	import { BIG_WIN_LEVELS } from '../game/constants';
	import { UI_COLORS } from '../game/palette';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT, TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';

	/**
	 * Win presentation tiers (SPEC §2.7), amounts in book units (100 = 1x):
	 *
	 *   boardNumber  10x-25x: the number counts up in the middle of the board,
	 *                ease-out, at most 1.5 s, holds 0.7 s. For >= 25x it counts
	 *                only to 25x and hands over to the big-win screen.
	 *   bigWinShow   one level per boundary: BIG (to 50x), SUPER (to 100x), MEGA
	 *                (to the total); each level 3.0 s, the number stops exactly
	 *                on the boundary before the next level; 1.0 s hold, 0.25 s
	 *                close. A tap skips to the final amount.
	 *   wincapShow   MAX WIN banner at 20,000x; the round closes after it.
	 *
	 * Each level is its own screen (SPEC §3.1): BIG = the fox, SUPER = the
	 * butcher, MEGA = the boss, on win_big/super/mega_bg with the hanging
	 * wooden title plate; MAX WIN keeps the MEGA screen. The number sits on its
	 * own ink plate, never on the art. Turbo: REF_TIMING turbo values.
	 */
	const context = getContext();

	const LEVEL_TEXT = ['BIG WIN', 'SUPER WIN', 'MEGA WIN'];
	const LEVEL_BG = ['bbWinBigBg', 'bbWinSuperBg', 'bbWinMegaBg'];
	const LEVEL_PERSON = ['bbFox', 'bbButcher', 'bbBoss'];
	/** native sizes (manifest_1114.json) for aspect ratios */
	const PERSON_SIZE: Record<string, [number, number]> = { bbFox: [558, 1400], bbButcher: [769, 1400], bbBoss: [738, 1400] };
	const TITLE_PLATE = { w: 910, h: 280 };

	let boardShow = $state(false);
	let boardValue = $state(0);
	let bigShow = $state(false);
	let bigValue = $state(0);
	let bigLevel = $state(0);
	let levelPunch = $state(0);
	let capShow = $state(false);
	let capValue = $state(0);
	let skip = false;

	const turbo = () => stateBet.isTurbo;
	const wait = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));
	const animate = (ms: number, step: (p: number) => void) =>
		new Promise<void>((resolve) => {
			const start = performance.now();
			const frame = (now: number) => {
				const p = skip ? 1 : Math.min(1, (now - start) / Math.max(1, ms));
				step(p);
				if (p < 1) requestAnimationFrame(frame);
				else resolve();
			};
			requestAnimationFrame(frame);
		});
	const easeOut = (p: number) => 1 - (1 - p) ** 3;

	/** board centre in MainContainer units */
	const centre = $derived.by(() => {
		const b = context.stateGameDerived.boardLayout();
		return { x: b.x, y: b.y, w: b.width * b.scale, h: b.height * b.scale };
	});

	context.eventEmitter.subscribeOnMount({
		boardNumber: async ({ to, hold }) => {
			skip = false;
			boardShow = true;
			boardValue = 0;
			const count = (turbo() ? REF_TIMING.boardNumber.turboCount : REF_TIMING.boardNumber.count) * 1000;
			await animate(count, (p) => (boardValue = to * easeOut(p)));
			boardValue = to;
			if (hold) await wait((turbo() ? REF_TIMING.boardNumber.turboHold : REF_TIMING.boardNumber.hold) * 1000);
			boardShow = false;
		},
		bigWinShow: async ({ amount }) => {
			skip = false;
			bigShow = true;
			bigValue = BIG_WIN_LEVELS[0] * 100;
			const levelMs = (turbo() ? REF_TIMING.bigWin.turboLevel : REF_TIMING.bigWin.level) * 1000;
			// boundaries: 25x -> 50x -> 100x -> total; one level per stretch
			const bounds = [...BIG_WIN_LEVELS.map((x) => x * 100), Infinity];
			for (let level = 0; level < 3; level++) {
				const from = bounds[level];
				const to = Math.min(amount, bounds[level + 1]);
				bigLevel = level;
				animate(380, (p) => (levelPunch = p));
				context.eventEmitter.broadcast({ type: 'soundOnce', name: level === 0 ? 'sfx_winlevel_big' : level === 1 ? 'sfx_winlevel_superwin' : 'sfx_winlevel_mega' });
				await animate(levelMs, (p) => (bigValue = from + (to - from) * p));
				bigValue = to;
				if (amount <= bounds[level + 1]) break;
			}
			bigValue = amount;
			await wait(skip ? 300 : (turbo() ? REF_TIMING.bigWin.turboHold : REF_TIMING.bigWin.hold) * 1000);
			await animate(REF_TIMING.bigWin.close * 1000, (p) => (levelPunch = 1 + p));
			bigShow = false;
			levelPunch = 0;
		},
		wincapShow: async ({ amount }) => {
			skip = false;
			capShow = true;
			capValue = amount;
			animate(380, (p) => (levelPunch = p));
			context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_winlevel_max' });
			await wait(3000);
			capShow = false;
			levelPunch = 0;
		},
	});

	/** the big-win scene's geometry, for the level on screen */
	const scene = $derived.by(() => {
		const level = capShow ? 2 : bigLevel;
		const canvas = context.stateLayoutDerived.canvasSizes();
		const main = context.stateLayoutDerived.mainLayout();
		const person = LEVEL_PERSON[level];
		const portrait = main.width < main.height;
		const ph = main.height * (portrait ? 0.57 : 0.92);
		const pw = (ph * PERSON_SIZE[person][0]) / PERSON_SIZE[person][1];
		const plateW = Math.min(centre.w * 0.72, main.width * 0.62);
		return {
			level,
			bg: LEVEL_BG[level],
			canvas,
			cover: Math.max(canvas.width / 1920, canvas.height / 1080),
			person,
			pw,
			ph,
			px: portrait ? main.width / 2 : Math.min(main.width * 0.2, centre.x - centre.w * 0.36),
			py: main.height + 10,
			cx: centre.x + (portrait ? 0 : centre.w * 0.12),
			cy: centre.y - (portrait ? centre.h * 0.25 : 0),
			plateW,
		};
	});

	const slam = (p: number) => (p <= 0 ? 0 : p >= 1 ? 1 : 1 + 0.6 * (1 - p) ** 2 * Math.cos(p * 3.2));
	const closing = $derived(levelPunch > 1 ? levelPunch - 1 : 0);
</script>

<!-- 10x-25x: the number in the middle of the board, on its own ink plate -->
{#if boardShow}
	<MainContainer>
		<Container x={centre.x} y={centre.y}>
			<Graphics
				draw={(g) => {
					g.clear();
					const w = centre.w * 0.5;
					const h = centre.h * 0.2;
					g.roundRect(-w / 2, -h / 2, w, h, 18).fill({ color: UI_COLORS.inkDeep, alpha: 0.85 });
					g.roundRect(-w / 2 + 4, -h / 2 + 4, w - 8, h - 8, 14).stroke({ width: 3, color: UI_COLORS.gold, alpha: 0.9 });
				}}
			/>
			<GoldText
				text={bookEventAmountToCurrencyString(boardValue)}
				fontSize={centre.h * 0.11}
				maxWidth={centre.w * 0.46}
				fontFamily={DISPLAY_FONT}
				fontWeight={DISPLAY_FONT_WEIGHT}
			/>
		</Container>
	</MainContainer>
{/if}

<!-- >= 25x: the big-win screen, one scene per level -->
{#if bigShow || capShow}
	<Container alpha={1 - closing}>
		<Sprite key={scene.bg} anchor={0.5} x={scene.canvas.width / 2} y={scene.canvas.height / 2} width={1920 * scene.cover} height={1080 * scene.cover} />
	</Container>
	<WinCoins />
	<MainContainer>
		<Container alpha={1 - closing}>
			<Sprite
				key={scene.person}
				anchor={{ x: 0.5, y: 1 }}
				x={scene.px}
				y={scene.py + (1 - Math.min(1, levelPunch)) * 80}
				width={scene.pw}
				height={scene.ph}
			/>
		</Container>
		<Container x={scene.cx} y={scene.cy} alpha={1 - closing} scale={1 - 0.15 * closing}>
			<Container y={-centre.h * 0.17} scale={slam(Math.min(1, levelPunch))}>
				<Sprite key="bbWinTitlePlate" anchor={0.5} width={scene.plateW} height={(scene.plateW * TITLE_PLATE.h) / TITLE_PLATE.w} />
				<GoldText
					y={scene.plateW * 0.03}
					text={capShow ? 'MAX WIN' : LEVEL_TEXT[bigLevel]}
					fontSize={scene.plateW * 0.1}
					maxWidth={scene.plateW * 0.7}
					letterSpacing={4}
					fill={capShow || bigLevel === 2 ? UI_COLORS.vermilion : UI_COLORS.ink}
					stroke={UI_COLORS.paper}
					fontFamily={TITLE_FONT}
					fontWeight={TITLE_FONT_WEIGHT}
				/>
			</Container>
			<Graphics
				draw={(g) => {
					g.clear();
					const w = scene.plateW * 0.86;
					const h = centre.h * 0.2;
					g.roundRect(-w / 2, centre.h * 0.09, w, h, 16).fill({ color: UI_COLORS.inkDeep, alpha: 0.92 });
					g.roundRect(-w / 2, centre.h * 0.09, w, h, 16).stroke({ width: 3, color: UI_COLORS.gold });
				}}
			/>
			<GoldText
				y={centre.h * 0.19}
				text={bookEventAmountToCurrencyString(capShow ? capValue : bigValue)}
				fontSize={centre.h * 0.12}
				maxWidth={scene.plateW * 0.8}
				fontFamily={DISPLAY_FONT}
				fontWeight={DISPLAY_FONT_WEIGHT}
			/>
		</Container>
	</MainContainer>
	<PressToContinue showLabel={false} tone="light" onpress={() => (skip = true)} />
{/if}
