<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics, RenderTexture, Sprite, Texture } from 'pixi.js';
	import { Rectangle, getContextApp, getContextParent } from 'pixi-svelte';
	import { getContext } from '../game/context';

	/**
	 * The book's page behind the board: the meadow, STRAW NIGHT, BRICK NIGHT and WOLF MOON, 512x300 (portrait 292x512) px
	 * pictures. Picture and moving parts are drawn off screen at a whole-number scale and shown from there, so every art
	 * px has the same size on every screen.
	 *
	 * What moves stands beside the board, never behind it: the windmill turns (right; faster while a reel is teased and in
	 * the free games), the tree's crown gives with a gust and rests (left), and while the wolf blows both are pressed to
	 * the left and leaves cross the page.
	 */
	const context = getContext();
	const app = getContextApp();
	const parent = getContextParent();

	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.height > canvas.width);
	const scene = $derived(
		context.stateGame.gameType !== 'freegame' ? 'Mg' : context.stateGame.bonusType === 'MFG' ? 'Mfg' : context.stateGame.bonusType === 'SFG' ? 'Sfg' : 'Fg',
	);
	const plateKey = $derived(`bhScene${scene}${portrait ? 'Port' : ''}`);
	const width = $derived(portrait ? 292 : 512);
	const height = $derived(portrait ? 512 : 300);
	const scale = $derived(Math.max(canvas.width / width, canvas.height / height));

	/** centres of the cut-out parts on the 512x300 picture */
	const SAILS = [468, 132] as const;
	const CROWN = [51, 128] as const;

	const root = new Container();
	const plate = new Sprite(Texture.EMPTY);
	const parts = new Container();
	const sails = new Sprite(Texture.EMPTY);
	const crown = new Sprite(Texture.EMPTY);
	const leaves = new Graphics();
	parts.addChild(crown, sails, leaves);
	root.addChild(plate, parts);
	const display = new Sprite(Texture.EMPTY);
	display.label = 'scene';
	display.zIndex = -3;
	parent.addToParent(display);
	let target: RenderTexture | null = null;
	let k = 1;
	const picture = (key: string) => {
		const found = ((app.stateApp.loadedAssets ?? {}) as Record<string, unknown>)[key];
		return found instanceof Texture ? found : Texture.EMPTY;
	};

	$effect(() => {
		plate.texture = picture(plateKey);
		crown.texture = picture(scene === 'Mfg' ? 'bhSceneCrownNight' : 'bhSceneCrown');
		crown.anchor.set(0.5);
		parts.visible = !portrait;
	});
	$effect(() => {
		const resolution = app.stateApp.pixiApplication?.renderer?.resolution ?? 1;
		const want = Math.max(1, Math.min(Math.ceil(scale * resolution - 0.05), Math.floor(2048 / Math.max(width, height))));
		if (!target || want !== k || target.width !== width * want || target.height !== height * want) {
			k = want;
			// a new target every time: a resized RenderTexture stops clearing (pixi v8)
			const old = target;
			target = RenderTexture.create({ width: width * k, height: height * k, scaleMode: 'linear', antialias: false, resolution: 1 });
			display.texture = target;
			old?.destroy(true);
			root.scale.set(k);
		}
		display.scale.set(scale / k);
		display.position.set(Math.round((canvas.width - width * scale) / 2), Math.round((canvas.height - height * scale) / 2));
	});

	/** a gust and a long rest: [seconds into the cycle, px], held between */
	const GUST: [number, number][] = [[0, 0], [0.2, -1], [0.5, -2], [1.1, -1], [1.5, 0], [1.9, 1], [2.4, 0]];
	const BLOWN = [-1, -3, -4, -5, -4, -5, -4, -3, -1, 1, 0];
	const held = (steps: [number, number][], t: number) => [...steps].reverse().find(([at]) => t >= at)?.[1] ?? 0;
	const LEAVES = Array.from({ length: 12 }, (_, i) => ({ y: 40 + ((i * 53) % 200), late: ((i * 37) % 100) / 180, color: [0x8cc257, 0x4b8b46, 0xf8cf52][i % 3] }));

	onMount(() => {
		let raf = 0;
		let drawnAt = 0;
		let turned = 0;
		let blowSeq = context.stateGame.wolf.seq;
		let blownAt = -99;
		const begin = performance.now();
		const tick = (now: number) => {
			raf = requestAnimationFrame(tick);
			// the parts step a dozen times a second: no need to draw the scene more often
			if (now - drawnAt < 60) return;
			drawnAt = now;
			const t = Math.max(0, now - begin) / 1000;
			const free = context.stateGame.gameType === 'freegame';
			const teased = context.stateGame.board.some((reel) => reel.reelState.anticipating);
			if (parts.visible) {
				turned += (free || teased ? 11 : 5) * 0.062;
				const wolf = context.stateGame.wolf;
				if (wolf.seq !== blowSeq) {
					blowSeq = wolf.seq;
					blownAt = wolf.act === 'blow' ? t : -99;
				}
				const gust = t - blownAt;
				const blowing = gust >= 0 && gust < 1.1;
				if (blowing) turned += 1.1;
				sails.texture = picture(`bhSails${Math.floor(turned) % 6}`);
				sails.anchor.set(0.5);
				sails.position.set(SAILS[0], SAILS[1]);
				const push = blowing ? BLOWN[Math.floor(gust * 10)] : held(GUST, t % 8);
				crown.position.set(CROWN[0] + push, CROWN[1] + (push < -2 ? 1 : 0));
				leaves.clear();
				if (blowing)
					for (const leaf of LEAVES) {
						const u = (gust - leaf.late) / 0.55;
						if (u <= 0 || u >= 1) continue;
						leaves.rect(Math.round(512 - u * 540), Math.round(leaf.y + Math.sin(u * 9 + leaf.y) * 7), 4, 2).fill(leaf.color);
					}
			}
			const renderer = app.stateApp.pixiApplication?.renderer;
			if (renderer && target) renderer.render({ container: root, target, clear: true });
		};
		raf = requestAnimationFrame(tick);
		return () => {
			cancelAnimationFrame(raf);
			root.destroy({ children: true });
			display.destroy();
			target?.destroy(true);
		};
	});
</script>

<Rectangle {...canvas} backgroundColor={0x2b1a1e} zIndex={-4} />
