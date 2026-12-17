<script lang="ts">
	// What the Spine rig cannot do by itself, rendered in Blender and laid over the mummy cat
	// (wp/tools/blender-fx/render_char.py; canvas measurements in tools/blender-fx/acts/mummy_char.json):
	//   aura    the CURSE: pale-green spirit wisps spiral up round the body while the old magic takes hold
	//   smoke   sand shaken out of the bandages when it lets go
	//   charge  the figure flickers toward the spirit's green
	// Mounted inside the SpineProvider, which adds it NEXT TO the Spine object, not into it: so every frame the
	// layer copies the Spine object's transform and sits right above it. With yDown the bones' world positions
	// are in that local space, so each effect rides the bone it belongs to (the aura the chest, the smoke and
	// sparks the head). The aura covers the head, torso and legs only: the arms swing far
	// out in these moves and a painted-on bolt would be left hanging in the air.
	import { onMount } from 'svelte';
	import { getContextApp, getContextSpine, getContextParent } from 'pixi-svelte';
	import { Container as PixiContainer, Rectangle, Sprite as PixiSprite, Texture } from 'pixi.js';
	import { fireEnergy } from '../game/mummyAmbienceMotion';
	import { mascotGround } from '../game/mascotGround';

	const { animationName }: { animationName: string } = $props();
	const app = getContextApp(), spine = getContextSpine(), parent = getContextParent();

	// delivery canvas (1024 x 1536, ground at 512,1515) -> rig space: half size, y up from the ground (negative = up)
	const local = (x: number, y: number) => ({ x: (x - 512) * 0.5, y: (y - 1456) * 0.5 });
	const BOLTS: { x: number; y: number }[] = [];
	// when each effect runs, in seconds from the start of the move
	const AURA: Record<string, [number, number]> = { shock: [0.05, 0.86], jolt: [0.05, 0.52] };
	const SMOKE: Record<string, number> = { shock: 0.9, jolt: 0.55, sigh: 0.3, stretch: 2.4, sneeze: 1.12 };
	const SPARKS: Record<string, number[]> = {};
	// Seated in the tomb: the whole figure a little darker and warmer than its art (it was brighter and cooler
	// than the torch-lit plate), breathing with the right-hand torch's flame. Slot colours shade it toward the floor
	// (design/grade_mummy_cat.py).
	const GRADE = { r: 0.94, g: 0.87, b: 0.77 }, TORCH_SEED = 1787 / 130;

	onMount(() => {
		const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, Texture>;
		const cut = (atlas: Texture | undefined, n: number, cols: number, w: number, h: number) =>
			atlas ? Array.from({ length: n }, (_, i) => new Texture({ source: atlas.source, frame: new Rectangle((i % cols) * w, Math.floor(i / cols) * h, w, h) })) : [];
		const aura = cut(assets.mummyAura, 24, 6, 256, 384), smoke = cut(assets.mummySmoke, 20, 5, 192, 192);
		const strikeCore = cut(assets.winFxStrikeCore, 18, 6, 256, 256), strikeGlow = cut(assets.winFxStrikeGlow, 18, 6, 256, 256);
		const root = new PixiContainer(); root.label = 'mummy character fx';
		parent.addToParent(root);
		const auraSprite = new PixiSprite(); auraSprite.blendMode = 'add'; auraSprite.tint = 0xc8ffe0; auraSprite.visible = false;
		const smokeSprite = new PixiSprite(); smokeSprite.anchor.set(0.5); smokeSprite.visible = false;
		const sparks = BOLTS.map(() => { const g = new PixiSprite(), c = new PixiSprite(); g.anchor.set(0.5); c.anchor.set(0.5); g.blendMode = 'add'; g.tint = 0x4ff0c8; g.visible = c.visible = false; return [g, c] as const; });
		root.addChild(smokeSprite, auraSprite, ...sparks.flat());

		// where the chest and head stand in the drawn pose; effects follow how far the bones have moved from there
		const Skeleton = spine.skeleton.constructor as unknown as new (data: typeof spine.skeleton.data) => typeof spine.skeleton;
		const rest = new Skeleton(spine.skeleton.data); rest.setToSetupPose(); rest.updateWorldTransform(0 as never);
		const offset = (bone: string) => {
			const now = spine.skeleton.findBone(bone), home = rest.findBone(bone);
			return now && home ? { x: now.worldX - home.worldX, y: now.worldY - home.worldY } : { x: 0, y: 0 };
		};

		let move = '', startedAt = performance.now(), smokeAt = -1;
		const color = spine.skeleton.color;
		const body = spine as unknown as PixiContainer;
		const update = () => {
			root.position.copyFrom(body.position); root.scale.copyFrom(body.scale); root.rotation = body.rotation;
			root.zIndex = body.zIndex; root.visible = body.visible;
			const name = animationName, now = performance.now();
			if (name !== move) { move = name; startedAt = now; }
			const t = (now - startedAt) / 1000;
			// aura + charge flicker
			const window = AURA[move], on = !!window && t >= window[0] && t <= window[1] && aura.length > 0;
			auraSprite.visible = on;
			if (on) {
				const chest = offset('chest'), frame = Math.floor(t * 24) % aura.length;
				auraSprite.texture = aura[frame];
				const corner = local(0, 0); auraSprite.position.set(corner.x + chest.x, corner.y + chest.y); auraSprite.width = 512; auraSprite.height = 768;
				auraSprite.alpha = Math.min(1, (t - window[0]) / 0.06, (window[1] - t) / 0.08);
				const flicker = Math.floor(t * 30) % 2 === 0;
				color.r = GRADE.r * (flicker ? 0.8 : 1); color.g = GRADE.g; color.b = GRADE.b * (flicker ? 0.86 : 1);
			} else {
				const torch = 1 + 0.045 * fireEnergy(now, TORCH_SEED);
				color.r = GRADE.r * torch; color.g = GRADE.g * torch; color.b = GRADE.b * (1 + 0.02 * fireEnergy(now, TORCH_SEED));
			}
			// the feet, for the contact shadow
			const fl = offset('footL'), fr = offset('footR');
			mascotGround.dx = (fl.x + fr.x) / 2; mascotGround.lift = Math.max(0, -Math.max(fl.y, fr.y)); mascotGround.live = body.visible;
			// smoke once, as the current lets go
			const smokeStart = SMOKE[move];
			if (smokeStart !== undefined && t >= smokeStart && smokeAt < startedAt) smokeAt = now;
			const sf = smokeAt < 0 ? -1 : Math.floor(((now - smokeAt) / 1000) * 24);
			smokeSprite.visible = sf >= 0 && sf < smoke.length;
			if (smokeSprite.visible) {
				const head = offset('head'), top = local(512, 170 - 140.8);
				smokeSprite.texture = smoke[sf]; smokeSprite.position.set(top.x + head.x, top.y + head.y);
				smokeSprite.width = smokeSprite.height = 204.8; smokeSprite.alpha = 0.92 * Math.min(1, (smoke.length - sf) / 5);
			}
			// sparks off the neck bolts on the beats of the big moves
			const beats = SPARKS[move] ?? [];
			const loopLength = move === 'anticipate' || move === 'dance2' ? 1.6 : Infinity;
			const local_t = Number.isFinite(loopLength) ? t % loopLength : t;
			let spark = -1;
			for (const beat of beats) { const f = Math.floor((local_t - beat) * 30); if (f >= 0 && f < strikeCore.length) spark = f; }
			const head = offset('head');
			sparks.forEach(([g, c], i) => {
				g.visible = c.visible = spark >= 0 && strikeCore.length > 0;
				if (!g.visible) return;
				g.texture = strikeGlow[spark]; c.texture = strikeCore[spark];
				const p = BOLTS[i]; g.position.set(p.x + head.x, p.y + head.y); c.position.copyFrom(g.position);
				g.setSize(130); c.setSize(130);
			});
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => {
			ticker.remove(update); color.r = color.g = color.b = 1; mascotGround.live = false;
			for (const list of [aura, smoke, strikeCore, strikeGlow]) for (const texture of list) texture.destroy(false);
			root.destroy({ children: true });
		};
	});
</script>
