<script lang="ts">
	import { zIndex } from 'constants-shared/zIndex';
	import { stateUrlDerived } from 'state-shared';

	import assets from '../../game/assets';
	import config from '../../game/config';
	import { GAME_FONT, BODY_FONT } from '../../game/fonts';
	import { stateGame } from '../../game/stateGame.svelte';
	import { getContext } from '../../game/context';

	const context = getContext();
	import { HOSTESS_FEATURE, HOSTESS_IDS, HOSTESS_NAME, hostessPick, setHostess, type HostessId } from '../../game/hostessPlay.svelte';

	// The driver pick (HOTLAP_SPEC §5). Unlike Hero Squad's pick this one CHANGES THE GAME: the
	// hostess decides the base-game move, the free spins, and which of the two maths modes every play is sent as
	// (game/hostessPlay.svelte.ts). Both play at the same RTP, which the note says. Shown by Game.svelte on the first
	// visit and whenever hostessPick.open is set (Features menu, settings); never in a replay.
	const artSrc = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';
	const PORTRAIT: Record<HostessId, string> = { roxy: 'bloomPortraitRoxy', jade: 'bloomPortraitJade' };
	const ACCENT: Record<HostessId, string> = { roxy: '#ff8a4a', jade: '#7fd4f5' };
	const social = stateUrlDerived.social();
	const word = social ? 'amount' : 'bet';

	const MOVE: Record<HostessId, string> = {
		roxy: `Burn trails turn cells WILD. Five on a reel add ${config.burnValues.join('× or ')}×.`,
		jade: 'Nitro Bottles of 2×, 3× and 5× multiply the lines they touch.',
	};
	const FEATURE: Record<HostessId, string> = {
		roxy: 'WILDS stick, and every spin each one burns into a neighbouring cell.',
		jade: `Bottles stay and stack up to ${config.potionLimit}×. At ${config.overheatAt}× a cell overheats onto its neighbour.`,
	};

	const close = () => {
		hostessPick.open = false;
	};
	const choose = (h: HostessId) => {
		context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'pick', hostess: h });
		setHostess(h);
	};
</script>

<svelte:window onkeydown={(e) => { if (e.key === 'Escape' && hostessPick.picked) close(); }} />
<div
	class="mp-backdrop"
	style:z-index={zIndex.modal + 1}
	style:--game-font={GAME_FONT}
	style:--body-font={BODY_FONT}
	role="dialog"
	aria-modal="true"
	aria-label="Choose your driver"
>
	<div class="mp-panel">
		{#if hostessPick.picked}
			<button type="button" class="mp-close" aria-label="Close" onclick={close}>×</button>
		{/if}
		<h2 class="mp-title">CHOOSE YOUR DRIVER</h2>
		<p class="mp-sub">Same track, two ways to run it.</p>
		<div class="mp-cards">
			{#each HOSTESS_IDS as h (h)}
				<button
					type="button"
					class="mp-card"
					class:mp-current={hostessPick.picked && stateGame.hostess === h}
					style:--accent={ACCENT[h]}
					onclick={() => choose(h)}
				>
					<span class="mp-in">
						<span class="mp-art">
							<img src={artSrc(PORTRAIT[h])} alt="" draggable="false" />
						</span>
						<span class="mp-feature">{HOSTESS_FEATURE[h]}</span>
						<span class="mp-line"><b>Base game</b> {MOVE[h]}</span>
						<span class="mp-line"><b>Free spins</b> {FEATURE[h]}</span>
					</span>
					<span class="mp-name">{HOSTESS_NAME[h]}</span>
				</button>
			{/each}
		</div>
		<p class="mp-note">
			Both drivers play at the same {(config.rtp * 100).toFixed(0)}% RTP with the same maximum win of 10,000× your {word}.
			You can change driver between rounds from the game bar.
		</p>
	</div>
</div>

<style lang="scss">
	.mp-backdrop {
		position: fixed;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		background: radial-gradient(ellipse at center, rgba(27, 30, 35, 0.8), rgba(8, 9, 11, 0.95));
		font-family: var(--body-font);
		overflow: auto;
	}
	.mp-panel {
		position: relative;
		width: min(96vw, 780px);
		max-height: 100%;
		box-sizing: border-box;
		padding: clamp(12px, 2.6vw, 26px);
		text-align: center;
		color: #eef1f4;
	}
	.mp-close {
		position: absolute;
		right: 4px;
		top: 4px;
		width: 44px;
		height: 44px;
		border-radius: 4px;
		border: 1px solid #8b949c;
		background: #22262c;
		color: #eef1f4;
		font: 24px/1 var(--game-font);
		cursor: pointer;
	}
	.mp-title {
		margin: 0;
		font-family: var(--game-font);
		font-weight: 400;
		font-size: clamp(18px, 3.6vw, 32px);
		letter-spacing: 0.08em;
		color: #ffffff;
		text-shadow: 0 2px 0 #0b0c0e;
	}
	.mp-sub {
		margin: 4px 0 clamp(10px, 2vw, 18px);
		font-size: clamp(11px, 1.7vw, 15px);
		opacity: 0.85;
	}
	.mp-cards {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: clamp(10px, 2.4vw, 26px);
	}
	/* A race-suit card: number stripe in the driver's colour, the portrait on asphalt, the text on a plate below it.
	   The portrait gives way first (flex), so no line of text can leave the card on a short or narrow screen. */
	.mp-card {
		position: relative;
		display: flex;
		flex-direction: column;
		min-width: 0;
		height: min(66dvh, 560px);
		padding: 0 0 0 7px;
		overflow: hidden;
		background: linear-gradient(90deg, var(--accent) 0 7px, #1d2026 7px);
		border: 1px solid #6d747d;
		border-radius: 5px;
		color: inherit;
		font: inherit;
		text-align: left;
		cursor: pointer;
		transition: transform 0.18s ease-out, border-color 0.18s ease-out;
		&:hover,
		&:focus-visible {
			transform: translateY(-4px);
			border-color: var(--accent);
			outline: none;
		}
		&.mp-current {
			border-color: var(--accent);
			box-shadow: 0 0 0 2px var(--accent);
		}
	}
	.mp-in {
		display: flex;
		flex: 1 1 auto;
		flex-direction: column;
		gap: 5px;
		min-height: 0;
		padding-bottom: 12px;
	}
	.mp-art {
		flex: 1 1 auto;
		min-height: 0;
		overflow: hidden;
		border-bottom: 3px solid var(--accent);
		background: repeating-linear-gradient(-62deg, transparent 0 46px, #ffffff08 46px 58px), radial-gradient(ellipse at 50% 40%, #434a53, #15171b 78%);
		img {
			width: 100%;
			height: 100%;
			object-fit: cover;
			object-position: 50% 8%;
			display: block;
		}
	}
	.mp-name {
		position: absolute;
		left: 20px;
		top: 10px;
		font-family: var(--game-font);
		font-size: clamp(22px, 5vw, 46px);
		font-style: italic;
		line-height: 1;
		letter-spacing: 0.02em;
		color: #fff;
		text-shadow: 0 2px 0 #0b0c0e, 0 0 10px #0b0c0e;
	}
	.mp-feature {
		flex: none;
		padding: 6px 14px 0;
		font-family: var(--game-font);
		font-size: clamp(14px, 2.6vw, 24px);
		line-height: 1.1;
		letter-spacing: 0.04em;
		color: var(--accent);
	}
	.mp-line {
		flex: none;
		padding: 0 14px;
		font-size: clamp(10px, 1.6vw, 14px);
		line-height: 1.35;
		color: #dfe3e7;
		overflow-wrap: anywhere;
		b {
			display: block;
			font-size: 0.78em;
			letter-spacing: 0.08em;
			text-transform: uppercase;
			color: #a4abb4;
		}
	}
	.mp-note {
		margin: clamp(10px, 2vw, 18px) 0 0;
		font-size: clamp(9px, 1.4vw, 12px);
		line-height: 1.5;
		opacity: 0.8;
	}
</style>
