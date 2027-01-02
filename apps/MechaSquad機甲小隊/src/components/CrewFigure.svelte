<script lang="ts">
	import { musicClock } from '../game/musicClock';
	import { onMount, untrack } from 'svelte';
	import { Rectangle, Texture } from 'pixi.js';
	import { stateBet } from 'state-shared';
	import { BaseSprite, Container, Graphics, getContextApp } from 'pixi-svelte';

	import {
		CREW_CUES,
		CREW_IDLE,
		CREW_ONCE,
		CREW_STAND,
		CREW_WATCH,
		FLOURISH_EVERY,
		RELEASE,
		crewSheetKey,
		crewStillKey,
		drawingAt,
		settle,
		tableFrames,
		type CrewClip,
		type SheetTable,
	} from '../game/crewSheets';
	import { getContext } from '../game/context';
	import { stageNow } from '../game/stageNow';
	import type { HeroId } from '../game/featureRules';
	import { stateGame, type CastCue } from '../game/stateGame.svelte';

	/**
	 * One pilot, drawn frame by frame (game/crewSheets.ts). A cue starts a clip; a clip that was watching goes
	 * out through its own exit first; when a clip is over the figure is back on its rest drawing. The clock is the
	 * display's frame, so every hold is exact; nothing is tweened, scaled or rotated.
	 */
	type Props = {
		hero: HeroId;
		x: number;
		y: number;
		/** standing height asked for, in parent units; rounded down so one art px is a whole number of screen px */
		height: number;
		/** screen px per parent unit */
		pixelScale: number;
		cue: CastCue;
		seq: number;
		/** no room overhead: a big win plays the drawings that keep the hands low */
		low?: boolean;
		/** the figure beside the board: it speaks, publishes its release and shows off now and then */
		lead?: boolean;
		/** starts its clip again after this many seconds of rest (the big-win page) */
		repeat?: number;
		ontap?: () => void;
	};
	const props: Props = $props();
	const app = getContextApp();
	const context = getContext();
	const assets = $derived((app.stateApp.loadedAssets ?? {}) as Record<string, Texture | Texture[]>);

	type Play = { clip: CrewClip; table: SheetTable; rate: number; loop: boolean };
	const REST: Play = { clip: 'idle_blink', table: CREW_IDLE, rate: 1, loop: true };
	let play = $state.raw<Play>(REST);
	let queue: Play[] = [];
	/** stageNow() the current clip started */
	let since = $state(0);
	let time = $state(0);

	const CLIP_OF: Partial<Record<CastCue, Exclude<CrewClip, 'idle_blink' | 'watch'>>> = {
		winSmall: 'win_small', winBig: 'win_big', sigh: 'sigh',
		command: 'command', upgrade: 'upgrade',
	};
	/** the acts that run with the board: twice as fast in Turbo */
	const ON_BOARD: readonly CastCue[] = ['command', 'upgrade'];
	const seconds = (table: SheetTable, rate: number) => tableFrames(table) / 60 / rate;

	const start = (next: Play[], now: number) => {
		[play, ...queue] = [...next, REST];
		since = now;
		time = now;
		saidClip = null;
	};

	const onCue = (cue: CastCue) => {
		const now = stageNow();
		const watching = play.clip === 'watch';
		const leaving = watching && !play.loop && play.table === CREW_WATCH.exit;
		const clip = CLIP_OF[cue];
		const fast = stateBet.isTurbo && ON_BOARD.includes(cue) ? 2 : 1;
		if (cue === 'watch') {
			if (watching && !leaving) return;
			start([{ clip: 'watch', table: CREW_WATCH.enter, rate: stateBet.isTurbo ? 2 : 1, loop: false }, { clip: 'watch', table: CREW_WATCH.loop, rate: 1, loop: true }], now);
			return;
		}
		const out: Play[] = watching && !leaving ? [{ clip: 'watch', table: CREW_WATCH.exit, rate: clip ? 2 * fast : 1, loop: false }] : [];
		if (!clip) {
			if (out.length) start(out, now);
			else if (!leaving) start([], now);
			return;
		}
		// cut short in the middle of something (a win while the arm is still out): through its last drawings first
		if (!watching && play !== REST && !play.loop && queue[0] === REST) {
			const at = drawingAt(play.table, ((now - since) / 1000) * 60 * play.rate, false);
			if (at > 2 && at < play.table.sequence[play.table.sequence.length - 1] - 1) out.push({ clip: play.clip, table: settle(play.table), rate: fast, loop: false });
		}
		if (clip === 'command' && props.lead) {
			const before = out.reduce((n, p) => n + seconds(p.table, p.rate), 0);
			const lead = CREW_ONCE.command.holds.slice(0, RELEASE).reduce((a, b) => a + b, 0) / 60 / fast;
			stateGame.castSkillRelease = now + (before + lead) * 1000;
		}
		const name = cue === 'winBig' && props.low ? 'win_big_low' : clip;
		start([...out, { clip: name, table: CREW_ONCE[name], rate: fast, loop: false }], now);
	};

	let seen = -1;
	$effect(() => {
		const { seq, cue } = props;
		if (seq === seen) return;
		// the first cue a figure sees is history unless it is the page's own act
		const first = seen < 0;
		seen = seq;
		if (first && props.lead) return;
		untrack(() => onCue(cue));
	});
	$effect(() => {
		props.hero;
		untrack(() => start([], stageNow()));
	});

	let saidClip: string | null = null;
	let saidDrawing = -1;
	const speak = (clip: CrewClip, drawing: number, table: SheetTable) => {
		if (!props.lead) return;
		const id = `${clip}:${since}`;
		if (saidClip !== id) {
			saidClip = id;
			saidDrawing = -1;
		}
		if (table === CREW_WATCH.exit || table === CREW_WATCH.loop || drawing <= saidDrawing) return;
		for (let i = saidDrawing + 1; i <= drawing; i++) {
			const sound = CREW_CUES[clip]?.[i];
			if (sound) context.eventEmitter.broadcast({ type: 'soundCue', name: sound.name, volume: sound.volume, delay: sound.name === 'crew_snap' ? musicClock.untilNext(4) : 0 });
		}
		saidDrawing = drawing;
	};

	/** a clip that is over hands over to the next one; now and then the rest is broken by a flourish */
	const advance = (now: number) => {
		for (let guard = 0; guard < 6; guard++) {
			const length = seconds(play.table, play.rate) * 1000;
			if (play.loop) {
				if (play !== REST) return;
				const rested = now - since;
				if (props.repeat !== undefined && rested > props.repeat * 1000) onCue(props.cue === 'idle' ? 'idle' : props.cue);
				else if (props.lead && rested > (FLOURISH_EVERY / 60) * 1000 && context.stateXstateDerived.isIdle())
					start([{ clip: 'flourish', table: CREW_ONCE.flourish, rate: 1, loop: false }], now);
				return;
			}
			if (now - since < length) return;
			since += length;
			play = queue.shift() ?? REST;
		}
	};
	onMount(() => {
		let raf = 0;
		const tick = () => {
			const now = stageNow();
			advance(now);
			time = Math.max(now, since);
			speak(play.clip, drawingAt(play.table, ((time - since) / 1000) * 60 * play.rate, play.loop), play.table);
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const sheet = (clip: CrewClip): Texture[] => {
		const list = assets[crewSheetKey(props.hero, clip)];
		return Array.isArray(list) ? list : [];
	};
	const elapsed = $derived(((time - since) / 1000) * 60 * play.rate);
	const drawing = $derived(drawingAt(play.table, elapsed, play.loop));
	const texture = $derived(sheet(play.clip)[drawing] ?? (assets[crewStillKey(props.hero)] as Texture | undefined) ?? Texture.EMPTY);

	// the rest breath: everything above the belt rises one art px and sinks again; the belt row is drawn twice so no
	// gap opens. Cut once per drawing.
	const BELT = 78;
	const halves = new WeakMap<Texture, { top: Texture; bottom: Texture }>();
	const cut = (t: Texture) => {
		const known = halves.get(t);
		if (known) return known;
		const { x, y, width, height } = t.frame;
		const made = {
			top: new Texture({ source: t.source, frame: new Rectangle(x, y, width, BELT) }),
			bottom: new Texture({ source: t.source, frame: new Rectangle(x, y + BELT - 1, width, height - BELT + 1) }),
		};
		halves.set(t, made);
		return made;
	};
	const resting = $derived(play.clip === 'idle_blink' && texture !== Texture.EMPTY && texture.frame.height > BELT);
	const breath = $derived(resting && Math.floor(elapsed / 60) % 4 >= 2 ? 1 : 0);

	/** parent units per art px: a whole number of screen px whenever there is room for one */
	const dot = $derived.by(() => {
		const raw = (props.height / CREW_STAND) * props.pixelScale;
		return (raw >= 1 ? Math.floor(raw) : raw) / props.pixelScale;
	});
	const onPixel = (v: number) => Math.round(v * props.pixelScale) / props.pixelScale;
	const ax = $derived(texture.defaultAnchor?.x ?? 0.5);
	const ay = $derived(texture.defaultAnchor?.y ?? 1);
	const left = $derived(-Math.round(ax * texture.frame.width));
	const top = $derived(-Math.round(ay * texture.frame.height));
	const tap = $derived({ eventMode: props.ontap ? ('static' as const) : ('auto' as const), cursor: props.ontap ? ('pointer' as const) : ('default' as const), onpointertap: () => props.ontap?.() });
</script>

<Container label={`crew:${props.hero}:${play.clip}`} x={onPixel(props.x)} y={onPixel(props.y)} scale={dot}>
	<!-- contact shadow: three rows of whole art px under the boots -->
	<Graphics
		draw={(g) => {
			g.clear();
			for (const [row, half] of [[-2, 26], [-1, 34], [0, 34], [1, 26]]) g.rect(-half, row, 2 * half, 1).fill({ color: 0x240a0c, alpha: 0.4 });
		}}
	/>
	{#if resting}
		{@const parts = cut(texture)}
		<BaseSprite texture={parts.bottom} anchor={0} x={left} y={top + BELT - 1} width={parts.bottom.frame.width} height={parts.bottom.frame.height} {...tap} />
		<BaseSprite texture={parts.top} anchor={0} x={left} y={top - breath} width={parts.top.frame.width} height={parts.top.frame.height} {...tap} />
	{:else}
		<BaseSprite {texture} anchor={0} x={left} y={top} width={texture.frame.width} height={texture.frame.height} {...tap} />
	{/if}
</Container>
