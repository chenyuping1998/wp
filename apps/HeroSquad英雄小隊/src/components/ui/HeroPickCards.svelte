<script lang="ts">
	import { onMount } from 'svelte';
	import { zIndex } from 'constants-shared/zIndex';

	import assets from '../../game/assets';
	import { HERO_IDS, HERO_NAME, HERO_SKILL, type HeroId } from '../../game/featureRules';
	import { heroPick, heroPickUi, setHeroPick } from '../../game/heroPick.svelte';
	import { gameText } from '../../game/i18nText';
	import { DISPLAY_FONT, GAME_FONT } from '../../game/fonts';
	import { getContext } from '../../game/context';
	import { HERO_IDLE_14, HERO_PICK_READY_4, HERO_SKILL_16, sheetDrawingAt, sheetFrames } from '../../game/heroSheetTables';

	// 12-11 batch 4 card frame (ui/frame_card, 79x80 art px at 4x; corners 12 art px), its lit edge, and the three
	// gems lifted off the top edge (ui/card_gems, 36x12 art px), which sit centred on the frame's top rail
	const artSrc = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';
	// Hero Squad pick cards (SPEC §3-1). Three cards, tap one to play with that hero. Looks only: the
	// pick never reaches the RGS or a book, so the note under the cards says results and odds are the same.
	// Shown by Game.svelte on the first visit (no stored pick) and whenever heroPickUi.open is set; never in
	// a replay. 12-11: each card shows its own hero breathing and blinking on its select pose; the one picked
	// steps into its rest pose and plays its skill (castbig/<hero>_skill) before the cards close.

	type Props = { onclose?: () => void };
	const props: Props = $props();

	// social play reads the en entries, which avoid the restricted words (check_social_words rule 6)
	const title = gameText('heroPickTitle');
	const note = gameText('heroPickNote');

	const ACCENT: Record<HeroId, string> = { knight: '#e8b04a', mage: '#a77be0', archer: '#7fc35d' };
	// 12-11 pick portraits: the card breathes on the hero's own select pose (people/<hero>_pick_idle, 14 drawings,
	// side idle as fallback); a tap plays pick -> rest (_pick_ready, 4 drawings), then the skill from that rest
	const SHEET_KEY: Record<HeroId, { idle: string; fallback: string; ready: string; skill: string }> = {
		knight: { idle: 'hsKnightPickIdle', fallback: 'hsKnightIdle', ready: 'hsKnightPickReady', skill: 'hsKnightSkill' },
		mage: { idle: 'hsMagePickIdle', fallback: 'hsMageIdle', ready: 'hsMagePickReady', skill: 'hsMageSkill' },
		archer: { idle: 'hsArcherPickIdle', fallback: 'hsArcherIdle', ready: 'hsArcherPickReady', skill: 'hsArcherSkill' },
	};

	// The card stage in art px, in the skill sheet's 170×226 box with the feet at (100, 225) as
	// castbig/*_skill.json's anchor puts them; the idle grid (112×160, feet at 56, 152) is laid on the same feet.
	// STAGE = what every idle and skill drawing of the three heroes covers (x 23-152, y 44-226) plus 6 px.
	// Drawn at the castbig sheets' 3 atlas px per art px, scaled up pixelated by CSS.
	const F = 3;
	const STAGE = { x: 17, y: 38, w: 141, h: 191 };
	const FEET = { x: 100, y: 225 };

	type Frame = { x: number; y: number; w: number; h: number };
	type Sheet = { img: HTMLImageElement; frames: Frame[]; ax: number; ay: number; factor: number };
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
				frames: list.map((f) => f.frame),
				ax: list[0]?.anchor?.x ?? 0.5,
				ay: list[0]?.anchor?.y ?? 1,
				factor: json.meta.artFactor ?? 1,
			};
		} catch {
			return undefined;
		}
	};

	const canvases: Partial<Record<HeroId, HTMLCanvasElement>> = $state({});
	const drawn: Partial<Record<HeroId, boolean>> = $state({});
	const sheets: Partial<Record<HeroId, { idle?: Sheet; ready?: Sheet; skill?: Sheet }>> = {};
	/** the card being played out after a tap (its skill), and when it started */
	let chosen = $state<HeroId | null>(null);
	let chosenAt = 0;
	let finishTimer: ReturnType<typeof setTimeout> | undefined;
	/** the three cards breathe out of step */
	const IDLE_OFFSET: Record<HeroId, number> = { knight: 0, mage: 47, archer: 101 };

	const draw = (hero: HeroId, frame: number) => {
		const cv = canvases[hero];
		const sh = sheets[hero];
		const ctx = cv?.getContext('2d');
		if (!cv || !ctx || !sh) return;
		const playing = chosen === hero && !!sh.skill;
		const readyFrames = sh.ready ? sheetFrames(HERO_PICK_READY_4) : 0;
		const inReady = playing && frame < readyFrames;
		const sheet = !playing ? sh.idle : inReady ? sh.ready : sh.skill;
		if (!sheet) return;
		const n = !playing
			? sheetDrawingAt(HERO_IDLE_14, frame + IDLE_OFFSET[hero], true)
			: inReady
				? sheetDrawingAt(HERO_PICK_READY_4, frame, false)
				: sheetDrawingAt(HERO_SKILL_16, frame - readyFrames, false);
		const fr = sheet.frames[Math.min(n, sheet.frames.length - 1)];
		const k = F / sheet.factor; // canvas px per atlas px
		ctx.clearRect(0, 0, cv.width, cv.height);
		ctx.imageSmoothingEnabled = false;
		ctx.drawImage(
			sheet.img,
			fr.x,
			fr.y,
			fr.w,
			fr.h,
			Math.round((FEET.x - STAGE.x) * F - fr.w * sheet.ax * k),
			Math.round((FEET.y - STAGE.y) * F - fr.h * sheet.ay * k),
			Math.round(fr.w * k),
			Math.round(fr.h * k),
		);
		if (!drawn[hero]) drawn[hero] = true;
	};

	onMount(() => {
		let raf = 0;
		const t0 = performance.now();
		for (const hero of HERO_IDS) {
			const slot: { idle?: Sheet; ready?: Sheet; skill?: Sheet } = {};
			sheets[hero] = slot;
			void loadSheet(SHEET_KEY[hero].idle)
				.then((s) => s ?? loadSheet(SHEET_KEY[hero].fallback))
				.then((s) => (slot.idle = s));
			void loadSheet(SHEET_KEY[hero].ready).then((s) => (slot.ready = s));
			void loadSheet(SHEET_KEY[hero].skill).then((s) => (slot.skill = s));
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
		};
	});

	const context = getContext();

	const close = () => {
		heroPickUi.open = false;
		props.onclose?.();
	};
	const finish = (hero: HeroId, animate: boolean) => {
		setHeroPick(hero, context.stateGame.castReaction.seq, animate);
		close();
		const arrival = heroPick.arrival;
		if (arrival?.showcase) context.eventEmitter.broadcast({ type: 'heroShowcase', performer: hero, startedAt: arrival.at });
	};

	const choose = (hero: HeroId) => {
		if (chosen) return;
		if (heroPick.picked && heroPick.hero === hero) return close();
		// the chosen hero's call + shield clang (音效需求單 §2-7)
		context.eventEmitter.broadcast({ type: 'soundCue', name: `hero_pick_${hero}`, volume: 0.9 });
		const reduce = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
		if (reduce) return finish(hero, false);
		if ((heroPick.picked && context.stateGame.castHand.show) || !sheets[hero]?.skill) return finish(hero, true);
		// the picked hero steps out of the pose (0.25 s) and shows off its skill once (about 1.1 s), then a short
		// hold on the last drawing
		chosen = hero;
		chosenAt = performance.now();
		const ready = sheets[hero]?.ready ? sheetFrames(HERO_PICK_READY_4) : 0;
		finishTimer = setTimeout(() => finish(hero, true), ((ready + sheetFrames(HERO_SKILL_16)) / 60) * 1000 + 280);
	};
</script>

<svelte:window onkeydown={(e) => { if (e.key === 'Escape' && heroPick.picked && !chosen) close(); }} />
<div
	class="hp-backdrop"
	style:--hp-card={`url("${artSrc('hsPickCard')}")`}
	style:--hp-card-lit={`url("${artSrc('hsPickCardLit')}")`}
	style:--hp-gems={`url("${artSrc('hsPickGems')}")`}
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
					<span class="hp-art" class:hp-loading={!drawn[hero]} style:--hp-still={`url("${artSrc(SHEET_KEY[hero].fallback.replace('Idle', 'Still'))}")`}>
						<canvas bind:this={canvases[hero]} width={STAGE.w * F} height={STAGE.h * F} aria-hidden="true"></canvas>
					</span>
					<span class="hp-name">{HERO_NAME[hero]}</span>
					<span class="hp-skill">{HERO_SKILL[hero]}</span>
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
		background: radial-gradient(ellipse at center, rgba(20, 14, 30, 0.72), rgba(8, 6, 14, 0.9));
		font-family: var(--game-font);
	}
	.hp-panel {
		position: relative;
		width: min(94vw, 760px);
		box-sizing: border-box;
		padding: clamp(14px, 3vw, 28px);
		background: #2a2036;
		border: 4px solid #e8b04a;
		box-shadow:
			0 0 0 4px #120c1a,
			0 10px 0 4px #120c1a;
		text-align: center;
		color: #f6ead2;
	}
	.hp-close {
		position: absolute;
		right: 6px;
		top: 6px;
		width: 44px;
		height: 44px;
		border: 1px solid #a39072;
		background: #30283d;
		color: #f6ead2;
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
		color: #ffd774;
		text-shadow: 3px 3px 0 #120c1a;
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
		background: #3a2d4a;
		background-clip: padding-box;
		/* the wooden frame: 12 art px corners at 1.5 css px per art px */
		border: 18px solid transparent;
		border-image: var(--hp-card) 48 / 18px stretch;
		image-rendering: pixelated;
		color: inherit;
		font: inherit;
		cursor: pointer;
		transition: transform 0.08s steps(2);
		&::before {
			content: '';
			position: absolute;
			top: -18px;
			left: 50%;
			width: 54px;
			height: 18px;
			transform: translateX(-50%);
			background: var(--hp-gems) center / 100% 100% no-repeat;
			image-rendering: pixelated;
			pointer-events: none;
		}
		&:hover,
		&:focus-visible {
			border-image-source: var(--hp-card-lit);
			transform: translateY(-4px);
			outline: none;
		}
		&.hp-current {
			border-image-source: var(--hp-card-lit);
			background: #45365a;
		}
		&:disabled {
			cursor: default;
		}
		&.hp-chosen {
			border-image-source: var(--hp-card-lit);
			background: #45365a;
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
		&.hp-loading {
			background: var(--hp-still) center bottom / auto 88% no-repeat;
		}
		canvas {
			width: 100%;
			aspect-ratio: 141 / 191;
			max-height: 42vh;
			object-fit: contain;
			image-rendering: pixelated;
		}
	}
	.hp-name {
		font-size: clamp(11px, 2.2vw, 18px);
		color: var(--accent);
		text-shadow: 2px 2px 0 #120c1a;
	}
	.hp-skill {
		font-size: clamp(8px, 1.5vw, 12px);
		opacity: 0.85;
	}
	.hp-note {
		margin: clamp(10px, 2.4vw, 20px) 0 0;
		font-size: clamp(8px, 1.5vw, 12px);
		line-height: 1.6;
		opacity: 0.8;
	}
</style>
