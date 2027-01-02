<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { Rectangle, Texture, type Container as PixiContainer } from 'pixi.js';
	import { stateBet } from 'state-shared';
	import { BaseSprite, Container, Graphics, getContextApp } from 'pixi-svelte';

	import {
		CREW_CATCH,
		CREW_CUES,
		CREW_IDLE,
		CREW_MUZZLE,
		CREW_ONCE,
		CREW_STAND,
		CREW_WATCH,
		FLOURISH_EVERY,
		STUNT_CUES,
		crewSheetKey,
		crewStillKey,
		drawingAt,
		kickback,
		rowStart,
		settle,
		stunt,
		tableFrames,
		travelAt,
		volley,
		type CrewClip,
		type SheetTable,
	} from '../game/crewSheets';
	import { getContext } from '../game/context';
	import { musicClock } from '../game/musicClock';
	import { siegeNow } from '../game/siegeNow';
	import type { HeroId } from '../game/featureRules';
	import { stateGame, type CastCue } from '../game/stateGame.svelte';
	import ParentRef from './ParentRef.svelte';

	/**
	 * One survivor, drawn frame by frame (game/crewSheets.ts). A cue starts a clip; a clip that was watching goes
	 * out through its own exit first; when a clip is over the figure is back on its rest drawing. The clock is the
	 * display's frame, so every hold is exact; nothing is scaled or rotated. Only the whole figure moves, in whole art px:
	 * a shot pushes it back, a stunt (game/crewStunts.ts) carries it off the ground.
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
		/** shots of its own instead of the board's: how many, seconds apart, the first at that performance.now() (the big-win page) */
		volley?: { shots: number; gap: number; first: number };
		ontap?: () => void;
	};
	const props: Props = $props();
	const app = getContextApp();
	const context = getContext();
	const assets = $derived((app.stateApp.loadedAssets ?? {}) as Record<string, Texture | Texture[]>);

	/** `shots`: the frames a shot goes off on */
	type Play = { clip: CrewClip; table: SheetTable; rate: number; loop: boolean; shots?: readonly number[]; heavy?: boolean };
	const REST: Play = { clip: 'idle_blink', table: CREW_IDLE, rate: 1, loop: true };
	let play = $state.raw<Play>(REST);
	let queue: Play[] = [];
	/** siegeNow() the current clip started */
	let since = $state(0);
	let time = $state(0);

	const CLIP_OF: Partial<Record<CastCue, Exclude<CrewClip, 'idle_blink' | 'watch' | 'stunt'>>> = {
		winSmall: 'win_small', winBig: 'win_big', sigh: 'sigh',
		shoot: 'shoot', reshoot: 'reshoot', dawn: 'dawn',
	};
	/** the acts that run with the board: twice as fast in Turbo */
	const ON_BOARD: readonly CastCue[] = ['shoot', 'reshoot', 'dawn'];
	const seconds = (table: SheetTable, rate: number) => tableFrames(table) / 60 / rate;

	const start = (next: Play[], now: number) => {
		[play, ...queue] = [...next, REST];
		since = now;
		time = now;
		saidClip = null;
	};

	let body: PixiContainer | undefined;
	const onCue = (cue: CastCue) => {
		const now = siegeNow();
		const watching = play.clip === 'watch';
		const leaving = watching && !play.loop && play.table === CREW_WATCH[props.hero].exit;
		const clip = CLIP_OF[cue];
		const fast = stateBet.isTurbo && ON_BOARD.includes(cue) ? 2 : 1;
		if (cue === 'watch') {
			if (watching && !leaving) return;
			start([{ clip: 'watch', table: CREW_WATCH[props.hero].enter, rate: stateBet.isTurbo ? 2 : 1, loop: false }, { clip: 'watch', table: CREW_WATCH[props.hero].loop, rate: 1, loop: true }], now);
			return;
		}
		const out: Play[] = watching && !leaving ? [{ clip: 'watch', table: CREW_WATCH[props.hero].exit, rate: clip ? 2 * fast : 1, loop: false }] : [];
		if (!clip) {
			if (out.length) start(out, now);
			else if (!leaving) start([], now);
			return;
		}
		// cut short in the middle of something (a win while the gun still smokes): through its last drawings first
		if (!watching && play !== REST && !play.loop && queue[0] === REST) {
			const at = drawingAt(play.table, ((now - since) / 1000) * 60 * play.rate, false);
			if (play.clip === 'stunt' ? now - since < seconds(play.table, play.rate) * 800 : at > 2 && at < play.table.sequence[play.table.sequence.length - 1] - 1) out.push({ clip: play.clip, table: settle(play.table), rate: fast, loop: false });
		}
		if (props.volley && (clip === 'shoot' || clip === 'reshoot')) {
			const { shots, gap, first } = props.volley;
			const before = out.reduce((n, p) => n + seconds(p.table, p.rate), 0);
			const late = Math.max(0, (first - now) / 1000 - before - volley(props.hero, clip, 1, 0, 0).release / 60);
			start([...out, { clip, table: volley(props.hero, clip, shots, gap * 60, late * 60).table, rate: 1, loop: false }], now);
			return;
		}
		if (clip === 'shoot' || clip === 'reshoot') {
			const { shots, gap, stunt: ends } = stateGame.castVolley;
			const before = out.reduce((n, p) => n + seconds(p.table, p.rate), 0);
			const plain = volley(props.hero, clip, shots, 0, 0).release / 60 / fast;
			const late = musicClock.untilNextAfter(before + plain, stateBet.isTurbo ? 4 : 2);
			const made = volley(props.hero, clip, shots, gap * 60 * fast, late * 60 * fast, ends);
			const times = Array.from({ length: shots }, (_, n) => made.release + n * gap * 60 * fast);
			const after: Play[] = ends ? [{ clip: 'stunt', table: stunt(props.hero, clip, 2 * musicClock.beat() * 60), rate: fast, loop: false, heavy: clip === 'reshoot' }] : [];
			start([...out, { clip, table: made.table, rate: fast, loop: false, shots: times }, ...after], now);
			if (props.lead) {
				stateGame.castSkillRelease = now + (before + made.release / 60 / fast) * 1000;
				const from = body?.toGlobal(CREW_MUZZLE[props.hero][clip]);
				stateGame.castMuzzle = from ? { x: from.x, y: from.y } : null;
				const hand = ends && clip === 'shoot' && props.hero === 'courier' ? body?.toGlobal(CREW_CATCH) : null;
				stateGame.castCatch = hand ? { x: hand.x, y: hand.y } : null;
			}
			return;
		}
		const name = cue === 'winBig' && props.low ? 'win_big_low' : clip;
		start([...out, { clip: name, table: CREW_ONCE[name], rate: fast, loop: false }], now);
	};

	let known: HeroId | null = null;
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
		const { hero } = props;
		untrack(() => {
			// not on the first: it would put out the cue the figure came up with
			if (known && known !== hero) start([], siegeNow());
			known = hero;
		});
	});

	let saidClip: string | null = null;
	let saidDrawing = -1;
	let stuntSaid = { since: -1, n: 0 };
	/** `drawing`: the one up when a sound handed over now is heard */
	const speak = (clip: CrewClip, drawing: number, table: SheetTable) => {
		if (!props.lead) return;
		if (clip === 'stunt') {
			const cues = STUNT_CUES[props.hero][play.heavy ? 'reshoot' : 'shoot'];
			if (stuntSaid.since !== since) stuntSaid = { since, n: 0 };
			const frame = ((time + musicClock.leadMs() - since) / 1000) * 60 * play.rate;
			while (stuntSaid.n < cues.length && frame >= rowStart(table, cues[stuntSaid.n].row)) {
				const { name, volume, rate } = cues[stuntSaid.n++];
				context.eventEmitter.broadcast({ type: 'soundCue', name, volume, rate, delay: musicClock.leadMs() / 1000 });
			}
			return;
		}
		const id = `${clip}:${since}`;
		if (saidClip !== id) {
			saidClip = id;
			saidDrawing = -1;
		}
		if (table === CREW_WATCH[props.hero].exit || table === CREW_WATCH[props.hero].loop || drawing <= saidDrawing) return;
		for (let i = saidDrawing + 1; i <= drawing; i++) {
			const sound = CREW_CUES[clip]?.[i];
			if (sound) context.eventEmitter.broadcast({ type: 'soundCue', name: sound.name, volume: sound.volume, delay: musicClock.leadMs() / 1000 });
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
			const now = siegeNow();
			advance(now);
			time = Math.max(now, since);
			speak(play.clip, drawingAt(play.table, ((time + musicClock.leadMs() - since) / 1000) * 60 * play.rate, play.loop), play.table);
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

	/** how far the figure is from its place, art px */
	const moved = $derived.by((): readonly [number, number] => {
		if (play.table.travel) {
			const [x, y] = travelAt(play.table, elapsed);
			// what is left of the last shot's push runs out into the stunt
			return play.clip === 'stunt' && elapsed < 10 ? [x + Math.round(kickback(props.hero, !!play.heavy, 3 + elapsed) * (1 - elapsed / 10)), y] : [x, y];
		}
		const shot = play.shots?.findLast((f) => f <= elapsed);
		return shot === undefined ? [0, 0] : [kickback(props.hero, play.clip === 'reshoot', elapsed - shot), 0];
	});
	/** dust where the boots come down: frames since, or -1 */
	const dusty = $derived.by(() => {
		if (play.clip !== 'stunt') return -1;
		const down = STUNT_CUES[props.hero][play.heavy ? 'reshoot' : 'shoot'].findLast((cue) => cue.name === 'drop_boot' && rowStart(play.table, cue.row) <= elapsed);
		const age = down ? Math.floor((elapsed - rowStart(play.table, down.row)) / 2) : -1;
		return age < 11 ? age : -1;
	});
	/** the shadow shrinks as it leaves the ground */
	const off = $derived(Math.min(12, Math.round(-moved[1] / 4)));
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
	<ParentRef onref={(container) => (body = container)} />
	<!-- contact shadow: three rows of whole art px under the boots -->
	<Graphics
		draw={(g) => {
			g.clear();
			for (const [row, half] of [[-2, 26], [-1, 34], [0, 34], [1, 26]]) g.rect(moved[0] - half + off, row, 2 * (half - off), 1).fill({ color: 0x1c0618, alpha: 0.4 });
		}}
	/>
	{#if dusty >= 0}
		<!-- two low clouds running out from under it, breaking up as they go -->
		<Graphics
			draw={(g) => {
				g.clear();
				for (const side of [-1, 1])
					for (const [at, up, size] of [[0, 0, 8], [7, 2, 7], [13, 0, 5], [4, 5, 5]]) {
						const r = size - Math.floor(dusty * 0.6);
						if (r < 2) continue;
						const x = moved[0] + side * (30 + at + Math.round(dusty * 2.2));
						g.rect(x - r, -up - r - Math.floor(dusty / 3), 2 * r, r + 2).rect(x - r + 2, -up - r - 2 - Math.floor(dusty / 3), 2 * r - 4, r + 6).fill({ color: size > 6 ? 0xd7b391 : 0xfde5b9, alpha: 0.9 - dusty * 0.05 });
					}
			}}
		/>
	{/if}
	{#if resting}
		{@const parts = cut(texture)}
		<BaseSprite texture={parts.bottom} anchor={0} x={left} y={top + BELT - 1} width={parts.bottom.frame.width} height={parts.bottom.frame.height} {...tap} />
		<BaseSprite texture={parts.top} anchor={0} x={left} y={top - breath} width={parts.top.frame.width} height={parts.top.frame.height} {...tap} />
	{:else}
		<BaseSprite {texture} anchor={0} x={left + moved[0]} y={top + moved[1]} width={texture.frame.width} height={texture.frame.height} {...tap} />
	{/if}
</Container>
