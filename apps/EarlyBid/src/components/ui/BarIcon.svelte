<script lang="ts">
	/**
	 * The bet bar's controls as small inline SVGs for the rules page's controls
	 * guide, so what the player reads matches what is on the bar (house-rules D2
	 * item 9). Drawn from the bar's own painted kit (game/barKit.ts, the same files
	 * MummyBar shows).
	 */
	import { BAR_KIT } from '../../game/barKit';

	type Kind =
		| 'buy'
		| 'menu'
		| 'info'
		| 'paytable'
		| 'settings'
		| 'sfx'
		| 'music'
		| 'readout'
		| 'bet'
		| 'minus'
		| 'plus'
		| 'spin'
		| 'auto'
		| 'turbo'
		/** super turbo: two bolts on the red face it has while it is on */
		| 'turbo2'
		/** replay again: Spin's disc with the replay mark, as the bar draws it at the end of a replay */
		| 'replay';
	const { kind, label = '' }: { kind: Kind; label?: string } = $props();

	// game/barKit.ts colours
	const INK = 'var(--swan-ink)';
	const PAPER = 'var(--swan-bone)';
	const FONT = 'var(--hm-title-font)';

	const I = BAR_KIT.icons;
	/** a round button with its painted mark */
	const ROUND: Partial<Record<Kind, string>> = {
		menu: I.menu?.src,
		minus: I.minus?.src,
		plus: I.plus?.src,
		auto: I.auto?.src,
		turbo: I.turbo?.src,
		turbo2: I.turbo2?.src,
	};
	/** a row of the menu pop-up: its icon on the tile */
	const TILE: Partial<Record<Kind, string>> = {
		info: I.info?.src,
		paytable: I.paytable?.src,
		settings: I.settings?.src,
		sfx: I.sound?.src,
		music: I.music?.src,
	};
	// the BUY BONUS sign, crest and all: 128 wide; its words sit in the plate's field
	const BUY_W = 128;
	const BUY_H = (BUY_W * BAR_KIT.buy.size[1]) / BAR_KIT.buy.size[0];
	const BUY_MID = BUY_H * (BAR_KIT.buy.label.y + BAR_KIT.buy.label.h / 2 - 0.5);
	const words = $derived(label.split(' ').filter(Boolean));
	const viewBox = $derived(
		kind === 'buy' ? `-64 ${-BUY_H / 2} 128 ${BUY_H}` : kind === 'readout' ? '-60 -30 120 60' : '-50 -50 100 100',
	);
</script>

<!-- BUY BONUS and the BALANCE readout are wider than they are tall, everything else square -->
<svg {viewBox} aria-hidden="true" class="bar-icon">
	{#if kind === 'buy'}
		<image href={BAR_KIT.buy.src} x={-BUY_W / 2} y={-BUY_H / 2} width={BUY_W} height={BUY_H} />
		{#each words as word, i (i)}
			<text
				x="0"
				y={BUY_MID + (i - (words.length - 1) / 2) * 15}
				text-anchor="middle"
				dominant-baseline="middle"
				font-family={FONT}
				font-size={words.length > 1 ? 14 : 16}
				fill={PAPER}>{word}</text
			>
		{/each}
	{:else if ROUND[kind]}
		<image href={(kind === 'turbo2' ? BAR_KIT.roundOn2 : BAR_KIT.round).src} x="-48" y="-48" width="96" height="96" />
		<image href={ROUND[kind]} x="-31" y="-31" width="62" height="62" />
	{:else if TILE[kind]}
		<rect x="-45" y="-45" width="90" height="90" rx="16" fill={INK} stroke={PAPER} stroke-width="4" />
		<image href={TILE[kind]} x="-30" y="-30" width="60" height="60" />
	{:else if kind === 'spin' || kind === 'replay'}
		<image href={BAR_KIT.spin.src} x="-50" y="-50" width="100" height="100" />
		<image href={(kind === 'replay' ? I.replay : I.spin)?.src} x="-22" y="-22" width="44" height="44" />
	{:else if kind === 'readout'}
		<!-- BALANCE: a plate in a light rim, the caption over the amount -->
		<rect x="-57" y="-27" width="114" height="54" rx="12" fill={INK} stroke={PAPER} stroke-width="3.5" />
		<text x="0" y="-9" text-anchor="middle" dominant-baseline="middle" font-family={FONT} font-size={label.length > 9 ? 11 : 14} fill={PAPER}>{label}</text>
		<rect x="-34" y="5" width="68" height="10" rx="5" fill={PAPER} />
	{:else}
		<!-- BET: the same plate, square in this list -->
		<rect x="-45" y="-36" width="90" height="72" rx="14" fill={INK} stroke={PAPER} stroke-width="3.5" />
		<text x="0" y="-12" text-anchor="middle" dominant-baseline="middle" font-family={FONT} font-size={label.length > 6 ? 11 : label.length > 4 ? 13 : 16} fill={PAPER}>{label}</text>
		<rect x="-24" y="6" width="48" height="10" rx="5" fill={PAPER} />
	{/if}
</svg>

<style>
	.bar-icon {
		width: 100%;
		height: 100%;
		display: block;
	}
</style>
