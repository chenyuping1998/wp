<script lang="ts">
	/**
	 * One drawn symbol act (game/symbolFrameAct.ts, Putt Monkey's player): drawings
	 * 1 and 8 are the resting sprite, 2..7 come from the symbol's atlas, each drawn
	 * at the resting sprite's scale with its own offset (the drawings leave the
	 * square: the sax blasts, the sticks fly, the record hops). One cel at a time,
	 * no blending, so the ink stays crisp.
	 *
	 * ON THE BAND (game/jazzBand.ts): a win plans the same phrase the mesh act
	 * did, so the first copy of an instrument still plays its notes on the chord,
	 * and the big drawing (4) lands on the phrase's first hit. Until then the act
	 * holds its wind-up (drawing 3).
	 */
	import { onMount } from 'svelte';
	import { Graphics, getContextApp, getContextParent } from 'pixi-svelte';
	import { Rectangle, Sprite as PixiSprite, Texture, type Graphics as PixiGraphics } from 'pixi.js';
	import { stateBetDerived } from 'state-shared';
	import { SYMBOL_SIZE } from '../game/constants';
	import type { getSymbolInfo } from '../game/utils';
	import { getContext } from '../game/context';
	import { MESH_WINS } from '../game/meshWin';
	import { JAZZ_HITS } from '../game/meshWin/phrase';
	import { planPhrase, claimPhrase } from '../game/jazzBand';
	import {
		FRAME_ACT_MS, LAND_ACT_SPEED, SYMBOL_FRAMES, WIN_HIT_MS, badgeAt, drawingAt, frameActKey,
		type PointFrame,
	} from '../game/symbolFrameAct';

	type Props = {
		symbolName: string;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		mode: 'land' | 'idle' | 'win';
		showWinFrame?: boolean;
		oncomplete?: () => void;
		/** the record's label in each drawing (SackBadge) */
		onbadge?: (frame: PointFrame) => void;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();
	const context = getContext();

	// SymbolMeshWin's pay frame: an ink-red keyline under a paper one
	const FRAME = 0xf3e9d2, KEYLINE = 0xd9342b;
	const drawFrame = (g: PixiGraphics) => {
		g.clear();
		if (!props.showWinFrame) return;
		const w = SYMBOL_SIZE * props.symbolInfo.sizeRatios.width;
		const h = SYMBOL_SIZE * props.symbolInfo.sizeRatios.height;
		const inset = SYMBOL_SIZE * 0.02;
		g.roundRect(-w / 2 + inset + 2, -h / 2 + inset + 2, w - inset * 2, h - inset * 2, SYMBOL_SIZE * 0.05).stroke({ width: 2, color: KEYLINE });
		g.roundRect(-w / 2 + inset, -h / 2 + inset, w - inset * 2, h - inset * 2, SYMBOL_SIZE * 0.05).stroke({ width: 2, color: FRAME });
	};

	onMount(() => {
		const speed = props.mode === 'land' ? LAND_ACT_SPEED : props.mode === 'idle' ? 1 : stateBetDerived.timeScale();
		const start = performance.now();
		const entry = SYMBOL_FRAMES.symbols[props.symbolName];
		const atlas = (app.stateApp.loadedAssets ?? {})[frameActKey(props.symbolName)] as Texture | undefined;
		const still = app.stateApp.loadedAssets?.[props.symbolInfo.assetKey] as Texture | undefined;

		// the win's beat: real ms after the start at which drawing 4 lands
		let hitReal = WIN_HIT_MS / speed;
		const spec = MESH_WINS[props.symbolName];
		if (props.mode === 'win' && spec) {
			const plan = planPhrase(props.symbolName, spec.durationMs, speed, start);
			if (plan.notes.length && claimPhrase(props.symbolName))
				context.eventEmitter.broadcast({ type: 'soundJazzNotes', notes: plan.notes });
			const first = JAZZ_HITS[props.symbolName]?.[0];
			if (first !== undefined) {
				let lo = 0, hi = plan.totalMs;
				for (let i = 0; i < 24; i++) {
					const mid = (lo + hi) / 2;
					if (plan.authored(mid) < first) lo = mid; else hi = mid;
				}
				// never earlier than the wind-up, never a long stall
				hitReal = Math.min(900, Math.max(WIN_HIT_MS / speed, hi));
			}
		}
		const total = props.mode === 'win' ? hitReal + (FRAME_ACT_MS - WIN_HIT_MS) / speed : FRAME_ACT_MS / speed;

		let finished = false;
		const finish = () => {
			if (finished) return;
			finished = true;
			props.onbadge?.(badgeAt(props.symbolName, 0));
			props.oncomplete?.();
		};
		// the end is promised even if the ticker stops (a hidden tab)
		const safety = setTimeout(finish, total + 400);
		if (!atlas || !entry || !still) {
			finish();
			return () => clearTimeout(safety);
		}

		const cols = SYMBOL_FRAMES.cols;
		const cels = Array.from({ length: 6 }, (_, i) => new Texture({
			source: atlas.source,
			frame: new Rectangle((i % cols) * entry.w, Math.floor(i / cols) * entry.h, entry.w, entry.h),
		}));
		const restW = SYMBOL_SIZE * props.symbolInfo.sizeRatios.width;
		const restH = SYMBOL_SIZE * props.symbolInfo.sizeRatios.height;
		const rest = new PixiSprite(still);
		rest.anchor.set(0.5);
		rest.setSize(restW, restH);
		parent.addToParent(rest);

		// one 384-space px of the drawings = restW / 384 display px
		const k = restW / SYMBOL_FRAMES.space;
		const cel = new PixiSprite(cels[0]);
		cel.label = `${props.mode} ${props.symbolName}`;
		cel.scale.set(k);
		cel.position.set(entry.x * k, entry.y * k);
		cel.visible = false;
		parent.addToParent(cel);

		let shown = -2;
		const update = () => {
			if (finished) return;
			const real = performance.now() - start;
			let ms = Math.max(0, real) * speed;
			if (props.mode === 'win') ms = real < hitReal ? Math.min(ms, WIN_HIT_MS - 1) : WIN_HIT_MS + (real - hitReal) * speed;
			const d = drawingAt(ms);
			if (d < 0) {
				cel.visible = false;
				rest.visible = true;
				finish();
				return;
			}
			if (d === shown) return;
			shown = d;
			const drawn = d >= 1 && d <= 6;
			rest.visible = !drawn;
			cel.visible = drawn;
			if (drawn) cel.texture = cels[d - 1];
			props.onbadge?.(badgeAt(props.symbolName, d));
		};
		update();
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => {
			clearTimeout(safety);
			ticker.remove(update);
			cel.destroy();
			rest.destroy();
			for (const texture of cels) texture.destroy(false);
		};
	});
</script>

<Graphics draw={drawFrame} />
