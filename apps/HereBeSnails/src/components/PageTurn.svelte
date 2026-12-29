<script lang="ts" module>
	import type { PagePrint } from '../game/pageTurn.svelte';

	export type EmitterEventPageTurn = { type: 'pageShut'; gilt?: boolean; print?: PagePrint } | { type: 'pageOpen' };
</script>

<script lang="ts">
	import { Container, Mesh, MeshGeometry, Rectangle, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { stateBet, stateModal } from 'state-shared';

	import { LEAF_ART } from '../game/artMetrics';
	import { getContext } from '../game/context';
	import { modeOfFeature } from '../game/betModeMeta';
	import { HEADING_FONT_WEIGHT, headingFont } from '../game/fonts';
	import { canvasLine } from '../game/i18nText';
	import { leafIndices, leafShape, leafUvs, printIndices, printOn, printsOn, printUvs, type Print } from '../game/leafShape';
	import { openPage, pageTurn, shutPage } from '../game/pageTurn.svelte';
	import { say } from '../game/say';

	/**
	 * The page that turns over the whole screen. The sheet's bend is game/leafShape.ts, its clock game/pageTurn.svelte.ts;
	 * here are the picture on it, what is printed there, the light along the bend and the shadow it throws on the page under it.
	 */
	const context = getContext();
	const app = getContextApp();
	const parent = getContextParent();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());

	context.eventEmitter.subscribeOnMount({
		pageShut: ({ gilt, print }) => shutPage(gilt, print),
		pageOpen: () => openPage(),
	});

	/** a strip of colours, left to right */
	const ramp = (stops: [number, string][]) => {
		const strip = document.createElement('canvas');
		strip.width = 256;
		strip.height = 1;
		const pen = strip.getContext('2d');
		if (!pen) return Texture.EMPTY;
		const fill = pen.createLinearGradient(0, 0, 256, 0);
		for (const [at, colour] of stops) fill.addColorStop(at, colour);
		pen.fillStyle = fill;
		pen.fillRect(0, 0, 256, 1);
		return Texture.from(strip);
	};
	const light = ramp([[0, 'rgba(255, 250, 232, 0.55)'], [0.5, 'rgba(255, 250, 232, 0)'], [0.501, 'rgba(48, 30, 14, 0)'], [1, 'rgba(48, 30, 14, 0.62)']]);
	const dark = ramp([[0, 'rgba(31, 21, 14, 0)'], [1, 'rgba(31, 21, 14, 0.6)']]);

	const shape = leafShape(0, { width: 1, height: 1 });
	const indices = leafIndices();
	const sheetOf = () => new MeshGeometry({ positions: shape.positions.slice(), uvs: new Float32Array(shape.positions.length), indices });
	const face = sheetOf();
	const shine = sheetOf();
	const root = new Container();
	root.label = 'page-turn';
	root.zIndex = 100;
	root.visible = false;
	// While the leaf is over the page, a press is for the leaf: nothing under it hears one, the bar least of all. The second of
	// two quick taps on the opening card used to land on Spin, and placed a bet nobody had seen the table for.
	root.eventMode = 'static';
	const reach = (root.hitArea = new Rectangle());
	/** The same for a key that goes down; not over a notice, which has the keys. One that comes up always gets through: what
	 *  was held before the leaf came has to end. */
	const keep = (event: KeyboardEvent) => {
		if (!pageTurn.cover || stateModal.modal) return;
		event.stopImmediatePropagation();
		if ([' ', 'ArrowUp', 'ArrowDown'].includes(event.key)) event.preventDefault();
	};
	const shadow = new Sprite(dark);
	const leaf = new Mesh({ geometry: face, texture: Texture.EMPTY });
	const shades = new Mesh({ geometry: shine, texture: light });
	/** the badge or the shell, and the name under it */
	const printed = () => new Mesh({ geometry: new MeshGeometry({ positions: printOn(shape, { x: 0, y: 0, width: 1, height: 1 }), uvs: printUvs(), indices: printIndices() }), texture: Texture.EMPTY });
	const emblem = printed();
	const name = printed();
	root.addChild(shadow, leaf, emblem, name, shades);
	parent.addToParent(root);

	const write = (geometry: MeshGeometry, name: 'aPosition' | 'aUV', values: Float32Array) => {
		const { buffer } = geometry.getAttribute(name);
		(buffer.data as Float32Array).set(values);
		buffer.update();
	};
	/** a name in the game's own lettering, dark red on the page, and as much of the page around it that no dot of the gilt one touches a letter */
	const NAME = { w: 1024, h: 170 };
	const lettering = (text: string, gilt: boolean) => {
		const sheet = document.createElement('canvas');
		[sheet.width, sheet.height] = [NAME.w, NAME.h];
		const pen = sheet.getContext('2d');
		if (!pen) return null;
		const font = (size: number) => `${HEADING_FONT_WEIGHT} ${size}px ${headingFont(text, true)}`;
		pen.font = font(100);
		pen.font = font(Math.min(130, (100 * NAME.w * 0.96) / pen.measureText(text).width));
		[pen.textAlign, pen.textBaseline, pen.fillStyle] = ['center', 'middle', '#8c2a17'];
		[pen.strokeStyle, pen.lineWidth, pen.lineJoin] = [gilt ? '#f7b727' : '#fae3b6', 16, 'round'];
		pen.strokeText(text, NAME.w / 2, NAME.h * 0.53);
		pen.fillText(text, NAME.w / 2, NAME.h * 0.53);
		return Texture.from(sheet);
	};
	const EMBLEM = { season: 'maBadgeHeadcount', gold: 'maBadgeGilt', shell: 'maRewardShell' } as const;
	let lines = $state.raw<{ emblem: Print; name: Print | null } | null>(null);
	// it changes while the page is out of sight; the texture of the last name goes with it
	$effect(() => {
		const { gilt, print } = pageTurn;
		const picture = (app.stateApp.loadedAssets as Record<string, Texture | undefined> | undefined)?.[EMBLEM[print]];
		const text = print === 'shell' ? null : lettering(canvasLine(say(`mode.${modeOfFeature(print, stateBet.activeBetModeKey)}`)), gilt);
		emblem.visible = !!picture;
		name.visible = !!text;
		if (picture) emblem.texture = picture;
		if (text) name.texture = text;
		lines = picture ? printsOn(canvas, LEAF_ART, picture.width / picture.height, text ? NAME.w / NAME.h : null) : null;
		return () => {
			if (!text) return;
			name.texture = Texture.EMPTY;
			text.destroy(true);
		};
	});
	const lightUvs = new Float32Array(shape.positions.length).fill(0.5);
	$effect(() => {
		const texture = (app.stateApp.loadedAssets as Record<string, Texture | undefined> | undefined)?.[pageTurn.gilt ? 'maLeafGilt' : 'maLeaf'];
		if (texture) leaf.texture = texture;
	});
	$effect(() => write(face, 'aUV', leafUvs(canvas, LEAF_ART)));
	$effect(() => {
		const { cover } = pageTurn;
		root.visible = cover > 0;
		if (!root.visible) return;
		const { width, height } = canvas;
		[reach.width, reach.height] = [width, height];
		leafShape(cover, canvas, shape);
		write(face, 'aPosition', shape.positions);
		write(shine, 'aPosition', shape.positions);
		if (lines) write(emblem.geometry, 'aPosition', printOn(shape, lines.emblem));
		if (lines?.name) write(name.geometry, 'aPosition', printOn(shape, lines.name));
		shape.shades.forEach((shade, i) => (lightUvs[i * 2] = shade));
		write(shine, 'aUV', lightUvs);
		// it falls on the page in front of the free edge: to the left of it on the way in, to the right on the way out
		const thrown = width * (0.06 + 0.22 * shape.lift);
		shadow.visible = shape.lift > 0.004;
		shadow.setSize(thrown, height);
		shadow.scale.x = Math.abs(shadow.scale.x) * (cover > 1 ? -1 : 1);
		shadow.position.set(shape.edge + (cover > 1 ? thrown * 0.92 : -thrown * 0.92), 0);
		shadow.alpha = Math.min(1, shape.lift * 5);
	});
</script>

<svelte:window onkeydowncapture={keep} />
