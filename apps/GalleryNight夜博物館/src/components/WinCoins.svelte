<script lang="ts">
	import { Container, ParticleEmitter } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { fountain as baseConfig } from 'constants-shared/particleConfig';
	import { LEVEL_PARTICLE_COIN_MAP } from 'constants-shared/particleCoin';

	import { getContext } from '../game/context';
	import type { WinLevelAlias } from '../game/winLevelMap';
	import symbolManifest from '../game/artBriefSymbols.json';

	type Props = {
		emit?: boolean;
		levelAlias?: WinLevelAlias;
	};

	const props: Props = $props();
	const context = getContext();
	const THEME = (symbolManifest as { theme?: string }).theme ?? 'spray';

	// 2026-11-27 (user: no two games the same effect — the same motion with other art counts as
	// the same): the coins used to leave all three boards in the one shared fountain. Each game now
	// throws them its own way; the level's frequency (how many) is kept, the motion is the game's:
	//   spray    a can bursting — a wide fan from one point, fast, spinning hard, falling steeply
	//   gallery  gold raining down from the ceiling — slow, drifting, barely turning
	//   fjord    a treasure chest spilling — coins pouring sideways off the top corners, the far
	//            layer from the left, the near layer (mirrored) from the right
	const MOTION: Record<string, Record<string, unknown>> = {
		spray: {
			speed: { start: 950, end: 950, minimumSpeedMultiplier: 0.5 },
			acceleration: { x: 0, y: 1150 },
			startRotation: { min: 200, max: 340 },
			rotationSpeed: { min: -420, max: 420 },
			scale: { start: 0.34, end: 0.3, minimumScaleMultiplier: 0.7 },
			spawnRect: { x: -20, y: 0, w: 40, h: 0 },
		},
		gallery: {
			speed: { start: 150, end: 230, minimumSpeedMultiplier: 0.55 },
			acceleration: { x: 0, y: 40 },
			startRotation: { min: 78, max: 102 },
			rotationSpeed: { min: -50, max: 50 },
			scale: { start: 0.28, end: 0.28, minimumScaleMultiplier: 0.6 },
			lifetime: { min: 9, max: 9 },
		},
		fjord: {
			speed: { start: 700, end: 700, minimumSpeedMultiplier: 0.55 },
			acceleration: { x: 0, y: 950 },
			startRotation: { min: -25, max: 30 },
			rotationSpeed: { min: -220, max: 220 },
			scale: { start: 0.32, end: 0.32, minimumScaleMultiplier: 0.75 },
		},
	};
	/** where the coins enter (off screen in landscape 1920×1080 and portrait 1080×1920), in main-layout px from the board centre, the same on screen for both
	 * depth layers (each layer's spawn is divided by its own scale): gallery from above the top edge,
	 * fjord from off the top-left corner (the mirrored near layer: top-right) */
	const spawnFor = (k: number) =>
		THEME === 'gallery'
			? { spawnRect: { x: -1100 / k, y: -1000 / k, w: 2200 / k, h: 40 } }
			: THEME === 'fjord'
				? { spawnRect: { x: -1050 / k, y: -900 / k, w: 40, h: 120 / k } }
				: {};
	const configFor = (k: number) => {
		const level = props?.levelAlias ? (LEVEL_PARTICLE_COIN_MAP[props.levelAlias] as Record<string, unknown> | null) : null;
		// the level's own spawn/speed would undo the game's motion: keep only how many
		const { speedOption: _s, spawnOption: _p, ...rest } = level ?? {};
		return { ...baseConfig, ...rest, ...(MOTION[THEME] ?? {}), ...spawnFor(k) } as typeof baseConfig;
	};
	const far = $derived(configFor(0.58));
	const near = $derived(configFor(1.3));
	const config = $derived(far);
	/** the near layer pours from the other side in Fjord Saga */
	const nearX = THEME === 'fjord' ? -1.3 : 1.3;
</script>

{#if config}
	<MainContainer>
		<!-- Two-depth coin rain. Scaling the container rather than the particle
		     config shrinks size AND screen velocity together, so the far layer
		     falls slower as well as smaller and reads as genuinely distant — a
		     single flat emitter reads as one sheet of coins at one distance. -->
		<Container
			x={context.stateGameDerived.boardLayout().x}
			y={context.stateGameDerived.boardLayout().y}
		>
			<Container scale={0.58} alpha={0.7}>
				<ParticleEmitter config={far} key="coins" emit={props.emit} />
			</Container>
			<Container scale={{ x: nearX, y: 1.3 }}>
				<ParticleEmitter config={near} key="coins" emit={props.emit} />
			</Container>
		</Container>
	</MainContainer>
{/if}
