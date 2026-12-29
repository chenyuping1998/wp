<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import { easeInOut, easeOut, overshoot } from '../game/animate';
	import { QUILL_ART, STRUCK_ART } from '../game/artMetrics';
	import { placeOf } from '../game/beastPlace';
	import { beastShow, type QuillPhase } from '../game/beastShow.svelte';
	import { getContext } from '../game/context';
	import { marginTime, progress, useMarginTime } from '../game/marginClock.svelte';
	import { quillPlan, struckWord } from '../game/quillPlan';

	/**
	 * The big quill and the hand that holds it, from outside the page. Its tip comes beside the beasts that were hit just
	 * now and have little left; when it strikes, the whole hand is there: one stroke of ink from the right to the left, across the
	 * whole beast, drops all round it, and the word.
	 */
	const context = getContext();
	onMount(useMarginTime);
	const page = $derived(context.stateGameDerived.page());
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const quill = $derived(beastShow.quill);

	/** the middle of those it may be about; the one it means, from the stroke on */
	const aim = $derived.by(() => {
		const slots = quill.slot !== null ? [quill.slot] : quill.slots;
		if (!slots.length) return null;
		const places = slots.map((slot) => placeOf(slot).body);
		const size = places[0].size;
		return { x: places.reduce((sum, body) => sum + body.x, 0) / slots.length, y: places.reduce((sum, body) => sum + body.foot - size * 0.45, 0) / slots.length, size };
	});
	const plan = $derived(aim ? quillPlan(aim, canvas, page.kind) : null);
	const width = $derived(plan?.width ?? 0);
	const height = $derived((width * QUILL_ART.h) / QUILL_ART.w);

	/** ... part of the time in which the word is read */
	const STAYS = 0.4;
	/** where the tip is and how the quill leans at the end of each phase; off the page the way it came, along its own length */
	const poseAt = (phase: QuillPhase) => (phase === 'peek' || phase === 'raised' || phase === 'stroke' ? plan![phase] : plan!.gone);
	const tip = $derived.by(() => {
		if (!aim || !plan || quill.phase === 'away') return null;
		// after the stroke it stays for a moment: that was its work
		const u = quill.phase === 'read' ? Math.max(0, progress(quill.at, quill.seconds) - STAYS) / (1 - STAYS) : progress(quill.at, quill.seconds);
		if (quill.phase === 'back' && u >= 1) return null;
		const from = poseAt(quill.was);
		const to = poseAt(quill.phase);
		if (quill.phase === 'stroke') {
			// first over to the one it means, then down across it
			const v = u < 0.25 ? easeInOut(u / 0.25) : easeInOut((u - 0.25) / 0.75);
			const [a, b] = u < 0.25 ? [from, plan.start] : [plan.start, to];
			return { x: a.x + (b.x - a.x) * v, y: a.y + (b.y - a.y) * v, turn: a.turn + (b.turn - a.turn) * v };
		}
		const v = quill.phase === 'peek' ? overshoot(0.9)(u) : easeInOut(u);
		// it waits, it does not freeze
		const hover = quill.phase === 'peek' || quill.phase === 'raised' ? u : 0;
		return { x: from.x + (to.x - from.x) * v + Math.sin(marginTime.t * 5.1) * aim.size * 0.012 * hover, y: from.y + (to.y - from.y) * v + Math.sin(marginTime.t * 3.7) * aim.size * 0.02 * hover, turn: from.turn + (to.turn - from.turn) * v + Math.sin(marginTime.t * 4.3) * 0.012 * hover };
	});
	/** while it is held up a drop gathers at the tip */
	const drop = $derived(quill.phase === 'raised' && tip ? Math.min(1, Math.max(0, marginTime.t - quill.at - quill.seconds) / 0.3) : 0);

	const struck = $derived.by(() => {
		if (!beastShow.struck) return null;
		const { slot, at, seconds, wordAt } = beastShow.struck;
		const { body, heart, lost } = placeOf(slot);
		const word = struckWord({ ...heart, size: body.size }, lost.y - lost.rise - lost.size * 0.5, page.margin, canvas, page.kind === 'spread');
		return { ...heart, size: body.size, drawn: easeInOut(progress(at + seconds * 0.25, seconds * 0.75)), wet: progress(at + seconds * 0.5, 0.42), word, said: wordAt === null ? null : progress(wordAt, 0.16) };
	});
	/** thrown out on every side, the larger ones less far */
	const DROPS = Array.from({ length: 11 }, (_, n) => ({ key: `maDrop${1 + (n % 4)}`, angle: (n / 11) * Math.PI * 2 + 0.35 * Math.sin(n * 5.3), reach: 0.62 + 0.3 * Math.abs(Math.sin(n * 2.9)), size: 0.2 - (n % 4) * 0.035 }));
</script>

<Container>
	{#if struck}
		<Sprite key="maStroke" anchor={{ x: 1, y: 0.5 }} x={struck.x + struck.size * 0.66} y={struck.y - struck.size * 0.14} rotation={-0.26} width={struck.size * 1.36 * struck.drawn} height={struck.size * 0.34} />
		{#if struck.wet > 0 && struck.wet < 1}
			{#each DROPS as { key, angle, reach, size }, n (n)}
				{@const far = struck.size * reach * easeOut(struck.wet)}
				<Sprite {key} anchor={0.5} x={struck.x + Math.cos(angle) * far} y={struck.y + Math.sin(angle) * far + struck.size * 0.34 * struck.wet ** 2} width={struck.size * size} height={struck.size * size} rotation={angle - Math.PI / 2} alpha={struck.wet < 0.7 ? 1 : (1 - struck.wet) / 0.3} />
			{/each}
		{/if}
	{/if}
</Container>
<Container>
	{#if tip}
		<!-- it turns about its tip, the lower left corner of the picture; the sleeve is as wide again as the hand -->
		<Sprite key="maQuill" anchor={{ x: 0, y: 1 }} x={tip.x} y={tip.y} width={width * 2} {height} rotation={tip.turn} />
	{/if}
</Container>
<Container>
	{#if tip && drop > 0}
		<Sprite key="maDrop1" anchor={{ x: 0.5, y: 0.1 }} x={tip.x} y={tip.y} width={width * 0.075 * drop} height={width * 0.1 * drop} />
	{/if}
</Container>
<Container>
	{#if struck?.said != null}
		{@const { word } = struck}
		{@const fall = easeOut(struck.said)}
		{@const scale = word.drop + (1 - word.drop) * fall}
		<Sprite key="maStruckOut" anchor={0.5} x={word.x(scale)} y={word.y(scale)} rotation={word.lean * fall} width={word.width * scale} height={(word.width * scale * STRUCK_ART.h) / STRUCK_ART.w} alpha={Math.min(1, struck.said * 3)} />
	{/if}
</Container>
