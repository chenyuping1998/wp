<script lang="ts" module>
	import type { Texture } from 'pixi.js';
	import type { SkeletonData } from '../vendor/spine-core-4.3.13/index.js';
	import { CastSpine43, measureClip, readCastData, type CastRig } from '../game/castSpine43';
	import type { CastWarps } from '../game/castWarp';
	import { BIG_ANCHOR, BIG_DRAWINGS, BIG_UNITS_PER_PX, DRAWN_MOVES, type DrawnMove } from '../game/castBigWin';

	export type CastWho = 'dj' | 'host';
	/** Skeleton-unit extents a placement needs (y UP, feet on 0, board on the left). */
	export type CastMeasure = {
		/** crown at rest */
		height: number;
		/** furthest reach toward the board (left) and away from it, over every clip this game plays */
		left: number;
		right: number;
		/** highest point of any clip */
		jump: number;
		/** the same reach toward / away from the board over every clip but the point (`gaze`): the body's own width.
		 *  The placement sizes the figure by this and steps him back for the point (Mascot.svelte). */
		bodyLeft: number;
		bodyRight: number;
	};
	export type CastLoaded = { rig: CastRig; data: SkeletonData; measure: CastMeasure };

	// The rigs and their packed drawings: design/cast_v2/build_game_cast.py.
	const RIG_URL: Record<CastWho, string> = {
		dj: new URL('../../assets/castSpine43/dj/cast.json', import.meta.url).href,
		host: new URL('../../assets/castSpine43/host/cast.json', import.meta.url).href,
	};
	// the drawn sheets' in-between warps (game/castWarp.ts): design/人物逐格_20261209/warp_table.py
	const WARP_URL: Record<CastWho, string> = {
		dj: new URL('../../assets/castSpine43/dj/warp.json', import.meta.url).href,
		host: new URL('../../assets/castSpine43/host/warp.json', import.meta.url).href,
	};
	const warps = new Map<CastWho, Promise<CastWarps | null>>();
	/** once per figure; a failed request only loses the in-betweens (the drawings cut) */
	const loadWarps = (who: CastWho) => {
		let pending = warps.get(who);
		if (!pending) {
			pending = fetch(WARP_URL[who])
				.then((response) => (response.ok ? (response.json() as Promise<CastWarps>) : null))
				.catch(() => null);
			warps.set(who, pending);
		}
		return pending;
	};
	export const CAST_PREFIX: Record<CastWho, string> = { dj: 'ss43dj_', host: 'ss43host_' };
	/** the hand-drawn big win sheet of each figure (game/castBigWin.ts) */
	export const CAST_BIG_SHEET: Record<CastWho, string> = { dj: 'ssCastBigDJ', host: 'ssCastBigHost' };
	/** the sheet's drawings, or null until it is loaded */
	export const castBigFrames = (assets: Record<string, unknown> | undefined, who: CastWho) => {
		const frames = assets?.[CAST_BIG_SHEET[who]];
		return Array.isArray(frames) && frames.length === BIG_DRAWINGS ? (frames as Texture[]) : null;
	};
	/** the hand-drawn moves' sheets (castBigWin.ts MOVE_STEPS, design/人物逐格_20261209) */
	export const CAST_MOVE_SHEET: Record<CastWho, Record<DrawnMove, string>> = {
		dj: { pump: 'ssCastPumpDJ', trigger: 'ssCastTriggerDJ', collect: 'ssCastCollectDJ' },
		host: { pump: 'ssCastPumpHost', trigger: 'ssCastTriggerHost', collect: 'ssCastCollectHost' },
	};
	export const castMoveFrames = (assets: Record<string, unknown> | undefined, who: CastWho, move: DrawnMove) => {
		const frames = assets?.[CAST_MOVE_SHEET[who][move]];
		return Array.isArray(frames) && frames.length === BIG_DRAWINGS ? (frames as Texture[]) : null;
	};
	/** the drawings' reach in skeleton units (y up, board on the left), to merge into CastMeasure */
	export const castBigReach = (frames: Texture[], who: CastWho) => {
		const k = BIG_UNITS_PER_PX[who], a = BIG_ANCHOR[who];
		let left = 0, right = 0, top = 0;
		for (const frame of frames) {
			const anchor = frame.defaultAnchor ?? { x: 0.5, y: 1 };
			left = Math.max(left, frame.frame.width * anchor.x * k - a.x);
			right = Math.max(right, frame.frame.width * (1 - anchor.x) * k + a.x);
			top = Math.max(top, frame.frame.height * anchor.y * k + a.y);
		}
		return { left, right, top };
	};
	export const CAST_CLIPS = ['idle', 'idle_fidget', 'gaze', 'react_small', 'gaze_dud', 'win_big', 'win_big_loop', 'win_big_end', 'ready', 'ready_up'];

	const loads = new Map<CastWho, Promise<CastLoaded>>();
	/** The rig, parsed and measured once per figure for the whole session. */
	export const loadCast = (who: CastWho) => {
		let pending = loads.get(who);
		if (!pending) {
			pending = fetch(RIG_URL[who])
				.then((response) => {
					if (!response.ok) throw new Error(`Unable to load the ${who} cast rig: ${response.status}`);
					return response.json() as Promise<CastRig>;
				})
				.then((rig) => {
					const data = readCastData(rig);
					const boxes = new Map(CAST_CLIPS.map((clip) => [clip, measureClip(data, clip)]));
					const all = [...boxes.values()];
					const measure: CastMeasure = {
						height: boxes.get('idle')!.maxY,
						left: Math.max(...all.map((b) => -b.minX)),
						right: Math.max(...all.map((b) => b.maxX)),
						jump: Math.max(...all.map((b) => b.maxY)),
						bodyLeft: Math.max(...CAST_CLIPS.filter((c) => c !== 'gaze').map((c) => -boxes.get(c)!.minX)),
						bodyRight: Math.max(...CAST_CLIPS.filter((c) => c !== 'gaze').map((c) => boxes.get(c)!.maxX)),
					};
					return { rig, data, measure };
				});
			loads.set(who, pending);
		}
		return pending;
	};
</script>

<script lang="ts">
	import { getContextApp, getContextParent } from 'pixi-svelte';

	type Props = {
		who: CastWho;
		/** the point between the feet, in the parent container */
		x: number;
		y: number;
		scale: number;
		alpha?: number;
		/** the live figure once its rig and drawings are in, for reactions */
		onready?: (figure: CastSpine43) => void;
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
		const tick = () => mounted?.update(performance.now());
		void loadCast(who).then(({ rig, data }) => {
			if (disposed) return;
			mounted = new CastSpine43(rig, data, texture, `ss-cast-${who}`);
			// behind the shout and anything else drawn in the same container
			mounted.view.zIndex = -1;
			parent.parent.addChild(mounted.view);
			parent.parent.sortChildren();
			app.stateApp.pixiApplication?.ticker.add(tick);
			mounted.update(performance.now());
			figure = mounted;
			const live = mounted;
			void loadWarps(who).then((table) => live.useWarps(table));
			props.onready?.(mounted);
		});
		return () => {
			disposed = true;
			app.stateApp.pixiApplication?.ticker.remove(tick);
			mounted?.destroy();
			figure = null;
		};
	});

	// the hand-drawn big win, as soon as both the figure and its sheet are in
	const bigFrames = $derived(castBigFrames(app.stateApp.loadedAssets as Record<string, unknown> | undefined, props.who));
	$effect(() => {
		if (figure && bigFrames) figure.useBigWin(bigFrames, props.who);
	});
	// the hand-drawn moves (pump / trigger / collect), each as soon as its sheet is in
	$effect(() => {
		if (!figure) return;
		const assets = app.stateApp.loadedAssets as Record<string, unknown> | undefined;
		for (const move of DRAWN_MOVES) figure.useDrawn(move, castMoveFrames(assets, props.who, move), props.who);
	});

	$effect(() => {
		if (!figure) return;
		figure.view.position.set(props.x, props.y);
		figure.view.scale.set(props.scale);
		figure.view.alpha = props.alpha ?? 1;
	});
</script>
