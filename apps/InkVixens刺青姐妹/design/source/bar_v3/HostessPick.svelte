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

	// Midnight Bloom hostess pick (SPEC §5, 2026-12-20). Unlike Hero Squad's pick this one CHANGES THE GAME: the
	// hostess decides the base-game move, the free spins, and which of the two maths modes every play is sent as
	// (game/hostessPlay.svelte.ts). Both play at the same RTP, which the note says. Shown by Game.svelte on the first
	// visit and whenever hostessPick.open is set (Features menu, settings); never in a replay.
	const artSrc = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';
	const PORTRAIT: Record<HostessId, string> = { vesper: 'bloomPortraitVesper', isolde: 'bloomPortraitIsolde' };
	const ACCENT: Record<HostessId, string> = { vesper: '#e7a6ff', isolde: '#b9f27a' };
	const social = stateUrlDerived.social();
	const word = social ? 'amount' : 'bet';

	const MOVE: Record<HostessId, string> = {
		vesper: 'Vines climb the reels and turn cells WILD.',
		isolde: 'Potions of 2×, 3× and 5× multiply the lines they touch.',
	};
	const FEATURE: Record<HostessId, string> = {
		vesper: 'WILDS stick, and every spin each one grows a vine into a neighbouring cell.',
		isolde: 'Potions stay on their cells and stack up, to 50× a cell.',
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
	style:--frame={`url("${artSrc('bloomCardFrame')}")`}
	style:--game-font={GAME_FONT}
	style:--body-font={BODY_FONT}
	role="dialog"
	aria-modal="true"
	aria-label="Choose your hostess"
>
	<div class="mp-panel">
		{#if hostessPick.picked}
			<button type="button" class="mp-close" aria-label="Close" onclick={close}>×</button>
		{/if}
		<h2 class="mp-title">CHOOSE YOUR HOSTESS</h2>
		<p class="mp-sub">She decides how the night plays out.</p>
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
			Both hostesses play at the same {(config.rtp * 100).toFixed(0)}% RTP with the same maximum win of 10,000× your {word}.
			You can change hostess between rounds from the game bar.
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
		background: radial-gradient(ellipse at center, rgba(34, 14, 44, 0.78), rgba(10, 5, 16, 0.94));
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
		color: #f6e6f4;
	}
	.mp-close {
		position: absolute;
		right: 4px;
		top: 4px;
		width: 44px;
		height: 44px;
		border-radius: 50%;
		border: 1px solid #c79a4a;
		background: #2c1534;
		color: #f6e6f4;
		font: 24px/1 var(--game-font);
		cursor: pointer;
	}
	.mp-title {
		margin: 0;
		font-family: var(--game-font);
		font-weight: 400;
		font-size: clamp(18px, 3.6vw, 32px);
		letter-spacing: 0.08em;
		color: #ffd98a;
		text-shadow: 0 2px 0 #3a1430, 0 0 18px rgba(255, 170, 230, 0.35);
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
	/* 12-20 (user: every word on a card must stay inside its frame). Measured off card_frame.webp (512x781): the
	   clear glass inside the gold runs x 15.4%-85.7%, y 19%-85.8% (the arch narrows above 31%), and the plum name
	   plaque sits at y 87%-95.5%. All text lives in .mp-in, laid inside that glass with a margin, or on the plaque;
	   sizes are in container units so the proportions hold at every card size, and the portrait gives way first
	   (it shrinks, the text never leaves the glass). The card keeps the frame's own shape on short screens instead
	   of stretching it. */
	.mp-card {
		position: relative;
		justify-self: center;
		width: min(100%, calc(70dvh * 512 / 781));
		aspect-ratio: 512 / 781;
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
		left: 18.5%;
		right: 17.5%;
		top: 21%;
		bottom: 16%;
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
		border-radius: 46% 46% 4px 4px / 22% 22% 4px 4px;
		background: radial-gradient(ellipse at 50% 35%, #4a2150, #1a0c22 75%);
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
		left: 24%;
		right: 24%;
		top: 87.2%;
		height: 8%;
		display: flex;
		align-items: center;
		justify-content: center;
		overflow: hidden;
		font-family: var(--game-font);
		font-size: min(5.2cqh, 7.6cqw);
		line-height: 1;
		letter-spacing: 0.1em;
		white-space: nowrap;
		color: var(--accent);
		text-shadow: 0 2px 0 #1a0c22;
	}
	.mp-feature {
		flex: none;
		font-family: var(--game-font);
		font-size: max(10px, 4.6cqw);
		line-height: 1.1;
		letter-spacing: 0.06em;
		color: #ffd98a;
	}
	.mp-line {
		flex: none;
		font-size: max(9px, 3.6cqw);
		line-height: 1.32;
		opacity: 0.92;
		overflow-wrap: anywhere;
		b {
			color: #ffd98a;
			font-weight: 700;
		}
	}
	/* the narrowest phones (Mobile S, 320 px: a card about 136 px wide) — tighter type and spacing so the two
	   lines still fit the glass under a smaller portrait */
	@container (max-width: 180px) {
		.mp-in {
			top: 20%;
			bottom: 15%;
			left: 17.5%;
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
