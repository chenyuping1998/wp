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

	// The valkyrie pick (VALKISS_SPEC §5). Unlike Hero Squad's pick this one CHANGES THE GAME: the
	// hostess decides the base-game move, the free spins, and which of the two maths modes every play is sent as
	// (game/hostessPlay.svelte.ts). Both play at the same RTP, which the note says. Shown by Game.svelte on the first
	// visit and whenever hostessPick.open is set (Features menu, settings); never in a replay.
	const artSrc = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';
	const PORTRAIT: Record<HostessId, string> = { sigrun: 'bloomPortraitSigrun', freya: 'bloomPortraitFreya' };
	const ACCENT: Record<HostessId, string> = { sigrun: '#ff9a55', freya: '#ffe3a1' };
	const social = stateUrlDerived.social();
	const word = social ? 'amount' : 'bet';

	const MOVE: Record<HostessId, string> = {
		sigrun: 'Spears pierce a row from the left. Every cell they pass turns WILD.',
		freya: `Shields of 2×, 3× and 5× multiply the lines they touch. ${config.wallSize} side by side form a wall: +${config.wallBonus}× each.`,
	};
	const FEATURE: Record<HostessId, string> = {
		sigrun: `WILDS stick, up to ${config.stickyLimit}, and spears add more along a row.`,
		freya: `Shields stay and stack up to ${config.potionLimit}× on a cell. Walls add more.`,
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
	aria-label="Choose your valkyrie"
>
	<div class="mp-panel">
		{#if hostessPick.picked}
			<button type="button" class="mp-close" aria-label="Close" onclick={close}>×</button>
		{/if}
		<h2 class="mp-title">CHOOSE YOUR VALKYRIE</h2>
		<p class="mp-sub">One gate, two ways to hold it.</p>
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
						<span class="mp-name">{HOSTESS_NAME[h]}</span>
						<span class="mp-feature">{HOSTESS_FEATURE[h]}</span>
						<span class="mp-line"><b>Base game</b> {MOVE[h]}</span>
						<span class="mp-line"><b>Free spins</b> {FEATURE[h]}</span>
					</span>
				</button>
			{/each}
		</div>
		<p class="mp-note">
			Both valkyries play at the same {(config.rtp * 100).toFixed(0)}% RTP with the same maximum win of 10,000× your {word}.
			You can change valkyrie between rounds from the game bar.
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
		background: radial-gradient(ellipse at center, rgba(36, 26, 21, 0.9), rgba(11, 8, 7, 0.985) 72%);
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
		color: #f7ecdc;
	}
	.mp-close {
		position: absolute;
		right: 4px;
		top: 4px;
		width: 44px;
		height: 44px;
		border-radius: 4px;
		border: 1px solid #b08a45;
		background: #271d18;
		color: #f7ecdc;
		font: 24px/1 var(--game-font);
		cursor: pointer;
	}
	.mp-title {
		margin: 0;
		font-family: var(--game-font);
		font-weight: 700;
		font-size: clamp(18px, 3.6vw, 32px);
		letter-spacing: 0.08em;
		color: #ffffff;
		text-shadow: 0 2px 0 #0b0807;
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
	/* A standing stone: notched corners, the portrait in daylight, a gold rule in the valkyrie's colour, the text below it.
	   The portrait gives way first (flex), so no line of text can leave the card on a short or narrow screen. */
	.mp-card {
		position: relative;
		display: flex;
		flex-direction: column;
		min-width: 0;
		height: min(66dvh, 560px);
		padding: 0;
		clip-path: polygon(16px 0, calc(100% - 16px) 0, calc(100% - 16px) 16px, 100% 16px, 100% calc(100% - 16px), calc(100% - 16px) calc(100% - 16px), calc(100% - 16px) 100%, 16px 100%, 16px calc(100% - 16px), 0 calc(100% - 16px), 0 16px, 16px 16px);
		overflow: hidden;
		background: #7d6136;
		border: 0;
		border-radius: 0;
		color: inherit;
		font: inherit;
		text-align: center;
		cursor: pointer;
		transition: transform 0.18s ease-out, background-color 0.18s ease-out;
		&:hover,
		&:focus-visible {
			transform: translateY(-4px);
			background: var(--accent);
			outline: none;
		}
		&.mp-current {
			background: var(--accent);
		}
	}
	.mp-in {
		display: flex;
		flex: 1 1 auto;
		flex-direction: column;
		gap: 5px;
		margin: 2px;
		background: #1f1714;
		/* the same notch, 2px in: what shows round it is the edge, unbroken at the corners */
		clip-path: polygon(16px 0, calc(100% - 16px) 0, calc(100% - 16px) 16px, 100% 16px, 100% calc(100% - 16px), calc(100% - 16px) calc(100% - 16px), calc(100% - 16px) 100%, 16px 100%, 16px calc(100% - 16px), 0 calc(100% - 16px), 0 16px, 16px 16px);
		min-height: 0;
		padding-bottom: 12px;
	}
	.mp-art {
		flex: 1 1 auto;
		min-height: 0;
		overflow: hidden;
		border-bottom: 3px solid var(--accent);
		background: radial-gradient(ellipse at 50% 100%, color-mix(in srgb, var(--accent) 55%, #33251f), #120d0c 82%);
		img {
			width: 100%;
			height: 100%;
			object-fit: cover;
			object-position: 50% 8%;
			display: block;
		}
	}
	.mp-name {
		flex: none;
		padding-top: 8px;
		font-family: var(--game-font);
		font-size: clamp(20px, 4.2vw, 36px);
		line-height: 1;
		font-weight: 700;
		letter-spacing: 0.08em;
		color: #fff3dc;
		text-shadow: 0 2px 0 #0b0807;
	}
	.mp-feature {
		flex: none;
		padding: 0 14px;
		font-family: var(--game-font);
		font-weight: 700;
		font-size: clamp(12px, 1.9vw, 18px);
		line-height: 1.1;
		letter-spacing: 0.04em;
		color: var(--accent);
	}
	.mp-line {
		flex: none;
		padding: 0 14px;
		font-size: clamp(10px, 1.6vw, 14px);
		line-height: 1.35;
		color: #eedfcb;
		overflow-wrap: anywhere;
		b {
			display: block;
			font-size: 0.78em;
			letter-spacing: 0.08em;
			text-transform: uppercase;
			color: #c4ad91;
		}
	}
	.mp-note {
		margin: clamp(10px, 2vw, 18px) 0 0;
		font-size: clamp(9px, 1.4vw, 12px);
		line-height: 1.5;
		opacity: 0.8;
	}
</style>
