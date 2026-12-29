<script lang="ts" module>
	import { Container, Mesh, MeshGeometry, type Texture } from 'pixi.js';

	import { ACT_TIMELINE } from '../game/actTimeline';
	import { bend, netOf, place, poseAt, trackAt, unpackSymbol, type FlowSymbol, type Track } from '../game/flowWarp';
	import { FLOW_WARP_SYMBOLS } from '../game/flowWarpSymbols';

	/**
	 * The drawn acts of the symbols (house rule C1b): one drawing bent toward the next (game/flowWarp.ts), on tracks of their
	 * own for a win at each speed and for a cell that stands idle (game/actTimeline.ts). A cell that does not act shows its
	 * plain picture and has none of this.
	 *
	 * Cells that start the same act together share one set of vertices, bent once a frame. What a cell has of its own, a
	 * container and its meshes, goes back to a pool. A mesh keeps its net for life: the batcher does not notice when a mesh
	 * changes to other triangles of the same number.
	 */
	export type WarpName = keyof typeof FLOW_WARP_SYMBOLS & keyof typeof ACT_TIMELINE;
	export type TrackName = keyof (typeof ACT_TIMELINE)[WarpName];

	const STILL: Record<WarpName, string> = { h1: 'maH1', h2: 'maH2', m1: 'maM1', m2: 'maM2', l1: 'maL1', l2: 'maL2', wild: 'maW', wild_big: 'maWBig' };
	const NAMES = Object.fromEntries(Object.entries(STILL).map(([name, key]) => [key, name as WarpName]));
	/** the act that belongs to a resting picture */
	export const warpOf = (assetKey: string): WarpName | undefined => NAMES[assetKey];
	export const trackOf = (name: WarpName, track: TrackName): Track => ACT_TIMELINE[name][track];

	const FRAMES_PER_MS = 60 / 1000;
	/** the act that fits a light of `ms`: the longest one that is at its peak, and holds it for a moment, before the light is over */
	const HOLD_FRAMES = 4;
	export const winTrack = (name: WarpName, ms: number): Track =>
		(['win', 'turbo'] as const).map((track) => trackOf(name, track)).find((track) => track.peak + HOLD_FRAMES <= ms * FRAMES_PER_MS) ?? trackOf(name, 'superTurbo');

	type Assets = Record<string, unknown>;
	const keyOf = (name: WarpName, tex: number) => (tex ? `maAct_${name}_f${tex}` : STILL[name]);
	const symbols = new Map<WarpName, { sym: FlowSymbol; textures: Map<number, Texture> }>();
	/** true once every drawing of the act has arrived: until then the plain picture and its plain move have to do */
	export const warpReady = (name: WarpName | undefined, assets: Assets | undefined): name is WarpName => {
		if (!name || !assets) return false;
		if (symbols.has(name)) return true;
		const wanted = [0, ...FLOW_WARP_SYMBOLS[name].frames];
		if (wanted.some((tex) => !assets[keyOf(name, tex)])) return false;
		symbols.set(name, { sym: unpackSymbol(FLOW_WARP_SYMBOLS[name]), textures: new Map(wanted.map((tex) => [tex, assets[keyOf(name, tex)] as Texture])) });
		return true;
	};

	/** the win every symbol played last: what leaves the board goes on from there (components/Projectiles.svelte) */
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
	/** one net of a symbol, back to front: `under`, the drawings, `over` */
	type Layer = { geometry: MeshGeometry; xy: Float32Array; texture: Texture; on: boolean };
	/** the vertices of one running act */
	type Rig = { name: WarpName; sym: FlowSymbol; layers: Layer[]; free: Puppet[] };
	/** what one cell shows of it */
	type Puppet = { root: Container; shadow: Side; picture: Side };
	type Side = { root: Container; skins: (Skin | null)[] };

	const rigs = new Map<WarpName, Rig[]>();
	const takeRig = (name: WarpName): Rig => {
		const free = rigs.get(name)?.pop();
		if (free) return free;
		const { sym, textures } = symbols.get(name)!;
		const layers = [...sym.under, ...sym.draw, ...sym.over].map((net): Layer => {
			const geometry = new MeshGeometry({ positions: new Float32Array(net.rest), uvs: net.uv, indices: new Uint32Array(net.index) });
			geometry.batchMode = 'batch';
			return { geometry, xy: geometry.positions, texture: textures.get(net.tex)!, on: false };
		});
		return { name, sym, layers, free: [] };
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
		const { sym, layers } = rig;
		const at = trackAt(track, frame);
		const first = sym.under.length;
		sym.under.forEach((piece, i) => (layers[i].on = place(piece, at, layers[i].xy)));
		if (sym.draw.length) {
			const now = poseAt(at);
			const shown = sym.draw.indexOf(netOf(sym, now.drawing));
			sym.draw.forEach((_, i) => (layers[first + i].on = i === shown));
			bend(sym, now, layers[first + shown].xy);
		}
		sym.over.forEach((piece, i) => {
			const layer = layers[first + sym.draw.length + i];
			layer.on = place(piece, at, layer.xy);
		});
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
