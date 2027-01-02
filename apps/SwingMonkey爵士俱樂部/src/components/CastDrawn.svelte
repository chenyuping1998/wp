<script lang="ts">
	/**
	 * The bandleader, hand-drawn (2026-12-05), played from a score since 2026-12-26 (game/castActs.ts).
	 *
	 * An act comes in as `act`: the rig is let go into its rest pose (the picture the drawings start and end on), the
	 * drawings take over, and at the end the rig is mixed back into its idle from that same pose. Between two drawings the
	 * one he leaves is pushed toward the next and, from half way, the next is pulled back toward it (castMoves.json), in
	 * the drawings' own paint: nothing is blended. The same meshes carry the wind-up (a little the wrong way first), the
	 * overshoot past the pose and the small dips of a held pose.
	 *
	 * A hand that crosses his whole body is further than the mesh carries it: a brush arc in the glove's white trails from
	 * where it was to the glove, out of the frame the drawing changes in, behind him.
	 *
	 * Until this version the holder was added with parent.addToParent inside onMount, which registers an onMount of its
	 * own and never ran: the rig was hidden and nothing stood in its place for the whole of every BIG WIN reaction.
	 */
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent, getContextSpine } from 'pixi-svelte';
	import { Container, Graphics, Mesh, MeshGeometry, Texture } from 'pixi.js';
	import data from '../game/castDrawnData.json';
	import moves from '../game/castMoves.json';
	import { castScore, type CastScore } from '../game/castActs';

	export type CastAct = { id: number; name: string; cue?: Parameters<typeof castScore>[2] };
	type Props = { act: CastAct | null; oncomplete: (id: number) => void };
	const props: Props = $props();

	type Clip = { key: string; x: number; y: number; w: number; h: number; cols: number; scale: number };
	const CLIPS = data.clips as Record<string, Clip>;
	const MOVES = moves.moves as Record<string, number[]>;
	const HANDS = moves.hands as Record<string, number[]>;
	/** how long the rig takes into its rest pose before the drawings stand in for it, and out of it afterwards */
	const LET_GO_MS = 110, TAKE_BACK_S = 0.32;
	const AIRBORNE = ['c4', 'c5', 'c6', 'c7'];
	const GLOVE = 0xfaf4e6, INK = 0x1c120c;
	const SHOULDER = { x: -8, y: -560 };

	const app = getContextApp();
	const parent = getContextParent();
	const spine = getContextSpine();

	onMount(() => {
		const assets = app.stateApp.loadedAssets ?? {};
		const restTex = assets[data.restKey] as Texture | undefined;
		if (!restTex || !Object.values(CLIPS).every((clip) => assets[clip.key])) return;

		// one mesh per picture he can be: the rest pose, and a cell of either reaction. Its points know their place in the
		// grid the moves are written on
		const N = 14, side = N + 1, count = side * side;
		const [bx0, by0, bx1, by1] = moves.box, grid = moves.grid, gs = grid + 1;
		const sheet = (x: number, y: number, w: number, h: number) => {
			const base = new Float32Array(count * 2), at = new Uint16Array(count), fu = new Float32Array(count), fv = new Float32Array(count);
			for (let j = 0, n = 0; j < side; j++)
				for (let i = 0; i < side; i++, n++) {
					const px = x + (w * i) / N, py = y + (h * j) / N;
					base[n * 2] = px; base[n * 2 + 1] = py;
					const u = Math.max(0, Math.min(grid - 1e-3, ((px - bx0) / (bx1 - bx0)) * grid)), v = Math.max(0, Math.min(grid - 1e-3, ((py - by0) / (by1 - by0)) * grid));
					at[n] = Math.floor(v) * gs + Math.floor(u); fu[n] = u % 1; fv[n] = v % 1;
				}
			return { base, at, fu, fv };
		};
		const rest = data.rest;
		const sheets = {
			rest: sheet(rest.x, rest.y, restTex.width * rest.scale, restTex.height * rest.scale),
			c: sheet(CLIPS.cheer.x, CLIPS.cheer.y, CLIPS.cheer.w * CLIPS.cheer.scale, CLIPS.cheer.h * CLIPS.cheer.scale),
			f: sheet(CLIPS.jazzFinale.x, CLIPS.jazzFinale.y, CLIPS.jazzFinale.w * CLIPS.jazzFinale.scale, CLIPS.jazzFinale.h * CLIPS.jazzFinale.scale),
		};
		const sheetOf = (d: string) => (d === 'rest' ? sheets.rest : d[0] === 'c' ? sheets.c : sheets.f);

		const positions = new Float32Array(sheets.rest.base), uvs = new Float32Array(count * 2), indices = new Uint32Array(N * N * 6);
		for (let j = 0, n = 0; j < N; j++)
			for (let i = 0; i < N; i++, n += 6) {
				const a = j * side + i;
				indices.set([a, a + 1, a + side, a + 1, a + side + 1, a + side], n);
			}
		const geometry = new MeshGeometry({ positions, uvs, indices });
		const body = new Mesh({ geometry, texture: restTex });
		const arcs = new Graphics();
		const holder = new Container({ label: 'castDrawn', eventMode: 'none', visible: false });
		holder.addChild(arcs, body);
		parent.parent.addChild(holder);

		let shown = '';
		const show = (d: string) => {
			if (d === shown) return;
			shown = d;
			const clip = d === 'rest' ? null : CLIPS[d[0] === 'c' ? 'cheer' : 'jazzFinale'];
			const texture = clip ? (assets[clip.key] as Texture) : restTex;
			const i = clip ? Number(d.slice(1)) - 2 : 0;
			const u0 = clip ? ((i % clip.cols) * clip.w) / texture.width : 0, v0 = clip ? (Math.floor(i / clip.cols) * clip.h) / texture.height : 0;
			const du = clip ? clip.w / texture.width : 1, dv = clip ? clip.h / texture.height : 1;
			for (let j = 0, n = 0; j < side; j++) for (let k = 0; k < side; k++, n += 2) { uvs[n] = u0 + (du * k) / N; uvs[n + 1] = v0 + (dv * j) / N; }
			geometry.getBuffer('aUV').update();
			if (body.texture !== texture) body.texture = texture;
		};
		/** push the shown drawing `amount` of the way toward another */
		const push = (d: string, toward: string | undefined, amount: number) => {
			const move = toward && Math.abs(amount) > 1e-4 ? MOVES[`${d}>${toward}`] : undefined;
			if (!move) return;
			const { at, fu, fv } = sheetOf(d);
			for (let n = 0; n < count; n++) {
				const a = at[n] * 2, c = a + gs * 2, u = fu[n], v = fv[n];
				for (let k = 0; k < 2; k++)
					positions[n * 2 + k] += amount * ((move[a + k] * (1 - u) + move[a + 2 + k] * u) * (1 - v) + (move[c + k] * (1 - u) + move[c + 2 + k] * u) * v);
			}
		};
		/** a glove's way round the shoulder, the short way */
		const reach = (a: number[], b: number[], hand: number, u: number) => {
			const polar = (p: number[]) => { const x = p[hand * 2] - SHOULDER.x, y = p[hand * 2 + 1] - SHOULDER.y; return [Math.hypot(x, y), Math.atan2(y, x)]; };
			const [r0, a0] = polar(a), [r1, a1] = polar(b);
			let turn = a1 - a0; if (turn > Math.PI) turn -= 2 * Math.PI; if (turn < -Math.PI) turn += 2 * Math.PI;
			const angle = a0 + turn * u, r = r0 + (r1 - r0) * u;
			return [SHOULDER.x + Math.cos(angle) * r, SHOULDER.y + Math.sin(angle) * r];
		};
		/** where the mesh has put the glove of drawing `to`, pushed `amount` of the way back toward `from` */
		const gloves = (to: string, from: string, amount: number) => {
			const move = MOVES[`${to}>${from}`];
			return HANDS[to].map((value, i) => {
				if (!move) return value;
				const x = HANDS[to][i & 2], y = HANDS[to][(i & 2) + 1];
				const u = Math.round(((x - bx0) / (bx1 - bx0)) * grid), v = Math.round(((y - by0) / (by1 - by0)) * grid);
				return value + amount * move[(v * gs + u) * 2 + (i & 1)];
			});
		};
		/** the trail: `age` 0 as the drawing changes, 1 when it has caught up */
		const sweep = (from: string, to: string, amount: number, age: number) => {
			// coming to rest is not a gesture
			if (!HANDS[from] || !HANDS[to] || to === 'rest') return;
			const a = HANDS[from], b = gloves(to, from, amount);
			const head = 1, tail = 0.12 + 0.88 * age;
			if (head - tail < 0.05) return;
			for (const hand of [0, 1]) {
				if (Math.hypot(a[hand * 2] - b[hand * 2], a[hand * 2 + 1] - b[hand * 2 + 1]) < 170) continue;
				// three dry strokes of the brush, not a solid shape: the inner and outer ones shorter
				const K = 12;
				for (const [off, cut, width] of [[-17, 0.3, 4], [0, 0, 6], [15, 0.45, 3.5]]) {
					for (let i = 0; i <= K; i++) {
						const w = tail + (head - tail) * (cut + ((0.93 - cut) * i) / K), p = reach(a, b, hand, w), q = reach(a, b, hand, w + 0.01);
						const dx = q[0] - p[0], dy = q[1] - p[1], len = Math.hypot(dx, dy) || 1;
						const x = p[0] - (dy / len) * off, y = p[1] + (dx / len) * off;
						if (i) arcs.lineTo(x, y); else arcs.moveTo(x, y);
					}
					arcs.stroke({ color: GLOVE, width, alpha: 0.72 * (1 - age * 0.6), cap: 'round', join: 'round' });
				}
			}
		};

		const EASE = {
			hit: (q: number) => (q < 0.4 ? -0.09 * Math.sin((Math.PI * q) / 0.8) : -0.09 + 1.09 * ((q - 0.4) / 0.6) ** 1.9),
			soft: (q: number) => q * q * (3 - 2 * q),
			up: (q: number) => 1 - (1 - q) ** 1.7,
			down: (q: number) => q ** 1.7,
		};
		/** how far into its travel each kind is half way, which is where the drawing changes */
		const SWAP = { hit: 0.83, soft: 0.5, up: 0.33, down: 0.67 };
		const PAST = { hit: 0.17, soft: 0.05, up: 0, down: 0 };
		/** past the pose and back, from rest and into rest */
		const settle = (x: number) => (x > 700 ? 0 : Math.exp(-x / 120) * Math.sin((2 * Math.PI * x) / 330));

		let playing: { id: number; start: number; score: CastScore; from: string } | null = null;
		/** the drawing he stands in: an act can take over from another */
		let standing = '';

		const play = (act: CastAct) => {
			const now = performance.now();
			playing = { id: act.id, start: now, score: castScore(act.name, now, act.cue), from: standing || 'rest' };
		};
		const letGo = () => {
			playing = null; standing = '';
			holder.visible = false;
			spine.renderable = true;
		};
		const update = () => {
			const act = props.act;
			if (act && act.id !== playing?.id) play(act);
			else if (!act && playing) letGo();
			if (!playing) return;
			const now = performance.now(), { score, start, id, from } = playing;

			// the rig rests while he is drawn; whatever is put on its track in the meantime is let go again
			const track = spine.state.tracks[0];
			if (track && track.animation?.name !== '<empty>') spine.state.setEmptyAnimation(0, LET_GO_MS / 1000);
			if (!standing && now - start < LET_GO_MS) return;

			if (score.end !== null && now >= score.end) {
				const idle = spine.state.setAnimation(0, 'jazzIdle', true);
				idle.mixDuration = TAKE_BACK_S;
				letGo();
				props.oncomplete(id);
				return;
			}

			const { steps } = score;
			let i = -1;
			while (i + 1 < steps.length && steps[i + 1].at <= now) i++;
			const here = i < 0 ? from : steps[i].d, before = i < 1 ? from : steps[i - 1].d, next = steps[i + 1];
			const leaving = next ? now - (next.at - next.travel) : -1;
			const u = next && leaving > 0 ? EASE[next.kind](leaving / next.travel) : 0;
			const d = next && u >= 0.5 ? next.d : here;

			show(d);
			positions.set(sheetOf(d).base);
			let dent = 0;
			if (next && u >= 0.5) push(d, here, 1 - u);
			else {
				if (next) push(d, next.d, u);
				if (i >= 0) {
					const since = now - steps[i].at;
					push(d, before, -PAST[steps[i].kind] * settle(since));
					if (steps[i].kind === 'hit' && !AIRBORNE.includes(d)) dent = 0.045 * Math.exp(-since / 110) * Math.cos((2 * Math.PI * since) / 280);
				}
				for (const pulse of score.pulses) {
					const since = now - pulse.at;
					if (since <= 0 || since > 700) continue;
					push(d, pulse.toward, pulse.amp * Math.exp(-since / 130) * Math.sin(Math.min(Math.PI / 2, (since / 60) * (Math.PI / 2))));
				}
			}
			geometry.getBuffer('aPosition').update();
			arcs.clear();
			if (next && u >= 0.5) sweep(here, next.d, 1 - u, (leaving / next.travel - SWAP[next.kind]) / (1 - SWAP[next.kind] + 60 / next.travel));
			else if (i >= 0 && now - steps[i].at < 60 && d === here) {
				const { kind, travel, at } = steps[i];
				sweep(before, here, 0, ((1 - SWAP[kind]) * travel + now - at) / ((1 - SWAP[kind]) * travel + 60));
			}
			standing = d;

			spine.renderable = false;
			holder.visible = true;
			holder.position.copyFrom(spine.position);
			holder.scale.set(spine.scale.x * (1 + 0.7 * dent), spine.scale.y * (1 - dent));
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => {
			ticker.remove(update);
			spine.renderable = true;
			holder.destroy({ children: true });
			geometry.destroy();
		};
	});
</script>
