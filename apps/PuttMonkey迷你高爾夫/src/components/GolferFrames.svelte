<script lang="ts">
	/**
	 * The golfer drawn from baked frames (2026-12-04; see game/golferPlayer.ts
	 * for why and for the hand-over rules). Sits where his skeleton sat: the
	 * caller's container has his origin (ground between the boots) and scale,
	 * and each sheet's box is placed in the same skeleton units.
	 *
	 * Memory: a frame is ~0.8 MB decoded, 609 of them would be ~500 MB, so the
	 * sheets are loaded when a move is about to play and dropped when unused.
	 * Idle stays; besides it at most KEEP other sheets are held. The files are
	 * pre-fetched into the HTTP cache after start-up, so a load is a decode.
	 */
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Assets, Rectangle, Sprite, Texture } from 'pixi.js';

	import { FRAMES, createGolferPlayer } from '../game/golferPlayer';

	type Props = {
		animationName: string;
		onstart?: (move: string) => void;
		oncomplete?: (move: string) => void;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	const KEEP = 4;
	const DISSOLVE_MS = 90;
	// resolved at run time from the bundle, like every asset URL in game/assets.ts
	const BASE = new URL('../../assets/sprites/golferFrames/', import.meta.url).href;
	const urlOf = (clip: string) => `${BASE}${clip}.webp`;

	const player = createGolferPlayer({
		start: (move) => props.onstart?.(move),
		complete: (move) => props.oncomplete?.(move),
	});
	$effect(() => {
		player.want(props.animationName);
	});

	type Sheet = { frames: Texture[]; used: number };
	const sheets = new Map<string, Sheet>();
	const loading = new Set<string>();
	// a sheet being unloaded is not loaded again until that has finished: a
	// load in the middle of it could get the texture that is being destroyed
	const unloading = new Map<string, Promise<void>>();
	let alive = true;
	const ready = (clip: string) => sheets.has(clip);
	const ensure = (clip: string) => {
		if (sheets.has(clip) || loading.has(clip)) return;
		loading.add(clip);
		(unloading.get(clip) ?? Promise.resolve())
			.then(() => Assets.load<Texture>(urlOf(clip)))
			.then((atlas) => {
				loading.delete(clip);
				if (!alive) return void Assets.unload(urlOf(clip));
				const c = FRAMES.clips[clip];
				const frames = Array.from({ length: c.n }, (_, i) => new Texture({
					source: atlas.source,
					frame: new Rectangle((i % c.cols) * c.w, Math.floor(i / c.cols) * c.h, c.w, c.h),
				}));
				sheets.set(clip, { frames, used: performance.now() });
			})
			.catch((error) => {
				loading.delete(clip);
				console.error('golfer frames', clip, error);
			});
	};
	const drop = (clip: string) => {
		const sheet = sheets.get(clip);
		if (!sheet) return;
		sheets.delete(clip);
		for (const texture of sheet.frames) texture.destroy(false);
		const done = Promise.resolve(Assets.unload(urlOf(clip))).catch(() => {}).then(() => {
			if (unloading.get(clip) === done) unloading.delete(clip);
		});
		unloading.set(clip, done);
	};

	onMount(() => {
		const sprite = new Sprite();
		const ghost = new Sprite();
		for (const s of [ghost, sprite]) {
			s.scale.set(1 / FRAMES.scale);
			s.visible = false;
			parent.addToParent(s);
		}
		sprite.label = 'golfer';
		let seen = player.changed;
		let ghostLeft = 0;
		let ghostClip = '';
		let shownClip = '';

		// everything into the HTTP cache once he is standing, one file at a time
		let prefetchStopped = false;
		const prefetch = setTimeout(async () => {
			for (const clip of Object.keys(FRAMES.clips)) {
				if (prefetchStopped) return;
				try { await fetch(urlOf(clip)); } catch { /* the load will try again */ }
			}
		}, 2500);
		ensure('idle');

		const update = () => {
			const ms = Math.min(100, app.stateApp.pixiApplication!.ticker.deltaMS);
			const needs = player.needs();
			for (const clip of needs) ensure(clip);
			player.step(ms, ready);

			const now = performance.now();
			for (const clip of needs) { const s = sheets.get(clip); if (s) s.used = now; }
			const spare = [...sheets.entries()]
				// never the sheet on screen, nor the one the fading frame comes from
				.filter(([clip]) => clip !== 'idle' && !needs.includes(clip) && clip !== player.clip && clip !== shownClip && !(ghostLeft > 0 && clip === ghostClip))
				.sort((a, b) => b[1].used - a[1].used);
			for (const [clip] of spare.slice(KEEP)) drop(clip);

			const sheet = sheets.get(player.clip);
			if (!sheet) return;
			const c = FRAMES.clips[player.clip];
			if (player.changed !== seen) {
				seen = player.changed;
				// the frame just left fades out UNDER the first one shown, which is
				// drawn solid: only where the new pose leaves a gap does the old
				// one show for a moment. (Until 2026-12-05 the new frame was faded
				// in over it too, so for 90 ms the whole figure was half see-through
				// on every change of move: the flicker.)
				if (sprite.visible) {
					ghost.texture = sprite.texture;
					ghost.position.copyFrom(sprite.position);
					ghost.visible = true;
					ghost.alpha = 1;
					ghostClip = shownClip;
					ghostLeft = DISSOLVE_MS;
				}
			}
			sprite.texture = sheet.frames[Math.min(player.frame, sheet.frames.length - 1)];
			sprite.position.set(c.x, c.y);
			sprite.visible = true;
			sprite.alpha = 1;
			shownClip = player.clip;
			if (ghostLeft > 0) {
				ghostLeft -= ms;
				ghost.alpha = Math.max(0, ghostLeft / DISSOLVE_MS);
				if (ghostLeft <= 0) ghost.visible = false;
			}
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => {
			alive = false;
			prefetchStopped = true;
			clearTimeout(prefetch);
			ticker.remove(update);
			sprite.destroy();
			ghost.destroy();
			for (const clip of [...sheets.keys()]) drop(clip);
		};
	});
</script>
