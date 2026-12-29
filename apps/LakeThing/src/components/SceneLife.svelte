<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { Color, Container, Graphics, MeshPlane, Sprite, type Texture } from 'pixi.js';
	import { getContextParent } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { debugging } from '../game/debug';
	import { lakeShow } from '../game/lakeShow.svelte';
	import type { Scene } from '../game/pageLayout';
	import { CURTAIN_SIDES } from '../game/curtainSides';
	import { NIGHT_SKY, PAPER } from '../game/palette';
	import { BLOCK, pieceKey, SCENE_ART, type PieceName } from '../game/sceneArt';
	import { actorsOf, boxAt, poseOf, type Actor } from '../game/sceneLayout';
	import { layers, noteHit, signalsAt } from '../game/sceneSignals';
	import { nowTime, showTime, useShowTime } from '../game/showTime.svelte';
	import { roomSize } from '../game/wallNow.svelte';
	import { barOn } from './ui/mummyBarGeometry';

	/**
	 * What moves by itself behind the board, in every scene (house rule C2): where it all is and how it goes is in game/sceneLayout.ts, the
	 * pictures are game/sceneArt.ts. Plain nodes, set once a frame; a page that is turned or another scene builds them anew.
	 *
	 * `front`: an upright page of a tall phone hides the room behind its low wall. What lies on the floor in front of that wall is drawn here
	 * a second time around, by the component over it (components/Game.svelte).
	 */
	type Props = {
		scene: Scene;
		front?: boolean;
		/** TALLER THAN THE DOOR: px the ceiling has come down */
		down?: number;
		/** ... from here over the page's edge, more than the picture is cut: what the room was moved up (game/sceneLayout.ts roomUp) */
		up?: number;
		/** ... and where the sky begins, px from the top of the page; none: no sky to be seen */
		skyFrom?: number;
		/** how dark the room behind a low wall is; not the light that falls into it, nor the sky, nor what is outside the window */
		tint?: number;
	};
	const props: Props = $props();
	onMount(() => useShowTime());

	const context = getContext();
	const root = new Container();
	root.eventMode = 'none';
	getContextParent().addToParent(root);
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const loaded = $derived(context.stateApp.loadedAssets as Record<string, Texture | undefined> | undefined);
	const actors = $derived.by(() => {
		const { scene } = props;
		// the page as it is in that scene: this one may still be fading out
		const page = context.stateGameDerived.page();
		return actorsOf({ scene, page, canvas, bar: barOn(canvas, page, scene === 'mg' ? 'base' : 'fg') }).filter(({ front }) => !!front === !!props.front);
	});

	type Node = { actor: Actor; node: Container; alpha: number; pose?: (bend: number) => void };
	let nodes: Node[] = [];
	/** the windows across the way, in the order they are lit in: two from the beginning, one more for every section on the wall */
	let lights: Sprite[] = [];
	const ORDER = [7, 3, 11, 5, 0, 13, 9, 2];
	const AWAKE = 2;
	/** share of the page: the ceiling has come no lower than this while there still is one (game/tallWall.ts) */
	const NEAR = 0.25;

	const pictureOf = (thing: Actor['thing']) => (thing === 'dowel' ? 'lkFly_dowel1' : pieceKey(thing as PieceName));
	/** the net a drawing of the curtain is painted on, between its two sides and its foot (game/curtainSides.ts): x and y, shares of the picture */
	const netOf = ({ left, right, foot }: (typeof CURTAIN_SIDES)[number]) => {
		const last = left.length - 1;
		return left.flatMap((_, row) =>
			foot.flatMap((_, column) =>
				[0, 1].map((i) => {
					const [u, v] = [column / last, row / last];
					const between = (r: number) => left[r][i] * (1 - u) + right[r][i] * u;
					return between(row) + v * (foot[column][i] - between(last));
				}),
			),
		);
	};
	const NETS = CURTAIN_SIDES.map(netOf);
	/** the drawings of the curtain, one net on all of them, which goes from the first one's shape to the last one's: the drawing that is nearest is on show */
	const curtain = (actor: Actor, textures: Texture[]) => {
		const node = new Container();
		const across = CURTAIN_SIDES[0].foot.length;
		const drawings = textures.map((texture) => node.addChild(new MeshPlane({ texture, verticesX: across, verticesY: CURTAIN_SIDES[0].left.length })));
		drawings.forEach(({ geometry }, n) => {
			geometry.uvs.set(NETS[n]);
			geometry.getBuffer('aUV').update();
		});
		const pose = (bend: number) => {
			const shown = Math.max(0, Math.min(drawings.length - 1, Math.round(bend)));
			const before = Math.max(0, Math.min(NETS.length - 2, Math.floor(bend)));
			drawings.forEach((mesh, n) => {
				mesh.visible = n === shown;
				if (n !== shown) return;
				const xy = mesh.geometry.positions;
				for (let i = 0; i < xy.length; i++) {
					const at = NETS[before][i] + (NETS[before + 1][i] - NETS[before][i]) * (bend - before);
					xy[i] = i % 2 ? (at - actor.ay) * actor.h : (at - actor.ax) * actor.w;
				}
				mesh.geometry.getBuffer('aPosition').update();
			});
		};
		return { node, pose };
	};
	/** flat, no picture: light through the two halves of a window, and the sky outside at night */
	const patch = ({ thing, w, h }: Actor) => {
		const node = new Graphics();
		if (thing === 'patch_night') return node.rect(0, 0, w, h).fill(NIGHT_SKY);
		const lean = Math.min(w * 0.16, h * 0.5);
		for (const from of [-0.5, 0.02]) {
			const [a, b] = [from * w, (from + 0.48) * w - lean];
			node.poly([a + lean, 0, b + lean, 0, b, h, a, h]);
		}
		return node.fill(PAPER);
	};
	const FAINT: Partial<Record<Actor['thing'], number>> = { patch_day: 0.55, night_light: 0.32, dawn_light: 0.42 };

	const build = () => {
		root.removeChildren().forEach((child) => child.destroy({ children: true }));
		[nodes, lights] = [[], []];
		const holes = new Map<string, Container>();
		for (const actor of actors) {
			const flat = actor.thing.startsWith('patch_');
			const keys = flat ? [] : actor.how.kind === 'curtain' ? [1, 2, 3].map((n) => pieceKey(`day_curtain${n}` as PieceName)) : [pictureOf(actor.thing)];
			const textures = keys.map((key) => loaded?.[key]);
			// a feature's own are fetched after the game has begun
			if (textures.some((texture) => !texture)) continue;
			const made = flat ? { node: patch(actor) } : actor.how.kind === 'curtain' ? curtain(actor, textures as Texture[]) : { node: new Sprite({ texture: textures[0], anchor: { x: actor.ax, y: actor.ay }, width: actor.w, height: actor.h }) };
			const node = new Container();
			node.addChild(made.node);
			let at = root;
			if (actor.clip) {
				const { x, y, width, height } = actor.clip;
				const id = `${x},${y}`;
				at = holes.get(id) ?? root.addChild(new Container());
				if (!holes.has(id)) {
					holes.set(id, at);
					at.mask = at.addChild(new Graphics().rect(x, y, width, height).fill(0xffffff));
				}
			}
			at.addChild(node);
			nodes.push({ actor, node, alpha: FAINT[actor.thing] ?? 1, pose: 'pose' in made ? made.pose : undefined });
			if (actor.thing !== 'night_block') continue;
			for (const [n, window] of ORDER.entries()) {
				const name = n % 2 ? 'night_lit2' : 'night_lit1';
				const texture = loaded?.[pieceKey(name)];
				if (!texture) continue;
				const k = actor.w / SCENE_ART.night_block.w;
				const [column, row] = [window % BLOCK.columns.length, Math.floor(window / BLOCK.columns.length)];
				const light = new Sprite({ texture, anchor: 0.5, x: (BLOCK.columns[column] - actor.ax) * actor.w, y: (BLOCK.rows[row] - actor.ay) * actor.h, width: SCENE_ART[name].w * k, height: SCENE_ART[name].h * k });
				light.alpha = n < AWAKE + lakeShow.seats.filter(({ value }) => value > 0).length ? 1 : 0;
				lights.push(node.addChild(light));
			}
		}
	};
	const colour = () => {
		for (const { actor, node } of nodes) {
			// what is seen through a window is not in the room
			const room = actor.sky || actor.clip || actor.as === 'light' ? 0xffffff : (props.tint ?? 0xffffff);
			node.tint = new Color(room).multiply(actor.tint ?? 0xffffff).toNumber();
		}
	};
	const place = (t: number) => {
		const signals = signalsAt(t);
		const awake = AWAKE + lakeShow.seats.filter(({ value }) => value > 0).length;
		lights.forEach((light, n) => (light.alpha += Math.sign((n < awake ? 1 : 0) - light.alpha) * Math.min(0.12, Math.abs((n < awake ? 1 : 0) - light.alpha))));
		for (const { actor, node, alpha, pose } of nodes) {
			const now = poseOf(actor.how, t, signals);
			pose?.(now.bend);
			// a lamp hangs from the ceiling, wherever that has got to; the sky is only where the roof is not
			const above = actor.sky ? Math.max(0, Math.min(1, ((props.skyFrom ?? -Infinity) - actor.y - actor.h * (1 - actor.ay)) / Math.max(1, actor.h * 0.4) + 1)) : 1;
			// ... and is gone once that is under the floor. Light on the wall is, as soon as the ceiling comes to it: it never lies on a beam
			const down = props.down ?? 0;
			const ceiling = down - (roomSize(canvas).height - canvas.height) / 2 - (props.up ?? 0);
			const gone = Math.max(0, Math.min(1, actor.hangs !== undefined ? (down / canvas.height - 0.55) / 0.15 : actor.onWall ? (ceiling - actor.y) / (actor.h * 0.25) : 0));
			// a step nearer it stays over what is under it; when the roof opens it goes down with everything else
			const lower = actor.hangs === undefined ? 0 : Math.min(down, actor.hangs) + Math.max(0, down - canvas.height * NEAR);
			node.position.set(actor.x + now.dx, actor.y + now.dy + lower);
			node.rotation = now.rotation;
			node.scale.set(now.sx, now.sy);
			node.alpha = alpha * now.alpha * above * (1 - gone);
			node.visible = node.alpha > 0.004;
		}
	};
	$effect(() => {
		void actors;
		void loaded;
		untrack(() => {
			build();
			colour();
			place(showTime.t || nowTime());
		});
	});
	$effect(() => place(showTime.t));
	$effect(() => {
		void props.tint;
		colour();
	});
	context.eventEmitter.subscribeOnMount({
		boardFrameImpact: ({ strength }) => noteHit(nowTime(), strength ?? 1),
	});
	if (debugging) {
		// the front one stays when the scene is another, and goes by the new name
		$effect(() => {
			const layer = `${props.scene}${props.front ? ' front' : ''}`;
			layers.set(layer, () => nodes.map(({ actor, node }) => ({ id: actor.id, as: actor.as, moves: actor.moves, shown: node.visible, box: actor.clip ?? boxAt(actor, showTime.t) })));
			return () => layers.delete(layer);
		});
	}
</script>
