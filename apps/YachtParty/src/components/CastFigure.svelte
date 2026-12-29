<script lang="ts" module>
	import type { Texture } from 'pixi.js';
	import type { SkeletonData } from '../vendor/spine-core-4.3.13/index.js';
	import { CastSpine43, readCastData, type CastRig } from '../game/castSpine43';
	import { castSpineOn, type CastWho } from '../game/castSet';

	export type { CastWho };
	export type CastLoaded = { rig: CastRig; data: SkeletonData };

	// The rigs and their packed drawings: design/build_game_cast.py. Their reach is
	// measured offline (design/measure_cast.mjs -> game/castMeasure.ts) so the stage
	// can place them before they load.
	const RIG_URL: Record<CastWho, string> = {
		host: new URL('../../assets/castSpine43/host/cast.json', import.meta.url).href,
		captain: new URL('../../assets/castSpine43/captain/cast.json', import.meta.url).href,
	};
	const CAST_PREFIX: Record<CastWho, string> = { host: 'yp43host_', captain: 'yp43captain_' };
	// 12-29: the figures whose rig plays every move (castSet.ts; design/build_cast_spine.py)
	const SPINE_URL: Partial<Record<CastWho, string>> = {
		host: new URL('../../assets/castSpine/host/cast.json', import.meta.url).href,
		captain: new URL('../../assets/castSpine/captain/cast.json', import.meta.url).href,
	};
	const SPINE_PREFIX: Record<CastWho, string> = { host: 'ypshost_', captain: 'ypscaptain_' };
	const rigUrl = (who: CastWho) => (castSpineOn(who) && SPINE_URL[who]) || RIG_URL[who];
	const prefixOf = (who: CastWho) => (castSpineOn(who) ? SPINE_PREFIX : CAST_PREFIX)[who];

	const loads = new Map<CastWho, Promise<CastLoaded>>();
	/** The rig, parsed once per figure for the whole session. */
	export const loadCast = (who: CastWho) => {
		let pending = loads.get(who);
		if (!pending) {
			pending = fetch(rigUrl(who))
				.then((response) => {
					if (!response.ok) throw new Error(`Unable to load the ${who} cast rig: ${response.status}`);
					return response.json() as Promise<CastRig>;
				})
				.then((rig) => ({ rig, data: readCastData(rig) }));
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
		if (!assets?.[`${prefixOf(props.who)}torso`]) return null;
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
			.then(({ rig, data }) => {
				if (disposed) return;
				mounted = new CastSpine43(rig, data, texture, props.label ?? `tt-cast-${who}`, who);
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
