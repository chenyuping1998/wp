<script lang="ts">
	import { onMount } from 'svelte';
	import { Sprite, getContextParent } from 'pixi-svelte';

	import LineToken from './LineToken.svelte';
	import type { LineThrow } from '../game/castThrow';

	// One grenade rolling along one payline, left to right. Deliberately quiet:
	// no blast on arrival — the job is to draw the eye along the line so the
	// player can read which symbols paid, not to put on a show.
	type Point = { x: number; y: number };

	type Props = {
		points: Point[];
		color: number;
		// ms before this runner starts (volley stagger)
		delay?: number;
		// shrinks when many lines run at once so the board stays readable
		scale?: number;
		entryMs?: number;
		travelMs?: number;
		settleMs?: number;
		// the inmate's own thing runs along the line instead of the spark; when it
		// left his hand it flies from there to the first cell during entryMs
		thrown?: LineThrow;
		// the line the throw is for; the others split off it on the way
		lead?: boolean;
		// after the last reel the lead one flies back into his hand, this long
		returnMs?: number;
		// fired as the grenade crosses each reel, so symbols light up in its wake
		onreel?: (reelIndex: number) => void;
		oncomplete?: () => void;
	};

	const props: Props = $props();

	const entryMs = $derived(props.entryMs ?? 80);
	const travelMs = $derived(props.travelMs ?? 540);
	const settleMs = $derived(props.settleMs ?? 140);
	const size = $derived(46 * (props.scale ?? 1));

	const parent = props.thrown?.from ? getContextParent() : null;
	// his hand, in this container's own space
	let from = $state.raw<Point | null>(null);

	let t = $state(-1); // ms since this runner's own start; < 0 while delayed
	let lastReel = -1;

	// Emit every reel between the last one reported and `reel`. Back-filling
	// matters on a dropped frame: the grenade can jump two reels in one tick and
	// the skipped reel's symbols would otherwise never light up.
	const reportReelsUpTo = (reel: number) => {
		for (let r = lastReel + 1; r <= reel; r++) props.onreel?.(r);
		if (reel > lastReel) lastReel = reel;
	};

	onMount(() => {
		let raf = 0;
		let start = 0;
		let done = false;
		const total = entryMs + travelMs + settleMs;
		const tick = (now: number) => {
			if (!start) {
				start = now + (props.delay ?? 0);
				// not at mount: the board's containers are placed by then, not before
				if (parent && props.thrown?.from) from = parent.parent.toLocal(props.thrown.from);
			}
			t = now - start;
			if (t >= entryMs) reportReelsUpTo(reelAt(travelAt(t)));
			if (t >= total && !done) {
				done = true;
				// guarantee the far end reported before handing back
				reportReelsUpTo(props.points.length - 1);
				props.oncomplete?.();
			}
			// a thing on its way back into the hand may still be flying (turbo
			// settles sooner than it returns): keep drawing until it is caught
			if (t >= Math.max(total, entryMs + travelMs + returnMs)) return;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const easeOutCubic = (p: number) => 1 - (1 - Math.min(Math.max(p, 0), 1)) ** 3;

	// cumulative segment lengths, so travel is at constant speed regardless of
	// how steep each hop between reels is
	const segments = $derived.by(() => {
		const lengths = props.points
			.slice(1)
			.map((pt, i) => Math.hypot(pt.x - props.points[i].x, pt.y - props.points[i].y));
		const total = lengths.reduce((sum, l) => sum + l, 0) || 1;
		return { lengths, total };
	});

	// 0 → 1 along the whole path, on a trapezoid velocity profile: the grenade
	// picks up speed after the toss, rolls at pace, then leans into a stop at
	// the last reel. Constant speed with hard ends is what makes this kind of
	// motion read as machine-driven.
	const ACC = 0.18; // fraction of the run spent accelerating
	const DEC = 0.26; // ...and decelerating (longer, so it arrives with weight)
	const AREA = 1 - ACC / 2 - DEC / 2;
	const distanceAt = (p: number) => {
		if (p <= 0) return 0;
		if (p >= 1) return 1;
		if (p < ACC) return p * p / (2 * ACC) / AREA;
		if (p <= 1 - DEC) return (ACC / 2 + (p - ACC)) / AREA;
		const q = p - (1 - DEC);
		return (ACC / 2 + (1 - DEC - ACC) + q - (q * q) / (2 * DEC)) / AREA;
	};
	const travelAt = (ms: number) => {
		if (ms < entryMs) return 0;
		if (ms >= entryMs + travelMs) return 1;
		return distanceAt((ms - entryMs) / travelMs);
	};
	const travel = $derived(t < 0 ? 0 : travelAt(t));

	// which reel the grenade is over at a given travel fraction
	const reelAt = (p: number) => {
		const { lengths, total } = segments;
		let want = total * p;
		let index = 0;
		while (index < lengths.length && want > lengths[index]) {
			want -= lengths[index];
			index++;
		}
		const f = lengths[index] ? want / lengths[index] : 0;
		return Math.min(props.points.length - 1, Math.round(index + f));
	};

	const lineAt = (p: number) => {
		const { lengths, total } = segments;
		let want = total * p;
		let index = 0;
		while (index < lengths.length && want > lengths[index]) {
			want -= lengths[index];
			index++;
		}
		const a = props.points[Math.min(index, props.points.length - 1)];
		const b = props.points[Math.min(index + 1, props.points.length - 1)];
		const f = lengths[index] ? want / lengths[index] : 0;
		return { x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f };
	};
	const pose = $derived(lineAt(travel));

	// ── the thrown thing ──────────────────────────────────────────────────────
	// Out of the hand it goes straight across the board to the line's first cell
	// (a punch's wind flat, a flicked or tossed thing in a low arc), bounces off
	// it and runs back along the line, left to right like every line.
	const LOB = { prisoner: 0.2, digger: 0.26, bruiser: 0.05 };
	const returnMs = $derived(from && props.lead ? (props.returnMs ?? 0) : 0);
	const tokenAt = (ms: number) => {
		const start = props.points[0];
		const back = ms - entryMs - travelMs;
		if (from && returnMs > 0 && back > 0) {
			const end = props.points[props.points.length - 1];
			const p = Math.min(1, back / returnMs);
			const lob = Math.hypot(from.x - end.x, from.y - end.y) * 0.5 * p * (1 - p);
			return { x: end.x + (from.x - end.x) * p, y: end.y + (from.y - end.y) * p - lob };
		}
		if (ms >= entryMs || !from) {
			const at = lineAt(travelAt(ms));
			return { x: at.x + (ms < entryMs ? -(1 - easeOutCubic(Math.max(0, ms) / entryMs)) * size * 2.2 : 0), y: at.y };
		}
		const p = 1 - (1 - Math.min(1, Math.max(0, ms) / entryMs)) ** 1.35;
		const lob = Math.hypot(start.x - from.x, start.y - from.y) * LOB[props.thrown!.who] * 4 * p * (1 - p);
		return { x: from.x + (start.x - from.x) * p, y: from.y + (start.y - from.y) * p - lob };
	};
	const GHOST_MS = 26;
	const tokens = $derived.by(() => {
		if (!props.thrown || t < 0) return [];
		// the others are hidden inside the lead one until the paths part
		const parted = props.lead || !from ? 1 : Math.min(1, Math.max(0, (t / entryMs - 0.35) / 0.4));
		// caught: gone the moment it reaches the hand, which is holding it again
		const fade = returnMs > 0 ? (t < entryMs + travelMs + returnMs ? 1 : 0) : alpha * parted;
		return [3, 2, 1, 0].flatMap((back) => {
			const ms = t - back * GHOST_MS;
			if (ms < 0 || (back > 0 && t > entryMs + travelMs + returnMs)) return [];
			const at = tokenAt(ms);
			const before = tokenAt(ms - 12);
			return [{ back, ms, ...at, heading: Math.atan2(at.y - before.y, at.x - before.x),
				alpha: fade * (back === 0 ? 1 : 0.34 - back * 0.08), scale: 1 - back * 0.1 }];
		});
	});

	// entry: drops in from the left of reel 1 and settles onto the start point
	const entryOffset = $derived(t < entryMs ? -(1 - easeOutCubic(Math.max(0, t) / entryMs)) * size * 2.2 : 0);

	// rolling: spin follows distance covered, so it never looks like it is
	// sliding sideways
	const rotation = $derived(travel * segments.total * 0.022);

	// after arriving it fades out and leaves the finished line behind
	const alpha = $derived.by(() => {
		if (t < 0) return 0;
		const arriveAt = entryMs + travelMs;
		if (t < arriveAt) return 1;
		return Math.max(0, 1 - (t - arriveAt) / settleMs);
	});

</script>

{#if props.thrown}
	{#each tokens as token (token.back)}
		{#if token.alpha > 0.01}
			<LineToken who={props.thrown.who} x={token.x} y={token.y} heading={token.heading} ms={token.ms}
				size={size * 1.55 * token.scale} alpha={token.alpha} ghost={token.back > 0} color={props.color} />
		{/if}
	{/each}
{:else if t >= 0 && alpha > 0}
	<!-- soft coloured halo so each grenade stays tied to its own line colour -->
	<Sprite
		key="fxGlow"
		anchor={0.5}
		x={pose.x + entryOffset}
		y={pose.y}
		tint={props.color}
		blendMode="add"
		width={size * 1.9}
		height={size * 1.9}
		alpha={alpha * 0.5}
	/>
	<!--
		This was keyed "gbH2" — GoBananas' H2 symbol — which does not exist in this
		game's asset registry, so the runner drew nothing and every winning line
		animated with an invisible token. A neon spark suits the theme better than
		a reel symbol flying down the payline, and it takes the line's own colour.
	-->
	<Sprite
		key="fxGlow"
		anchor={0.5}
		x={pose.x + entryOffset}
		y={pose.y}
		tint={props.color}
		blendMode="add"
		{rotation}
		width={size}
		height={size}
		{alpha}
	/>
{/if}
