<script lang="ts" module>
	import type { Texture } from 'pixi.js';
	import type { SkeletonData } from '../vendor/spine-core-4.3.13/index.js';
	import { CastSpine43, readCastData, type CastRig } from '../game/castSpine43';
	import type { LiveData } from '../game/castLive';

	export type CastWho = 'miner' | 'teller';
	export type CastLoaded = { rig: CastRig; data: SkeletonData; live: LiveData };

	// The rigs and their packed drawings: design/build_game_cast.py. Their reach is
	// measured offline (design/measure_cast.mjs -> game/castMeasure.ts) so the stage
	// can place them before they load.
	const RIG_URL: Record<CastWho, string> = {
		miner: new URL('../../assets/castSpine43/miner/cast.json', import.meta.url).href,
		teller: new URL('../../assets/castSpine43/teller/cast.json', import.meta.url).href,
	};
	// the drawn moves' pieces, meshes and joints (castLive.ts); their atlas pages are assets (ttLive_*)
	const LIVE_URL: Record<CastWho, string> = {
		miner: new URL('../../assets/castLive/miner/live.json', import.meta.url).href,
		teller: new URL('../../assets/castLive/teller/live.json', import.meta.url).href,
	};
	const json = <T,>(url: string, who: CastWho) =>
		fetch(url).then((response) => {
			if (!response.ok) throw new Error(`Unable to load the ${who} cast rig: ${response.status}`);
			return response.json() as Promise<T>;
		});
	export const CAST_PREFIX: Record<CastWho, string> = { miner: 'tt43miner_', teller: 'tt43teller_' };

	const loads = new Map<CastWho, Promise<CastLoaded>>();
	/** The rig, parsed once per figure for the whole session. */
	export const loadCast = (who: CastWho) => {
		let pending = loads.get(who);
		if (!pending) {
			pending = Promise.all([json<CastRig>(RIG_URL[who], who), json<LiveData>(LIVE_URL[who], who)]).then(([rig, live]) => ({ rig, data: readCastData(rig), live }));
			// a failed fetch may be retried by the next mount
			pending.catch(() => loads.delete(who));
			loads.set(who, pending);
		}
		return pending;
	};
</script>

<script lang="ts">
	import { getContextApp, getContextParent } from 'pixi-svelte';

	type Props = {
		who: CastWho;
        label?: string;
		/** the skeleton origin (between the feet), in the parent container */
		x: number;
		y: number;
		scale: number;
		/** the live figure once its rig and drawings are in, null when it goes */
		onready?: (figure: CastSpine43 | null) => void;
		/** every frame after the figure has posed (the effects that ride on it) */
		ontick?: (figure: CastSpine43) => void;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	const textures = $derived.by(() => {
		const assets = app.stateApp.loadedAssets as Record<string, unknown> | undefined;
		if (!assets?.[`${CAST_PREFIX[props.who]}torso`]) return null;
		return (name: string) => assets[name] as Texture | undefined;
	});

	let figure = $state<CastSpine43 | null>(null);

	// Re-mounts when the figure changes; the drawings are shared, the meshes are not.
	$effect(() => {
		const who = props.who;
		const texture = textures;
		if (!texture) return;
		let disposed = false;
		let mounted: CastSpine43 | null = null;
		const tick = () => {
			if (!mounted) return;
			mounted.update(performance.now());
			props.ontick?.(mounted);
		};
		void loadCast(who)
			.then(({ rig, data, live }) => {
				if (disposed) return;
				mounted = new CastSpine43(rig, data, texture, props.label ?? `tt-cast-${who}`, who, live);
				// behind anything else drawn in the same container (the fuse's sparkle)
				mounted.view.zIndex = -1;
				parent.parent.addChild(mounted.view);
				parent.parent.sortChildren();
				app.stateApp.pixiApplication?.ticker.add(tick);
				mounted.update(performance.now());
				figure = mounted;
				props.onready?.(mounted);
			})
			.catch((error) => console.error(error));
		return () => {
			disposed = true;
			app.stateApp.pixiApplication?.ticker.remove(tick);
			mounted?.destroy();
			figure = null;
			props.onready?.(null);
		};
	});

	$effect(() => {
		if (!figure) return;
		figure.view.position.set(props.x, props.y);
		figure.view.scale.set(props.scale);
	});
</script>
