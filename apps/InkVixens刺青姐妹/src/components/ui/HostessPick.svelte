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

	// Ink Vixens hostess pick (SPEC §5, 2026-12-20). Unlike Hero Squad's pick this one CHANGES THE GAME: the
	// hostess decides the base-game move, the free spins, and which of the two maths modes every play is sent as
	// (game/hostessPlay.svelte.ts). Both play at the same RTP, which the note says. Shown by Game.svelte on the first
	// visit and whenever hostessPick.open is set (Features menu, settings); never in a replay.
	const artSrc = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';
	const PORTRAIT: Record<HostessId, string> = { sable: 'bloomPortraitSable', ruby: 'bloomPortraitRuby' };
	const ACCENT: Record<HostessId, string> = { sable: '#6fe0cf', ruby: '#ff8c7a' };
	const social = stateUrlDerived.social();
	const word = social ? 'amount' : 'bet';

	const MOVE: Record<HostessId, string> = {
		sable: 'She draws one unbroken line through 2 to 4 cells. Every cell it crosses turns WILD.',
		ruby: 'She floods 1 or 2 low symbols with color. They all become one high symbol.',
	};
	const FEATURE: Record<HostessId, string> = {
		sable: 'A WILD line on every spin, growing from 3 to 5 cells as the back piece fills.',
		ruby: 'New colors on every spin. Each finished panel makes one of them stay.',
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
	aria-label="Choose your artist"
>
	<div class="mp-panel">
		{#if hostessPick.picked}
			<button type="button" class="mp-close" aria-label="Close" onclick={close}>×</button>
		{/if}
		<h2 class="mp-title">CHOOSE YOUR ARTIST</h2>
		<p class="mp-sub">Sable works in line, Ruby works in color.</p>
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
			Both artists play at the same {(config.rtp * 100).toFixed(0)}% RTP with the same maximum win of 10,000× your {word}.
			You can change artist between rounds from the game bar.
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
		background: radial-gradient(ellipse at center, rgba(12, 20, 23, 0.8), rgba(4, 7, 9, 0.95));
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
		background: #0c1417;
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
		color: #6fe0cf;
		text-shadow: 0 2px 0 #0c1417;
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
	/* The card is drawn in CSS (no frame art yet): a sheet of flash pinned by its corners, the artist on top, her two
	   lines under her, her name along the foot. The portrait gives way first, so every word stays inside. */
	.mp-card {
		position: relative;
		justify-self: center;
		width: min(100%, calc(72dvh * 683 / 1024));
		aspect-ratio: 683 / 1024;
		container-type: size;
		padding: 0;
		overflow: hidden;
		background: linear-gradient(#16232a, #0c1417 62%);
		border: 2px solid color-mix(in srgb, var(--accent) 62%, #0c1417);
		border-radius: 14px;
		color: inherit;
		font: inherit;
		cursor: pointer;
		transition:
			transform 0.18s ease-out,
			border-color 0.18s ease-out;
		&:hover,
		&:focus-visible {
			transform: translateY(-4px);
			border-color: var(--accent);
			outline: none;
		}
		&.mp-current {
			border-color: var(--accent);
			box-shadow: 0 0 22px color-mix(in srgb, var(--accent) 45%, transparent);
		}
	}
	.mp-in {
		position: absolute;
		inset: 0 0 11% 0;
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
		-webkit-mask-image: linear-gradient(#000 84%, transparent);
		mask-image: linear-gradient(#000 84%, transparent);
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
		inset: auto 0 0 0;
		height: 10%;
		display: flex;
		align-items: center;
		justify-content: center;
		font-family: var(--game-font);
		font-size: min(5.4cqh, 9cqw);
		line-height: 1;
		letter-spacing: 0.08em;
		white-space: nowrap;
		color: #0c1417;
		background: var(--accent);
	}
	.mp-feature {
		flex: none;
		font-family: var(--game-font);
		font-size: max(11px, 6cqw);
		line-height: 1.1;
		letter-spacing: 0.06em;
		color: var(--accent);
	}
	.mp-line {
		flex: none;
		padding: 0 5cqw;
		font-size: max(9px, 4cqw);
		line-height: 1.32;
		opacity: 0.94;
		overflow-wrap: anywhere;
		b {
			color: var(--accent);
			font-weight: 700;
		}
	}
	/* the narrowest phones (Mobile S, 320 px: a card about 136 px wide) */
	@container (max-width: 180px) {
		.mp-in {
			gap: 2px;
		}
		.mp-feature {
			font-size: 9.5px;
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
