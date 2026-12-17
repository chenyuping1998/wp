<script lang="ts">
	import { getContextSpine } from 'pixi-svelte';
	import { onMount } from 'svelte';
	import type { MascotExpression } from './Mascot.svelte';

	// The four painted heads and two hair pieces, chosen by Mascot's expression.
	// Blinking belongs here: it only shows on the resting face, and it is timed
	// like a person's (uneven gaps, the occasional double) rather than on a
	// metronome, which is what the fixed 4.7 s interval used to look like.
	const { expression, animationName = 'idle' }: { expression: MascotExpression; animationName?: string } = $props();
	const spine = getContextSpine();

	let blink = $state(false);

	// ELECTROCUTED. While the current runs (the same windows as the lightning in VoltCharacterFx) the face
	// spasms: wide-eyed gritted teeth and screwed-shut eyes alternate every 60 ms, hair on end throughout.
	// When the current lets go he stays frozen wide-eyed for a beat, hair still up, then blinks twice and
	// comes back to himself. All four painted heads; no new art.
	const CURRENT: Record<string, [number, number]> = { shock: [0.05, 0.86], jolt: [0.05, 0.52] };
	let shockFace = $state<string | null>(null), shockHair = $state(false);
	$effect(() => {
		const window = CURRENT[animationName];
		if (!window) { shockFace = null; shockHair = false; return; }
		const start = performance.now();
		let raf = 0;
		const tick = () => {
			const t = (performance.now() - start) / 1000;
			if (t < window[0]) { shockFace = 'head_zap'; shockHair = true; }
			else if (t <= window[1]) { shockFace = Math.floor((t - window[0]) / 0.06) % 2 ? 'head_blink' : 'head_zap'; shockHair = true; }
			else if (t <= window[1] + 0.35) { shockFace = 'head_zap'; shockHair = true; }              // stunned
			else if (t <= window[1] + 0.62) { const u = t - window[1] - 0.35; shockFace = u < 0.09 || (u > 0.17 && u < 0.25) ? 'head_blink' : 'head_zap'; shockHair = u < 0.12; }
			else { shockFace = null; shockHair = false; return; }
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	$effect(() => {
		if (shockFace) {
			spine.skeleton.setAttachment('head', shockFace);
			spine.skeleton.setAttachment('hair', shockHair ? 'hair_zap' : 'hair');
			return;
		}
		const head =
			expression === 'shock' || expression === 'zap' ? 'head_zap'
			: expression === 'laugh' ? 'head_laugh'
			: expression === 'blink' || blink ? 'head_blink'
			: 'head_idle';
		spine.skeleton.setAttachment('head', head);
		spine.skeleton.setAttachment('hair', expression === 'shock' ? 'hair_zap' : 'hair');
	});

	onMount(() => {
		let timer: ReturnType<typeof setTimeout>;
		const close = (again: boolean) => {
			blink = true;
			timer = setTimeout(() => {
				blink = false;
				timer = again ? setTimeout(() => close(false), 150) : setTimeout(() => close(Math.random() < 0.18), 2400 + Math.random() * 3200);
			}, 120);
		};
		timer = setTimeout(() => close(false), 1800 + Math.random() * 2000);
		return () => clearTimeout(timer);
	});
</script>
