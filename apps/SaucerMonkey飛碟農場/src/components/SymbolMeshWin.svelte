<script lang="ts" module>
	import { buildRig, type Pose, type Rig } from '../game/meshWin/meshRig';
	import type { MeshWinSpec } from '../game/meshWin';

	// one rig per spec for every copy on the board — it depends only on the drawing
	const rigs = new Map<string, Rig>();
	const rigFor = (spec: MeshWinSpec) => {
		let rig = rigs.get(spec.symbol);
		if (!rig) rigs.set(spec.symbol, (rig = buildRig(spec.rig)));
		return rig;
	};
</script>

<script lang="ts">
	/**
	 * A winning symbol's act: the PAINTING leaps off its card (Jade Teahouse,
	 * 2026-10-09, 「讓圖案本身動起來」).
	 *
	 * Every Jade symbol is a cut-out painting drawn over a separate paper card
	 * (Symbol.svelte draws the card, and keeps drawing it). So the card never
	 * moves; this draws, on top of it, in the 256px canvas of the art:
	 *   shadow   a soft silhouette ON THE CARD, spreading and darkening as the
	 *            subject rises; it follows the subject sideways, never up
	 *   subject  the painting (or the royal's letter) through a deforming mesh
	 * The acting lives in game/meshWin/*.ts; this only feeds pixi the pose.
	 *
	 * The royals' letters are pixi Text on their label. The mesh's texture is
	 * rendered from a Text with the very same style and box, so the letter that
	 * leaps is pixel for pixel the one that was there.
	 *
	 * The hit's light falls ON the painting (game/meshWin/saucerFx.ts, 2026-11-06): the acting part flashing
	 * inside its own outline, the whole subject's additive copy lifting on the beats (rim), and a feathered gloss
	 * band rolling over the glass — plus the few things the object really does (the bolt, the fizz, the beam).
	 * No halos, bursts or sparkle dots. All of it is placed through the rig, so it rides the acting.
	 */
	import { Mesh, MeshGeometry, Sprite, Container, Rectangle, Text, Texture, Graphics as FxGraphics } from 'pixi.js';
	import { Graphics, getContextApp, getContextParent } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateBetDerived } from 'state-shared';
	import { onMount } from 'svelte';

	import { SYMBOL_SIZE, LOW_LETTER_SCALE, LOW_LETTER_DY } from '../game/constants';
	import { GAME_FONT } from '../game/fonts';
	import { getSymbolInfo } from '../game/utils';
	import { CANVAS, boneFrame, skin, type Point } from '../game/meshWin/meshRig';
	import { SAUCER_FX, glossBand } from '../game/meshWin/saucerFx';
	import { MESH_WINS } from '../game/meshWin';
	import ImpactDust from './ImpactDust.svelte';
	import { getContext } from '../game/context';
	import type { EmitterEventSound } from './Sound.svelte';

	type EmitterEventSoundAct = Extract<EmitterEventSound, { type: 'soundSymbolAct' }>;
	// each high pay's signature sound, on the beat its act hits (saucerWins.ts / saucerFx.ts beats)
	const ACT_SIGNATURE: Partial<Record<string, { ms: number; cue: EmitterEventSoundAct['cue'] }>> = {
		H1: { ms: 390, cue: 'H1' }, // the shot
		H2: { ms: 290, cue: 'H2' }, // the antenna's boing
		H3: { ms: 310, cue: 'H3' }, // tuning in
		H4: { ms: 930, cue: 'H4' }, // the cap pops on the landing
		W: { ms: 330, cue: 'W' }, // the captain's antenna
		S: { ms: 350, cue: 'S' }, // the saucer banks away
	};
	const context = getContext();

	type Props = {
		x?: number;
		y?: number;
		symbolName: string;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		/** a spec to play instead of the symbol's win (an idle act, a landing) */
		spec?: MeshWinSpec;
		/** the royal's letter, when the symbol is one */
		letter?: string;
		/** which reel the cell is on */
		reel?: number;
		/** the pay frame round the cell (every winning symbol but the Scatter) */
		showWinFrame?: boolean;
		oncomplete?: () => void;
		/** play at normal speed whatever the bet speed (the landings) */
		fixedSpeed?: boolean;
		startedAt?: number;
		hitAt?: number;
		motionRate?: number;
		/** every frame's pose, for things drawn over the mesh that ride it */
		onpose?: (rig: Rig, pose: Pose) => void;
	};

	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();
	const spec = props.spec ?? MESH_WINS[props.symbolName];

	const SHADOW_ALPHA = 0.35, SHADOW_SPREAD = 0.12, SHADOW_DROP = 3;
	// SymbolWinAnim's frame: an ink-red keyline under a paper one
	const FRAME = 0xe9e1c8, KEYLINE = 0xe8433a;

	// a royal's letter sits smaller, on its TV screen's centre (constants.ts)
	const fit = ((SYMBOL_SIZE * props.symbolInfo.sizeRatios.height) / CANVAS) * (props.letter ? LOW_LETTER_SCALE : 1);
	const dy = props.letter ? SYMBOL_SIZE * LOW_LETTER_DY : 0;

	const drawFrame = (g: PixiGraphics) => {
		g.clear();
		const w = SYMBOL_SIZE * props.symbolInfo.sizeRatios.width;
		const h = SYMBOL_SIZE * props.symbolInfo.sizeRatios.height;
		const inset = SYMBOL_SIZE * 0.02;
		g.roundRect(-w / 2 + inset + 2, -h / 2 + inset + 2, w - inset * 2, h - inset * 2, SYMBOL_SIZE * 0.05).stroke({ width: 2, color: KEYLINE });
		g.roundRect(-w / 2 + inset, -h / 2 + inset, w - inset * 2, h - inset * 2, SYMBOL_SIZE * 0.05).stroke({ width: 2, color: FRAME });
	};
	let dust = $state(false);

	// the letters' textures, one per letter for the whole session
	const letterTextures = (globalThis as { __jadeLetters?: Map<string, Texture> }).__jadeLetters ??= new Map();
	const letterTexture = (letter: string): Texture | undefined => {
		if (letter === 'Q') return app.stateApp.loadedAssets?.gbQGlyph as Texture | undefined;
		const cached = letterTextures.get(letter);
		if (cached) return cached;
		const renderer = app.stateApp.pixiApplication?.renderer;
		if (!renderer) return undefined;
		// the same Text Symbol.svelte typesets, in the same 140px box
		const box = SYMBOL_SIZE * props.symbolInfo.sizeRatios.height;
		const holder = new Container();
		const text = new Text({
			text: letter,
			anchor: 0.5,
			style: { fontFamily: GAME_FONT, fontWeight: '400', fontSize: letter.length > 1 ? 51 : 62, fill: 0x141a33 },
		});
		text.position.set(box / 2, box / 2);
		holder.addChild(text);
		const texture = renderer.generateTexture({
			target: holder,
			frame: new Rectangle(0, 0, box, box),
			resolution: (CANVAS * 2) / box,
			antialias: true,
		});
		holder.destroy({ children: true });
		letterTextures.set(letter, texture);
		return texture;
	};

	const root = new Container();

	onMount(() => {
		const speed = props.fixedSpeed ? 1 : props.motionRate ?? stateBetDerived.timeScale();
		const started = props.startedAt ?? performance.now();
		let showedHit = false;
		const remaining = (ms: number) => Math.max(0, started + ms / speed - performance.now());
		root.label = `meshWin ${spec.symbol} reel ${props.reel ?? '?'}`;
		// completion and the landing are on TIMERS, not the frame loop: rAF stops
		// in a hidden tab, and the board awaits the completion to move on
		const done = setTimeout(() => props.oncomplete?.(), remaining(spec.durationMs));
		const land = setTimeout(() => (dust = !props.spec), remaining(spec.landMs));
		// the act's sound, on its beats (2026-11-06): the whoosh as it leaves the card, its own signature
		// on the hit, the tock as it lands. Win acts only — not the idle acts or the board landings.
		const cues: number[] = [];
		if (!props.spec && props.startedAt === undefined) {
			const emit = (cue: EmitterEventSoundAct['cue']) => context.eventEmitter.broadcast({ type: 'soundSymbolAct', cue });
			const at = (ms: number, cue: EmitterEventSoundAct['cue']) => cues.push(setTimeout(() => emit(cue), ms / speed) as unknown as number);
			at(Math.max(0, spec.hitMs - 240), 'rise');
			const sig = props.letter ? undefined : ACT_SIGNATURE[spec.symbol];
			if (sig) at(sig.ms, sig.cue);
			if (spec.landMs < spec.durationMs) at(spec.landMs, 'land');
		}
		const clearTimers = () => {
			clearTimeout(done);
			clearTimeout(land);
			cues.forEach((c) => clearTimeout(c));
		};

		const assets = app.stateApp.loadedAssets ?? {};
		const subjectTex = props.letter ? letterTexture(props.letter) : (assets[spec.sprite ?? spec.key] as Texture | undefined);
		const shadowTex = assets[`${spec.key}Shadow`] as Texture | undefined;
		if (!subjectTex) {
			console.error(`SymbolMeshWin: ${spec.key} subject not loaded`);
			return clearTimers;
		}

		const rig = rigFor(spec);
		const positions = new Float32Array(rig.rest);
		const geometry = new MeshGeometry({ positions, uvs: rig.uvs, indices: rig.indices });

		const shadow = shadowTex ? new Sprite(shadowTex) : null;
		if (shadow) shadow.alpha = 0;
		const subject = new Mesh({ geometry, texture: subjectTex });

		// the hit's printed effects — the win acts only, not an idle act or a landing
		const fx = props.spec || props.letter ? undefined : SAUCER_FX[spec.symbol];
		const back = new FxGraphics(), front = new FxGraphics(), glint = new FxGraphics();
		let flash: Mesh<MeshGeometry> | undefined, flashGeometry: MeshGeometry | undefined;
		// the whole subject again, additive: it lifts on the act's beats (shares the subject's geometry)
		let rim: Mesh<MeshGeometry> | undefined;
		glint.blendMode = 'add';
		if (fx) {
			rim = new Mesh({ geometry, texture: subjectTex });
			rim.blendMode = 'add';
			rim.tint = 0xfff4dc;
			rim.alpha = 0;
			// the acting part's own triangles, drawn again additive: it flashes inside its outline, no halo
			const bones = fx.flash.bones.map((name) => rig.bones.findIndex((b) => b.name === name)).filter((b) => b >= 0);
			const B = rig.bones.length, owned = (v: number) => bones.reduce((sum, b) => sum + rig.weights[v * B + b], 0);
			const lit: number[] = [];
			for (let i = 0; i < rig.indices.length; i += 3) {
				const [a, b, c] = [rig.indices[i], rig.indices[i + 1], rig.indices[i + 2]];
				if ((owned(a) + owned(b) + owned(c)) / 3 > 0.5) lit.push(a, b, c);
			}
			if (lit.length) {
				flashGeometry = new MeshGeometry({ positions, uvs: rig.uvs, indices: new Uint32Array(lit) });
				flash = new Mesh({ geometry: flashGeometry, texture: subjectTex });
				flash.blendMode = 'add';
				flash.tint = fx.flash.tint;
				flash.alpha = 0;
			}
		}

		const content = new Container();
		content.position.set(-CANVAS / 2, -CANVAS / 2);
		if (shadow) content.addChild(shadow);
		content.addChild(back, subject);
		if (rim) content.addChild(rim);
		if (flash) content.addChild(flash);
		content.addChild(glint, front);
		root.addChild(content);
		root.scale.set(fit);
		root.position.set(props.x ?? 0, (props.y ?? 0) + dy);
		// on top of the card Symbol.svelte draws in the same container
		parent.parent.addChild(root);

		const tick = () => {
			const now = performance.now();
			let t = Math.max(0, now - started) * speed;
			if (props.startedAt !== undefined) {
				if (props.hitAt === undefined) t = Math.min(t, spec.hitMs - 1);
				else {
					t = spec.hitMs + (showedHit ? Math.max(0, now - props.hitAt) * speed : 0);
					showedHit = true;
				}
			}
			const pose = spec.pose(rig, t);
			skin(rig, pose, spec.feetY, positions);
			geometry.getBuffer('aPosition').update();
			root.scale.set(fit * pose.plateHit);
			props.onpose?.(rig, pose);

			if (fx) {
				const at = (bone: string, p: Point): Point => {
					const f = boneFrame(rig, pose, spec.feetY, bone, p);
					return [f.x, f.y];
				};
				back.clear();
				front.clear();
				glint.clear();
				fx.back?.(back, t, at);
				fx.front?.(front, t, at);
				if (flash && flashGeometry) {
					flash.alpha = Math.min(1, fx.flash.at(t));
					if (flash.alpha > 0) flashGeometry.getBuffer('aPosition').update();
				}
				if (rim) {
					rim.alpha = Math.min(0.35, fx.rim(t));
					rim.visible = rim.alpha > 0.004;
				}
				const gl = fx.gloss;
				if (gl && t > gl.from && t < gl.to) {
					// a feathered band of light rolling over the gloss, clipped to it, riding the part; it swells in
					// and out over its pass so it never starts or stops as a hard shape
					const u = (t - gl.from) / (gl.to - gl.from);
					const k = (gl.peak ?? 0.38) * Math.sin(Math.PI * u) ** 0.8;
					for (const [poly, a] of glossBand(gl.shape, u, gl.angle))
						glint.poly(poly.flatMap((p) => at(gl.bone, p))).fill({ color: 0xfff6dc, alpha: k * a });
				}
			}

			if (shadow) {
				const air = pose.air;
				const spread = 1 + SHADOW_SPREAD * air;
				shadow.alpha = SHADOW_ALPHA * air;
				shadow.scale.set((CANVAS / shadow.texture.width) * spread);
				shadow.position.set(
					CANVAS / 2 - (CANVAS * spread) / 2 + pose.rigid.dx,
					spec.feetY - spec.feetY * spread + SHADOW_DROP * air,
				);
			}
		};
		tick();
		const ticker = app.stateApp.pixiApplication?.ticker;
		ticker?.add(tick);

		return () => {
			clearTimers();
			ticker?.remove(tick);
			root.removeFromParent();
			// textures belong to the asset loader (or the letter cache); the
			// geometry is ours
			root.destroy({ children: true });
			geometry.destroy();
			flashGeometry?.destroy();
		};
	});
</script>

{#if props.showWinFrame ?? true}
	<!-- the pay frame round the cell: still, like the card under it -->
	<Graphics draw={drawFrame} x={props.x ?? 0} y={props.y ?? 0} />
{/if}

{#if dust}
	<!-- the landing, at the subject's feet -->
	<ImpactDust
		x={props.x ?? 0}
		y={(props.y ?? 0) + dy + (spec.feetY - CANVAS / 2) * fit}
		oncomplete={() => (dust = false)}
	/>
{/if}
