<script lang="ts">
	import { Container, Graphics as PixiGraphics, Mesh, MeshGeometry, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onDestroy } from 'svelte';
	import { stateBet } from 'state-shared';

	import framesMeta from '../game/sumoFramesMeta.json';
	import { cheerTrack, holdBreath, holdsFor, leanAt, pumpTrack, retime, SUMO_FRAME_FPS, WARP_EDGE, warpAt, type FrameTrack, type LeanTable } from '../game/sumoFrameTimeline';
	import { sampleWarp, warpFor } from '../game/sumoFrameWarp';

	// THE BIG MOVES, HAND-DRAWN (review 2026-11-19, "character animations could be
	// improved"): the shiko stomp and the salt throw play as drawings
	// (design/sumo_frames, game-reskin references/frame-animation.md), standing on
	// exactly the point the skeleton stands on, so the switch skeleton -> drawings
	// -> skeleton does not jump (keys 1 and 8 ARE the skeleton's rest render).
	// Drawn the way SumoFigure is drawn: height = the figure's rig height on screen,
	// mirrored the same way. The effects (stomp shake and dust, the salt) are code,
	// fired on the cue drawing, never painted into the frames.
	type Props = {
		x: number;
		y: number;
		height: number;
		cast: 'mg' | 'fg';
		move: 'shiko' | 'salt' | 'cheer' | 'pump';
		mirror?: boolean;
		/** cheer: go back to rest the short way and end (the plaque has gone) */
		release?: boolean;
		oncue?: (point: { x: number; y: number }) => void;
		oncomplete?: () => void;
		/** the skeleton must be drawn under the drawing (the hand-over fades, 2026-11-23) / may hide again */
		onentering?: () => void;
		onentered?: () => void;
		onleaving?: () => void;
		/** false: start fully drawn (the drawn move before it ended on the same rest drawing) */
		fadeIn?: boolean;
		/** asked as the move ends: true when another drawn move follows, so it ends without fading out */
		chained?: () => boolean;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	const RIG_HEIGHT = 1400; // SumoFigure: scale = height / 1400 per rig unit
	type Meta = { key: string; drawings: number; order: string[]; cue: number; originFromPin: number[]; pxPerRig: number; cuePoint: number[]; segments?: Record<string, string[]>; lean?: LeanTable };
	// a move whose drawings are not in this build: nothing to draw, end at once (the director moves on)
	const MISSING: Meta = { key: '', drawings: 0, order: ['r'], cue: -1, originFromPin: [0, 0], pxPerRig: 1, cuePoint: [0, 0], segments: {} };
	const meta = (framesMeta[`${props.cast}_${props.move}` as keyof typeof framesMeta] as Meta | undefined) ?? MISSING;
	const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, unknown>;
	const frames = ((assets[meta.key] as Texture[] | undefined) ?? []) as Texture[];
	// the atlas did not load (a failed request): the skeleton stays on instead of an empty sprite, so he never
	// vanishes for the length of a cheer
	const unusable = meta === MISSING || frames.length === 0;
	if (unusable) {
		if (meta !== MISSING) console.warn(`cast frames: ${meta.key} not loaded, the skeleton keeps the stage`);
		queueMicrotask(() => complete());
	}
	// shiko / salt play their drawings once in atlas order; the cheer and the pump play a track built from
	// the atlas' key-to-key segments (sumoFrameTimeline: cheerTrack / pumpTrack)
	const linear = props.move === 'shiko' || props.move === 'salt';
	const linOrder = frames.length === meta.order.length ? meta.order : meta.order.slice(0, frames.length);
	// lean-in (2026-11-23): a 2-frame hold before a big step borrows a frame from the next drawing
	const holds = linear ? retime(linOrder, holdsFor(props.move as 'shiko' | 'salt', linOrder), meta.lean) : [];
	const texOf = (name: string) => frames[Math.max(0, meta.order.indexOf(name))];
	let track: FrameTrack | null = linear ? null : props.move === 'cheer' ? cheerTrack(meta.segments ?? {}) : pumpTrack(meta.segments ?? {});
	if (track) track = { ...track, holds: retime(track.names, track.holds, meta.lean) };
	// the hand-over: the drawing fades in over the skeleton (its rest render, a few px from the idle pose) and
	// out to it again, instead of a hard swap (2026-11-23)
	const FADE_MS = 90;
	let pos = 0;
	let entered = 0;
	let exiting = false;
	const ends = holds.reduce<number[]>((acc, h) => [...acc, (acc[acc.length - 1] ?? 0) + h], []);
	const cueAt = meta.cue > 0 ? ends[meta.cue - 1] : 0;
	const speed = stateBet.isTurbo ? 1.5 : 1;

	const root = new Container();
	root.label = `cast frames ${props.cast} ${props.move}`;
	root.eventMode = 'none';
	const fadesIn = !unusable && props.fadeIn !== false;
	root.alpha = fadesIn ? 0 : 1;
	if (fadesIn) queueMicrotask(() => props.onentering?.());
	else if (!unusable) queueMicrotask(() => props.onentered?.());
	parent.addToParent(root);
	// the drawing on screen is a mesh, not a sprite (2026-11-24): at rest its grid is exactly the sprite's quad about
	// the anchor (the pinned foot); near a swap its vertices are pushed along the warp mesh (sumoFrameWarp)
	const VX = 21, VY = 29;
	const uvs = new Float32Array(VX * VY * 2);
	const indices: number[] = [];
	for (let j = 0; j < VY; j++)
		for (let i = 0; i < VX; i++) {
			uvs[(j * VX + i) * 2] = i / (VX - 1);
			uvs[(j * VX + i) * 2 + 1] = j / (VY - 1);
			if (i < VX - 1 && j < VY - 1) {
				const k = j * VX + i;
				indices.push(k, k + 1, k + VX, k + 1, k + VX + 1, k + VX);
			}
		}
	const geometry = new MeshGeometry({ positions: new Float32Array(VX * VY * 2), uvs, indices: new Uint32Array(indices) });
	const sprite = new Mesh({ geometry, texture: frames[0] ?? Texture.EMPTY });
	root.addChild(sprite);
	const warpKey = `${props.cast}_${props.move}`;
	const disp: [number, number] = [0, 0];
	let anchorX = 0.5, anchorY = 1;
	// the warp last drawn, and on a cheer release the push it was caught in: the release track restarts its clock on
	// the same drawing with no previous one, so the push is let go over WARP_EDGE frames instead of snapping back
	let lastWarp: { name?: string; other?: string; amount: number } = { amount: 0 };
	let residual: { name?: string; other?: string; amount: number } | null = null;
	/** vertices: the drawing about its anchor, pushed `amount` of the way along the mesh toward `other` */
	const place = (tex: Texture, name: string | undefined, other: string | undefined, amount: number) => {
		const w = tex.width, h = tex.height;
		const warp = amount > 0 ? warpFor(warpKey, meta.order, name, other) : null;
		const pos = geometry.positions;
		for (let j = 0; j < VY; j++)
			for (let i = 0; i < VX; i++) {
				const k = (j * VX + i) * 2;
				let lx = (i / (VX - 1) - anchorX) * w, ly = (j / (VY - 1) - anchorY) * h;
				if (warp) {
					sampleWarp(warp, lx, ly, disp);
					lx += amount * disp[0];
					ly += amount * disp[1];
				}
				pos[k] = lx;
				pos[k + 1] = ly;
			}
		geometry.getBuffer('aPosition').update();
		return !!warp;
	};
	const fx = new PixiGraphics();
	root.addChild(fx);

	const rigScale = $derived(props.height / RIG_HEIGHT);
	const flip = $derived(props.mirror ? -1 : 1);
	// the drawing's pinned foot, placed so the rig origin lands on (x, y)
	const pin = $derived({
		x: props.x - flip * meta.originFromPin[0] * rigScale,
		y: props.y - meta.originFromPin[1] * rigScale,
	});
	const drawScale = $derived(rigScale / meta.pxPerRig);

	// the first drawing (the skeleton's own rest pose) holds while the hand-over fade runs; the move's clock
	// starts after it, so the fade never shows the skeleton's guard under a drawing already on its way
	// …and before it, REST_MS for the skeleton to ease onto that pose (Mascot: SumoFigure toRest)
	// = Mascot restMixFor + about a frame: 0.3 s for the win pump since 11-24, 0.15 s for the rest
	const REST_MS = fadesIn ? (props.move === 'pump' ? 316 : 160) : 0;
	const fadeStart = performance.now() + REST_MS;
	let start = fadeStart + (fadesIn ? FADE_MS : 0);
	let cued = false;
	let done = false;
	let completed = false;
	let entered_ = !fadesIn;
	let leavingAt = -1;
	let raf = 0;
	const complete = () => {
		if (completed) return;
		completed = true;
		props.oncomplete?.();
	};
	// the move is over: fade back to the skeleton (shown under it again), then report done
	const fadeOut = (now: number) => {
		if (leavingAt < 0) {
			leavingAt = now;
			props.onleaving?.();
		}
		const u = (now - leavingAt) / FADE_MS;
		root.alpha = Math.max(0, 1 - u);
		if (u >= 1) {
			complete();
			return;
		}
		raf = requestAnimationFrame(fadeOut);
	};
	const fadeIn = (now: number) => {
		if (entered_) return;
		root.alpha = Math.max(0, Math.min(1, (now - fadeStart) / FADE_MS));
		if (root.alpha >= 1) {
			entered_ = true;
			props.onentered?.();
		}
	};

	// salt grains (the throw) and a dust ring (the stomp), in screen space
	type Grain = { x: number; y: number; vx: number; vy: number; s: number };
	let grains: Grain[] = [];
	let dustAt = -1;
	let dustPoint = { x: 0, y: 0 };

	const cuePoint = () => ({
		x: props.x + flip * meta.cuePoint[0] * rigScale,
		y: props.y + meta.cuePoint[1] * rigScale,
	});

	const show = (tex: Texture | undefined, framesIn: number, hold: number, name?: string, next?: string, prev?: string, prevHold?: number, nextHold?: number) => {
		if (tex && sprite.texture !== tex) sprite.texture = tex;
		// every call, not only on a swap: the mesh is created already holding the first drawing, so a swap-only read
		// left the first drawing on the default anchor — half a body off its pinned foot (caught in game, 11-24)
		anchorX = sprite.texture.defaultAnchor?.x ?? 0.5;
		anchorY = sprite.texture.defaultAnchor?.y ?? 1;
		// the warp toward the neighbour (a missing pair — the stomp landing, the throw, a stale table — swaps hard)
		const wa = warpAt(framesIn, hold, prev !== undefined ? prevHold : undefined, next !== undefined ? nextHold : undefined);
		let other = wa.toward > 0 ? next : wa.toward < 0 ? prev : undefined;
		let amount = wa.amount;
		if (residual && residual.name === name) {
			const r = residual.amount * Math.max(0, 1 - Math.max(0, framesIn) / WARP_EDGE);
			if (r > amount) {
				other = residual.other;
				amount = r;
			} else if (r <= 0) residual = null;
		} else residual = null;
		const warped = place(sprite.texture, name, other, amount);
		lastWarp = { name, other, amount: warped ? amount : 0 };
		const warpsOut = !!warpFor(warpKey, meta.order, name, next);
		sprite.position.set(pin.x, pin.y);
		// moving hold (round 4): about the anchor, which is the pinned foot, so the foot stays put
		const [bx, by] = holdBreath(framesIn, hold);
		// lean-in toward the next drawing (squash about the foot line, shear with the feet fixed); the shear is
		// in drawing x, so a mirrored figure leans the other way on screen: sin(skew.x) = -flip * shear.
		// Never with the warp: a pair the mesh carries does not also lean
		const [sy, shear] = name && !warped && !warpsOut ? leanAt(meta.lean, name, next, framesIn, hold) : [1, 0];
		sprite.scale.set(flip * drawScale * bx, drawScale * by * sy);
		sprite.skew.x = Math.asin(Math.max(-0.3, Math.min(0.3, -flip * shear)));
	};
	// placed before the first render (it used to sit at the parent's origin for one frame: a flash of feet in
	// the top-left corner at the start of every drawn move)
	if (!unusable) {
		if (linear) show(frames[0], 0, holds[0] ?? 0, linOrder[0], linOrder[1], undefined, undefined, holds[1]);
		else show(texOf(track!.names[0]), 0, track!.holds[0] ?? 0, track!.names[0], track!.names[1], undefined, undefined, track!.holds[1]);
	}

	const tickTrack = (now: number) => {
		const t = track!;
		const f = ((now - start) / 1000) * SUMO_FRAME_FPS * speed;
		while (pos < t.names.length - 1 && f - entered >= t.holds[pos]) {
			entered += t.holds[pos];
			pos++;
		}
		if (props.release && !exiting) {
			// back to the rest drawing the short way, 3 frames a drawing: the current cycle walked backwards with
			// its loops erased, so a belly drum does not replay its beats in reverse on the way out
			exiting = true;
			residual = lastWarp.name === t.names[pos] && lastWarp.amount > 0 ? { ...lastWarp } : null;
			const cs = Math.max(0, ...t.cycleStarts.filter((c) => c <= pos));
			const path = [t.names[pos]];
			for (const n of t.names.slice(cs, pos).reverse()) {
				const seen = path.indexOf(n);
				if (seen >= 0) path.length = seen + 1;
				else path.push(n);
			}
			const back = path.slice(1);
			track = { names: path, holds: [Math.min(3, t.holds[pos]), ...back.map((_, k) => (k === back.length - 1 ? 2 : 3))], cycleStarts: [0] };
			pos = 0;
			entered = f;
			raf = requestAnimationFrame(tickTrack);
			return;
		}
		fadeIn(now);
		show(texOf(t.names[pos]), f - entered, t.holds[pos], t.names[pos], t.names[pos + 1], t.names[pos - 1], t.holds[pos - 1], t.holds[pos + 1]);
		if (!done && pos === t.names.length - 1 && f - entered >= t.holds[pos]) {
			done = true;
			if (props.chained?.()) complete();
			else raf = requestAnimationFrame(fadeOut);
			return;
		}
		raf = requestAnimationFrame(tickTrack);
	};

	const tick = (now: number) => {
		const f = ((now - start) / 1000) * SUMO_FRAME_FPS * speed;
		let i = ends.findIndex((e) => f < e);
		if (i < 0) i = frames.length - 1;
		fadeIn(now);
		show(frames[Math.min(i, frames.length - 1)], f - (i > 0 ? ends[i - 1] : 0), holds[i] ?? 0, linOrder[i], linOrder[i + 1], linOrder[i - 1], holds[i - 1], holds[i + 1]);

		if (!cued && f >= cueAt) {
			cued = true;
			const p = cuePoint();
			if (props.move === 'salt') {
				// the salt flies off the glove toward the ring (the board side)
				grains = Array.from({ length: 28 }, (_, k) => {
					const a = -0.9 + ((k * 37) % 28) / 28 * 1.1;
					const v = (0.55 + ((k * 13) % 10) / 22) * props.height * 1.2;
					return { x: p.x, y: p.y, vx: flip * Math.cos(a) * v, vy: Math.sin(a) * v, s: props.height * (0.009 + 0.005 * (k % 3)) };
				});
			} else {
				dustAt = now;
				dustPoint = { x: p.x, y: props.y };
			}
			props.oncue?.(p);
		}

		// effects
		fx.clear();
		const dt = 1 / 60;
		if (grains.length) {
			for (const g of grains) {
				g.x += g.vx * dt;
				g.y += g.vy * dt;
				g.vy += props.height * 1.6 * dt;
			}
			const age = (f - cueAt) / SUMO_FRAME_FPS;
			const a = Math.max(0, 1 - age / 1.1);
			for (const g of grains) {
				fx.poly([g.x, g.y - g.s, g.x + g.s, g.y, g.x, g.y + g.s, g.x - g.s, g.y]).fill({ color: 0xefeadc, alpha: a }).stroke({ width: 1.2, color: 0x282828, alpha: a * 0.8 });
			}
			if (a <= 0) grains = [];
		}
		if (dustAt > 0) {
			const u = (now - dustAt) / 650;
			if (u < 1) {
				const r = props.height * (0.12 + 0.3 * (1 - (1 - u) ** 3));
				for (let k = 0; k < 9; k++) {
					const side = k % 2 ? 1 : -1;
					const ox = side * r * (0.4 + (k / 9) * 0.8);
					const oy = -props.height * 0.03 * Math.sin(u * Math.PI) * (1 + (k % 3));
					fx.ellipse(dustPoint.x + ox, dustPoint.y + oy, props.height * 0.05 * (1 + u), props.height * 0.025 * (1 + u))
						.fill({ color: 0xe4e0d4, alpha: 0.8 * (1 - u) })
						.stroke({ width: 1.5, color: 0x282828, alpha: 0.5 * (1 - u) });
				}
			} else dustAt = -1;
		}

		const total = ends[ends.length - 1] ?? 0;
		if (!done && f >= total && !grains.length && dustAt < 0) {
			done = true;
			if (props.chained?.()) complete();
			else raf = requestAnimationFrame(fadeOut);
			return;
		}
		raf = requestAnimationFrame(tick);
	};
	raf = requestAnimationFrame(linear ? tick : tickTrack);

	// hidden tab: rAF stops, so the move still reports done (the round must not wait on it)
	const total = (linear ? (ends[ends.length - 1] ?? 0) : track!.holds.reduce((a, b) => a + b, 0)) / SUMO_FRAME_FPS / speed;
	const safety = setTimeout(() => {
		done = true;
		complete();
	}, (total + 1.3 + (FADE_MS + REST_MS) / 1000) * 1000);
	// hidden tab during a cheer: rAF is parked, so a release must still end the move
	$effect(() => {
		if (!props.release || linear) return;
		const t = setTimeout(() => {
			done = true;
			complete();
		}, 1500);
		return () => clearTimeout(t);
	});

	onDestroy(() => {
		cancelAnimationFrame(raf);
		clearTimeout(safety);
		if (!sprite.destroyed) sprite.destroy();
		geometry.destroy();
		if (!fx.destroyed) fx.destroy();
		if (!root.destroyed) root.destroy();
	});
</script>
