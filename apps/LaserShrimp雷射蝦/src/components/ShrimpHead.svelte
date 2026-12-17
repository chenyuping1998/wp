<script lang="ts">
	import { MeshPlane, Rectangle, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Spring } from 'svelte/motion';
	import { ease, lerp } from '../game/motion';
	import { CAPTAIN, rig } from '../game/shrimpRig.svelte';

	const app = getContextApp();
	const { parent } = getContextParent();
	const recoil = new Spring(0, { stiffness: .15, damping: .51 });
	let crown = $state.raw<{ mesh: MeshPlane; pins: Float32Array }>();

	$effect(() => {
		const captain = app.stateApp.loadedAssets?.captain as Texture | undefined;
		if (!captain) return;
		const texture = new Texture({ source: captain.source, frame: new Rectangle(0, 0, CAPTAIN.width, 510) });
		const mesh = new MeshPlane({ texture, verticesX: 41, verticesY: 21, label: 'Shrimp crown' });
		const geometry = mesh.geometry;
		const positions = geometry.positions;
		// Each detail moves in one image. Keep the face and collar anchored so
		// the outline stays continuous when the hat and fins sway.
		const pins = new Float32Array(positions.length / 2 * 5);
		for (let i = 0; i < positions.length / 2; i++) {
			const x = positions[i * 2];
			const y = positions[i * 2 + 1];
			const eye = ease((x - 525) / 62) * ease((y - 93) / 36);
			const brim = 1 - ease((x - 367) / 79);
			const cap = (1 - ease((x - 545) / 145)) * (1 - eye)
				* (1 - ease((y - 235 - brim * 76) / 94));
			const fin = ease((x - 307) / 56) * (1 - ease((x - 400) / 170))
				* ease((y - 224) / 91) * (1 - ease((y - 402) / 65));
			const feelerDepth = lerp(61, 198, ease((x - 830) / 140));
			const feeler = ease((x - 647) / 215) * (1 - ease((y - feelerDepth) / 31));
			pins.set([x, y, cap, fin, feeler], i * 5);
		}
		parent.addChild(mesh);
		crown = { mesh, pins };
		return () => {
			if (!mesh.destroyed) mesh.destroy();
			texture.destroy();
			geometry.destroy(true);
		};
	});

	$effect(() => {
		recoil.target = rig.recoil[0] + rig.recoil[1];
	});

	$effect(() => {
		if (!crown) return;
		const { mesh, pins } = crown;
		const positions = mesh.geometry.getBuffer('aPosition');
		const phase = rig.breathe * 2 * Math.PI;
		const kick = recoil.current;
		const rise = rig.air;
		const tilt = .087 * Math.sin(phase - .44) + .042 * rig.brace - .068 * kick - .045 * rise;
		const finSway = 17 * Math.sin(phase - 1.07) + 18 * kick - 12 * rise;
		const feelerSway = 29 * Math.sin(phase - 1.52) - 23 * kick + 22 * rise;
		const feelerDrift = 13 * Math.sin(phase - 1.20) + 13 * kick;
		for (let i = 0; i < pins.length / 5; i++) {
			const offset = i * 5;
			const x = pins[offset];
			const y = pins[offset + 1];
			const capTurn = tilt * pins[offset + 2];
			const fin = pins[offset + 3];
			const feeler = pins[offset + 4];
			positions.data[i * 2] = x - (y - 224) * capTurn - .40 * finSway * fin + feelerDrift * feeler;
			positions.data[i * 2 + 1] = y + (x - 421) * capTurn + finSway * fin + feelerSway * feeler;
		}
		positions.update();
	});
</script>
