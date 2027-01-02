<script lang="ts">
	// Into the free spins (and out again) by the hand of the gunslinger who plays them.
	//   enter  the street dims, she draws in the middle of the picture and fires at the board: Scarlett fans three
	//          quick shots, Delilah places two. Each bullet throws dust off the board; the last one raises the
	//          sandstorm that carries the picture into her own evening.
	//   exit   she tips the barrel up to let the smoke off it and the storm blows back the other way.
	// Cause first: muzzle, tracer, hit, then the wall.
	import { onMount } from 'svelte';
	import { Container, Graphics, SpineProvider, Sprite, getContextSpine } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { PULSE } from '../game/musicClock';
	import { FEATURE_ENTRY, FEATURE_EXIT, entryCue, entryEase } from '../game/bloomFeatureEntry';
	import type { HostessId } from '../game/hostessPlay.svelte';
	import { bloomBoard, type CastPoint } from '../game/bloomBoard.svelte';
	import { CAST, SKELETON_HEIGHT, castPlacement, sideArea } from '../game/castRig';
	import FangWinPose from './FangWinPose.svelte';
	import HostessMotion from './HostessMotion.svelte';
	import HostessVoice from './HostessVoice.svelte';
	import DustWall from './DustWall.svelte';
	import Cel from './Cel.svelte';

	const props: { hostess: HostessId; direction: 'enter' | 'exit'; oncover: () => void; oncomplete: () => void } = $props();
	const context = getContext();
	const size = $derived(context.stateLayoutDerived.canvasSizes());
	const returning = $derived(props.direction === 'exit');
	const plan = $derived((returning ? FEATURE_EXIT : FEATURE_ENTRY)[props.hostess]);
	const scarlett = $derived(props.hostess === 'scarlett');
	const portrait = $derived(size.width / size.height < 1.16);
	const unit = $derived(Math.min(size.width, size.height));
	const wallTint = $derived(scarlett ? 0xffffff : 0xa4afd9);
	const wallSand = $derived(scarlett ? 0xb9662c : 0x5d5878);
	const board = $derived.by(() => {
		const l = context.stateLayoutDerived.mainLayout();
		const b = context.stateGameDerived.boardLayout();
		return {
			x: l.x + (b.x - l.width / 2) * l.scale, y: l.y + (b.y - l.height / 2) * l.scale,
			w: b.width * b.scale * l.scale, h: b.height * b.scale * l.scale,
		};
	});
	const staging = $derived.by(() => {
		const height = Math.min(size.height * 1.5, size.width * (portrait ? 2.1 : 1.1));
		return { x: size.width * (portrait ? 0.66 : 0.77), y: size.height * (portrait ? 0.3 : 0.06) + height * 0.9, scale: height / SKELETON_HEIGHT };
	});

	// she walks in from her own spot beside the board (on a phone there is none: she fades in from the side)
	const spot = $derived.by(() => {
		const l = context.stateLayoutDerived.mainLayout();
		const area = sideArea(l, context.stateGameDerived.boardLayout());
		if (!area) return null;
		const p = castPlacement(CAST[props.hostess], area);
		return { x: l.x + (p.x - l.width / 2) * l.scale, y: l.y + (p.y - l.height / 2) * l.scale, scale: p.scale * l.scale };
	});

	let elapsed = $state(0);
	let reduced = $state(false);
	let tip = $state<CastPoint>();
	const talk = { open: 0, wide: 0 };
	const coverAt = $derived(reduced ? 410 : plan.cover);
	const endAt = $derived(reduced ? 930 : plan.end);
	const ease = (from: number, to: number) => entryEase((elapsed - from) / (to - from));
	const walkIn = $derived(ease(0, 300));
	const pose = $derived.by(() => {
		const from = spot ?? { x: staging.x + unit * 0.16, y: staging.y, scale: staging.scale };
		const mix = (a: number, b: number) => a + (b - a) * walkIn;
		return { x: mix(from.x, staging.x), y: mix(from.y, staging.y), scale: mix(from.scale, staging.scale) };
	});
	const actorAlpha = $derived((spot ? 1 : walkIn) * (1 - ease(plan.cover - 40, plan.cover + 30)));
	const shade = $derived(reduced ? Math.min(ease(60, coverAt), 1 - ease(520, endAt)) : walkIn * 0.55 * (1 - ease(plan.cover, plan.reveal)));
	// where each bullet strikes, in board widths / heights from its middle
	const SHOTS = {
		scarlett: [{ dt: 0, x: -0.28, y: -0.3 }, { dt: 150, x: -0.42, y: -0.02 }, { dt: 300, x: -0.34, y: -0.17 }],
		delilah: [{ dt: 0, x: -0.3, y: -0.1 }, { dt: 300, x: -0.4, y: -0.26 }],
	} as const;
	// 2027-01-02: the shots fall on the sixteenths of the base music (150 ms; hers two apart). The clip has them a little
	// closer (build_cast.py: .46/.58/.695 and .46/.73), so between the first and the last it runs slower.
	const CLIP_SHOTS = { scarlett: [460, 580, 695], delilah: [460, 730] } as const;
	const clipAt = (ms: number) => {
		const from = CLIP_SHOTS[props.hostess], to = SHOTS[props.hostess];
		for (let i = 1; i < to.length; i++) {
			const a = from[0] + to[i - 1].dt, b = from[0] + to[i].dt;
			if (ms > a && ms <= b) return from[i - 1] + ((ms - a) / (b - a)) * (from[i] - from[i - 1]);
		}
		const last = to.length - 1, end = from[0] + to[last].dt;
		return ms <= from[0] ? ms : from[last] + (ms - end);
	};
	const shots = $derived(returning || reduced ? [] : SHOTS[props.hostess].map((shot) => ({
		...shot, age: elapsed - plan.release - shot.dt, to: { x: board.x + shot.x * board.w, y: board.y + shot.y * board.h },
	})));
	const origin = $derived(tip ?? { x: staging.x - 0.24 * SKELETON_HEIGHT * staging.scale, y: staging.y - 0.72 * SKELETON_HEIGHT * staging.scale });
	// the wall starts once the last bullet has struck and covers exactly at plan.cover (p .42)
	const wall = $derived.by(() => {
		const from = plan.cover - (returning ? 430 : 400);
		if (elapsed < from) return 0;
		if (elapsed < plan.cover) return 0.42 * (elapsed - from) / (plan.cover - from);
		if (elapsed < plan.reveal) return 0.42 + 0.16 * (elapsed - plan.cover) / (plan.reveal - plan.cover);
		return Math.min(1, 0.58 + 0.42 * (elapsed - plan.reveal) / Math.min(720, plan.end - plan.reveal));
	});
	// the picture kicks with every shot
	const kick = $derived.by(() => {
		for (let i = shots.length - 1; i >= 0; i--) {
			const a = shots[i].age;
			if (a >= 0 && a < 220) return Math.exp(-a / 60) * Math.cos(a / 14) * unit * 0.009;
		}
		return 0;
	});
	const breath = $derived(returning ? (elapsed - plan.release) / 620 : -1);

	function sound(cue: 'featureDialogue' | 'featureExitDialogue' | 'gunUp' | 'shot' | 'blow' | 'storm', at?: number) {
		context.eventEmitter.broadcast({ type: 'soundBloom', cue, hostess: props.hostess, at });
	}
	onMount(() => {
		reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
		bloomBoard.offStage = !reduced;
		const now = performance.now(), due = entryCue.releaseAt - plan.release;
		const started = !returning && Math.abs(due - now) < 150 ? due : now;
		// on the frame, not on a 16 ms timer: a timer skips or doubles a step every few frames. The slow timer is for a hidden tab
		const advance = () => { elapsed = Math.max(0, Math.min(endAt, performance.now() - started)); };
		let frame = requestAnimationFrame(function next() { advance(); frame = requestAnimationFrame(next); });
		const clock = setInterval(() => { if (document.hidden) advance(); }, 100);
		const timers = [
			setTimeout(() => sound(returning ? 'featureExitDialogue' : 'featureDialogue'), reduced ? 155 : plan.line),
			setTimeout(() => { bloomBoard.offStage = false; props.oncover(); }, coverAt),
			setTimeout(props.oncomplete, endAt),
		];
		if (!reduced) {
			// each is sent ahead with the moment it is to be heard, so the speakers' delay is not in it
			const heard = (cue: 'gunUp' | 'shot' | 'blow' | 'storm', ms: number) =>
				timers.push(setTimeout(() => sound(cue, started + ms), Math.max(0, started + ms - 120 - now)));
			heard('storm', plan.cover - 420);
			if (returning) heard('blow', plan.release - 60);
			else {
				// the hammer three quarters of a beat before the shot, in the time of the music that starts on it
				heard('gunUp', Math.max(60, plan.release - 750 * PULSE[scarlett ? 'fs_scarlett' : 'fs_delilah']));
				for (const shot of SHOTS[props.hostess]) heard('shot', plan.release + shot.dt);
			}
		}
		return () => {
			cancelAnimationFrame(frame);
			clearInterval(clock);
			bloomBoard.offStage = false;
			for (const timer of timers) clearTimeout(timer);
		};
	});

	function sample(spine: ReturnType<typeof getContextSpine>) {
		const hand = spine.skeleton.findBone('propTip');
		if (hand) tip = { x: pose.x + hand.worldX * pose.scale, y: pose.y + hand.worldY * pose.scale };
	}
	const clip = $derived(returning ? 'blow' : 'duel');
	const clipTime = $derived(returning ? elapsed / 1000 * 1.05 : clipAt(elapsed) / 1000);
</script>

<Container zIndex={1000}>
	<Graphics eventMode="static" draw={(g) => g.clear().rect(0, 0, size.width, size.height).fill({ color: scarlett ? 0x2a0f0a : 0x10131f, alpha: Math.max(0.001, shade) })} />
	{#if !reduced}
		<Container x={kick} y={kick * 0.4}>
			{#if actorAlpha > 0.002}
				<Sprite key="bloomGlow" anchor={0.5} x={staging.x} y={size.height * 0.45} width={unit * 1.3} height={unit * 1.6}
					tint={scarlett ? 0xff7a3a : 0x7f97d8} alpha={0.3 * actorAlpha * walkIn} blendMode="add" />
				<Container x={pose.x} y={pose.y} scale={pose.scale} alpha={actorAlpha}>
					<SpineProvider key={scarlett ? 'scarlettHostess' : 'delilahHostess'} autoUpdate={false}>
						<HostessMotion hostess={props.hostess} mix={0.34} {talk} />
						<FangWinPose animation={clip} time={clipTime} onpose={sample} />
						<HostessVoice lively={0.7} {talk} />
					</SpineProvider>
				</Container>
			{/if}
			{#each shots as shot (shot.dt)}
				{#if shot.age >= 0 && shot.age < 760}
					{@const dx = shot.to.x - origin.x}
					{@const dy = shot.to.y - origin.y}
					{@const angle = Math.atan2(dy, dx)}
					{@const head = Math.min(1, shot.age / 75)}
					<!-- the sheet's flame points left with its root at .88 of the frame -->
					<Cel key="sdMuzzle" t={shot.age / 430} anchor={{ x: 0.88, y: 0.5 }} x={origin.x} y={origin.y} width={unit * 0.34} alpha={actorAlpha} />
					{#if shot.age < 130}
						<Sprite key="sdTracer" anchor={{ x: 1, y: 0.5 }} x={origin.x + dx * head} y={origin.y + dy * head} rotation={angle}
							width={Math.min(unit * 0.5, Math.hypot(dx, dy) * head + 1)} height={unit * 0.026} blendMode="add" alpha={1 - Math.max(0, shot.age - 75) / 55} />
					{/if}
					{@const hit = shot.age - 70}
					{#if hit >= 0}
						<Sprite key="bloomGlow" anchor={0.5} x={shot.to.x} y={shot.to.y} width={unit * 0.34} height={unit * 0.34} tint={0xffc27a} blendMode="add" alpha={Math.max(0, 1 - hit / 170)} />
						<Cel key="sdSmoke" t={hit / 680} x={shot.to.x} y={shot.to.y - unit * 0.02} width={unit * 0.34} tint={scarlett ? 0xe2b184 : 0xaab2d0} alpha={0.75} rotation={shot.dt} />
					{/if}
				{/if}
			{/each}
			{#if breath > 0 && breath < 1 && tip}
				<Cel key="sdSmoke" t={breath} anchor={{ x: 0.5, y: 0.8 }} x={tip.x - unit * 0.06 * breath} y={tip.y} width={unit * 0.22} alpha={0.6 * actorAlpha} />
			{/if}
		</Container>
		<DustWall w={size.width} h={size.height} p={wall} flip={!returning} tint={wallTint} sand={wallSand} time={elapsed / 1000} />
	{/if}
</Container>
