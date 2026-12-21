<script lang="ts">
	import { onMount } from 'svelte';
	import { Texture, type Graphics as PixiGraphics } from 'pixi.js';
	import { BaseSprite, Container, Graphics, Text, getContextApp } from 'pixi-svelte';
	import { opponentArtOf } from '../game/fighterSheets';

	import { fight } from '../game/fight.svelte';
	import { opponentName, isChallenger, OPP_HP } from '../game/fightRules';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';

	/**
	 * KO Arcade's fight HUD over the opponent (美術需求單 §5, animation brief §3–§4), drawn in code until the
	 * health-bar art arrives (第 1 批 B1-hp):
	 *   name plate, health bar (green > 50 %, yellow > 25 %, red) with the white ghost bar catching up behind,
	 *   KO counter (five fists; challengers add a number), the multiplier plate (a KO's new multiplier waits,
	 *   blinking, until the next spin pays it).
	 * Hard edges only (pixel art): rectangles on a whole-pixel grid.
	 * 12-18 batch 3 art: each opponent's own name plate (120×20), the KO counter's drawn fists (unlit → lighting up,
	 * 8 drawings) and the multiplier plate by tier (bronze < 8, silver < 25, gold < 100, rainbow), all at 1 art px = u.
	 * Layout in u (art px): plate 0–20, bar 21–28, fists and the multiplier plate from 30 (the plate to 66).
	 */
	type Props = { x: number; y: number; width: number; mainScale: number };
	const props: Props = $props();

	const INK = 0x14021b;
	const STEEL = 0x463a54;
	const STEEL_HI = 0xbdabc6;
	const GREEN = 0x5ad65a;
	const YELLOW = 0xffe068;
	const RED = 0xeb4c1b;
	const GOLD = 0xffb04a;

	/** whole canvas px in MainContainer px */
	const snap = (v: number) => Math.round(v * props.mainScale) / props.mainScale;
	const u = $derived(snap(props.width / 120));
	const barH = $derived(u * 7);
	const barW = $derived(snap(props.width));

	const app = getContextApp();
	const asset = (k: string) => app.stateApp.loadedAssets?.[k];
	const tex = (k: string) => (asset(k) instanceof Texture ? (asset(k) as Texture) : Texture.EMPTY);
	const fistFrames = $derived((asset('koKoCounter') as Texture[] | undefined) ?? []);

	let blink = $state(true);
	let now = $state(0);
	/** when each fist lit up (performance.now()), for its 8-drawing light-up */
	let litAt: number[] = $state([]);
	let lastKos = 0;
	$effect(() => {
		const k = fight.kos;
		if (k < lastKos) litAt = [];
		else for (let i = lastKos; i < k; i++) litAt[i] = performance.now();
		lastKos = k;
	});
	// 12-19 動畫需求單 §3 ③④: on every hit the bar flashes white for two frames, and the damage pops out of the
	// drained edge in the fighter-game manner: up 6 art px, a hold, then drops back into the bar (whole px, hard
	// steps). A new spin's committed multiplier slams its plate (oversize → 1 in three steps).
	let flashUntil = $state(0);
	let pops: { id: number; text: string; born: number; x: number; big: boolean }[] = $state([]);
	let popId = 0;
	let lastHit = fight.hitSeq;
	$effect(() => {
		const seq = fight.hitSeq;
		if (seq === lastHit) return;
		lastHit = seq;
		const t = performance.now();
		flashUntil = t + 34;
		const ratio = Math.max(0, fight.hp / fight.maxHp);
		const x = barW - u - Math.round(((barW - 2 * u) * ratio) / u) * u;
		pops = [...pops.filter((p) => t - p.born < POP_MS), { id: ++popId, text: `-${fight.lastDamage}`, born: t, x, big: fight.hitStrong }];
	});
	const POP_MS = 620;
	const popY = (age: number) => (age < 90 ? -Math.ceil(age / 30) * 2 : age < 420 ? -6 : -6 + Math.ceil((age - 420) / 50) * 2);
	let multSlamAt = $state(-1e9);
	let lastMult = fight.mult;
	$effect(() => {
		const m = fight.mult;
		if (m !== lastMult && m > lastMult) multSlamAt = performance.now();
		lastMult = m;
	});
	const multScale = $derived.by(() => {
		const age = now - multSlamAt;
		return age < 50 ? 1.5 : age < 100 ? 1.25 : age < 150 ? 0.92 : 1;
	});
	// holds in ms per drawing (unlit 1st drawing is never replayed): 2–8 = knuckles light, swell, flash, settle
	const LIGHT_HOLDS = [70, 70, 80, 120, 80, 70, 0];
	const fistFrame = (i: number): Texture => {
		if (!fistFrames.length) return Texture.EMPTY;
		if (i >= Math.min(fight.kos, pips)) return fistFrames[0];
		let t = now - (litAt[i] ?? -1e9);
		for (let d = 0; d < LIGHT_HOLDS.length; d++) {
			if (t < LIGHT_HOLDS[d]) return fistFrames[d + 1];
			t -= LIGHT_HOLDS[d];
		}
		return fistFrames[7];
	};
	onMount(() => {
		const id = setInterval(() => (blink = !blink), 260);
		let raf = 0;
		const tick = (t: number) => {
			now = t;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => {
			clearInterval(id);
			cancelAnimationFrame(raf);
		};
	});

	const drawBar = (g: PixiGraphics) => {
		g.clear();
		const w = barW;
		const h = barH;
		const inner = { x: u, y: u, w: w - 2 * u, h: h - 2 * u };
		g.rect(0, 0, w, h).fill(INK);
		g.rect(u * 0.5, u * 0.5, w - u, h - u).fill(STEEL);
		g.rect(inner.x, inner.y, inner.w, inner.h).fill(INK);
		const ratio = Math.max(0, fight.hp / fight.maxHp);
		const ghost = Math.max(ratio, Math.max(0, fight.ghostHp / fight.maxHp));
		// the bar drains toward the opponent's side (right to left from the opponent's corner)
		const ghostW = Math.round((inner.w * ghost) / u) * u;
		const fillW = Math.round((inner.w * ratio) / u) * u;
		if (ghostW > 0) g.rect(inner.x + inner.w - ghostW, inner.y, ghostW, inner.h).fill(0xfaeee7);
		const colour = ratio > 0.5 ? GREEN : ratio > 0.25 ? YELLOW : RED;
		if (fillW > 0) {
			g.rect(inner.x + inner.w - fillW, inner.y, fillW, inner.h).fill(now < flashUntil ? 0xffffff : colour);
			g.rect(inner.x + inner.w - fillW, inner.y, fillW, u).fill({ color: 0xffffff, alpha: 0.45 });
		}
		// rivets
		g.rect(u * 0.5, h / 2 - u / 2, u, u).fill(STEEL_HI);
		g.rect(w - u * 1.5, h / 2 - u / 2, u, u).fill(STEEL_HI);
	};

	const pips = OPP_HP.length;

	const name = $derived(opponentName(fight.opponent));
	const nameStyle = $derived({
		fontFamily: DISPLAY_FONT,
		fontWeight: DISPLAY_FONT_WEIGHT,
		fontSize: snap(u * 7),
		fill: isChallenger(fight.opponent) ? GOLD : 0xfaeee7,
		stroke: { color: INK, width: snap(u * 1.2), join: 'round' as const },
		letterSpacing: 1,
	});
	const multStyle = $derived({
		fontFamily: DISPLAY_FONT,
		fontWeight: DISPLAY_FONT_WEIGHT,
		// the inset window is 26×16 art px: shrink long numbers to fit
		fontSize: snap(u * Math.min(11, 24 / (0.62 * `x${fight.mult}`.length))),
		fill: fight.mult >= 100 ? 0xfaeee7 : fight.mult >= 25 ? GOLD : fight.mult >= 8 ? 0xfaeee7 : 0xffb04a,
		stroke: { color: INK, width: snap(u * 1.6), join: 'round' as const },
	});
	const nextStyle = $derived({ ...multStyle, fontSize: snap(u * 6), fill: GOLD });
	const tier = $derived(fight.mult >= 100 ? 'Rainbow' : fight.mult >= 25 ? 'Gold' : fight.mult >= 8 ? 'Silver' : 'Bronze');
	const plateKey = $derived(`koPlate${opponentArtOf(fight.opponent).replace(/^./, (c) => c.toUpperCase())}`);
	const koExtra = $derived(fight.kos > pips ? `+${fight.kos - pips}` : '');
</script>

{#if fight.show}
	<Container x={snap(props.x - barW / 2)} y={snap(props.y)}>
		<BaseSprite texture={tex(plateKey)} roundPixels width={barW} height={u * 20} />
		<Text text={name} x={barW / 2} y={u * 10} anchor={0.5} style={nameStyle} />
		<Container y={snap(u * 21)}>
			<Graphics draw={(g) => { void fight.hp; void fight.ghostHp; void fight.maxHp; void (now < flashUntil); drawBar(g); }} />
			{#each pops as pop (pop.id)}
				{#if now - pop.born < POP_MS}
					<Text
						text={pop.text}
						x={pop.x}
						y={snap(u * (popY(now - pop.born) - 2))}
						anchor={{ x: 0.5, y: 1 }}
						alpha={now - pop.born < 520 ? 1 : 0.5}
						style={{ ...nameStyle, fontSize: snap(u * (pop.big ? 11 : 8)), fill: pop.big ? 0xffffff : GOLD }}
					/>
				{/if}
			{/each}
		</Container>
		<Container y={snap(u * 30)}>
			{#each Array.from({ length: pips }, (_, i) => i) as i (i)}
				<BaseSprite texture={fistFrame(i)} roundPixels x={u * (i * 15 - 1)} y={-u} width={u * 18} height={u * 18} />
			{/each}
			{#if koExtra}
				<Text text={koExtra} x={u * 76} y={u * 16} anchor={{ x: 1, y: 0 }} style={{ ...nameStyle, fill: GOLD }} />
			{/if}
			{#if fight.next !== null && blink}
				<Text text={`NEXT x${fight.next}`} x={0} y={u * 19} style={nextStyle} />
			{/if}
		</Container>
		<Container x={barW - u * 22} y={snap(u * 48)} scale={multScale}>
			<BaseSprite texture={tex(`koMult${tier}`)} roundPixels x={-u * 22} y={-u * 18} width={u * 44} height={u * 36} />
			<Text text={`x${fight.mult}`} x={0} y={-u} anchor={0.5} style={multStyle} />
		</Container>
	</Container>
{/if}
