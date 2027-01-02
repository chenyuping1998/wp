<script lang="ts">
	import { onMount } from 'svelte';
	import { zIndex } from 'constants-shared/zIndex';

	import assets from '../../game/assets';
	import { HERO_IDS, HERO_NAME, type HeroId } from '../../game/featureRules';
	import { heroPick, heroPickUi, setHeroPick } from '../../game/heroPick.svelte';
	import { gameText } from '../../game/i18nText';
	import { DISPLAY_FONT, GAME_FONT } from '../../game/fonts';
	import { getContext } from '../../game/context';
	import { CREW_IDLE, CREW_ONCE, crewSheetKey, drawingAt, tableFrames } from '../../game/crewSheets';

	const artSrc = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';
	// The survivors' cards (SPEC §3). Three cards, tap one to play with that survivor. Looks only: the
	// pick never reaches the RGS or a book, so the note under the cards says results and odds are the same.
	// Shown by Game.svelte on the first visit (no stored pick) and whenever heroPickUi.open is set; never in
	// a replay. Each card shows its own survivor at rest; the one picked shows off once before the cards close.

	type Props = { onclose?: () => void };
	const props: Props = $props();

	// social play reads the en entries, which avoid the restricted words (check_social_words rule 6)
	const title = gameText('heroPickTitle');
	const note = gameText('heroPickNote');

	const ACCENT: Record<HeroId, string> = { sheriff: '#fdcb25', cheer: '#ff7ab8', courier: '#fc8718' };

	// the card stage in art px, feet at (78, 172); drawn at one canvas px per art px and scaled up pixelated by CSS
	const STAGE = { w: 156, h: 178 };
	const FEET = { x: 78, y: 172 };

	type Frame = { x: number; y: number; w: number; h: number };
	type Sheet = { img: HTMLImageElement; frames: (Frame & { ax: number; ay: number })[]; factor: number };
	const loadSheet = async (key: string): Promise<Sheet | undefined> => {
		const src = (assets as Record<string, { src?: string }>)[key]?.src;
		if (!src) return undefined;
		try {
			const json = await (await fetch(src)).json();
			const list = Object.values(json.frames as Record<string, { frame: Frame; anchor?: { x: number; y: number } }>);
			const img = new Image();
			img.src = new URL(json.meta.image, new URL(src, location.href)).href;
			await img.decode();
			return {
				img,
				frames: list.map((f) => ({ ...f.frame, ax: f.anchor?.x ?? 0.5, ay: f.anchor?.y ?? 1 })),
				factor: json.meta.artFactor ?? 1,
			};
		} catch {
			return undefined;
		}
	};

	const canvases: Partial<Record<HeroId, HTMLCanvasElement>> = $state({});
	const sheets: Partial<Record<HeroId, { idle?: Sheet; show?: Sheet }>> = {};
	/** the card being played out after a tap, and when it started */
	let chosen = $state<HeroId | null>(null);
	let chosenAt = 0;
	let finishTimer: ReturnType<typeof setTimeout> | undefined;
	/** the three cards breathe out of step */
	const IDLE_OFFSET: Record<HeroId, number> = { sheriff: 0, cheer: 67, courier: 141 };

	const draw = (hero: HeroId, frame: number) => {
		const cv = canvases[hero];
		const sh = sheets[hero];
		const ctx = cv?.getContext('2d');
		if (!cv || !ctx || !sh) return;
		const playing = chosen === hero && !!sh.show;
		const sheet = playing ? sh.show : sh.idle;
		if (!sheet) return;
		const n = playing ? drawingAt(CREW_ONCE.flourish, frame, false) : drawingAt(CREW_IDLE, frame + IDLE_OFFSET[hero], true);
		const fr = sheet.frames[Math.min(n, sheet.frames.length - 1)];
		// atlas px per art px: 1 in the source, 1 after the build's packing too
		const k = 1 / sheet.factor;
		ctx.clearRect(0, 0, cv.width, cv.height);
		ctx.imageSmoothingEnabled = false;
		ctx.drawImage(sheet.img, fr.x, fr.y, fr.w, fr.h, Math.round(FEET.x - fr.w * fr.ax * k), Math.round(FEET.y - fr.h * fr.ay * k), Math.round(fr.w * k), Math.round(fr.h * k));
	};

	onMount(() => {
		let raf = 0;
		const t0 = performance.now();
		for (const hero of HERO_IDS) {
			const slot: { idle?: Sheet; show?: Sheet } = {};
			sheets[hero] = slot;
			void loadSheet(crewSheetKey(hero, 'idle_blink')).then((sheet) => (slot.idle = sheet));
			void loadSheet(crewSheetKey(hero, 'flourish')).then((sheet) => (slot.show = sheet));
		}
		const tick = (now: number) => {
			for (const hero of HERO_IDS) {
				const frame = Math.floor(((chosen === hero ? now - chosenAt : now - t0) / 1000) * 60);
				draw(hero, frame);
			}
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => {
			cancelAnimationFrame(raf);
			clearTimeout(finishTimer);
			// a spin pressed while the picked survivor shows off takes the cards away: the pick still counts
			if (chosen) setHeroPick(chosen);
		};
	});

	const context = getContext();

	const close = () => {
		heroPickUi.open = false;
		props.onclose?.();
	};
	const finish = (hero: HeroId) => {
		setHeroPick(hero);
		close();
	};

	const choose = (hero: HeroId) => {
		if (chosen) return;
		if (heroPick.picked && heroPick.hero === hero) return close();
		context.eventEmitter.broadcast({ type: 'soundCrewDialogue', hero, line: 'pick' });
		const reduce = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
		if (reduce || !sheets[hero]?.show) return finish(hero);
		chosen = hero;
		chosenAt = performance.now();
		finishTimer = setTimeout(() => finish(hero), (tableFrames(CREW_ONCE.flourish) / 60) * 1000 + 200);
	};
</script>

<svelte:window onkeydown={(e) => { if (e.key === 'Escape' && heroPick.picked && !chosen) close(); }} />
<div
	class="hp-backdrop"
	style:z-index={zIndex.modal + 1} role="dialog" aria-modal="true" aria-label={title} style:--display-font={DISPLAY_FONT} style:--game-font={GAME_FONT}>
	<div class="hp-panel">
		{#if heroPick.picked && !chosen}
			<button type="button" class="hp-close" aria-label={gameText('close')} onclick={close}>×</button>
		{/if}
		<h2 class="hp-title">{title}</h2>
		<div class="hp-cards">
			{#each HERO_IDS as hero (hero)}
				<button
					class="hp-card"
					class:hp-current={!chosen && heroPick.picked && heroPick.hero === hero}
					class:hp-chosen={chosen === hero}
					class:hp-faded={chosen && chosen !== hero}
					style:--accent={ACCENT[hero]}
					disabled={!!chosen}
					onclick={() => choose(hero)}
				>
					<span class="hp-art">
						<canvas bind:this={canvases[hero]} width={STAGE.w} height={STAGE.h} aria-hidden="true"></canvas>
					</span>
					<span class="hp-name">{HERO_NAME[hero]}</span>
				</button>
			{/each}
		</div>
		<p class="hp-note">{note}</p>
	</div>
</div>

<style lang="scss">
	.hp-backdrop {
		position: fixed;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		background: rgba(28, 6, 24, 0.82);
		font-family: var(--game-font);
	}
	.hp-panel {
		position: relative;
		width: min(94vw, 760px);
		box-sizing: border-box;
		padding: clamp(14px, 3vw, 28px);
		background: #2e2436;
		border: 4px solid #fdcb25;
		box-shadow:
			0 0 0 4px #1c0618,
			0 10px 0 4px #1c0618;
		text-align: center;
		color: #fde5b9;
	}
	.hp-close {
		position: absolute;
		right: 6px;
		top: 6px;
		width: 44px;
		height: 44px;
		border: 1px solid #596b83;
		background: #3a1f5c;
		color: #fde5b9;
		font: 700 24px/1 var(--game-font);
		cursor: pointer;
	}
	.hp-title,
	.hp-name {
		font-family: var(--display-font);
		font-weight: 700;
	}
	.hp-title {
		margin: 0 0 clamp(10px, 2.4vw, 22px);
		padding-inline: 38px;
		font-size: clamp(14px, 3.2vw, 26px);
		letter-spacing: 0.06em;
		color: #feef6f;
		text-shadow: 3px 3px 0 #1c0618;
	}
	.hp-cards {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: clamp(8px, 2vw, 18px);
	}
	.hp-card {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 6px;
		position: relative;
		padding: clamp(8px, 1.6vw, 14px) 4px;
		background: #3a1f5c;
		/* a steel frame, one step of light at the top left */
		border: 4px solid #596b83;
		box-shadow:
			0 0 0 4px #1c0618,
			inset 0 0 0 4px #1c0618;
		image-rendering: pixelated;
		color: inherit;
		font: inherit;
		cursor: pointer;
		transition: transform 0.08s steps(2);
		&:hover,
		&:focus-visible {
			border-color: var(--accent);
			transform: translateY(-4px);
			outline: none;
		}
		&.hp-current {
			border-color: var(--accent);
			background: #4a4556;
		}
		&:disabled {
			cursor: default;
		}
		&.hp-chosen {
			border-color: var(--accent);
			background: #4a4556;
			transform: translateY(-6px);
		}
		&.hp-faded {
			opacity: 0.35;
			transform: none;
			transition: opacity 0.2s steps(3);
		}
	}
	.hp-art {
		width: 100%;
		display: flex;
		align-items: flex-end;
		justify-content: center;
		canvas {
			width: 100%;
			aspect-ratio: 156 / 178;
			max-height: 42vh;
			object-fit: contain;
			image-rendering: pixelated;
		}
	}
	.hp-name {
		font-size: clamp(11px, 2.2vw, 18px);
		color: var(--accent);
		text-shadow: 2px 2px 0 #1c0618;
	}
	.hp-note {
		margin: clamp(10px, 2.4vw, 20px) 0 0;
		font-size: clamp(8px, 1.5vw, 12px);
		line-height: 1.6;
		opacity: 0.8;
	}
</style>
