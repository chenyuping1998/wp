<script lang="ts">
	import { getContextApp, SpineProvider } from 'pixi-svelte';
	import { onMount } from 'svelte';
	import SymbolSpineClock from './SymbolSpineClock.svelte';

	const { asset, clip, height, duration, oncomplete }: {
		asset: string;
		clip: 'land' | 'idle';
		height: number;
		duration: number;
		oncomplete?: () => void;
	} = $props();
	const app = getContextApp();
	let seek: ((seconds: number) => void) | undefined;

	onMount(() => {
		const ticker = app.stateApp.pixiApplication?.ticker;
		const started = performance.now();
		let finished = false;
		const finish = () => {
			if (finished) return;
			finished = true;
			clearTimeout(timer);
			ticker?.remove(tick);
			seek?.(duration);
			oncomplete?.();
		};
		const tick = () => {
			const elapsed = (performance.now() - started) / 1000;
			if (elapsed >= duration) finish();
			else seek?.(elapsed);
		};
		// Pixi caps frame deltas. Sample elapsed time so the last frame still
		// reaches the settled pose before the timer hands back to the sprite.
		const timer = setTimeout(finish, duration * 1000);
		ticker?.add(tick);
		return () => {
			ticker?.remove(tick);
			clearTimeout(timer);
		};
	});
</script>

<SpineProvider key={asset} {height}>
	<SymbolSpineClock {clip} connect={(next) => (seek = next)} />
</SpineProvider>
