<script lang="ts">
	// Her gun: the flash and powder smoke leave the muzzle on the shot, then a thread of smoke climbs off the warm barrel
	// and is gone. Nothing burns while she idles. Also tells the board where the muzzle is (trackCastOrigin).
	import { onMount } from 'svelte';
	import { Container, getContextApp, getContextSpine, Sprite } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { bloomBoard, trackCastOrigin } from '../game/bloomBoard.svelte';
	import { jolt } from '../game/recoil.svelte';
	import type { HostessId } from '../game/hostessPlay.svelte';
	import Cel from './Cel.svelte';

	const props: { hostess: HostessId; placement: { x: number; y: number; scale: number } } = $props();
	const context = getContext();
	const app = getContextApp();
	const spine = getContextSpine();
	const tip = spine.skeleton.findBone('propTip'), grip = spine.skeleton.findBone('g3') ?? spine.skeleton.findBone('r3');
	// `turn`: from the sheet's flame, which points left, to where the barrel points now
	let x = $state(0), y = $state(0), turn = $state(0), now = $state(0), reduced = $state(false);

	// Scarlett's shots into the air (build_cast.py: win at .86 s, bigwin at .3 and 1.5 s); ms since the last one
	let sky = $state(-1);
	const SKY: Record<string, number[]> = { win: [0.86], bigwin: [0.3, 1.5] };
	const skyShot = () => {
		const entry = spine.state.tracks[0], name = entry?.animation?.name ?? '';
		if (props.hostess !== 'scarlett' || !entry || !SKY[name]) return -1;
		const t = entry.getAnimationTime(), shot = SKY[name].findLast((at) => t >= at);
		return shot === undefined ? -1 : (t - shot) * 1000;
	};

	// one report for each shot into the air, when she is there to be seen; sent a little before the clip gets there, so
	// the sound can be placed on the frame that flashes
	let sentFor = 0;
	const report = () => {
		const entry = spine.state.tracks[0], name = entry?.animation?.name ?? '';
		if (props.hostess !== 'scarlett' || !entry || !SKY[name] || bloomBoard.offStage) return;
		const speed = entry.timeScale * spine.state.timeScale || 1, t = entry.getAnimationTime();
		const next = SKY[name].find((at) => at > t && at - t < 0.1 * speed);
		if (next === undefined) return;
		const at = performance.now() + ((next - t) / speed) * 1000;
		if (at - sentFor < 200) return;
		sentFor = at;
		context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'shot', hostess: props.hostess, at });
		jolt(2, -0.3, 1, at);
	};

	onMount(() => {
		if (!tip) return;
		const preference = matchMedia('(prefers-reduced-motion: reduce)');
		const updatePreference = () => { reduced = preference.matches; };
		updatePreference();
		preference.addEventListener('change', updatePreference);
		const ticker = app.stateApp.pixiApplication!.ticker;
		const track = trackCastOrigin(() => ({
			x: props.placement.x + tip.worldX * props.placement.scale,
			y: props.placement.y + tip.worldY * props.placement.scale,
		}));
		const advance = () => {
			if (document.hidden) return;
			x = tip.worldX;
			y = tip.worldY;
			if (grip) turn = Math.atan2(y - grip.worldY, x - grip.worldX) - Math.PI;
			now = performance.now();
			sky = skyShot();
			report();
		};
		ticker.add(advance);
		return () => {
			ticker.remove(advance);
			track();
			preference.removeEventListener('change', updatePreference);
		};
	});

	const cast = $derived(bloomBoard.cast?.hostess === props.hostess ? bloomBoard.cast : null);
	const age = $derived(cast?.releaseAt != null ? (now - cast.releaseAt) * cast.speed : -1);
	// while a collect runs its own flashes are drawn over the board (ShowdownLayer); here only the smoke that follows
	const firing = $derived(age >= 0 && age < 430 && !bloomBoard.collect);
</script>

{#if tip && !reduced && age >= 0 && age < 1500}
	<Container {x} {y}>
		{#if firing}
			<Cel key="sdMuzzle" t={age / 430} anchor={{ x: 0.88, y: 0.5 }} width={230} rotation={turn} />
		{/if}
		{#if age < 170}
			<Sprite key="bloomGlow" anchor={0.5} width={280} height={240} tint={0xffb766} blendMode="add" alpha={0.7 * (1 - age / 170)} />
		{/if}
		<Cel key="sdSmoke" t={(age - 260) / 1200} anchor={{ x: 0.5, y: 0.82 }} x={-26 * Math.max(0, age - 260) / 1200} width={130} alpha={0.42} />
	</Container>
{/if}
{#if tip && !reduced && sky >= 0 && sky < 900}
	<Container {x} {y}>
		<Cel key="sdMuzzle" t={sky / 430} anchor={{ x: 0.88, y: 0.5 }} width={210} rotation={turn} />
		<Cel key="sdSmoke" t={(sky - 60) / 840} anchor={{ x: 0.5, y: 0.82 }} x={-18 * sky / 900} width={120} alpha={0.5} />
	</Container>
{/if}
