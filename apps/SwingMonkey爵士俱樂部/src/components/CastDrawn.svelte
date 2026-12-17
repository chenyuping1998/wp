<script lang="ts">
	/**
	 * The bandleader's big reactions, hand-drawn (2026-12-05, "…人物也是"),
	 * Tunnel Teller's castDrawn: the rig keeps running its clip on track 0 (the
	 * timing, the complete that sends him back to idle, the mixes), and while
	 * that clip has drawings (game/castDrawnData.json, written by
	 * design/逐格_20261205/process_cast.py) the rig is not rendered and the
	 * drawing for the clip's track time is shown in its place, in rig units on
	 * the rig's own origin and scale. The first and last drawings are the rig's
	 * rest pose rendered, so both hand-overs are the same picture.
	 *
	 * Inside the SpineProvider (it reads the skeleton); its sprite sits beside
	 * the skeleton in the same parent, so the ink shadow catches it too.
	 */
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent, getContextSpine } from 'pixi-svelte';
	import { Container, Rectangle, Sprite, Texture } from 'pixi.js';
	import data from '../game/castDrawnData.json';

	type Clip = { key: string; x: number; y: number; w: number; h: number; cols: number; scale: number; holds: number[] };
	const CLIPS = data.clips as Record<string, Clip>;

	const app = getContextApp();
	const parent = getContextParent();
	const spine = getContextSpine();

	onMount(() => {
		const assets = app.stateApp.loadedAssets ?? {};
		const restTex = assets[data.restKey] as Texture | undefined;
		if (!restTex) return;
		const cels: Record<string, Texture[]> = {};
		for (const [name, clip] of Object.entries(CLIPS)) {
			const atlas = assets[clip.key] as Texture | undefined;
			if (!atlas) continue;
			cels[name] = Array.from({ length: clip.holds.length - 2 }, (_, i) => new Texture({
				source: atlas.source,
				frame: new Rectangle((i % clip.cols) * clip.w, Math.floor(i / clip.cols) * clip.h, clip.w, clip.h),
			}));
		}

		const holder = new Container({ label: 'castDrawn', eventMode: 'none' });
		const sprite = new Sprite(restTex);
		holder.addChild(sprite);
		holder.visible = false;
		parent.addToParent(holder);

		let shown = '';
		const update = () => {
			const track = spine.state.tracks[0];
			const name = track?.animation?.name ?? '';
			const clip = CLIPS[name];
			// out of anything but the idle, the mix is the rig's: draw once it has landed
			const from = track?.mixingFrom?.animation?.name;
			const mixing = !!from && from !== 'jazzIdle' && !CLIPS[from] && track!.mixTime < track!.mixDuration;
			const drawn = !!clip && !!cels[name] && !mixing;
			spine.renderable = !drawn;
			holder.visible = drawn;
			if (!drawn) {
				shown = '';
				return;
			}
			holder.position.copyFrom(spine.position);
			holder.scale.copyFrom(spine.scale);
			let left = track!.trackTime;
			let d = clip.holds.length - 1;
			for (let i = 0; i < clip.holds.length; i++) {
				if (left < clip.holds[i]) { d = i; break; }
				left -= clip.holds[i];
			}
			const rest = d === 0 || d === clip.holds.length - 1;
			const id = rest ? 'rest' : `${name}${d}`;
			if (id === shown) return;
			shown = id;
			if (rest) {
				sprite.texture = restTex;
				sprite.position.set(data.rest.x, data.rest.y);
				sprite.scale.set(data.rest.scale);
			} else {
				sprite.texture = cels[name][d - 1];
				sprite.position.set(clip.x, clip.y);
				sprite.scale.set(clip.scale);
			}
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => {
			ticker.remove(update);
			spine.renderable = true;
			holder.destroy({ children: true });
			for (const list of Object.values(cels)) for (const t of list) t.destroy(false);
		};
	});
</script>
