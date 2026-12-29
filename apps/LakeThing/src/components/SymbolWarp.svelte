<script lang="ts" module>
	import { Container, Mesh, MeshGeometry, type Texture } from 'pixi.js';

	import { ACT_TIMELINE, type ActTimeline } from '../game/actTimeline';
	import { place, trackAt, unpackSymbol, type FlowSymbol, type Part, type Track } from '../game/flowWarp';
	import { FLOW_WARP_SYMBOLS } from '../game/flowWarpSymbols';

	/**
	 * The drawn acts of the symbols (house rule C1b): a symbol is a few pieces of cut paper that move from drawing to drawing
	 * (game/flowWarp.ts), on tracks of their own for a win at each speed and for a cell that stands idle (game/actTimeline.ts). A cell
	 * that does not act shows its plain picture and has none of this.
	 *
	 * Cells that start the same act together share one set of vertices, moved once a frame. What a cell has of its own, a container
	 * and its meshes, goes back to a pool. A piece has one mesh for each drawing it is filled from, and a mesh keeps its net for life:
	 * the batcher does not notice when a mesh changes to other triangles of the same number.
	 */
	export type WarpName = string;
	export type TrackName = keyof ActTimeline;

	/** the resting picture of every symbol that has a drawn act, by the act's name */
	const STILL: Record<WarpName, string> = Object.fromEntries(Object.keys(FLOW_WARP_SYMBOLS).map((name) => [name, `lk${name.toUpperCase()}`]));
	/** the bag of screws is not here: it does not act in its cell, it is only seen on its way to its burst (components/JamSpray.svelte) */
	const NAMES = Object.fromEntries(Object.keys(ACT_TIMELINE).map((name) => [STILL[name], name as WarpName]));
	/** the act that belongs to a resting picture */
	export const warpOf = (assetKey: string): WarpName | undefined => NAMES[assetKey];
	export const trackOf = (name: WarpName, track: TrackName): Track => ACT_TIMELINE[name][track];

	const FRAMES_PER_MS = 60 / 1000;
	/** the act that fits a light of `ms`: the longest one that is at its peak, and holds it for a moment, before the light is over */
	const HOLD_FRAMES = 4;
	export const winTrack = (name: WarpName, ms: number): Track =>
		(['win', 'turbo'] as const).map((track) => trackOf(name, track)).find((track) => track.peak + HOLD_FRAMES <= ms * FRAMES_PER_MS) ?? trackOf(name, 'superTurbo');

	type Assets = Record<string, unknown>;
	const keyOf = (name: WarpName, tex: number) => (tex ? `lkAct_${name}_f${tex}` : STILL[name]);
	const symbols = new Map<WarpName, { sym: FlowSymbol; textures: Map<number, Texture> }>();
	/** true once every drawing of the act has arrived: until then the plain picture and its plain move have to do */
	export const warpReady = (name: WarpName | undefined, assets: Assets | undefined): name is WarpName => {
		if (!name || !assets) return false;
		if (symbols.has(name)) return true;
		if (!FLOW_WARP_SYMBOLS[name]) return false;
		const sym = unpackSymbol(FLOW_WARP_SYMBOLS[name]);
		if (sym.textures.some((tex) => !assets[keyOf(name, tex)])) return false;
		symbols.set(name, { sym, textures: new Map(sym.textures.map((tex) => [tex, assets[keyOf(name, tex)] as Texture])) });
		return true;
	};

	/** the win every symbol played last */
	const wins = new Map<WarpName, { track: Track; start: number }>();
	export const noteWin = (name: WarpName, track: Track, start: number) => wins.set(name, { track, start });
	export const lastWin = (name: WarpName) => wins.get(name);

	// ── what is drawn ────────────────────────────────────────────────────────────────────────────────────────────
	class Skin extends Mesh<MeshGeometry> {
		/** its vertices have moved */
		moved() {
			this.onViewUpdate();
		}
	}
	/** a piece filled from one drawing; the pieces lie back to front, and all layers of a piece have the same vertices */
	type Layer = { geometry: MeshGeometry; texture: Texture; on: boolean };
	type Cut = { piece: Part; xy: Float32Array; layers: Layer[] };
	/** the vertices of one running act */
	type Rig = { name: WarpName; sym: FlowSymbol; cuts: Cut[]; layers: Layer[]; free: Puppet[] };
	/** what one cell shows of it */
	type Puppet = { root: Container; shadow: Side; picture: Side };
	type Side = { root: Container; skins: (Skin | null)[] };

	const rigs = new Map<WarpName, Rig[]>();
	const takeRig = (name: WarpName): Rig => {
		const free = rigs.get(name)?.pop();
		if (free) return free;
		const { sym, textures } = symbols.get(name)!;
		const cuts = sym.parts.map((piece): Cut => {
			const xy = new Float32Array(piece.count * 2);
			const layers = piece.skins.map(({ tex, uv }): Layer => {
				const geometry = new MeshGeometry({ positions: xy, uvs: uv, indices: new Uint32Array(piece.index) });
				geometry.batchMode = 'batch';
				return { geometry, texture: textures.get(tex)!, on: false };
			});
			return { piece, xy, layers };
		});
		return { name, sym, cuts, layers: cuts.flatMap(({ layers }) => layers), free: [] };
	};
	const side = (count: number): Side => ({ root: new Container(), skins: Array.from({ length: count }, () => null) });
	const takePuppet = (rig: Rig): Puppet => {
		const free = rig.free.pop();
		if (free) return free;
		const puppet = { root: new Container(), shadow: side(rig.layers.length), picture: side(rig.layers.length) };
		// the flat print shadow every symbol has (components/SymbolArt.svelte)
		puppet.shadow.root.tint = 0x2b211c;
		puppet.shadow.root.alpha = 0.22;
		puppet.root.pivot.set(rig.sym.size / 2);
		return puppet;
	};

	// ── what runs ────────────────────────────────────────────────────────────────────────────────────────────────
	type Act = { rig: Rig; track: Track; start: number; cells: Set<Puppet>; still: boolean };
	const acts: Act[] = [];
	const pose = ({ rig, track }: Act, frame: number) => {
		const at = trackAt(track, frame);
		for (const { piece, xy, layers } of rig.cuts) {
			const skin = place(piece, at, xy);
			layers.forEach((layer, i) => (layer.on = i === skin));
		}
	};
	const dress = ({ rig }: Act, { root, skins }: Side) =>
		rig.layers.forEach((layer, i) => {
			let skin = skins[i];
			if (!skin) {
				// a drawing gets its mesh when it is first on show, not all of them in the frame the act starts
				if (!layer.on) return;
				skin = skins[i] = new Skin({ geometry: layer.geometry, texture: layer.texture });
				root.addChildAt(skin, skins.slice(0, i).filter(Boolean).length);
			}
			skin.visible = layer.on;
			if (layer.on) skin.moved();
		});
	/** the renderer must not be told of vertices that move inside something hidden: it has no place for them */
	const seen = (node: Container | null): boolean => !node || (node.visible && seen(node.parent));
	const show = (act: Act, puppet: Puppet) => {
		if (!seen(puppet.root)) return;
		if (puppet.shadow.root.parent) dress(act, puppet.shadow);
		dress(act, puppet.picture);
	};

	let raf = 0;
	const tick = (now: number) => {
		raf = 0;
		for (const act of acts) {
			if (act.still) continue;
			const frame = Math.max(0, now - act.start) * FRAMES_PER_MS;
			pose(act, frame);
			act.cells.forEach((puppet) => show(act, puppet));
			act.still = frame >= act.track.frames;
		}
		if (acts.some((act) => !act.still)) raf = requestAnimationFrame(tick);
	};

	/** cells that start this close to each other are one act, ms */
	const TOGETHER = 8;
	const join = (name: WarpName, track: Track, start: number, puppetOf: (rig: Rig) => Puppet) => {
		let act = acts.find((other) => other.rig.name === name && other.track === track && Math.abs(other.start - start) < TOGETHER);
		if (!act) {
			act = { rig: takeRig(name), track, start, cells: new Set(), still: false };
			acts.push(act);
			pose(act, Math.max(0, performance.now() - start) * FRAMES_PER_MS);
		}
		const puppet = puppetOf(act.rig);
		act.cells.add(puppet);
		show(act, puppet);
		raf ||= requestAnimationFrame(tick);
		return { act, puppet };
	};
	const leave = ({ act, puppet }: ReturnType<typeof join>) => {
		puppet.root.removeFromParent();
		act.cells.delete(puppet);
		act.rig.free.push(puppet);
		if (act.cells.size) return;
		acts.splice(acts.indexOf(act), 1);
		rigs.set(act.rig.name, [...(rigs.get(act.rig.name) ?? []), act.rig]);
	};
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { getContextParent } from 'pixi-svelte';

	import { SYMBOL_SIZE } from '../game/constants';

	/**
	 * One act, once, from the moment it is mounted or, with `start`, from then on; it stands still at its last position.
	 * Mount it only when `warpReady`. All of it is read at that moment: another act is another component.
	 */
	type Props = {
		name: WarpName;
		track: Track;
		/** performance.now() it began at */
		start?: number;
		/** how large the resting picture is drawn */
		size?: number;
		shadow?: boolean;
	};
	const { name, track, start = performance.now(), size = SYMBOL_SIZE, shadow = true }: Props = $props();

	/** the resting picture takes this much less than the canvas of an act */
	const CANVAS = 1.25;
	const root = new Container();
	getContextParent().addToParent(root);
	onMount(() => {
		root.scale.set((size * CANVAS) / symbols.get(name)!.sym.size);
		const mine = join(name, track, start, (rig) => {
			const puppet = takePuppet(rig);
			puppet.root.removeChildren();
			if (shadow) puppet.root.addChild(puppet.shadow.root);
			puppet.root.addChild(puppet.picture.root);
			// it lies where the picture's shadow lies, whatever the scale of the canvas
			puppet.shadow.root.position.set(2 / root.scale.x, 4 / root.scale.x);
			root.addChild(puppet.root);
			return puppet;
		});
		return () => leave(mine);
	});
</script>
