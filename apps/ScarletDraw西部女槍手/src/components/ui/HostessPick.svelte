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

	// Scarlet Draw hostess pick (SPEC §5, 2026-12-20). Unlike Hero Squad's pick this one CHANGES THE GAME: the
	// hostess decides the base-game move, the free spins, and which of the two maths modes every play is sent as
	// (game/hostessPlay.svelte.ts). Both play at the same RTP, which the note says. Shown by Game.svelte on the first
	// visit and whenever hostessPick.open is set (Features menu, settings); never in a replay.
	const artSrc = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';
	const PORTRAIT: Record<HostessId, string> = { scarlett: 'bloomPortraitScarlett', delilah: 'bloomPortraitDelilah' };
	const CARD: Record<HostessId, string> = { scarlett: 'sdCardScarlett', delilah: 'sdCardDelilah' };
	const ACCENT: Record<HostessId, string> = { scarlett: '#ff8a72', delilah: '#9cc8f2' };
	const social = stateUrlDerived.social();
	const word = social ? 'amount' : 'bet';

	const MOVE: Record<HostessId, string> = {
		scarlett: 'She nails up bounties, collects them all and multiplies the total by 2×, 3× or 5×.',
		delilah: 'She collects every bounty, stays put while the rest respins, and collects again.',
	};
	const FEATURE: Record<HostessId, string> = {
		scarlett: 'Every collect gets a Quick Draw on top of the cylinder multiplier, up to 10×.',
		delilah: 'Two collects load the cylinder faster on its way up to 10×.',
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
	aria-label="Choose your gunslinger"
>
	<div class="mp-panel">
		{#if hostessPick.picked}
			<button type="button" class="mp-close" aria-label="Close" onclick={close}>×</button>
		{/if}
		<h2 class="mp-title">CHOOSE YOUR GUNSLINGER</h2>
		<p class="mp-sub">She decides how the bounties are collected.</p>
		<div class="mp-cards">
			{#each HOSTESS_IDS as h (h)}
				<button
					type="button"
					class="mp-card"
					class:mp-current={hostessPick.picked && stateGame.hostess === h}
					style:--accent={ACCENT[h]}
					style:--frame={`url("${artSrc(CARD[h])}")`}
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
			Both gunslingers play at the same {(config.rtp * 100).toFixed(0)}% RTP with the same maximum win of 10,000× your {word}.
			You can change gunslinger between rounds from the game bar.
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
		background: radial-gradient(ellipse at center, rgba(27, 14, 11, 0.78), rgba(7, 3, 2, 0.94));
		font-family: var(--body-font);
		overflow: auto;
	}
	.mp-panel {
		position: relative;
		width: min(96vw, 840px);
		max-height: 100%;
		box-sizing: border-box;
		padding: clamp(12px, 2.6vw, 26px);
		text-align: center;
		color: #fff;
	}
	.mp-close {
		position: absolute;
		right: 4px;
		top: 4px;
		width: 44px;
		height: 44px;
		border-radius: 50%;
		border: 1.6px solid #ffffffb8;
		background: #1b0e0b;
		color: #fff;
		font: 24px/1 var(--game-font);
		cursor: pointer;
	}
	.mp-title {
		margin: 0;
		font-family: var(--game-font);
		font-weight: 400;
		font-size: clamp(18px, 3.6vw, 32px);
		letter-spacing: 0.08em;
		color: #ffb35c;
		text-shadow: 0 2px 0 #1b0e0b;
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
	/* Every word stays inside its frame. Measured off card_scarlett.webp (683x1024): the opening runs x 14.6%-84.4%,
	   y 12.2%-89.5% (its top corners are rounded), the brass name plate x 28%-73%, y 89%-96.6%. The woman stands in the
	   opening over the evening sky, the words on the dark of the street below her; the portrait gives way first. */
	.mp-card {
		position: relative;
		justify-self: center;
		width: min(100%, calc(72dvh * 683 / 1024));
		aspect-ratio: 683 / 1024;
		container-type: size;
		padding: 0;
		background: var(--frame) center / 100% 100% no-repeat;
		border: 0;
		color: inherit;
		font: inherit;
		cursor: pointer;
		transition:
			transform 0.18s ease-out,
			filter 0.18s ease-out;
		&:hover,
		&:focus-visible {
			transform: translateY(-4px);
			filter: drop-shadow(0 0 14px color-mix(in srgb, var(--accent) 55%, transparent));
			outline: none;
		}
		&.mp-current {
			filter: drop-shadow(0 0 18px color-mix(in srgb, var(--accent) 75%, transparent));
		}
	}
	.mp-in {
		position: absolute;
		left: 16.5%;
		right: 17.5%;
		top: 13.5%;
		bottom: 13%;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 1.2cqh;
		overflow: hidden;
		text-align: center;
	}
	.mp-art {
		flex: 1 1 auto;
		min-height: 0;
		width: 100%;
		overflow: hidden;
		border-radius: 14% 14% 0 0 / 12% 12% 0 0;
		-webkit-mask-image: linear-gradient(#000 82%, transparent);
		mask-image: linear-gradient(#000 82%, transparent);
		img {
			width: 100%;
			height: 100%;
			object-fit: cover;
			object-position: 50% 0;
			display: block;
		}
	}
	.mp-name {
		position: absolute;
		left: 29%;
		right: 28%;
		top: 89.4%;
		height: 6.8%;
		display: flex;
		align-items: center;
		justify-content: center;
		overflow: hidden;
		font-family: var(--game-font);
		font-size: min(4.6cqh, 6.8cqw);
		line-height: 1;
		letter-spacing: 0.06em;
		white-space: nowrap;
		color: #3a170c;
		text-shadow: 0 1px 0 #ffe9b4;
	}
	.mp-feature {
		flex: none;
		font-family: var(--game-font);
		font-size: max(10px, 4.6cqw);
		line-height: 1.1;
		letter-spacing: 0.06em;
		color: #ffb35c;
	}
	.mp-line {
		flex: none;
		font-size: max(9px, 3.6cqw);
		line-height: 1.32;
		opacity: 0.92;
		overflow-wrap: anywhere;
		b {
			color: #ffb35c;
			font-weight: 700;
		}
	}
	/* the narrowest phones (Mobile S, 320 px: a card about 136 px wide) — tighter type and spacing so the two
	   lines still fit the glass under a smaller portrait */
	@container (max-width: 180px) {
		.mp-in {
			top: 13%;
			bottom: 12%;
			left: 15.5%;
			right: 16.5%;
			gap: 2px;
		}
		.mp-feature {
			font-size: 9px;
			letter-spacing: 0.03em;
		}
		.mp-line {
			font-size: 8.5px;
			line-height: 1.22;
		}
	}
	.mp-note {
		margin: clamp(10px, 2vw, 18px) 0 0;
		font-size: clamp(9px, 1.4vw, 12px);
		line-height: 1.5;
		opacity: 0.8;
	}
</style>
