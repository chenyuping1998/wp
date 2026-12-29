<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, getContextApp, Rectangle, Sprite } from 'pixi-svelte';

	import { bagTrack } from '../game/actTimeline';
	import { easeInOut, easeOut, overshoot } from '../game/animate';
	import { BOARD_DIMENSIONS, BOARD_SIZES, EMPTY_BAG, SYMBOL_INFO_MAP, SYMBOL_SIZE } from '../game/constants';
	import { jamShow } from '../game/jamShow.svelte';
	import { remainsOf } from '../game/landingNow';
	import { progress, useShowTime } from '../game/showTime.svelte';
	import { getSymbolX, getSymbolY } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';
	import SymbolArt from './SymbolArt.svelte';
	import SymbolValue from './SymbolValue.svelte';
	import SymbolWarp, { warpReady } from './SymbolWarp.svelte';

	/**
	 * The bags of screws burst, all of them together: a bag swells where it stands, in its drawn act (house rule C1b; the last of the eight
	 * drawings is the torn bag), and its screws come down on the three cells by three around it; the numbers they fall on change as they land. What a bag
	 * adds stands on it until it is torn. Torn it comes down to the size at which it stays on the board (constants.ts EMPTY_BAG).
	 */
	onMount(useShowTime);
	const u = $derived(progress(jamShow.at, jamShow.seconds));
	const { phase } = $derived(jamShow);
	const pop = overshoot(1.6);

	/** screws a cell: more of them where there is a number to change */
	const ON_HIT = 3;
	const hash = (n: number) => {
		const v = Math.sin(n * 91.7 + 47.3) * 43758.5453;
		return v - Math.floor(v);
	};
	const screws = $derived(
		jamShow.jars.flatMap((bag) => {
			const cells = [];
			for (let reel = bag.reel - 1; reel <= bag.reel + 1; reel++) {
				for (let row = bag.row - 1; row <= bag.row + 1; row++) {
					if (reel < 0 || row < 0 || reel >= BOARD_DIMENSIONS.x || row >= BOARD_DIMENSIONS.y) continue;
					const hit = bag.hits.some((one) => one.reel === reel && one.row === row);
					for (let n = 0; n < (hit ? ON_HIT : 1); n++) {
						const seed = bag.reel * 131 + bag.row * 57 + reel * 17 + row * 7 + n * 3.1;
						const loose = { x: hash(seed + 1) - 0.5, y: hash(seed + 2) - 0.5 };
						// where there is a number they go into the corners of its door: it changes as they land, and is read
						const corner = (Math.floor(hash(seed - n * 3.1) * 4) + n) % 4;
						const at = hit ? { x: (corner % 3 ? 0.4 : -0.4) + loose.x * 0.08, y: (corner > 1 ? 0.4 : -0.4) + loose.y * 0.08 } : { x: loose.x * 0.7, y: loose.y * 0.7 };
						cells.push({
							id: `${bag.reel},${bag.row},${reel},${row},${n}`,
							key: `lkJam_screw${1 + Math.floor(hash(seed) * 3)}` as const,
							from: { x: getSymbolX(bag.reel), y: getSymbolY(bag.row) },
							to: { x: getSymbolX(reel) + at.x * SYMBOL_SIZE, y: getSymbolY(row) + at.y * SYMBOL_SIZE },
							turn: (hash(seed + 3) - 0.5) * 9,
							late: hash(seed + 4) * 0.25,
							size: SYMBOL_SIZE * (0.3 + 0.1 * hash(seed + 5)),
						});
					}
				}
			}
			return cells;
		}),
	);
	/** the flash of the burst goes out over the cells the bag reaches, and is gone before anything lands on them */
	const flash = $derived(SYMBOL_SIZE * 3 * (0.35 + 0.7 * easeOut(u)));
	/** its drawn act; until its drawings are there the resting picture gets up to a fifth larger, shaking */
	const app = getContextApp();
	const REST = SYMBOL_INFO_MAP.J.static;
	const acts = $derived(warpReady('j', app.stateApp.loadedAssets));
	const swollen = $derived(1 + 0.2 * easeOut(u) + 0.03 * Math.sin(u * 40) * u);
	/** in a quick round it swells before it has come to rest: it goes on from there */
	const landed = $derived(phase === 'swell' ? jamShow.jars.map((bag) => remainsOf(bag, 'J', jamShow.at * 1000)) : []);
	const left = $derived(landed.map((of) => of(u * jamShow.seconds * 1000)));
	/** it stands on its lower seam, whatever its size */
	const SEAM = 0.43 * SYMBOL_SIZE;
	const torn = $derived(1 + 0.2 * (phase === 'show' ? pop(u) : phase === 'spray' ? 1 : 1 - easeInOut(u)));
</script>

<BoardContainer>
	<Container>
		<!-- what would be past the edge of the board is not there -->
		<Rectangle isMask x={0} y={0} width={BOARD_SIZES.width} height={BOARD_SIZES.height} />
		{#each jamShow.jars as bag (`${bag.reel},${bag.row}`)}
			<Sprite key="lkJam_area" visible={phase === 'show'} anchor={0.5} x={getSymbolX(bag.reel)} y={getSymbolY(bag.row)} width={flash} height={flash} alpha={1 - easeInOut(Math.max(0, u - 0.4) / 0.6)} />
		{/each}
	</Container>
	<Container>
		{#each jamShow.jars as bag, n (`${bag.reel},${bag.row}`)}
			{#if phase === 'swell' && acts}
				<Container x={getSymbolX(bag.reel) + (left[n]?.x ?? 0) * SYMBOL_SIZE} y={getSymbolY(bag.row)} scale={left[n]?.scale ?? 1}>
					<SymbolWarp name="j" track={bagTrack(jamShow.seconds)} start={jamShow.at * 1000} size={SYMBOL_SIZE * REST.sizeRatios.width} />
				</Container>
			{:else if phase !== 'off'}
				<Container x={getSymbolX(bag.reel)} y={getSymbolY(bag.row) + SEAM} pivot={{ x: 0, y: SEAM }} scale={phase === 'swell' ? swollen : torn}>
					<SymbolArt symbolInfo={phase === 'swell' ? REST : EMPTY_BAG.static} />
				</Container>
			{/if}
		{/each}
	</Container>
	<Container>
		{#if phase === 'swell'}
			{#each jamShow.jars as bag, n (`${bag.reel},${bag.row}`)}
				<Container x={getSymbolX(bag.reel) + (left[n]?.x ?? 0) * SYMBOL_SIZE} y={getSymbolY(bag.row)} scale={left[n]?.scale ?? 1}><SymbolValue name="J" value={bag.value} /></Container>
			{/each}
		{/if}
	</Container>
	<Container>
		{#if phase === 'spray' || phase === 'grow'}
			{#each screws as { id, key, from, to, turn, late, size } (id)}
				{@const v = phase === 'spray' ? easeInOut(Math.max(0, (u - late) / (1 - late))) : 1}
				<Sprite
					{key}
					anchor={0.5}
					x={from.x + (to.x - from.x) * v}
					y={from.y + (to.y - from.y) * v - Math.sin(Math.PI * v) * SYMBOL_SIZE * 0.55}
					width={size}
					height={size}
					rotation={turn * v}
					alpha={phase === 'grow' ? 1 - u : Math.min(1, v * 8)}
				/>
			{/each}
		{/if}
	</Container>
</BoardContainer>
