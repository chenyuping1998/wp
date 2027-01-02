<script lang="ts">
	// She says it: her mouth follows the recording and her head goes with the words. Mounted inside her SpineProvider.
	// Works on top of whatever clip is playing: castFaces.ts parts the lips of the face that is on, the head turn is added
	// after the clip has posed her.
	import { onMount } from 'svelte';
	import { getContextSpine } from 'pixi-svelte';
	import { mouthAt } from '../game/speech';
	import type { Talk } from '../game/castFaces';

	const props: { /** head turn, degrees at full voice */ lively?: number; talk?: Talk } = $props();
	const spine = getContextSpine();
	const head = spine.skeleton.findBone('head');

	onMount(() => {
		if (!head) return;
		let last = performance.now(), mouth = 0, wide = 0, voice = 0, here = 0, sway = 0;
		// a clip that does not key the head leaves last frame's value standing, with our turn still in it: take that out first
		const posed = { rotation: head.rotation, y: head.y }, wrote = { rotation: NaN, y: NaN };
		const clean = () => {
			for (const key of ['rotation', 'y'] as const) {
				if (head[key] === wrote[key]) head[key] = posed[key];
				else posed[key] = head[key];
				wrote[key] = NaN;
			}
		};
		const before = spine.beforeUpdateWorldTransforms;
		spine.beforeUpdateWorldTransforms = (object) => {
			before?.(object);
			const now = performance.now(), dt = Math.min(0.1, (now - last) / 1000), say = mouthAt(now);
			last = now;
			const toward = (from: number, to: number, seconds: number) => from + (to - from) * (1 - Math.exp(-dt / seconds));
			mouth = toward(mouth, say.open, say.open > mouth ? 0.018 : 0.034);
			wide = toward(wide, say.wide, 0.05);
			voice = toward(voice, say.open, 0.11);
			here = toward(here, say.talking ? 1 : 0, 0.22);
			sway += dt;
			if (props.talk) { props.talk.open = mouth; props.talk.wide = wide; }
			clean();
			if (here < 0.004) return;
			// the stressed words lift the chin; between them the head drifts a little to the side she leans on
			const lively = props.lively ?? 1;
			head.rotation += here * lively * (3.4 * (voice - 0.32) + 1.1 * Math.sin(sway * 2.3));
			head.y += here * lively * 2.2 * (voice - 0.3);
			wrote.rotation = head.rotation;
			wrote.y = head.y;
		};
		return () => {
			spine.beforeUpdateWorldTransforms = before;
			clean();
			if (props.talk) props.talk.open = 0;
		};
	});
</script>
