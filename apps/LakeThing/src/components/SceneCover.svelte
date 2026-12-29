<script lang="ts" module>
	export type EmitterEventSceneCover = { type: 'coverShut' } | { type: 'coverOpen' };
</script>

<script lang="ts">
	import { Container, Rectangle, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { stateModal } from 'state-shared';

	import { getContext } from '../game/context';
	import { foldAt, openCover, sceneCover, shutCover } from '../game/sceneCover.svelte';
	import { FOLD_BEATS } from '../game/showTiming';

	/**
	 * What closes over the whole screen while the page under it changes: a folded sheet of instructions. It opens from the left,
	 * two folds to a beat, four beats, until the page is full, and closes in the same direction. Its clock is game/sceneCover.svelte.ts.
	 * The two folds of a beat are one page, with a step of the cabinet in its green field: one section, two, one too far along, the whole.
	 */
	const context = getContext();
	const app = getContextApp();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());

	context.eventEmitter.subscribeOnMount({
		coverShut: () => shutCover(),
		coverOpen: () => openCover(),
	});

	const root = new Container();
	root.label = 'scene-cover';
	root.zIndex = 100;
	root.visible = false;
	// While it is over the page, a press is for it: nothing under it hears one, the bar least of all. The second of two quick
	// taps on the opening card used to land on Spin, and placed a bet nobody had seen the table for.
	root.eventMode = 'static';
	const reach = (root.hitArea = new Rectangle());
	/** The same for a key that goes down; not over a notice, which has the keys. One that comes up always gets through: what
	 *  was held before it came has to end. */
	const keep = (event: KeyboardEvent) => {
		if (!sceneCover.shut || stateModal.modal) return;
		event.stopImmediatePropagation();
		if ([' ', 'ArrowUp', 'ArrowDown'].includes(event.key)) event.preventDefault();
	};
	getContextParent().addToParent(root);

	/** two folds to a beat, and every other one shows its other face */
	const AT_ONCE = 2;
	const count = FOLD_BEATS * AT_ONCE;
	const FACES = ['lkFold_light', 'lkFold_shade'] as const;
	/** how dark a fold is that stands on its edge, of 255 */
	const SHADE = 112;
	const folds: Sprite[] = [];
	/** The green field, in shares of a page (art/fold: 84 to 876 of 960 across, 66 to 536 of 1080 down), and how much of its width a picture has. */
	const FIELD = { y: 0.279, height: 0.435, print: 0.72 };
	/** the green of a fold in the shade is this much darker, of 1: so is what is printed on it */
	const IN_SHADE = 0.955;
	const STEPS = 4;
	/** a picture is two halves, one on each fold of its page. An upright page has room for more than one: they go on from page to page */
	let halves: { sprite: Sprite; fold: number }[] = [];
	const layPrints = (steps: Texture | undefined, width: number, height: number) => {
		halves.forEach(({ sprite }) => (sprite.texture.destroy(), sprite.destroy()));
		halves = [];
		if (!steps) return;
		const page = width / FOLD_BEATS;
		const print = { width: page * FIELD.print, height: (page * FIELD.print * steps.height) / (steps.width / STEPS) };
		const rows = Math.max(1, Math.min(STEPS, Math.floor((height * FIELD.height) / (print.height * 1.9))));
		const half = steps.width / STEPS / 2;
		for (let fold = 0; fold < count; fold++)
			for (let row = 0; row < rows; row++) {
				const step = (Math.floor(fold / AT_ONCE) + row) % STEPS;
				const sprite = root.addChild(new Sprite(new Texture({ source: steps.source, frame: new Rectangle(steps.frame.x + (step * 2 + (fold % 2)) * half, steps.frame.y, half, steps.height) })));
				sprite.anchor.y = 0.5;
				sprite.y = height * (FIELD.y + FIELD.height * ((row + 0.5) / rows - 0.5));
				sprite.height = print.height;
				halves.push({ sprite, fold });
			}
	};
	$effect(() => {
		const { width, height } = canvas;
		[reach.width, reach.height] = [width, height];
		const loaded = app.stateApp.loadedAssets;
		while (folds.length < count) folds.push(root.addChild(new Sprite(Texture.WHITE)));
		folds.forEach((fold, n) => {
			fold.texture = (loaded?.[FACES[n % 2]] as Texture | undefined) ?? Texture.WHITE;
			fold.height = height;
			fold.y = 0;
			fold.visible = n < count;
		});
		layPrints(loaded?.lkFold_steps as Texture | undefined, width, height);
	});
	$effect(() => {
		const { shut, leaving } = sceneCover;
		root.visible = shut > 0;
		const wide = canvas.width / count;
		// 0 = standing on its edge, 1 = flat
		const flat = folds.slice(0, count).map((_, n) => {
			const part = foldAt(Math.floor(n / AT_ONCE), leaving ? 1 - shut : shut);
			return leaving ? 1 - part : part;
		});
		// one sheet: a fold begins where the one before it ends. It opens from the left edge of the page and closes to the right one
		let x = leaving ? canvas.width - flat.reduce((sum, open) => sum + open * wide, 0) : 0;
		flat.forEach((open, n) => {
			const fold = folds[n];
			fold.x = x;
			// a pixel under the next one: no seam between them
			fold.width = open * wide + 1;
			fold.visible = open > 0.001;
			fold.tint = Math.round(SHADE + (255 - SHADE) * open) * 0x010101;
			x += open * wide;
		});
		for (const { sprite, fold } of halves) {
			const { x: from, visible } = folds[fold];
			const open = flat[fold];
			sprite.visible = visible;
			sprite.width = FIELD.print * wide * open;
			sprite.x = fold % 2 ? from : from + (1 - FIELD.print) * wide * open;
			sprite.tint = Math.round((SHADE + (255 - SHADE) * open) * (fold % 2 ? IN_SHADE : 1)) * 0x010101;
		}
	});
</script>

<svelte:window onkeydowncapture={keep} />
