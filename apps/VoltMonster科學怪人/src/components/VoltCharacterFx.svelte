<script lang="ts">
	// What the Spine rig cannot do by itself, rendered in Blender and laid over the monster
	// (wp/tools/blender-fx/render_char.py; canvas measurements in tools/blender-fx/acts/volt_char.json):
	//   aura    lightning crawling over his body and arcing between his neck bolts while he is shocked
	//   smoke   three puffs off his head when the current lets go
	//   sparks  the neck bolts spit sparks on his big moments (the win line's own strike, wp/tools/winline-fx)
	//   charge  the whole figure flickers toward the colour of the current
	// Mounted inside the SpineProvider, which adds it NEXT TO the Spine object, not into it: so every frame the
	// layer copies the Spine object's transform and sits right above it. With yDown the bones' world positions
	// are in that local space, so each effect rides the bone it belongs to (the aura the chest, the smoke and
	// sparks the head). The aura covers the head, torso and legs only: the arms swing far
	// out in these moves and a painted-on bolt would be left hanging in the air.
	import { onMount } from 'svelte';
	import { getContextApp, getContextSpine, getContextParent } from 'pixi-svelte';
	import { Container as PixiContainer, Rectangle, Sprite as PixiSprite, Texture } from 'pixi.js';
	import { sceneLight } from '../game/sceneLight';
	import { mascotGround } from '../game/mascotGround';
	// Seated in the lab (review: blend the character with the background): a little darker and cooler than his art,
	// which was brighter and warmer than the stormy plate, and lit up by the same lightning as the room.
	const GRADE = { r: 0.8, g: 0.87, b: 0.95 };

	const { animationName }: { animationName: string } = $props();
	const app = getContextApp(), spine = getContextSpine(), parent = getContextParent();

	// delivery canvas (1024 x 1536, ground at 512,1515) -> rig space: half size, y up from the ground (negative = up)
	const local = (x: number, y: number) => ({ x: (x - 512) * 0.5, y: (y - 1515) * 0.5 });
	const BOLTS = [local(352, 345), local(672, 345)];
	// when each effect runs, in seconds from the start of the move
	const AURA: Record<string, [number, number]> = { shock: [0.05, 0.86], jolt: [0.05, 0.52] };
	const SMOKE: Record<string, number> = { shock: 0.9, jolt: 0.55, sigh: 0.3, sneeze: 1.12 };
	const SPARKS: Record<string, number[]> = { fistPump: [0.34], flex: [0.36, 0.78], cheer: [0.3], clap: [0.37, 0.97], dance2: [0.1, 0.9], laugh: [0.4], anticipate: [0.5, 1.3], taDa: [0.36], airGuitar: [0.38, 0.78, 1.18, 1.58], stomp: [0.37, 0.77, 1.17, 1.57], pointUp: [0.28], jazzHands: [0.3, 0.7, 1.1], startle: [0.08], robot: [0.25, 0.7, 1.15], bellyLaugh: [0.4] };

	onMount(() => {
		const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, Texture>;
		const cut = (atlas: Texture | undefined, n: number, cols: number, w: number, h: number) =>
			atlas ? Array.from({ length: n }, (_, i) => new Texture({ source: atlas.source, frame: new Rectangle((i % cols) * w, Math.floor(i / cols) * h, w, h) })) : [];
		const aura = cut(assets.voltAura, 24, 6, 256, 384), smoke = cut(assets.voltSmoke, 20, 5, 192, 192);
		const strikeCore = cut(assets.winFxStrikeCore, 18, 6, 256, 256), strikeGlow = cut(assets.winFxStrikeGlow, 18, 6, 256, 256);
		const root = new PixiContainer(); root.label = 'volt character fx';
		parent.addToParent(root);
		const auraSprite = new PixiSprite(); auraSprite.blendMode = 'add'; auraSprite.visible = false;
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
				auraSprite.position.set(-256 + chest.x, -757.5 + chest.y); auraSprite.width = 512; auraSprite.height = 768;
				auraSprite.alpha = Math.min(1, (t - window[0]) / 0.06, (window[1] - t) / 0.08);
				const flicker = Math.floor(t * 30) % 2 === 0;
				color.r = GRADE.r * (flicker ? 0.72 : 1); color.g = GRADE.g; color.b = GRADE.b * (flicker ? 0.95 : 1);
			} else {
				const f = sceneLight.flash;
				color.r = GRADE.r + (1 - GRADE.r) * 0.75 * f; color.g = GRADE.g + (1 - GRADE.g) * 0.9 * f; color.b = Math.min(1, GRADE.b + 0.1 * f);
			}
			const fl = offset('footL'), fr = offset('footR');
			mascotGround.dx = (fl.x + fr.x) / 2; mascotGround.lift = Math.max(0, -Math.max(fl.y, fr.y)); mascotGround.live = body.visible;
			// smoke once, as the current lets go
			const smokeStart = SMOKE[move];
			if (smokeStart !== undefined && t >= smokeStart && smokeAt < startedAt) smokeAt = now;
			const sf = smokeAt < 0 ? -1 : Math.floor(((now - smokeAt) / 1000) * 24);
			smokeSprite.visible = sf >= 0 && sf < smoke.length;
			if (smokeSprite.visible) {
				const head = offset('head'), top = local(512, 105 - 140.8);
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
