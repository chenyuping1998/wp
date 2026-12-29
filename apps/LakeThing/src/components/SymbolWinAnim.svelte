<script lang="ts">
	import { Container, getContextApp, Sprite } from 'pixi-svelte';
	import { onMount, untrack } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';

	import { SYMBOL_SIZE } from '../game/constants';
	import { stateGame } from '../game/stateGame.svelte';
	import type { getSymbolInfo } from '../game/utils';
	import { afterglow, getSymbolWinMotion, HOLD_MS } from '../game/symbolWinMotion';
	import { remainsOf } from '../game/landingNow';
	import { cardBeat, beatAmount, CARD_BEAT_PEAK_MS } from '../game/cardBeat';
	import { burstId, winBursts } from '../game/winBursts.svelte';
	import { cardKey } from '../game/symbolCards';
	import SymbolArt from './SymbolArt.svelte';
	import SymbolValue from './SymbolValue.svelte';
	import SymbolWarp, { noteWin, warpOf, warpReady, winTrack } from './SymbolWarp.svelte';

	/**
	 * A paying symbol, once: it plays its drawn act up to its peak and stays there, moving, until its cell leaves the board. The act is
	 * the one made for the time the group is lit, at its own speed. Its ground and its frame are drawn for
	 * all paying cells together, under every picture (components/WinBursts.svelte).
	 *
	 * Without its drawings the resting picture does it all: it hits (cardBeat) and makes its own move (symbolWinMotion), pressed
	 * into the time of the light.
	 */
	type Props = {
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		symbolName: string;
		cell?: { reel: number; row: number };
		value?: number;
		oncomplete?: () => void;
	};
	const props: Props = $props();

	let elapsed = $state(0);
	/** the same in real time */
	let seconds = $state(0);
	const motion = $derived(getSymbolWinMotion(props.symbolName));
	const frame = $derived(motion.frame(elapsed));

	const app = getContextApp();
	const warp = untrack(() => {
		const name = warpOf(props.symbolInfo.assetKey);
		if (!warpReady(name, app.stateApp.loadedAssets)) return null;
		const act = { name, track: winTrack(name, stateGame.lightMs), start: performance.now() };
		noteWin(act.name, act.track, act.start);
		return act;
	});
	/** in a quick round it pays before it has come to rest: it goes on from there */
	const landed = untrack(() => remainsOf(props.cell, props.symbolName, performance.now()));
	const left = $derived(landed(seconds * 1000));
	/** once the drawn act is at its peak the picture goes on by itself */
	const glow = $derived(warp ? afterglow(props.symbolName, seconds - warp.track.peak / 60) : null);

	/** the light gets shorter along a chain and in turbo: what is not drawn runs that much faster */
	const pace = untrack(() => HOLD_MS / stateGame.lightMs);
	const real = (ms: number) => ms / pace;
	const amount = beatAmount(stateGame.winningCells.length) * Math.min(1.1, untrack(() => motion.hitScale));
	const beat = $derived(cardBeat(elapsed, amount));
	const flash = new Tween(0, { duration: real(300), easing: cubicOut });

	const BURST_MS = 560;
	const burst = $derived.by(() => {
		const u = (elapsed - 90) / BURST_MS;
		if (u <= 0 || u >= 1) return { size: 1, alpha: 0, turn: 0 };
		const open = 1 - (1 - Math.min(1, u / 0.35)) ** 3;
		return { size: 1.15 + 0.75 * open * Math.min(1, amount), alpha: u < 0.45 ? 1 : 1 - (u - 0.45) / 0.55, turn: 0.1 * u };
	});
	$effect(() => {
		if (!props.cell) return;
		const id = burstId(props.cell);
		winBursts.cells[id] = burst;
		return () => {
			delete winBursts.cells[id];
		};
	});

	const lit = $derived(Math.min(1, elapsed / 80));
	// what does not change is written once
	$effect(() => {
		const card = cardKey(props.symbolName);
		if (!props.cell || !card) return;
		const id = burstId(props.cell);
		winBursts.grounds[id] = { card, lit: untrack(() => lit) };
		return () => {
			delete winBursts.grounds[id];
		};
	});
	$effect(() => {
		const now = lit;
		const ground = props.cell && untrack(() => winBursts.grounds[burstId(props.cell!)]);
		if (ground) ground.lit = now;
	});

	onMount(() => {
		const started = performance.now();
		let raf = 0;
		const tick = (now: number) => {
			seconds = Math.max(0, now - started) / 1000;
			elapsed = seconds * 1000 * pace;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		// it is over when the cell leaves, not when the light is: a group that waits stays at its peak
		if (warp) {
			return () => {
				cancelAnimationFrame(raf);
				props.oncomplete?.();
			};
		}
		const settle = setTimeout(() => {
			flash.set(0.5, { duration: 0 });
			flash.set(0, { duration: real(260), easing: cubicOut });
		}, real(CARD_BEAT_PEAK_MS - 60));
		const done = setTimeout(() => props.oncomplete?.(), real(HOLD_MS));
		return () => {
			cancelAnimationFrame(raf);
			clearTimeout(settle);
			clearTimeout(done);
			props.oncomplete?.();
		};
	});
</script>

{#snippet lights(behind: boolean)}
	{#each frame.overlays.filter((overlay) => !!overlay.behind === behind) as overlay, i (i)}
		<Sprite
			anchor={0.5}
			key={overlay.key}
			x={overlay.x * SYMBOL_SIZE}
			y={overlay.y * SYMBOL_SIZE}
			width={overlay.width * SYMBOL_SIZE}
			height={overlay.height * SYMBOL_SIZE}
			rotation={overlay.rotation}
			alpha={overlay.alpha}
			tint={overlay.tint}
			blendMode="add"
		/>
	{/each}
{/snippet}

<Container x={left.x * SYMBOL_SIZE} y={left.y * SYMBOL_SIZE} rotation={left.rotation} scale={left.scale}>
		<Container>
			{#if warp}
				<Container rotation={glow!.rotation} x={glow!.x * SYMBOL_SIZE} y={glow!.y * SYMBOL_SIZE} scale={glow!.scale}>
					<SymbolWarp {...warp} size={SYMBOL_SIZE * props.symbolInfo.sizeRatios.width} />
				</Container>
				<Container>
					<SymbolValue name={props.symbolName} value={props.value} />
				</Container>
			{:else}
				<Container>{@render lights(true)}</Container>
				<Container
					scale={{ x: beat.scaleX * frame.scaleX, y: beat.scaleY * frame.scaleY }}
					rotation={frame.rotation}
					x={frame.dx * SYMBOL_SIZE}
					y={(frame.dy + beat.dy) * SYMBOL_SIZE}
				>
					<Container>
						<SymbolArt symbolInfo={props.symbolInfo} />
					</Container>
					<Container>
						<SymbolValue name={props.symbolName} value={props.value} />
					</Container>
					<Container>
						{#if frame.bloomAlpha > 0.01}
							<SymbolArt symbolInfo={props.symbolInfo} overlayTint={frame.bloomTint} overlayAlpha={frame.bloomAlpha} />
						{/if}
					</Container>
					{#if flash.current > 0.01}
						<SymbolArt symbolInfo={props.symbolInfo} overlayTint={0xffffff} overlayAlpha={flash.current} />
					{/if}
				</Container>
				<Container>{@render lights(false)}</Container>
			{/if}
		</Container>
</Container>
