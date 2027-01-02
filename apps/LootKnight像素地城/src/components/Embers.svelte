<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { BOARD_ART_DOT } from '../game/constants';

	/**
	 * Embers of the torches climbing across the whole screen behind a card (free games in and out, big win). Review
	 * 2026-11-18: a card that waits for START must keep something moving on screen. Squares on the board's dots, gold at the
	 * floor and dark red where they go out. (12-25: these were the racing game's confetti and paper streamers.)
	 * `active` false lights no new ones.
	 */
	type Props = { active?: boolean; count?: number };
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();
	const root = new PIXI.Container();
	root.label = 'lk-embers';
	getContextParent().addToParent(root);

	const HEAT = [0xffce73, 0xe6a64b, 0xed713e, 0xd34242, 0x9c263d];
	type Ember = { s: PIXI.Sprite; x: number; y: number; rise: number; drift: number; phase: number; size: number; age: number; life: number };
	const rnd = (a: number, b: number) => a + Math.random() * (b - a);
	const light = (ember: Ember, age: number) => {
		// (the screen's width and height are 1)
		Object.assign(ember, { x: rnd(-0.02, 1.02), y: rnd(0.9, 1.05), rise: rnd(0.12, 0.3), drift: rnd(-0.012, 0.03), phase: rnd(0, 6.28), size: Math.random() < 0.3 ? 3 : Math.random() < 0.5 ? 2 : 1, age, life: rnd(2.2, 4.6) });
	};

	onMount(() => {
		const embers = Array.from({ length: props.count ?? 34 }, () => {
			const ember = { s: new PIXI.Sprite(PIXI.Texture.WHITE) } as Ember;
			light(ember, 0);
			ember.age = rnd(0, ember.life);
			root.addChild(ember.s);
			return ember;
		});
		const ticker = app.stateApp.pixiApplication?.ticker;
		const tick = () => {
			const dt = Math.min(0.05, (ticker?.deltaMS ?? 16) / 1000);
			const { width, height } = context.stateLayoutDerived.canvasSizes();
			const dot = BOARD_ART_DOT * context.stateGameDerived.boardLayout().scale * context.stateLayoutDerived.mainLayout().scale;
			for (const ember of embers) {
				ember.age += dt;
				const p = ember.age / ember.life;
				if (p >= 1) {
					ember.s.visible = false;
					if (props.active ?? true) light(ember, 0);
					continue;
				}
				// it climbs slower as it cools, weaving in the draught
				const x = ember.x + ember.drift * ember.age + 0.008 * Math.sin(ember.age * 2.3 + ember.phase);
				const y = ember.y - ember.rise * ember.age * (1 - 0.22 * p);
				const size = Math.max(1, ember.size - (p > 0.75 ? 2 : p > 0.5 ? 1 : 0)) * dot;
				ember.s.visible = true;
				ember.s.tint = HEAT[Math.min(HEAT.length - 1, Math.floor(p * HEAT.length))];
				ember.s.setSize(size);
				ember.s.position.set(Math.round((x * width) / dot) * dot, Math.round((y * height) / dot) * dot);
			}
		};
		tick();
		ticker?.add(tick);
		return () => ticker?.remove(tick);
	});
</script>
