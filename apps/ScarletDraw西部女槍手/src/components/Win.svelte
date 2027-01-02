<script lang="ts" module>
	import type { WinLevelData } from '../game/winLevelMap';

	export type EmitterEventWin =
		| { type: 'winShow' }
		| { type: 'winHide' }
		| { type: 'winUpdate'; amount: number; winLevelData: WinLevelData };
</script>

<script lang="ts">
	// What a spin paid. Small wins: the amount rolls over the board and stops on a beat. Big wins are a timetable
	// (game/beatPlan.ts winClimb): the plaque comes down on BIG on a beat, the count reaches the next tier's floor four
	// beats later just as the heavier plaque lands on top of the one before, and the last figure falls on a bar line. A
	// press brings the plaque that was paid down at once.
	import { onDestroy, onMount } from 'svelte';
	import { Container, Sprite, getContextApp } from 'pixi-svelte';
	import BannerMesh from './BannerMesh.svelte';
	import { FadeContainer } from 'components-pixi';
	import { waitForResolve } from 'utils-shared/wait';
	import { stateBet } from 'state-shared';
	import { bookEventAmountToCountUpString, bookEventAmountToBetAmountMultiplier } from 'utils-shared/amount';
	import { musicClock } from '../game/musicClock';
	import { climbValue, payPlan, winClimb, type ClimbStage } from '../game/beatPlan';
	import { payFall, winFoot } from '../game/winFoot';
	import { jolt } from '../game/recoil.svelte';
	import { plaqueCue } from '../game/stage.svelte';
	import { musicBeatMs } from '../game/stateGame.svelte';
	import { CanvasSizeRectangle, MainContainer } from 'components-layout';

	import WinCoins from './WinCoins.svelte';
	import BigWinFx from './BigWinFx.svelte';
	import WinAmountFlare from './WinAmountFlare.svelte';
	import FxBurst from './FxBurst.svelte';
	import GoldCount from './GoldCount.svelte';
	import { warmGlyphs } from '../game/goldGlyphs';
	import PressToContinue from './PressToContinue.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { getContext } from '../game/context';

	const context = getContext();

	// leather plaques, 1280 x 720; `y`: the middle of the field each leaves for the amount, from its own middle
	const TIERS = ['big', 'superwin', 'mega', 'epic', 'max'];
	const PLAQUE: Record<string, { key: string; y: number; glow: number }> = {
		big: { key: 'gbWinBannerBig', y: 0.056, glow: 0xff9a45 },
		superwin: { key: 'gbWinBannerSuperwin', y: 0.056, glow: 0xff8038 },
		mega: { key: 'gbWinBannerMega', y: 0.047, glow: 0xf0602c },
		epic: { key: 'gbWinBannerEpic', y: 0.072, glow: 0xffb648 },
		max: { key: 'gbWinBannerMax', y: 0.05, glow: 0xffcf70 },
	};
	const BW = SYMBOL_SIZE * 5.9, BH = (BW * 720) / 1280;
	/** how long a plaque falls before it lands */
	const DROP_MS = 190;

	let reduced = $state(false);
	let show = $state(false);
	let now = $state(0);
	let amount = $state(0);
	let winLevelData = $state<WinLevelData>();
	let stages = $state.raw<ClimbStage[]>([]);
	let hit = $state(0);
	let beatMs = $state(500);
	let endAt = $state(Infinity);
	/** a win without a plaque drops into the WIN: when it gets there, and how long it falls */
	let dropAt = $state(Infinity);
	let dropMs = $state(400);
	let bursts = $state.raw<{ id: number; scale: number }[]>([]);
	let raf = 0, run = 0, canDismissAt = 0, nextId = 0;
	let timers: ReturnType<typeof setTimeout>[] = [];
	let oncomplete = () => {};

	const app = getContextApp();
	onMount(() => warmGlyphs(() => app.stateApp.pixiApplication?.renderer, [BH * 0.2, SYMBOL_SIZE]));
	onMount(() => { reduced = matchMedia('(prefers-reduced-motion: reduce)').matches; });
	const at = (moment: number, run: () => void) => { timers.push(setTimeout(run, Math.max(0, moment - performance.now()))); };
	const clear = () => { timers.forEach(clearTimeout); timers = []; };
	const tick = () => { now = performance.now(); raf = requestAnimationFrame(tick); };
	const stop = () => { clear(); cancelAnimationFrame(raf); raf = 0; };
	onDestroy(stop);

	const isBig = $derived(winLevelData?.type === 'big');
	const settled = $derived(now >= endAt);
	const x = $derived(bookEventAmountToBetAmountMultiplier(amount));
	const shown = $derived(settled ? amount
		: isBig ? (x ? (amount * climbValue(stages, now)) / x : amount)
		: amount * Math.min(1, Math.max(0, (now - hit) / Math.max(1, endAt - hit))) ** 0.8);
	const drop = $derived.by(() => {
		const t = reduced || dropAt === Infinity ? 0 : Math.min(1, 1 - (dropAt - now) / dropMs);
		if (t <= 0) return { x: 0, y: 0, scale: 1, alpha: 1 };
		const b = context.stateGameDerived.boardLayout(), to = winFoot(context.stateLayoutDerived), u = payFall(t);
		return { x: (to.x - b.x) * u, y: (to.y - b.y) * u, scale: 1 - 0.6 * Math.max(0, u), alpha: 1 - Math.max(0, (t - 0.9) / 0.1) };
	});
	const current = $derived(stages.findLastIndex((k) => now >= k.at));
	const falling = $derived.by(() => {
		const next = stages[current + 1];
		const t = next ? 1 - (next.at - now) / DROP_MS : -1;
		return t > 0 && !reduced ? { tier: next.tier, t } : null;
	});
	const tier = $derived(stages[current]?.tier);
	const since = $derived(tier ? now - stages[current].at : -1);
	const level = $derived(tier ? TIERS.indexOf(tier) + 1 : 0);
	// a skipped count drops straight to the paid tier: the ones it jumped count as in since then
	const sinceTier = $derived(TIERS.map((name, i) => (now - (stages.find((k) => TIERS.indexOf(k.tier) >= i)?.at ?? now)) / 1000));
	const beats = $derived((now - hit) / beatMs);
	const pose = $derived.by(() => {
		if (since < 0 || reduced) return { scale: 1, flash: 0, glow: 0.34, blink: 0 };
		// the plaque takes the count: a nudge on every beat, a push on the first of the bar
		const count = settled ? 0 : Math.exp(-((((beats % 1) + 1) % 1) * beatMs) / 90) * (Math.floor(beats + 1e-3) % 4 === 0 ? 0.034 : 0.016) * (beats >= 1 ? 1 : 0);
		const p = Math.min(1, since / 300), phase = ((((beats % 2) + 2) % 2) * beatMs) / 1000;
		const landed = settled ? Math.max(0, 1 - (now - endAt) / 320) : 0;
		return {
			scale: 1 + count + 0.13 * (1 - p) ** 2 * Math.cos(p * 7) + 0.07 * landed * Math.sin(landed * Math.PI),
			flash: Math.max(0, 0.2 * (1 - p * 1.5)),
			glow: 0.4 + 0.24 * Math.exp(-phase * 3),
			blink: Math.max(0.55 * (1 - Math.min(1, since / 300)), phase < 0.3 ? 0.26 * (1 - phase / 0.3) : 0, 0.5 * landed),
		};
	});

	// the night behind the plaque: a colour for every tier, and the guns light the town up (and her in it) as they go off
	const NIGHT = [0x160805, 0x240a05, 0x33070a, 0x3b1c07, 0x0d0605];
	const mixed = (a: number, b: number, t: number) => [16, 8, 0].reduce((sum, s) => sum + (Math.round(((a >> s) & 255) * (1 - t) + ((b >> s) & 255) * t) << s), 0);
	const night = $derived(level > 1 ? mixed(NIGHT[level - 2], NIGHT[level - 1], Math.min(1, since / 700)) : NIGHT[0]);
	const gunlight = $derived.by(() => {
		if (reduced || since < 0) return 0;
		const beat = ((((beats % 1) + 1) % 1) * beatMs) / 1000;
		const last = settled ? Math.exp(-(now - endAt) / 260) : 0;
		return Math.min(1, Math.max(last, (0.5 + 0.1 * level) * Math.exp(-beat / 0.17)));
	});

	/** everything that goes with one plaque landing; sent a little ahead so the sounds can be placed */
	const land = (stage: ClimbStage) => {
		context.eventEmitter.broadcast({ type: 'soundBigWinBlast', at: stage.at });
		context.eventEmitter.broadcast({ type: 'soundWinTier', tier: stage.tier, at: stage.at });
		jolt(12, 0, 1, stage.at);
		at(stage.at, () => { bursts = [...bursts, { id: nextId++, scale: 2.1 + 0.16 * TIERS.indexOf(stage.tier) }]; });
	};
	/** the last figure: the loop stops, the count is closed, and the screen holds */
	const finish = (moment: number, holdMs: number) => {
		const mine = run;
		if (isBig || (winLevelData?.level ?? 0) > 3) at(moment - 90, () => context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'countEnd', at: moment }));
		at(moment, () => context.eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_bigwin_coinloop' }));
		if (isBig) jolt(8, 0, 1, moment);
		let done = moment + holdMs;
		if (!isBig && amount > 0) {
			const plan = payPlan({ now: done, count: 1, beat: musicBeatMs(), grid: (beats, from) => musicClock.nextAt(beats, from), k: stateBet.isTurbo ? 0.55 : 1 });
			dropMs = plan.flight;
			done = dropAt = plan.lands[0];
			at(done - 110, () => context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'coinIn', n: 4, at: dropAt }));
		}
		at(done, () => { if (mine === run && show) oncomplete(); });
	};

	const press = () => {
		if (!show) return;
		const t = performance.now();
		if (t >= endAt) {
			if (t >= canDismissAt) oncomplete();
			return;
		}
		clear();
		const last = stages[stages.length - 1];
		if (isBig && last) {
			context.eventEmitter.broadcast({ type: 'soundWinCut' });
			const moment = t + 140;
			if (t < last.at) {
				stages = [...stages.slice(0, Math.max(0, current + 1)), { ...last, at: moment, until: moment, from: last.to }];
				if (hit > t) hit = moment;
				land(stages[stages.length - 1]);
			}
			endAt = moment;
		} else endAt = t;
		canDismissAt = endAt + 220;
		finish(endAt, isBig ? 2.5 * beatMs : 260);
	};

	context.eventEmitter.subscribeOnMount({
		winShow: () => {}, // winUpdate brings the picture up: a big one only just before its plaque falls
		winHide: () => { run++; show = false; stop(); },
		winUpdate: async (event) => {
			run++;
			stop();
			bursts = [];
			dropAt = Infinity;
			amount = event.amount;
			winLevelData = event.winLevelData;
			const start = performance.now(), music = musicBeatMs();
			beatMs = music ?? (stateBet.isTurbo ? 340 : 520);
			canDismissAt = 0;
			now = start;
			if (event.winLevelData.type === 'big') {
				// room for the fanfare's pickup (three quarters of a beat) and the speakers' delay before the blow
				// the win lines have led up to a downbeat of their own (WinLines, game/beatPlan.ts buildPlan): that one, then
				const earliest = start + Math.max(300, 0.75 * beatMs + 90);
				hit = !music ? start + 300 : plaqueCue.at > earliest - 40 && plaqueCue.at < earliest + 2 * beatMs ? plaqueCue.at : musicClock.nextAt(1, earliest);
				at(hit - 360, () => (show = true));
				stages = winClimb({ x: bookEventAmountToBetAmountMultiplier(event.amount), alias: event.winLevelData.alias, hit, beat: beatMs });
				endAt = stages[stages.length - 1].until;
				// MAX WIN has its figure when its plaque lands
				if (event.winLevelData.alias === 'max') endAt = stages[stages.length - 1].at;
				context.eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_bigwin_coinloop', at: hit });
				stages.forEach((stage, i) => {
					if (i === 0) { land(stage); return; }
					if (music) at(stage.at - 2.4 * beatMs, () => context.eventEmitter.broadcast({ type: 'soundWinRiser', at: stage.at }));
					at(stage.at - 1.1 * beatMs, () => land(stage));
				});
				finish(endAt, (event.winLevelData.alias === 'max' ? 6 : 2.5) * beatMs);
			} else {
				stages = [];
				hit = start;
				show = true;
				const soonest = start + Math.min(1100, event.winLevelData.presentDuration);
				endAt = music ? musicClock.nextAt(0.5, soonest) : soonest;
				finish(endAt, 300);
			}
			raf = requestAnimationFrame(tick);
			await waitForResolve((resolve) => (oncomplete = resolve));
		},
	});
</script>

<FadeContainer {show}>
	{#if winLevelData}
		{@const board = context.stateGameDerived.boardLayout()}
		{#if isBig}
			<CanvasSizeRectangle backgroundColor={night} backgroundAlpha={0.6 - 0.2 * gunlight} />
			<MainContainer>
				<BigWinFx x={board.x} y={board.y} s={(now - hit) / 1000} {beats} tier={level} since={sinceTier} finale={settled ? (now - endAt) / 1000 : -1} {reduced} />
			</MainContainer>
		{/if}

		<!-- behind the plaque: a coin never covers the amount -->
		<WinCoins emit={show && now >= hit && !settled} levelAlias={winLevelData.alias} />

		<MainContainer>
			<Container x={board.x} y={board.y}>
				{#if isBig}
					{@const plaque = PLAQUE[tier ?? 'big']}
					{@const ay = BH * plaque.y}
					<!-- behind the plaque, so the amount can be read the moment it lands -->
					<Container label="Win bursts">
						{#each bursts as burst (burst.id)}
							<FxBurst scale={burst.scale} flavour="jungle" oncomplete={() => (bursts = bursts.filter((k) => k.id !== burst.id))} />
						{/each}
					</Container>
					<Container scale={pose.scale} visible={current >= 0}>
						<Sprite key="fxGlow" anchor={0.5} tint={plaque.glow} blendMode="add" width={BW * 1.45} height={BH * 1.8} alpha={pose.glow} />
						<!-- Keep a stable draw order while Pixi appends newly mounted meshes and flare frames. -->
						<Container label="Win plaque">
							{#if current >= 0}
								{#key plaque.key}
									<BannerMesh key={plaque.key} width={BW} height={BH} blink={pose.blink} landed={settled} />
								{/key}
							{/if}
						</Container>
						<Container label="Win amount flare">
							{#if current >= 0}
								{#key `${plaque.key}${settled}`}<WinAmountFlare y={ay} width={BW * 0.7} />{/key}
							{/if}
						</Container>
						<GoldCount y={ay} maxWidth={BW * 0.52} maxHeight={BH * 0.2} text={bookEventAmountToCountUpString(shown, amount)} fontSize={BH * 0.2} />
					</Container>
					<Container label="Falling plaque">
						{#if falling}
							<!-- the next one comes down on top of it -->
							<Sprite key={PLAQUE[falling.tier].key} anchor={0.5} y={-BH * 0.5 * (1 - falling.t ** 2)} width={BW * (1.75 - 0.75 * falling.t ** 2)} height={BH * (1.75 - 0.75 * falling.t ** 2)}
								rotation={-0.1 * (1 - falling.t)} alpha={Math.min(1, falling.t * 2.4)} />
						{/if}
					</Container>
				{:else}
					<!-- small wins: just the rolling amount over the board -->
					<Container x={drop.x} y={drop.y} alpha={drop.alpha} scale={drop.scale * (1 + (settled ? 0.12 * Math.sin(Math.PI * Math.min(1, (now - endAt) / 200)) : 0))}>
						<GoldCount maxWidth={context.stateLayoutDerived.canvasSizes().width / context.stateLayoutDerived.mainLayout().scale}
							text={bookEventAmountToCountUpString(shown, amount)} fontSize={SYMBOL_SIZE} />
					</Container>
				{/if}
			</Container>
		</MainContainer>

		{#if pose.flash > 0 && isBig}
			<CanvasSizeRectangle backgroundColor={0xffdca0} backgroundAlpha={pose.flash} />
		{/if}

		<PressToContinue showLabel={isBig && current >= 0} position="betweenBoardAndBottom" onpress={press} />
	{/if}
</FadeContainer>
