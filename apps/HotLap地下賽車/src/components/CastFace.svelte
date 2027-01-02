<script lang="ts">
	// Her expressions: the animations name them, FaceMotion moves the features from one to the next.
	import { onMount } from 'svelte';
	import { getContextApp, getContextSpine } from 'pixi-svelte';
	import { garage, spring } from '../game/garageMotion.svelte';
	import { prepareDriverFrame, type ThrowPlan } from '../game/driverMotion';
	import { FaceMotion } from '../game/castFaces';
	import type { HostessId } from '../game/hostessPlay.svelte';

	const props: { hostess: HostessId; originX: number; scale: number; plan?: ThrowPlan; externalClock?: boolean } = $props();
	const app = getContextApp();
	const spine = getContextSpine();

	onMount(() => {
		const before = spine.beforeUpdateWorldTransforms;
		const face = new FaceMotion(spine.skeleton as never, props.hostess, props.originX, props.scale);
		// These bones have a keyed rotation on every clip. Add the gust after
		// the animation has set the pose and before the mesh is skinned.
		const locks = (props.hostess === 'roxy' ? ['h1','h2','h3'] : ['p1','p2','p3','fold','hem'])
			.map(name => spine.skeleton.findBone(name));
		const throwDrag = props.hostess === 'roxy' ? [-1.5,-3.2,-5.2] : [1.4,3.3,5.4,-3.7,-6.1];
		const reduced = matchMedia('(prefers-reduced-motion: reduce)');
		const degrees = [2.1,4.7,6.8,6.3,9.6];
		const delay = [120,180,245,155,230];
		const ticker = app.stateApp.pixiApplication!.ticker;
		let now = performance.now(), dt = 0;
		const tick = () => {
			const time = performance.now();
			dt = Math.max(0, Math.min(.05, (time-now)/1000));
			now = time;
		};
		// Only the board driver uses the game ticker. The feature entry
		// already samples the same rig explicitly from its own timeline.
		const advance = () => {
			tick();
			const track = spine.state.tracks[0];
			if (!track || !dt || document.hidden) return;
			prepareDriverFrame(track, dt, now, props.plan);
			spine.update(dt);
		};
		if (!props.externalClock) ticker.add(advance, undefined, 25);
		spine.beforeUpdateWorldTransforms = (object) => {
			before?.(object);
			if (props.externalClock) tick();
			const track = spine.state.tracks[0];
			const age = track?.animation?.name === 'cast' ? track.trackTime*1000 : -1;
			const focus = age >= 0 ? (age < 540 ? 1 : .36) :
				now-garage.start < 940 ? .78 : .36*Math.max(0, Math.cos((now/930)+(props.hostess==='jade'?2:0)))**6;
			face.update(dt*(track?.timeScale ?? 1), reduced.matches ? 0 : focus);
			if (!document.hidden && !reduced.matches && (now - garage.start < 1250 || age >= 0)) {
				locks.forEach((bone,i) => {
					if (!bone) return;
					// Let the roots catch up first, then let the ends settle before
					// the return to idle. The keyed rotations reset every frame.
					const t = age - delay[i] * .54;
					const drag = spring((t-275)*1.45) - .36*spring(t*2.2);
					bone.rotation += degrees[i]*spring(now-garage.start-delay[i]) + throwDrag[i]*drag;
				});
			}
		};
		return () => {
			ticker.remove(advance);
			spine.beforeUpdateWorldTransforms = before;
		};
	});
</script>
