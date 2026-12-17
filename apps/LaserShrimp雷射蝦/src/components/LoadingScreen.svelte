<script lang="ts">
	// Start screen, after Raygun Riot's splash: the full scene, the wordmark in
	// sonar orbit rings, a charge dial while assets load, then three feature
	// cards and a round start button. English throughout, whatever the locale.
	// Styles: static/assets/boot.css (carried over from the original build).
	import { onMount } from 'svelte';
	import { assets } from '$app/paths';
	import { getContext } from '../game/context';
	import config from '../game/config';
	import { wordmarkPlacement } from '../game/stateLayout';
	import { reducedMotion } from '../game/motion';

	let { onloaded, oncovered }: { onloaded: () => void; oncovered: () => void } = $props();
	const context = getContext();
	const art = (file: string) => `${assets}/assets/game-art/${file}`;
	const spins = config.betModes.base.startSpins;

	let progress = $state(0);
	let phase = $state<'loading' | 'ready' | 'exit'>('loading');
	let logo = $state<HTMLImageElement>();
	let handoff: Animation | undefined;
	let entryDeadline: ReturnType<typeof setTimeout>;
	let revealFrame = 0;
	let ended = false;
	const finish = () => {
		if (ended) return;
		ended = true;
		clearTimeout(entryDeadline);
		cancelAnimationFrame(revealFrame);
		onloaded();
	};
	const dock = $derived.by(() => {
		const layout = context.stateLayoutDerived.mainLayout();
		const board = context.stateGameDerived.boardLayout();
		return {
			x: layout.x + (board.x - layout.width / 2) * layout.scale,
			y: layout.y + (board.y - layout.height / 2) * layout.scale,
		};
	});
	const shutterMs = 800;

	const start = () => {
		if (phase !== 'ready') return;
		phase = 'exit';
		context.eventEmitter.broadcast({ type: 'soundUnlock' });
		if (!logo || reducedMotion()) return finish();
		const bob = getComputedStyle(logo).transform;
		logo.style.animation = 'none';
		const from = logo.getBoundingClientRect();
		const layout = context.stateLayoutDerived.mainLayout();
		const at = wordmarkPlacement();
		const dx = layout.x + (at.x - layout.width / 2) * layout.scale - (from.x + from.width / 2);
		const dy = layout.y + (at.y - layout.height / 2) * layout.scale - (from.y + from.height / 2);
		const factor = at.width * layout.scale / from.width;
		handoff = logo.animate([
			{ transform: bob, easing: 'cubic-bezier(.33,.1,.31,1)' },
			{ transform: `translate(${dx * .54}px,${dy * .54 - 7}px) scale(${(1 + factor) / 2})`,
				offset: .45, easing: 'cubic-bezier(.24,.68,.28,1)' },
			{ transform: `translate(${dx}px,${dy}px) scale(${factor})` },
		], { duration: shutterMs, fill: 'forwards' });
		entryDeadline = setTimeout(finish, shutterMs + 180);
		// Reveal the game behind the sealed doors, between the 36% and 51% CSS keyframes.
		const reveal = () => {
			const age = Number(handoff?.currentTime ?? 0);
			if (age < shutterMs * .43) revealFrame = requestAnimationFrame(reveal);
			else if (age < shutterMs * .51) oncovered();
		};
		revealFrame = requestAnimationFrame(reveal);
		void handoff.finished.then(finish, () => {});
	};

	onMount(() => {
		const began = performance.now();
		let raf = 0;
		let doneAt = 0;
		const tick = (now: number) => {
			const loaded = context.stateApp.loaded;
			const limit = Math.min(100, (now - began) / 22);
			const assetPercent = loaded ? 100 : Math.min(94, context.stateApp.loadingProgress ?? 0);
			progress = Math.max(progress, Math.min(assetPercent, limit));
			if (loaded && progress >= 100) {
				doneAt ||= now;
				if (now - doneAt >= 220) {
					phase = 'ready';
					return;
				}
			}
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		const key = (event: KeyboardEvent) => {
			if (event.code === 'Space' || event.code === 'Enter') {
				event.preventDefault();
				start();
			}
		};
		window.addEventListener('keydown', key, true);
		return () => {
			cancelAnimationFrame(raf);
			cancelAnimationFrame(revealFrame);
			clearTimeout(entryDeadline);
			handoff?.cancel();
			window.removeEventListener('keydown', key, true);
		};
	});
</script>

<svelte:head><link rel="stylesheet" href={`${assets}/assets/boot.css`} /></svelte:head>

<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
<div id="boot-screen" data-phase={phase} data-live={context.stateApp.loaded ? '' : undefined}
	role="status" aria-live="polite" lang="en" onclick={start}
	style:--dock-x={dock.x + 'px'} style:--dock-y={dock.y + 'px'} style:--shutter-time={shutterMs + 'ms'}>
	<div class="boot-scene" aria-hidden="true"></div>
	<div class="boot-vignette" aria-hidden="true"></div>
	<div class="boot-shutter" aria-hidden="true">
		<i class="boot-shutter-lock"></i>
		<i class="boot-shutter-scan"></i>
	</div>
	<img class="boot-captain" src={`${assets}/assets/brine-captain.png`} alt="" draggable="false" />
	<div class="boot-logo">
		<svg class="boot-orbits" viewBox="0 0 400 200" aria-hidden="true">
			<circle class="ping" cx="200" cy="100" r="92" />
			<circle class="ping" cx="200" cy="100" r="92" />
			<ellipse class="ring back" cx="200" cy="100" rx="186" ry="54" transform="rotate(-9 200 100)" />
			<ellipse class="ring" cx="200" cy="100" rx="176" ry="70" transform="rotate(14 200 100)" />
			<path id="boot-orbit-a" d="M14 100a186 54 0 1 0 372 0a186 54 0 1 0 -372 0" fill="none" transform="rotate(-9 200 100)" />
			<path id="boot-orbit-b" d="M24 100a176 70 0 1 1 352 0a176 70 0 1 1 -352 0" fill="none" transform="rotate(14 200 100)" />
			<circle class="bead" r="7"><animateMotion dur="5.6s" repeatCount="indefinite"><mpath href="#boot-orbit-a" /></animateMotion></circle>
			<circle class="bead warm" r="5.5"><animateMotion dur="4.3s" begin="-1.7s" repeatCount="indefinite"><mpath href="#boot-orbit-b" /></animateMotion></circle>
			<circle class="bead" r="4"><animateMotion dur="4.3s" begin="-3.6s" repeatCount="indefinite"><mpath href="#boot-orbit-b" /></animateMotion></circle>
		</svg>
		<img bind:this={logo} src={art('laser-shrimp-wordmark.webp')} alt="Laser Shrimp" width="720" height="261" draggable="false" />
	</div>
	<div class="boot-meter" style={`--charge:${progress}%`}>
		<div class="boot-dial">
			<img src={art('symbol-energy-v2.webp')} alt="" draggable="false" />
			<b>{Math.round(progress)}%</b>
		</div>
		<span>CHARGING BLASTERS</span>
		<div class="boot-charge-track" aria-hidden="true"><i></i></div>
		<progress id="boot-progress" value={progress / 100} max="1" aria-label="Loading game assets"></progress>
	</div>
	<div class="boot-cards">
		<article class="boot-card twin">
			<div class="boot-demo" aria-hidden="true">
				<img class="cell" src={art('symbol-energy-v2.webp')} alt="" />
				<i class="beam a"></i><i class="beam b"></i>
				<img class="target" src={art('symbol-crystal-v2.webp')} alt="" />
			</div>
			<div>
				<h2>TWIN BLASTERS</h2>
				<p>An <b>Energy Cell</b> fires both blasters in Standard mode. Each shot can draw a different <b>ammo effect</b>.</p>
			</div>
		</article>
		<article class="boot-card overcharge">
			<div class="boot-demo" aria-hidden="true">
				<i class="flash"></i>
				<img class="before" src={art('symbol-shell-v2.webp')} alt="" />
				<img class="after" src={art('symbol-wild-v2.webp')} alt="" />
				<span class="tag x2">×2</span><span class="tag x4">×4</span>
			</div>
			<div>
				<h2>OVERCHARGE</h2>
				<p>A hit adds <b>×2</b>. A second hit on the same symbol makes a <b>×4 Wild</b>, then up to <b>×{config.maxFactor}</b>.</p>
			</div>
		</article>
		<article class="boot-card free">
			<div class="boot-demo" aria-hidden="true">
				<div class="beacons">
					{#each [0, 1, 2, 3] as i (i)}<img src={art('symbol-beacon-v2.webp')} alt="" />{/each}
				</div>
				<span class="award">{spins} FREE SPINS</span>
			</div>
			<div>
				<h2>FREE SPINS</h2>
				<p><b>4 Beacons</b> award <b>{spins}</b> Free Spins. Wilds lock in place. Every <b>3 Beacons</b> add <b>2</b> more spins.</p>
			</div>
		</article>
	</div>
	<button class="boot-start" type="button" aria-label="Start game" disabled={phase !== 'ready'} onclick={start}>
		<img src={art('emblem-score.webp')} alt="" draggable="false" />
	</button>
	<p class="boot-hint">PRESS ANYWHERE TO CONTINUE</p>
</div>
