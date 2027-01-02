<script lang="ts">
	// The shoulder caps (design/apply_shoulder_caps.mjs) fill the seam that opens when an arm is raised. At rest
	// they are not needed and, being a little wider than the arm's root, would show as a bump on the shoulder line,
	// so each one fades in only as its arm lifts away from the drawn pose: 0 below 15 degrees, full by 45.
	import { onMount } from 'svelte';
	import { getContextApp, getContextSpine } from 'pixi-svelte';

	const app = getContextApp(), spine = getContextSpine();
	onMount(() => {
		const sk = spine.skeleton;
		const Skeleton = sk.constructor as unknown as new (data: typeof sk.data) => typeof sk;
		const rest = new Skeleton(sk.data); rest.setToSetupPose(); rest.updateWorldTransform(0 as never);
		const pairs = (['l', 'r'] as const).map((side) => ({
			slot: sk.findSlot(`shoulder_cap_${side}`),
			arm: sk.findBone(side === 'l' ? 'upperArmL' : 'upperArmR'),
			home: rest.findBone(side === 'l' ? 'upperArmL' : 'upperArmR'),
		})).filter((p) => p.slot && p.arm && p.home);
		if (!pairs.length) return;
		const update = () => {
			for (const { slot, arm, home } of pairs) {
				let d = Math.abs(arm!.getWorldRotationX() - home!.getWorldRotationX()) % 360;
				if (d > 180) d = 360 - d;
				const u = Math.max(0, Math.min(1, (d - 15) / 30));
				slot!.color.a = u * u * (3 - 2 * u);
			}
		};
		update();
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update, undefined, -5);
		return () => ticker.remove(update);
	});
</script>
