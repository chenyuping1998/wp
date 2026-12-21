<script lang="ts">
	import {
		HERO_IDLE_14,
		HERO_SIGH_KNEEL_15,
		HERO_STANDUP_12,
		HERO_FLOURISH_15,
		HERO_SKILL_16,
		HERO_SKILL_RELEASE_DRAWING,
		HERO_WATCH_12,
		HERO_WIN_BIG_16,
		HERO_WIN_BIG_LOW_15,
		HERO_WIN_SMALL_15,
	} from '../game/heroSheetTables';
	import { FIGHTER_IDLE } from '../game/fighterSheets';
	import { onMount, untrack } from 'svelte';
	import { Texture } from 'pixi.js';
	import { BaseSprite, Container, Graphics, getContextApp } from 'pixi-svelte';
	import {
		CAST_BIG_FPS,
		CAST_IDLE,
		CAST_WATCH,
		IDLE_FLOURISH,
		castBigDrawingAt,
		castBigHolds,
		castBigSequence,
		castCheer,
		castReact,
	} from '../game/castBigTimeline';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { HERO_FIGURE_CUES } from '../game/heroSoundCues';

	/**
	 * Loot Knight's side figure.
	 * 12-05 rewrite ("動態要更順"):
	 * - the clock is the display's own frame (rAF), so a 2-frame hold shows 2 frames; it used to be a
	 *   15 Hz setInterval that skipped short holds and showed the idle on uneven 67 / 133 ms steps;
	 * - one size for every sheet: the idle grid is 112×160 art px, the castbig sheets carry the same grid at
	 *   `meta.artFactor` (3), so one art pixel is the same size on screen in all of them;
	 * - the idle restarts at its first drawing when an action ends.
	 * 12-05 second pass ("轉輪啟動時騎士的動作太短像抽動", "人物動作不夠大"):
	 * - `watch` (the reels spin) goes into a ready pose (castbig/<who>_watch), breathes on it while the reels run
	 *   and goes back to rest on the next cue (the stop, a win), never cut;
	 * - `cheer` (a small win) plays the big sheet up to the peak and back; `react` stays the small sheet (cards);
	 * - every IDLE_FLOURISH.every idle cycles the small reaction plays slowly.
	 * An action is a list of steps (sheet, drawing, hold); a cue that comes while the figure is ready plays the
	 * watch exit first.
	 */
	type Action = 'idle' | 'arrive' | 'showcase' | 'react' | 'celebrate' | 'watch' | 'cheer' | 'sigh' | 'skill';
	type Props = {
		who: 'driver' | 'rival';
		x: number;
		y: number;
		height: number;
		width?: number;
		action: Action;
		seq: number;
		startAt?: number;
		rate?: number;
		repeat?: number;
		alpha?: number;
		facing?: 'left' | 'right';
		/** Hero Squad: the picked hero's own sheets (idle, skill) instead of the Loot Knight figure */
		hero?: 'knight' | 'mage' | 'archer';
		tint?: number;
		/** Hero Squad: little room above the figure, so a big win plays win_big_low (nothing raised overhead) */
		low?: boolean;
		/** tap handler (Hero Squad: the side figure reopens the pick cards between rounds) */
		ontap?: () => void;
		/** 12-12: this figure says its drawings' sounds and publishes the skill's release (the side hero only; the
		 * big-win card's figure stays silent so nothing doubles) */
		voice?: boolean;
	};
	type Sheet = 'idle' | 'still' | 'celebrate' | 'small' | 'watch' | 'winSmall' | 'winBig' | 'winBigLow' | 'sighKneel' | 'standup' | 'flourish';
	type Step = { sheet: Sheet; drawing: number; hold: number };

	const props: Props = $props();
	const app = getContextApp();
	const context = getContext();
	const none = { winSmall: '', winBig: '', winBigLow: '', sighKneel: '', standup: '', flourish: '' };
	// 12-19 KO Arcade: the three fighters' own sheets (第 2 批 cast, 160×160 like Hero Squad's grid). Same drawing
	// counts as the Hero Squad tables (watch 12, win_small 15, win_big 16, win_big_low 15, column super 16), idle 8.
	// No kneel / stand-up / flourish sheets: those cues fall back to idle.
	const heroKeys = (F: string) => ({
		idle: `ko${F}Idle`, still: '', celebrate: `ko${F}SuperCol`, small: '', watch: `ko${F}Watch`,
		winSmall: `ko${F}WinSmall`, winBig: `ko${F}WinBig`, winBigLow: `ko${F}WinBigLow`,
		sighKneel: '', standup: '', flourish: '',
	});
	const keys: Record<string, Record<Sheet, string>> = {
		driver: { idle: 'lkKnightIdle', still: 'hhDriver', celebrate: 'hhCastBigDriver', small: 'lkKnightSmall', watch: 'lkKnightWatch', ...none },
		rival: { idle: 'lkBossIdle', still: 'hhRival', celebrate: 'hhCastBigRival', small: 'lkBossSmall', watch: 'lkBossWatch', ...none },
		// Hero Squad 12-11 (design/cels/build_hero_cels.py): idle, skill and the §3-1 reactions, all with in-betweens
		knight: heroKeys('Master'),
		mage: heroKeys('Robot'),
		archer: heroKeys('Wrestler'),
	};
	const figure = $derived(props.hero ?? props.who);
	/**
	 * Hero idle (6 drawings: rest, chest +1, +2, out = rest, -1, blink) and skill (8 keys: rest, wind-up, charge,
	 * charge peak, RELEASE, follow-through, recover, rest). Keys only: the 16-drawing table of the animation brief
	 * (§3-1 [6,5,5,5,4,4,7,1,2,2,3,3,4,4,5,8]) summed onto its key positions (K5 on drawing 8, no in-between before it).
	 * With the in-betweens the sheets grow and these tables are picked by length.
	 */
	const HERO_IDLE: Record<number, { sequence: readonly number[]; holds: readonly number[] }> = {
		6: { sequence: [0, 1, 2, 1, 0, 4, 0, 5, 0], holds: [16, 12, 16, 12, 10, 14, 70, 6, 50] },
		8: FIGHTER_IDLE, // 12-19 KO fighters (game/fighterSheets.ts)
		14: HERO_IDLE_14, // game/heroSheetTables.ts (shared with the pick cards)
	};
	const HERO_SKILL: Record<number, { sequence: readonly number[]; holds: readonly number[] }> = {
		8: { sequence: [0, 1, 2, 3, 4, 5, 6, 7], holds: [11, 10, 8, 7, 3, 8, 13, 8] },
		16: HERO_SKILL_16,
	};
	/** a small win: the wind-up and back only (動態節制: the full skill is kept for big wins); until win_small lands */
	const HERO_CHEER: Record<number, { sequence: readonly number[]; holds: readonly number[] }> = {
		8: { sequence: [0, 1, 2, 1, 0], holds: [6, 8, 14, 8, 6] },
		16: { sequence: [0, 1, 2, 3, 4, 3, 2, 1, 0], holds: [4, 4, 5, 6, 14, 5, 4, 4, 4] },
	};
	/** 12-12 the side hero's idle glance: the ready pose comes up slowly, holds with one breath, and goes */
	const HERO_GLANCE = {
		sequence: [...HERO_WATCH_12.enter.sequence.slice(0, -1), 11, 10, 11, ...HERO_WATCH_12.exit.sequence],
		holds: [...HERO_WATCH_12.enter.holds.slice(0, -1).map((h) => Math.round(h * 1.6)), 36, 24, 30, ...HERO_WATCH_12.exit.holds.map((h) => Math.round(h * 1.6))],
	};
	/** the idle grid's height in art px (design/build_loot_knight_art.py figures) */
	const GRID_H = 160;
	/** art px per atlas px of the castbig sheets (their JSON meta.artFactor) */
	const BIG_FACTOR = 3;
	const assets = $derived((app.stateApp.loadedAssets ?? {}) as Record<string, Texture | Texture[]>);
	let time = $state(performance.now());
	let started = $state(performance.now());
	/** the action shown before the current cue (a cue after `watch` plays its exit first) */
	let from: Action = 'idle';
	let fromAction = $state<Action>('idle');

	const frames = (sheet: Sheet): Texture[] => {
		const key = keys[figure][sheet];
		const list = key ? assets[key] : undefined;
		return Array.isArray(list) ? list : [];
	};
	const steps = (sheet: Sheet, s: { sequence: readonly number[]; holds: readonly number[] }): Step[] =>
		s.sequence.map((drawing, i) => ({ sheet, drawing, hold: s.holds[i] ?? 0 }));

	$effect(() => {
		props.seq;
		props.hero;
		const now = props.action;
		fromAction = from;
		from = now;
		started = props.startAt ?? performance.now();
	});

	onMount(() => {
		let raf = 0;
		const tick = (now: number) => {
			time = now;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const watchTable = $derived(props.hero && frames('watch').length === 12 ? HERO_WATCH_12 : CAST_WATCH[frames('watch').length]);

	/** the cue's steps: the watch exit when it comes out of the ready pose, then the action's own */
	const plan = $derived.by((): Step[] => {
		const big = frames('celebrate').length;
		if (props.action === 'showcase') return HERO_SKILL[big] ? steps('celebrate', HERO_SKILL[big]) : [];
		const out: Step[] = [];
		if (fromAction === 'watch' && props.action !== 'watch' && watchTable) out.push(...steps('watch', watchTable.exit));
		// (a second `watch` while ready, the scatter tease, keeps breathing on the pose)
		if (props.action === 'watch' && watchTable) {
			if (fromAction !== 'watch') out.push(...steps('watch', watchTable.enter));
		}
		else if (props.action === 'arrive' && props.hero && watchTable === HERO_WATCH_12) {
			out.push(...steps('watch', watchTable.enter).slice(0, -1));
			out.push({ sheet: 'watch', drawing: 11, hold: 10 });
			out.push(...steps('watch', watchTable.exit).slice(1));
		}
		else if (props.action === 'react' && frames('small').length) out.push(...steps('small', castReact(frames('small').length)));
		// Hero Squad §3-1: each reaction has its own drawn sheet (the skill is the hero's own HERO play)
		// (12-13: the knight's win_small is the redrawn K-win-small-b, sword and shield in hand throughout)
		else if (props.hero && props.action === 'cheer' && frames('winSmall').length === 15) out.push(...steps('winSmall', HERO_WIN_SMALL_15));
		else if (props.hero && props.action === 'celebrate' && props.low && frames('winBigLow').length === 15) out.push(...steps('winBigLow', HERO_WIN_BIG_LOW_15));
		else if (props.hero && props.action === 'celebrate' && frames('winBig').length === 16) out.push(...steps('winBig', HERO_WIN_BIG_16));
		// 12-13 Loot Knight's disappointment: down on one knee, then the stand-up
		else if (props.hero && props.action === 'sigh' && frames('sighKneel').length === 15 && frames('standup').length === 12)
			out.push(...steps('sighKneel', HERO_SIGH_KNEEL_15), ...steps('standup', HERO_STANDUP_12));
		else if (props.hero && props.action === 'skill' && HERO_SKILL[big]) out.push(...steps('celebrate', HERO_SKILL[big]));
		else if (props.hero && (props.action === 'cheer' || props.action === 'celebrate') && big) {
			const table = (props.action === 'cheer' ? HERO_CHEER : HERO_SKILL)[big];
			if (table) out.push(...steps('celebrate', table));
		}
		else if (props.action === 'cheer' && big) out.push(...steps('celebrate', castCheer(big)));
		else if (props.action === 'celebrate' && big)
			out.push(...steps('celebrate', { sequence: castBigSequence(props.who, big), holds: castBigHolds(props.who, big) }));
		return out;
	});

	const sum = (holds: readonly number[]) => holds.reduce((a, b) => a + b, 0);

	/** the plan's sheet for each step's own action (the watch exit in front of a cue is not the cue's sheet) */
	const lead = $derived(plan.findIndex((step) => step.sheet !== 'watch' || props.action === 'watch' || props.action === 'arrive'));

	// 12-12 (音效對拍): the skill's release drawing (7) is when HeroStage launches the projectile
	$effect(() => {
		props.seq;
		if (!props.voice) return;
		if (props.action !== 'skill' || !props.hero || lead < 0) {
			stateGame.castSkillRelease = 0;
			return;
		}
		const before = sum(plan.slice(0, lead).map((step) => step.hold));
		const toRelease = before + sum(plan.slice(lead, lead + HERO_SKILL_RELEASE_DRAWING).map((step) => step.hold));
		stateGame.castSkillRelease = started + (toRelease / CAST_BIG_FPS / (props.rate ?? 1)) * 1000;
	});

	/** the step on screen, by index into the plan (-1 past the end) */
	const stepIndex = $derived.by(() => {
		const frames60 = (Math.max(0, time - started) * (props.rate ?? 1) * CAST_BIG_FPS) / 1000;
		let f = frames60;
		for (let i = 0; i < plan.length; i++) {
			if (f < plan[i].hold) return i;
			f -= plan[i].hold;
		}
		return -1;
	});
	// each drawing that makes a sound says it as it comes on screen (heroSoundCues.ts): the wind-up, the swing,
	// the crouch and the peak of a win land on the frame that shows them, not on the event that started them
	let saidSeq = -1;
	let saidStart = -1;
	let saidIndex = -1;
	const playDrawingCue = (sheet: Sheet, drawing: number) => {
		const cue = props.hero && HERO_FIGURE_CUES[props.hero][sheet]?.[drawing];
		if (!cue) return;
		context.eventEmitter.broadcast({ type: 'soundCue', name: cue.name, volume: cue.volume });
		if (cue.name.startsWith('hero_crouch_')) dustAt = performance.now();
		if (cue.name.startsWith('hero_crouch_') || cue.name.startsWith('hero_flourish_big_')) squashAt = performance.now();
	};
	$effect(() => {
		const i = stepIndex;
		if (props.seq !== saidSeq || started !== saidStart) {
			saidSeq = props.seq;
			saidStart = started;
			saidIndex = -1;
		}
		if (i < 0 || !props.hero || !props.voice || i <= saidIndex) return;
		// A short hold can fall between screen updates. Keep its cue without replaying a long gap.
		const first = Math.max(0, lead, i - saidIndex <= 4 ? saidIndex + 1 : i);
		saidIndex = i;
		for (const step of plan.slice(first, i + 1)) untrack(() => playDrawingCue(step.sheet, step.drawing));
	});
	/** when the last squash started (performance.now), 0 for none */
	let squashAt = $state(0);
	/** three hard steps, 50 ms each: squashed, half, back (no tween: pixel art moves in steps) */
	const squash = $derived.by(() => {
		if (!squashAt) return 1;
		const step = Math.floor((time - squashAt) / 50);
		return step === 0 ? 0.95 : step === 1 ? 0.975 : 1;
	});
	/** when the last dust puff started (performance.now), 0 for none */
	let dustAt = $state(0);
	/** kofx_dust (pixelfx ground-slam, design/build_ko_fx.py, 15 fps) */
	const dust = $derived.by(() => {
		const list = assets.kofx_dust;
		const since = entering && plan.length ? time - started - 150 : dustAt ? time - dustAt : -1;
		if (!Array.isArray(list) || !list.length) return null;
		const i = Math.floor((since / 1000) * 15);
		return i >= 0 && i < list.length ? list[i] : null;
	});
	const pick = (sheet: Sheet, drawing: number) => {
		const list = frames(sheet);
		return list.length ? (list[drawing % list.length] ?? null) : null;
	};

	/** the drawing on screen and whether it comes from a castbig sheet */
	const shown = $derived.by((): { texture: Texture | null; big: boolean; flourishStep?: number } => {
		const frames60 = (Math.max(0, time - started) * (props.rate ?? 1) * CAST_BIG_FPS) / 1000;
		const holds = plan.map((s) => s.hold);
		const length = sum(holds);
		const gap = (props.repeat ?? 0) * CAST_BIG_FPS;
		const local = props.repeat && length ? frames60 % (length + gap) : frames60;
		if (local < length) {
			const step = plan[castBigDrawingAt(holds, local)];
			const texture = step && pick(step.sheet, step.drawing);
			if (texture) return { texture, big: step.sheet !== 'idle' };
		}
		const after = local - length;
		// ready: breathe on the ready pose until the next cue
		if (props.action === 'watch' && watchTable) {
			const loop = watchTable.loop;
			const step = castBigDrawingAt(loop.holds, after % sum(loop.holds));
			const texture = pick('watch', loop.sequence[step] ?? 0);
			if (texture) return { texture, big: true };
		}
		// idle (from its first drawing once an action is over; on the wall clock when nothing has played)
		const idleAt = plan.length || props.action !== 'idle' ? after : (time * CAST_BIG_FPS) / 1000;
		const idleTable = (props.hero && (HERO_IDLE[frames('idle').length] ?? HERO_IDLE[6])) || CAST_IDLE;
		const idleLen = sum(idleTable.holds);
		// 12-12: the heroes have no `small` sheet, so their idle never varied. Now the side hero now and then looks
		// to the board and takes up its ready pose (the watch drawings, slower than a spin's), holds it a moment and
		// relaxes: one glance every IDLE_FLOURISH.every idle loops, nothing in between (動態節制)
		// 12-13: and with the drawn flourish in, the breaks alternate: the flourish (sword toss / staff polish /
		// arrow check), then the glance, like Loot Knight's figure varying its idle
		const glanceOk = props.hero && props.voice && !frames('small').length && frames('watch').length === 12;
		const flourishOk = glanceOk && frames('flourish').length === 15;
		const rest = idleLen * IDLE_FLOURISH.every;
		// the breaks of one super-cycle, in order: [idle, break] pairs; two when both breaks are drawn
		const breaks: { sheet: Sheet; table: { sequence: readonly number[]; holds: readonly number[] } | undefined }[] = flourishOk
			? [{ sheet: 'flourish', table: HERO_FLOURISH_15 }, { sheet: 'watch', table: HERO_GLANCE }]
			: glanceOk
				? [{ sheet: 'watch', table: HERO_GLANCE }]
				: [{ sheet: 'small', table: IDLE_FLOURISH.by[frames('small').length] }];
		const cycle = breaks.reduce((n, b) => n + rest + (b.table ? sum(b.table.holds) : 0), 0);
		let inCycle = Math.max(0, idleAt) % cycle;
		for (const b of breaks) {
			const len = b.table ? sum(b.table.holds) : 0;
			if (inCycle < rest) break;
			if (b.table && inCycle < rest + len) {
				const step = castBigDrawingAt(b.table.holds, inCycle - rest);
				const texture = pick(b.sheet, b.table.sequence[step] ?? 0);
				if (texture) return { texture, big: true, flourishStep: b.sheet === 'flourish' ? step : undefined };
				break;
			}
			inCycle -= rest + len;
		}
		const idle = frames('idle');
		if (idle.length) {
			const step = castBigDrawingAt(idleTable.holds, inCycle % idleLen);
			return { texture: idle[(idleTable.sequence[step] ?? 0) % idle.length] ?? idle[0], big: false };
		}
		return { texture: null, big: false };
	});
	let lastFlourishStep = -1;
	$effect(() => {
		const step = shown.flourishStep ?? -1;
		if (step === lastFlourishStep) return;
		const first = step > lastFlourishStep && step - lastFlourishStep <= 4 ? lastFlourishStep + 1 : step;
		lastFlourishStep = step;
		if (!props.voice || !props.hero || step < 0) return;
		for (let i = first; i <= step; i++) untrack(() => playDrawingCue('flourish', HERO_FLOURISH_15.sequence[i]));
	});

	const texture = $derived(shown.texture ?? (assets[keys[figure].still] as Texture | undefined) ?? Texture.EMPTY);

	/** screen units per art pixel: the idle grid fills `height`, clamped by `width` */
	const artPx = $derived.by(() => {
		const byHeight = props.height / GRID_H;
		const idleW = 112;
		return props.width ? Math.min(byHeight, props.width / idleW) : byHeight;
	});
	const drawScale = $derived(shown.big ? artPx / BIG_FACTOR : artPx);
	const entering = $derived(props.action === 'arrive' || props.action === 'showcase');
	const arrivalX = $derived(
		entering && plan.length
			? Math.round(9 * (1 - Math.min(1, Math.max(0, time - started) / 150)) ** 2) * artPx
			: 0,
	);
</script>

<Container label={`cast:${figure}:${props.action}`} x={Math.round(props.x + arrivalX)} y={Math.round(props.y)} alpha={props.alpha ?? 1} scale={{ x: props.facing === 'right' ? -1 : 1, y: 1 }}>
	{#if props.voice}
		<!-- 12-12 contact shadow: a stepped pixel ellipse under the boots (3 rows of whole art pixels), so the hero
		     stands ON the ground beside the board rather than floating in front of it -->
		<Graphics
			draw={(g) => {
				g.clear();
				const a = Math.max(1, Math.round(artPx));
				for (const [row, half] of [[-1, 13], [0, 18], [1, 13]] as const) g.rect(-half * a, row * a - a / 2, 2 * half * a, a).fill({ color: 0x151321, alpha: 0.32 });
			}}
		/>
	{/if}
	<BaseSprite
		{texture}
		roundPixels
		anchor={texture.defaultAnchor ?? { x: 0.5, y: 0.95 }}
		width={texture.orig.width * drawScale * (2 - squash)}
		height={texture.orig.height * drawScale * squash}
		tint={props.tint ?? 0xffffff}
		eventMode={props.ontap ? 'static' : 'auto'}
		cursor={props.ontap ? 'pointer' : 'default'}
		onpointertap={() => props.ontap?.()}
	/>
	{#if dust}
		<BaseSprite texture={dust} roundPixels anchor={dust.defaultAnchor ?? { x: 0.5, y: 0.7 }} width={dust.orig.width * artPx * 0.6} height={dust.orig.height * artPx * 0.6} alpha={0.85} />
	{/if}
</Container>
