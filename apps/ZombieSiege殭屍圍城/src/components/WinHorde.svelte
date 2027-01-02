<script lang="ts" module>
	import type { HeroId } from '../game/featureRules';

	/** the beats of a level's four shots; the last is the riff's chord */
	export const SHOT_BEATS = [1, 2, 3, 4] as const;
	/** zombies each of them takes: BIG, SUPER, MEGA, MAX */
	export const KILLS = [[1, 1, 1, 2], [1, 2, 2, 3], [2, 2, 2, 4], [2, 3, 3, 4]] as const;
	/** beats from the hand to the zombie: a bullet, a ball, a pizza box */
	export const FLIGHT: Record<HeroId, number> = { sheriff: 1 / 8, cheer: 3 / 8, courier: 3 / 8 };
</script>

<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { CREW_MUZZLE } from '../game/crewSheets';
	import { CREW_LIGHT } from '../game/heroPick.svelte';
	import { SIEGE_FX, type SiegeFx } from '../game/siegeFx';

	/**
	 * The big win's own little siege: a horde comes across the roof at the survivor, on the riff. A shot on each of the
	 * first three beats knocks the front ones off their feet, the fourth is the chord and blows up what is left. Every
	 * picture follows from the level's own clock, so a tap that jumps ahead shows the same.
	 */
	type Props = {
		/** ms since the level came on, and ms of one beat of its music */
		age: number; beat: number; level: number; seq: number; hero: HeroId;
		/** screen px: the survivor's feet and its art px, the horde's ground, its front at the start, the screen; k px per art px */
		foot: { x: number; y: number }; person: number; ground: number; front: number; width: number; height: number; k: number;
	};
	const props: Props = $props();
	const app = getContextApp();
	const texture = (key: string) => {
		const found = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[key];
		return found instanceof PIXI.Texture ? found : PIXI.Texture.EMPTY;
	};

	const horde = new PIXI.Container();
	const air = new PIXI.Graphics();
	onMount(() => () => {
		for (const child of [...horde.children]) child.destroy();
		if (!air.destroyed) air.destroy();
	});
	getContextParent().addToParent(horde);

	const LOOKS = ['ZO', 'ZC', 'ZJ'] as const;
	/** a shambling step: the lean it is in, twice a beat, and how high the hop is, art px */
	const LEAN = [16, 1] as const;
	/** art px: from one zombie to the next, and what each walks in a beat */
	const APART = 28;
	const WALK = 17;
	const hash = (n: number) => {
		const h = Math.sin(n * 91.7 + 13.1) * 43758.5453;
		return h - Math.floor(h);
	};
	/** how a hit throws it, art px and seconds; the blast throws harder */
	const THROWN: Record<HeroId, { vx: number; vy: number; g: number; spin: number }> = {
		sheriff: { vx: 200, vy: -300, g: 880, spin: 1.7 },
		cheer: { vx: 60, vy: -420, g: 900, spin: 1.2 },
		courier: { vx: 380, vy: -190, g: 620, spin: -2.2 },
	};

	type Zombie = { look: string; i: number; shot: number; nth: number; of: number; lane: number; off: number; body: PIXI.Sprite; hat: PIXI.Sprite | null };
	let zombies: Zombie[] = [];
	type Play = { s: PIXI.Sprite; name: SiegeFx; at: number; x: number; y: number; k: number; flip: boolean };
	let plays: Play[] = [];
	let made = -1;

	/** where zombie i stands on the ground `b` beats in, screen px */
	const placeOf = (z: Pick<Zombie, 'i' | 'lane' | 'off'>, b: number) => ({
		x: props.front + (z.i * APART + z.off - WALK * b) * props.k,
		y: props.ground + z.lane * props.k,
	});
	const muzzle = () => {
		const m = CREW_MUZZLE[props.hero].shoot;
		return { x: props.foot.x + m.x * props.person, y: props.foot.y + m.y * props.person };
	};
	/** beat at which shot n reaches what it is meant for */
	const hitAt = (n: number) => SHOT_BEATS[n] + FLIGHT[props.hero];

	const build = () => {
		horde.removeChild(air);
		horde.removeChildren().forEach((c) => c.destroy());
		zombies = [];
		plays = [];
		const fx = (name: SiegeFx, at: number, x: number, y: number, k = props.k, flip = false) => {
			const s = new PIXI.Sprite(PIXI.Texture.EMPTY);
			s.visible = false;
			plays.push({ s, name, at, x, y, k, flip });
			return s;
		};
		const kills = KILLS[props.level];
		let i = 0;
		kills.forEach((of, shot) => {
			for (let nth = 0; nth < of; nth++, i++) {
				const look = LOOKS[(i + props.seq) % 3];
				const body = new PIXI.Sprite(texture(`zsKo${look}f16`));
				const hat = texture(`zsKo${look}p1`) === PIXI.Texture.EMPTY ? null : new PIXI.Sprite(texture(`zsKo${look}p1`));
				if (hat) hat.visible = false;
				zombies.push({ look, i, shot, nth, of, lane: Math.round((i % 2) * 5 + hash(i) * 2), off: Math.round((hash(i + 40) - 0.5) * 8), body, hat });
			}
		});
		// the ones further back first
		for (const z of [...zombies].sort((a, b) => a.lane - b.lane)) horde.addChild(z.body, ...(z.hat ? [z.hat] : []));
		const { hero, level, k } = props;
		const hand = muzzle();
		const shots = hero === 'sheriff' ? (level >= 2 ? 'mzShotgun' : 'mzSheriff') : hero === 'cheer' ? 'mzCheer' : 'mzCourier';
		const marks = hero === 'sheriff' ? 'hitSheriff' : hero === 'cheer' ? 'hitCheer' : 'hitCourier';
		kills.forEach((of, shot) => {
			horde.addChild(fx(shots, SHOT_BEATS[shot], hand.x, hand.y, props.person));
			const hit = hitAt(shot);
			const mine = zombies.filter((z) => z.shot === shot);
			if (shot < 3) {
				for (const z of mine) {
					const p = placeOf(z, hit);
					horde.addChild(fx(marks, hit + z.nth * 0.06, p.x - 6 * k, p.y - 34 * k), fx('goo', hit + 0.05 + z.nth * 0.06, p.x, p.y));
				}
				return;
			}
			// the chord
			const [a, b] = [placeOf(mine[0], hit), placeOf(mine[of - 1], hit)];
			const mid = (a.x + b.x) / 2;
			if (level === 0) horde.addChild(fx('shell', hit, a.x, props.ground + 6 * k), fx('shell', hit + 0.25, b.x, props.ground + 6 * k, k, true));
			else horde.addChild(fx('blast', hit, mid, props.ground + 8 * k), fx('shell', hit + 0.5, b.x, props.ground + 8 * k, k, true));
		});
		// the last thing that is thrown goes over the blast
		for (const z of zombies) if (z.shot === 3) horde.addChild(z.body, ...(z.hat ? [z.hat] : []));
		horde.addChild(air);
	};

	const put = (s: PIXI.Sprite, key: string, x: number, y: number, k: number, flip = false) => {
		const t = texture(key);
		s.texture = t;
		if (t.defaultAnchor) s.anchor.copyFrom(t.defaultAnchor);
		s.scale.set(flip ? -k : k, k);
		s.position.set(Math.round(x), Math.round(y));
		s.visible = true;
	};

	const show = (b: number, seconds: number) => {
		const { k, hero } = props;
		air.clear();
		for (const z of zombies) {
			const hit = hitAt(z.shot) + z.nth * 0.06;
			if (b < hit) {
				const p = placeOf(z, b);
				const step = b * 2 + z.i * 0.5;
				const u = step - Math.floor(step);
				// the front one sees what is coming a moment before
				const scared = hit - b < 0.3;
				const shiver = scared && Math.floor(b * 24) % 2 ? k : 0;
				const up = scared ? 0 : Math.round(5 * 4 * u * (1 - u));
				// the drawing's point is its middle: a zombie is 60 tall, its feet on the ground
				put(z.body, `zsKo${z.look}f${scared ? 1 : LEAN[((Math.floor(step) % 2) + 2) % 2]}`, p.x + shiver, p.y - (30 + up) * k, k);
				if (z.hat) z.hat.visible = false;
				continue;
			}
			const t = ((b - hit) * props.beat) / 1000;
			const from = placeOf(z, hit);
			const way = THROWN[hero];
			const last = z.shot === 3;
			const side = z.of === 1 ? 0.3 : (z.nth / (z.of - 1)) * 2 - 1;
			const vx = last ? side * 210 + 30 : hero === 'cheer' ? way.vx * (z.nth % 2 ? -1 : 1) : way.vx * (1 + 0.2 * z.nth);
			const vy = last ? -520 + 90 * Math.abs(side) : way.vy * (1 - 0.08 * z.nth);
			// struck: it hangs there for a moment
			const held = last ? 0 : 0.05;
			const s = Math.max(0, t - held);
			const x = from.x + vx * s * k;
			const y = from.y - 30 * k + (vy * s + (way.g * s * s) / 2) * k;
			if (s > 2.2 || y > props.height + 80 * k || x > props.width + 80 * k) {
				z.body.visible = false;
				if (z.hat) z.hat.visible = false;
				continue;
			}
			const turned = Math.floor(s * (last ? (side < 0 ? -1.9 : 1.9) : way.spin) * 16);
			put(z.body, `zsKo${z.look}f${1 + (((turned % 16) + 16) % 16)}`, x, y, k);
			if (z.hat) put(z.hat, `zsKo${z.look}p${1 + (Math.floor(s * 12) % 8)}`, from.x + (14 - vx * 0.18 * s) * k, from.y + (-54 - 230 * s + 215 * s * s) * k, k);
		}
		const hand = muzzle();
		const light = CREW_LIGHT[hero];
		SHOT_BEATS.forEach((at, n) => {
			const flight = FLIGHT[hero];
			const u = (b - at) / flight;
			if (u < 0 || u >= 1) return;
			const target = zombies.find((z) => z.shot === n);
			if (!target) return;
			const to = placeOf(target, at + flight);
			to.y -= 32 * k;
			if (hero === 'sheriff') {
				// two looks of a tracer: the whole way, then only the end of it
				const from = u < 0.5 ? 0 : 0.5;
				const steps = Math.ceil(Math.hypot(to.x - hand.x, to.y - hand.y) / k);
				for (let i = Math.floor(steps * from); i < steps; i++) {
					const v = i / steps;
					air.rect(Math.round((hand.x + (to.x - hand.x) * v) / k) * k, Math.round((hand.y + (to.y - hand.y) * v) / k) * k, k, k * (v > from + 0.3 ? 2 : 1)).fill(v > from + 0.3 ? light.hi : light.band);
				}
				return;
			}
			const arc = (v: number) => ({ x: hand.x + (to.x - hand.x) * v, y: hand.y + (to.y - hand.y) * v - 50 * k * 4 * v * (1 - v) });
			for (let i = 1; i < 7; i++) {
				const v = u - i * 0.05;
				if (v < 0) break;
				const q = arc(v);
				const s = (i < 3 ? 5 : i < 5 ? 3 : 2) * k;
				air.rect(Math.round(q.x - s / 2), Math.round(q.y - s / 2), s, s).fill({ color: i % 2 ? light.band : light.hi, alpha: 0.9 - i * 0.1 });
			}
			const q = arc(u);
			const s = 9 * k;
			air.rect(Math.round(q.x - s / 2), Math.round(q.y - s / 2), s, s).fill(0x1c0618);
			air.rect(Math.round(q.x - s / 2) + k, Math.round(q.y - s / 2) + k, s - 2 * k, s - 2 * k).fill(light.band);
		});
		for (const p of plays) {
			const { frames, seconds: long } = SIEGE_FX[p.name];
			const t = seconds - (p.at * props.beat) / 1000;
			if (t < 0 || t >= long) p.s.visible = false;
			else put(p.s, `zsFx_${p.name}${Math.min(frames - 1, Math.floor((t / long) * frames))}`, p.x, p.y, p.k, p.flip);
		}
	};

	$effect(() => {
		// a new level, or a screen of another size: placed again
		const id = props.seq * 1e6 + props.width + props.height;
		if (props.k <= 0) return;
		if (id !== made) {
			build();
			made = id;
		}
		show(props.age / props.beat, props.age / 1000);
	});
</script>
