<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { Rectangle, Texture } from 'pixi.js';
	import { stateBet } from 'state-shared';
	import { BaseSprite, Container, Graphics, Sprite, getContextApp } from 'pixi-svelte';

	import {
		CREW_CUES,
		CREW_IDLE,
		CREW_ONCE,
		CREW_STAND,
		CREW_WATCH,
		WIND, toolTip,
		INSPECTIONS,
		REST_BREAKS,
		WATCH_LOOPS,
		actionTable,
		crewRelease,
		watchExit,
		crewSheetKey,
		crewStillKey,
		drawingAt,
		framesTo,
		tableFrames,
		type CrewClip,
		type SheetTable,
	} from '../game/crewSheets';
	import { heroPickUi } from '../game/heroPick.svelte';
	import { crewAccent, restDetail } from '../game/crewAccent';
	import { getContext } from '../game/context';
	import type { HeroId } from '../game/featureRules';
	import type { SfxName } from './Sound.svelte';
	import { stateGame, type CastCue } from '../game/stateGame.svelte';

	/**
	 * One crew member, drawn frame by frame (game/crewSheets.ts). A cue starts a clip; a clip that was watching goes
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

	type Play = { clip: CrewClip; table: SheetTable; rate: number; loop: boolean; leaving?: boolean; quiet?: boolean };
	const REST: Play = { clip: 'idle_blink', table: CREW_IDLE, rate: 1, loop: true };
	let play = $state.raw<Play>(REST);
	let queue: Play[] = [];
	/** performance.now() the current clip started */
	let since = $state(0);
	let time = $state(0);

	const CLIP_OF: Partial<Record<CastCue, Exclude<CrewClip, 'idle_blink' | 'watch'>>> = {
		winSmall: 'win_small', winBig: 'win_big', sigh: 'sigh',
		collect: 'collect', dynamite: 'dynamite', key: 'key', alarm: 'alarm', grand: 'grand',
	};
	/** the acts on the Hold & Spin board run with it: twice as fast in Turbo */
	const ON_BOARD: readonly CastCue[] = ['collect', 'dynamite', 'key', 'alarm', 'grand'];
	const seconds = (table: SheetTable, rate: number) => tableFrames(table) / 60 / rate;

	const start = (next: Play[], now: number) => {
		[play, ...queue] = [...next, REST];
		since = now;
		time = now;
		saidClip = null;
	};

	let breakIndex = 0;
	let cheers = 0;
	const onCue = (cue: CastCue) => {
		const now = performance.now();
		const watching = play.clip === 'watch' && !play.quiet;
		const leaving = watching && play.leaving;
		const clip = CLIP_OF[cue];
		const fast = stateBet.isTurbo && ON_BOARD.includes(cue) ? 2 : 1;
		if (cue === 'watch') {
			if (watching && !leaving) return;
			start([{ clip: 'watch', table: CREW_WATCH.enter, rate: stateBet.isTurbo ? 2 : 1, loop: false }, { clip: 'watch', table: WATCH_LOOPS[props.hero], rate: 1, loop: true }], now);
			return;
		}
		const out: Play[] = watching && (!leaving || clip) ? [{ clip: 'watch', table: watchExit(drawing), rate: clip ? 2 * fast : 1, loop: false, leaving: true }] : [];
		if (!clip) {
			if (out.length) start(out, now);
			else if (!leaving) start([], now);
			return;
		}
		// Alternate celebrations on successive payout beats, respecting the low ceiling.
		const second = (cue === 'winBig' || cue === 'winSmall') && cheers++ % 2 === 1;
		const name = cue === 'winBig' && (props.low || second) ? 'win_big_low'
			: cue === 'winSmall' && second ? 'flourish' : clip;
		const table = actionTable(props.hero, name);
		start([...out, { clip: name, table, rate: fast, loop: false }], now);
		const release = crewRelease(props.hero, name);
		if (props.lead && release !== undefined) {
			const before = out.reduce((n, p) => n + seconds(p.table, p.rate), 0);
			stateGame.castSkillRelease = now + (before + framesTo(table, release) / 60 / fast) * 1000;
		}
	};

	// Reset before dispatching a new cue. Otherwise a newly mounted results figure
	// discards its first cheer in the hero-change effect.
	$effect(() => {
		props.hero;
		breakIndex = 0;
		cheers = 0;
		untrack(() => start([], performance.now()));
	});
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

	let saidClip: string | null = null;
	let saidDrawing = -1;
	const speak = (clip: CrewClip, drawing: number) => {
		if (!props.lead || (clip === 'alarm' && stateGame.sceneCovered)) return;
		const id = `${clip}:${since}`;
		if (saidClip !== id) {
			saidClip = id;
			saidDrawing = -1;
		}
		if (play.leaving || play.loop || play.quiet || drawing <= saidDrawing) return;
		for (let i = saidDrawing + 1; i <= drawing; i++) {
			const release = crewRelease(props.hero,clip);
			const cueAt = clip === 'key' || clip === 'dynamite' ? 8 : clip === 'collect' ? 6 : undefined;
			if (cueAt !== undefined && i === cueAt && i !== release) continue;
			const sound = CREW_CUES[clip]?.[i === release && cueAt !== undefined ? cueAt : i];
			const line = sound?.name === 'crew_cheer' ? (clip === 'grand' ? 'big' : 'cheer') : sound?.name === 'crew_sigh' ? 'sigh' : undefined;
			if (line) context.eventEmitter.broadcast({ type: 'crewVoice', hero: props.hero, line });
			if (sound) context.eventEmitter.broadcast({ type: 'soundCue', name: (sound.own ? `${sound.name}_${props.hero}` : sound.name) as SfxName, volume: sound.volume, duration: i === release && cueAt !== undefined ? 0.24/play.rate : undefined });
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
				else if (props.lead && rested > REST_BREAKS[breakIndex].gap * 1000 / 60 && context.stateXstateDerived.isIdle()
					&& !heroPickUi.open && !stateGame.sceneCovered && !stateGame.winCelebrationShow && !stateGame.holdActive) {
					const { inspection } = REST_BREAKS[breakIndex];
					const check = inspection === null ? undefined : INSPECTIONS[props.hero][inspection];
					const action = check ?? { clip: 'flourish' as const, table: CREW_ONCE.flourish };
					start([{ ...action, quiet: !!check, rate: 1, loop: false }], now);
					breakIndex = (breakIndex + 1) % REST_BREAKS.length;
				}
				return;
			}
			if (now - since < length) return;
			since += length;
			play = queue.shift() ?? REST;
		}
	};
	onMount(() => {
		let raf = 0;
		const tick = (now: number) => {
			advance(now);
			time = Math.max(now, since);
			speak(play.clip, drawingAt(play.table, ((time - since) / 1000) * 60 * play.rate, play.loop));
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
	$effect(() => {
		if (!props.lead) return;
		const kind = props.cue;
		const [dx,dy] = toolTip(props.hero, kind === 'dynamite' || kind === 'key' ? kind : 'collect');
		stateGame.castHand = { show: true, x: onPixel(props.x) + dx*dot, y: onPixel(props.y) + dy*dot };
		return () => { stateGame.castHand.show = false; };
	});
	const energy = $derived.by(() => {
		const kind = play.clip;
		if (!props.lead || play.quiet || !(kind === 'collect' || kind === 'key' || kind === 'dynamite')) return null;
		const end = crewRelease(props.hero,kind)!;
		const pts = WIND[props.hero][kind];
		const first = end+1-pts.length;
		const from = framesTo(play.table, first);
		const release = framesTo(play.table, end);
		const u = (elapsed-from)/(release-from);
		const sustain = play.table.holds[end];
		if (u < 0 || elapsed >= release + sustain) return null;
		const [x,y] = pts[Math.min(end,Math.max(first,drawing))-first];
		return {x,y,step: Math.min(15, Math.floor(16*u)), alpha: Math.min(1,u*4,1-(elapsed-release)/sustain)};
	});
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
			for (const [row, half] of [[-2, 26], [-1, 34], [0, 34], [1, 26]]) g.rect(-half, row, 2 * half, 1).fill({ color: 0x0f0212, alpha: 0.4 });
		}}
	/>
	{#if resting}
		{@const parts = cut(texture)}
		<BaseSprite texture={parts.bottom} anchor={0} x={left} y={top + BELT - 1} width={parts.bottom.frame.width} height={parts.bottom.frame.height} {...tap} />
		<BaseSprite texture={parts.top} anchor={0} x={left} y={top - breath} width={parts.top.frame.width} height={parts.top.frame.height} {...tap} />
	{:else}
		<BaseSprite {texture} anchor={0} x={left} y={top} width={texture.frame.width} height={texture.frame.height} {...tap} />
	{/if}
	{#if resting}
		<Graphics y={-breath} draw={(g) => restDetail(g,props.hero,Math.floor(elapsed/3))} />
	{:else if energy}
		<BaseSprite {texture} anchor={0} x={left} y={top} width={texture.frame.width} height={texture.frame.height}
			tint={props.hero === 'hacker' ? 0x49e7fb : props.hero === 'locksmith' ? 0xfedd23 : 0xfd7c13}
			blendMode="add" alpha={0.33*energy.alpha} />
		<Sprite key={`phFx_${props.hero}_wind${energy.step}`} anchor={0.5} x={energy.x} y={energy.y}
			width={62} height={62} alpha={energy.alpha} />
	{/if}
	{#if play.clip === 'watch' && play.loop && props.lead}
		<Graphics draw={(g) => crewAccent(g, props.hero, Math.floor(elapsed / 4))} />
	{/if}
</Container>
