<script lang="ts">
	import { getContextSpine, SpineTrack } from 'pixi-svelte';
	import { onMount } from 'svelte';
	import type { MascotExpression } from './Mascot.svelte';

	// Head attachment and the face track (gaze, pupil, mouth bones) for whatever
	// the body is doing. Blinks are uneven and sometimes double; they show on any
	// resting face, not only in idle.
	const { animationName, expression }: { animationName: string; expression: MascotExpression } = $props();
	const spine = getContextSpine();
	let blink = $state(false), mouthOpen = $state(false);

	const reacting = $derived(expression === 'laugh');
	const startled = $derived(expression === 'zap' || expression === 'shock');
	const CALM = new Set(['idle', 'look', 'scratch', 'bellyScratch', 'footTap', 'stretch', 'peek']);
	const FOCUS = new Set(['point', 'pointLoop', 'anticipate']);
	const clip = $derived(CALM.has(animationName) ? 'face_scan' : FOCUS.has(animationName) ? 'face_focus' : reacting ? 'face_react' : 'face_greet');
	$effect(() => { animationName; mouthOpen = false; });
	// CURSED (the shock and jolt moves): the same windows as the spirit wisps in MummyCharacterFx.
	const CURRENT: Record<string, [number, number]> = { shock: [0.05, 0.86], jolt: [0.05, 0.52] };
	let cursedFace = $state<string | null>(null);
	$effect(() => {
		const window = CURRENT[animationName];
		if (!window) { cursedFace = null; return; }
		const start = performance.now();
		let raf = 0;
		const tick = () => {
			const t = (performance.now() - start) / 1000;
			if (t < window[0]) cursedFace = 'head_talk';
			else if (t <= window[1]) cursedFace = Math.floor((t - window[0]) / 0.07) % 2 ? 'head_blink' : 'head_talk';
			else if (t <= window[1] + 0.35) cursedFace = 'head_talk';
			else if (t <= window[1] + 0.62) { const u = t - window[1] - 0.35; cursedFace = u < 0.09 || (u > 0.17 && u < 0.25) ? 'head_blink' : 'head_idle'; }
			else { cursedFace = null; return; }
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
	$effect(() => {
		if (cursedFace) { spine.skeleton.setAttachment('head', cursedFace); return; }
		spine.skeleton.setAttachment('head', reacting ? 'head_laugh' : startled || mouthOpen ? 'head_talk' : blink || expression === 'blink' ? 'head_blink' : 'head_idle');
	});
	onMount(() => {
		let timer: ReturnType<typeof setTimeout>;
		const close = (again: boolean) => {
			blink = true;
			timer = setTimeout(() => {
				blink = false;
				timer = again ? setTimeout(() => close(false), 150) : setTimeout(() => close(Math.random() < 0.18), 2400 + Math.random() * 3200);
			}, 130);
		};
		timer = setTimeout(() => close(false), 1800 + Math.random() * 2000);
		return () => clearTimeout(timer);
	});
</script>

<SpineTrack
	trackIndex={2}
	animationName={clip}
	loop={clip === 'face_scan' || clip === 'face_react' || clip === 'face_focus'}
	mixDuration={0.18}
	listener={{ event: (_entry, event) => { if (event.data.name === 'face_open') mouthOpen = true; if (event.data.name === 'face_close') mouthOpen = false; } }}
/>
