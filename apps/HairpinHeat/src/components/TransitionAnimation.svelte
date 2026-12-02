<script lang="ts">
	/**
	 * MG <-> FG transition (SPEC §2.6: a full-screen beat of about 1.2 s), Hairpin Heat's own (1126J; the
	 * 1123C placeholder slid a flat, straight-edged picture across). The chequered flag
	 * (fx/transition_flag.jpg) is a cloth: its two free edges flutter and are traced in ink, a ripple runs
	 * along it, drawn smoke (fx/smoke_00..11) is pushed ahead of the leading edge on the way in and left
	 * behind the trailing edge on the way out. Geometry and timing: game/transitionFlag.ts, run by
	 * design/check_transition_cover.mjs (every screen pixel covered from the swap to the lift, 11 sizes,
	 * normal and turbo; nothing on screen at mount / unmount).
	 *
	 *   0.00-0.40  the wash rises and the flag sweeps in from the right
	 *   0.40       full cover -> `onblack` (the caller swaps the scene here; the wash alone is opaque)
	 *   0.40-0.80  held (the flag flutters in place)
	 *   0.80       `onclear` (stateGame.sceneCovered -> false: the intro card and the cast's entry start)
	 *   0.80-1.20  the flag sweeps on out to the left and the wash clears; `oncomplete`
	 * Each part is featureScaled (halved in turbo) — the placeholder's timing, unchanged. The sound of the
	 * wipe is the caller's (bookEventHandlerMap: poster_tear as the cover starts).
	 */
	import { onMount } from 'svelte';
	import { AlphaFilter, Container, Graphics, Mesh, MeshGeometry, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { UI_COLORS } from '../game/palette';
	import { featureScaled } from '../game/timeScale';
	import {
		EDGE_INK,
		PUFF_COUNT,
		SMOKE_FRAMES,
		TRANSITION_MS,
		clothEdge,
		clothGrid,
		clothPositions,
		flagFrame,
		puffs,
	} from '../game/transitionFlag';

	type Props = { onblack?: () => void; onclear?: () => void; oncomplete: () => void };
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();

	const IN_MS = featureScaled(TRANSITION_MS.in);
	const HOLD_MS = featureScaled(TRANSITION_MS.hold);
	const OUT_MS = featureScaled(TRANSITION_MS.out);
	const TOTAL_MS = IN_MS + HOLD_MS + OUT_MS;
	const timing = { inMs: IN_MS, holdMs: HOLD_MS, outMs: OUT_MS };

	let elapsed = 0;
	let blackFired = false;
	let clearFired = false;
	let completed = false;

	// ── the pieces (canvas px, over everything: zIndex 100 as before) ────────────────────────────
	const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, unknown>;
	const texture = (key: string) => assets[key] as Texture | undefined;
	const root = new Container({ label: 'hh-transition', zIndex: 100 });
	getContextParent().addToParent(root);
	const wash = new Graphics();
	const grid = clothGrid();
	const positions = new Float32Array(grid.vx * grid.vy * 2);
	const flagTexture = texture('hhTransitionFlag');
	// without the picture (never expected: it is preloaded) the wash alone still hides the swap
	const geometry = flagTexture ? new MeshGeometry({ positions, uvs: grid.uvs, indices: grid.indices }) : null;
	const cloth = geometry && flagTexture ? new Mesh({ geometry, texture: flagTexture, label: 'hh-transition-cloth' }) : null;
	const ink = new Graphics();
	const smokeTextures = Array.from({ length: SMOKE_FRAMES }, (_, i) => texture(`hhSmoke${String(i).padStart(2, '0')}`) ?? Texture.EMPTY);
	// the puffs fade as one picture (their ink outlines would show through each other one by one)
	const smoke = new Container({ label: 'hh-transition-smoke' });
	const smokeFade = new AlphaFilter({ alpha: 1, resolution: 'inherit' });
	const smokeFilters = [smokeFade];
	const puffSprites = Array.from({ length: PUFF_COUNT }, () => {
		const sprite = new Sprite(smokeTextures[0]);
		sprite.anchor.set(0.5);
		sprite.visible = false;
		smoke.addChild(sprite);
		return sprite;
	});
	root.addChild(wash);
	if (cloth) root.addChild(cloth);
	root.addChild(ink, smoke);

	const draw = () => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		const frame = flagFrame(elapsed, width, height, timing);
		wash.clear().rect(0, 0, width, height).fill({ color: UI_COLORS.inkDeep, alpha: frame.wash });
		if (geometry) {
			clothPositions(frame, positions);
			geometry.getBuffer('aPosition').update();
		}
		// ink along both free edges, on the mesh's own edge vertices
		ink.clear();
		if (cloth) {
			const stroke = { width: Math.max(2, height * EDGE_INK), color: UI_COLORS.ink, join: 'round' as const, cap: 'round' as const };
			for (const side of ['lead', 'trail'] as const) {
				const points = clothEdge(frame, side);
				ink.moveTo(points[0][0], points[0][1]);
				for (let i = 1; i < points.length; i++) ink.lineTo(points[i][0], points[i][1]);
				ink.stroke(stroke);
			}
		}
		const list = puffs(frame);
		// every puff of a frame shares one alpha (transitionFlag.puffs)
		const alpha = list[0]?.alpha ?? 0;
		smoke.visible = alpha > 0;
		smokeFade.alpha = alpha;
		const fading = alpha > 0 && alpha < 1;
		const hasFade = Array.isArray(smoke.filters) ? smoke.filters.length === 1 : !!smoke.filters;
		if (fading !== hasFade) smoke.filters = fading ? smokeFilters : [];
		puffSprites.forEach((sprite, i) => {
			const puff = list[i];
			if (!puff) {
				sprite.visible = false;
				return;
			}
			sprite.visible = true;
			sprite.texture = smokeTextures[puff.frame];
			sprite.position.set(puff.x, puff.y);
			sprite.scale.set(puff.flip ? -puff.scale : puff.scale, puff.scale);
			sprite.rotation = puff.rotation;
		});
	};

	onMount(() => {
		const start = performance.now();
		let raf = 0;
		draw();
		const tick = (now: number) => {
			elapsed = now - start;
			draw();
			if (!blackFired && elapsed >= IN_MS) {
				blackFired = true;
				props.onblack?.();
			}
			// the hold is over: the flag starts to fly out and the scene shows again
			if (!clearFired && elapsed >= IN_MS + HOLD_MS) {
				clearFired = true;
				props.onclear?.();
			}
			if (elapsed >= TOTAL_MS) {
				if (!completed) {
					completed = true;
					props.oncomplete();
				}
				return;
			}
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => {
			cancelAnimationFrame(raf);
			smoke.filters = [];
			smokeFade.destroy();
			for (const sprite of puffSprites) sprite.destroy();
			smoke.destroy();
			ink.destroy();
			wash.destroy();
			cloth?.destroy();
			geometry?.destroy();
		};
	});
</script>
