<script lang="ts">
	import { onDestroy, onMount, untrack } from 'svelte';
	import { Texture } from 'pixi.js';
	import { BaseSprite, Container, Graphics, getContextApp } from 'pixi-svelte';
	import type { Container as PixiContainer, Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import ParentRef from './ParentRef.svelte';
	import { drawKnightGuard, drawKnightImpact } from '../game/knightFx';
	import { CAST_ART_FACTOR } from '../game/castBigTimeline';
	import { CAST_HAND, createCastPlayer, type CastCueSpec, type CastFx, type CastMoment, type CastSheet, type CastView, type CastWho } from '../game/castActs';
	import castFlow from '../game/castFlow.json';
	import castTalk from '../game/castTalk.json';
	import { mouthOf } from '../game/castVoice';
	import { castStage, type CastStage } from '../game/castStage';

	/**
	 * Loot Knight's figures: the one beside the board (`fx`) and the ones on the cards. What is drawn when, how an act
	 * starts from any other and lands on the beat, and which drawing makes which sound is game/castActs.ts (12-25);
	 * this draws it, sounds it and gives it weight.
	 * One size for every sheet: the idle grid is 112×160 art px, the castbig sheets carry the same grid at
	 * `meta.artFactor`, so one art pixel is the same size on screen in all of them.
	 */
	type Props = {
		who: CastWho;
		x: number;
		y: number;
		height: number;
		width?: number;
		/** what to play, in order; a new `seq` starts it */
		acts: CastCueSpec[];
		seq: number;
		/** the cards: stand this many seconds, then play the last act again (its key on a beat) */
		again?: number;
		alpha?: number;
		facing?: 'left' | 'right';
		/** the board-side figure (Cast): plays its foley on the drawn keys, draws its contact shadow, landing squash
		 *  and dust, and signs in on castStage. Off for the cards' copies. */
		fx?: boolean;
	};

	const props: Props = $props();
	const app = getContextApp();
	const context = untrack(() => props.fx) ? getContext() : null;
	const keys = {
		driver: {
			idle: 'lkKnightIdle', still: 'hhDriver', celebrate: 'hhCastBigDriver', small: 'lkKnightSmall', watch: 'lkKnightWatch',
			lose: 'hhCastLoseDriver', getup: 'lkKnightGetup', flourish: 'lkKnightFlourish', flow: 'lkKnightFlow', talk: 'lkKnightTalk',
		},
		rival: {
			idle: 'lkBossIdle', still: 'hhRival', celebrate: 'hhCastBigRival', small: 'lkBossSmall', watch: 'lkBossWatch',
			lose: 'hhCastLoseRival', getup: 'lkBossGetup', flourish: 'lkBossFlourish', flow: 'lkBossFlow', talk: 'lkBossTalk',
		},
	} as const;
	/** the idle grid's height in art px (design/build_loot_knight_art.py figures) */
	const GRID_H = 160;
	/** atlas px per art px of the castbig sheets (their JSON meta.artFactor; round 2 stores 1) */
	const BIG_FACTOR = CAST_ART_FACTOR;
	/** the idle sheet (people/<who>_idle) is stored at art size */
	const IDLE_FACTOR = 1;
	const assets = $derived((app.stateApp.loadedAssets ?? {}) as Record<string, Texture | Texture[]>);
	const frames = (sheet: CastSheet | 'flow' | 'talk'): Texture[] => {
		const list = assets[keys[props.who][sheet]];
		return Array.isArray(list) ? list : [];
	};
	/** toward the board: the drawings face left */
	const direction = $derived(props.facing === 'right' ? -1 : 1);

	let time = $state(performance.now());
	let view = $state.raw<CastView>({ sheet: 'idle', drawing: 0, dx: 0, dy: 0, height: 0, held: 0 });
	/**
	 * 2027-01-01 (「人物動作流暢自然」): a held drawing is not a photograph. Each hold has its own run of drawings, one every
	 * three display frames (design/build_cast_flow.py): the body goes past the pose and comes back, the cape is still
	 * on its way. castFlow.json says which; past the end of a run its last second goes on, out and back.
	 */
	const runs = untrack(() => (castFlow as unknown as Record<CastWho, Record<string, number[]>>)[props.who]);
	const STEP_MS = (castFlow.step * 1000) / 60;
	let flow = $state(-1);
	/** what the mouth does to the line being spoken (game/castVoice.ts): 0 as drawn, 1 half open, 2 open */
	let mouth = $state<0 | 1 | 2>(0);
	const mouths = untrack(() => (castTalk as unknown as Record<CastWho, Record<string, [number, number]>>)[props.who]);
	const flowAt = (next: CastView): number => {
		const run = runs[`${next.sheet}_${next.drawing}`];
		if (!run) return -1;
		const step = Math.max(0, Math.floor(next.held / STEP_MS + 0.02));
		if (step < run.length) return run[step];
		if (next.sheet === 'watch') return run[step % run.length];
		// (held longer than the act lays out: the drawings of its second half, there and back)
		const half = Math.max(1, Math.floor(run.length / 2));
		const over = (step - run.length) % (2 * half);
		return run[Math.min(run.length - 1, over < half ? run.length - 1 - over : run.length - 2 * half + over)];
	};
	// (one player per figure: Cast and the cards key this component by who it is)
	const player = untrack(() => createCastPlayer(props.who, performance.now(), { again: () => props.again, show: props.fx }));
	let mounted = false;
	// (by value: a card hands over a new object every frame, and that must not cue the same act again and again)
	const seq = $derived(props.seq);
	$effect(() => {
		seq;
		const acts = untrack(() => props.acts);
		const first = !mounted;
		mounted = true;
		// back beside the board after a card: the reaction it was asked for before that is over
		if (first && props.fx && acts[0]?.act !== 'show' && acts[0]?.act !== 'watch') return;
		player.cue(acts);
	});

	onMount(() => {
		let raf = 0;
		const tick = (now: number) => {
			time = now;
			const next = player.tick(now);
			if (next.sheet !== view.sheet || next.drawing !== view.drawing || next.dx !== view.dx || next.dy !== view.dy || next.height !== view.height) view = next;
			flow = flowAt(next);
			mouth = mouthOf(props.who, now);
			if (props.fx) {
				for (const sound of next.sounds) context?.eventEmitter.broadcast({ type: 'soundCue', name: sound.name, volume: sound.volume, rate: sound.rate, at: sound.at });
				for (const moment of next.moments) happen(moment, now);
			}
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	/** the drawing on screen (a sheet that is not loaded falls back to standing) */
	const shown = $derived.by((): { texture: Texture; big: boolean } => {
		const drawn = (flow >= 0 ? frames('flow')[flow] : undefined) ?? frames(view.sheet)[view.drawing];
		if (drawn) return { texture: drawn, big: view.sheet !== 'idle' };
		const idle = frames('idle')[0] ?? (assets[keys[props.who].still] as Texture | undefined);
		return { texture: idle ?? Texture.EMPTY, big: false };
	});
	const texture = $derived(shown.texture);
	/** the jaw over the drawing (design/build_cast_talk.py): only where the drawn mouth is shut, in a frame of its size */
	const jaw = $derived.by(() => {
		if (!mouth) return undefined;
		const drawn = flow >= 0 && frames('flow')[flow] ? `flow_${flow}` : `${view.sheet}_${view.drawing}`;
		const index = mouths[drawn]?.[mouth - 1];
		return index === undefined ? undefined : frames('talk')[index];
	});

	/** screen units per art pixel: the idle grid fills `height`, clamped by `width` */
	const artPx = $derived.by(() => {
		const byHeight = props.height / GRID_H;
		const idleW = 112;
		return props.width ? Math.min(byHeight, props.width / idleW) : byHeight;
	});
	const drawScale = $derived(shown.big ? artPx / BIG_FACTOR : artPx / IDLE_FACTOR);

	// ── the sword's sweep, the dust, the flagstones, the struck sparks ──
	type FxKey = 'lkCastLanding' | 'lkCastClang' | 'lkCastSlam';
	type FxPlay = { id: number; key: FxKey; at: number; x: number; y: number; flip: number; size: number };
	/** design/build_cast_dust.py (12-26): drawn for the figure's own dot, so nothing here is scaled */
	const FX_FRAME_MS = 1000 / 24;
	const fxFrames = (key: FxKey) => ((app.stateApp.loadedAssets ?? {}) as Record<string, unknown>)[key] as Texture[] | undefined;
	let fxPlays = $state<FxPlay[]>([]);
	let fxId = 0;
	let fxNode: PixiContainer | undefined;
	/** x, y in art px from the foot anchor; flip 1 = as rendered (swings to the right) */
	const playFx = (key: FxKey, x: number, y: number, flip: number, size: number) => {
		if (!props.fx || !fxFrames(key)?.length) return;
		const now = performance.now();
		fxPlays = [...fxPlays.filter((f) => now - f.at < (fxFrames(f.key)?.length ?? 0) * FX_FRAME_MS), { id: ++fxId, key, at: now, x, y, flip, size }];
	};

	// ── what a drawn moment does (castActs MOMENTS) ──
	let landing = $state({ at: -1e9, size: 0 });
	let beats = $state<{ at: number; fx: CastFx }[]>([]);
	const BEAT_MS = { guard: 240, contact: 210 } as const;
	const happen = (moment: CastMoment, now: number) => {
		for (const fx of moment.fx ?? []) {
			if (fx.kind === 'sparks') playFx('lkCastClang', fx.x * direction, fx.y, 1, 1);
			else beats = [...beats.filter((beat) => now - beat.at < 300), { at: now, fx }];
		}
		if (moment.land) {
			landing = { at: now, size: moment.land };
			// the full landing of the big win slams; the rest raise dust
			playFx(moment.land >= 1 ? 'lkCastSlam' : 'lkCastLanding', 0, 0, 1, moment.land);
		}
	};

	// ── the stage: how long the wind-up takes, and where the lines leave the blade ──
	const stage: CastStage | null = untrack(() => props.fx)
		? {
				who: player.who,
				leadMs: (act, quick) => player.leadMs(act, performance.now(), quick),
				hand: () => {
					const point = CAST_HAND[props.who];
					return fxNode ? fxNode.toGlobal({ x: (point.x + view.dx) * direction * artPx, y: point.y * artPx }) : null;
				},
			}
		: null;
	if (stage) castStage.current = stage;
	onDestroy(() => {
		if (stage && castStage.current === stage) castStage.current = null;
	});

	/** 0..1 of the landing still to go, in three steps (pixel art: the squash snaps, it does not ease) */
	const LAND_MS = 150;
	const landLeft = $derived(Math.max(0, 1 - (time - landing.at) / LAND_MS));
	const squash = $derived(props.fx ? Math.ceil(landLeft * 3) / 3 * landing.size : 0);
	/** 12-18: a heavy landing (>= 0.7) kicks the figure sideways a whole art pixel or two, alternating, for ~130 ms */
	const SHAKE_MS = 130;
	const shakeX = $derived.by(() => {
		if (!props.fx || landing.size < 0.7) return 0;
		const t = time - landing.at;
		if (t < 0 || t >= SHAKE_MS) return 0;
		const step = Math.floor(t / (1000 / 30));
		return (step % 2 ? -1 : 1) * Math.ceil(2 * landing.size * (1 - t / SHAKE_MS)) * artPx;
	});
	/** the contact shadow draws in while the figure is off the ground */
	const air = $derived(1 - 0.45 * Math.min(1, view.height / 30));

	const drawShadow = (g: PixiGraphics) => {
		g.clear();
		if (!props.fx) return;
		const px = artPx;
		const w = 30 * air;
		// a stepped ellipse, one art pixel per row
		const rows = [0.55, 0.9, 1, 0.9, 0.55];
		rows.forEach((k, i) => {
			const rw = Math.round(w * k);
			g.rect(Math.round((-rw / 2) * px), Math.round((i - 3) * px), Math.round(rw * px), Math.ceil(px));
		});
		g.fill({ color: 0x07080f, alpha: 0.34 * air });
	};
	const drawWeaponFx = (g: PixiGraphics) => {
		g.clear();
		if (props.who !== 'driver') return;
		const px = Math.max(1, Math.round(artPx * 1.8));
		for (const { at, fx } of beats) {
			if (fx.kind !== 'guard' && fx.kind !== 'contact') continue;
			const phase = (time - at) / BEAT_MS[fx.kind];
			const x = fx.x * artPx * direction * (1 + 0.03 * squash);
			const y = fx.y * artPx * (1 - 0.05 * squash);
			if (fx.kind === 'guard') drawKnightGuard(g, x, y, px, phase, direction);
			else drawKnightImpact(g, x, y, px, phase);
		}
	};
</script>

<Container x={Math.round(props.x)} y={Math.round(props.y)} alpha={props.alpha ?? 1}>
	{#if props.fx}
		<Graphics draw={drawShadow} />
	{/if}
</Container>
<Container
	x={Math.round(props.x) + shakeX + view.dx * direction * artPx}
	y={Math.round(props.y) + view.dy * artPx}
	alpha={props.alpha ?? 1}
	scale={{ x: direction * (1 + 0.03 * squash), y: 1 - 0.05 * squash }}
>
	<BaseSprite
		{texture}
		roundPixels
		anchor={texture.defaultAnchor ?? { x: 0.5, y: 0.95 }}
		width={texture.orig.width * drawScale}
		height={texture.orig.height * drawScale}
	/>
	<BaseSprite
		texture={jaw ?? Texture.EMPTY}
		visible={!!jaw}
		roundPixels
		anchor={jaw?.defaultAnchor ?? { x: 0.5, y: 0.95 }}
		width={(jaw?.orig.width ?? 1) * drawScale}
		height={(jaw?.orig.height ?? 1) * drawScale}
	/>
</Container>
{#if props.fx}
	<Container x={Math.round(props.x)} y={Math.round(props.y)} alpha={props.alpha ?? 1}>
		<ParentRef onref={(node) => (fxNode = node)} />
		{#each fxPlays as play (play.id)}
			{@const frames = fxFrames(play.key) ?? []}
			{@const index = Math.floor((time - play.at) / FX_FRAME_MS)}
			{#if index >= 0 && index < frames.length}
				<BaseSprite
					texture={frames[index]}
					roundPixels
					anchor={frames[index].defaultAnchor ?? { x: 0.5, y: 0.5 }}
					x={Math.round(play.x * artPx)}
					y={Math.round(play.y * artPx)}
					scale={{ x: play.flip * artPx, y: artPx }}
				/>
			{/if}
		{/each}
		{#if props.who === 'driver'}
			<Graphics label="lk-side-weapon-fx" draw={drawWeaponFx} />
		{/if}
	</Container>
{/if}
