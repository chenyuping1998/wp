<script lang="ts">
	// From the loading screen into the game: the saloon stands across the street in the evening, we walk up its steps,
	// the doors are thrown open, the room's lamplight takes the picture and gives way to the street with the reels, the
	// last sun running over them from left to right. Timing: game/greenhouseEntry.ts; pictures: design/scarlet/saloon_front.py
	// (one camera 15 m before the wall, 1.75 m high, 140 px to the metre on the wall), so every layer grows by its own depth.
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { getContext } from '../game/context';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { OPEN_AT, moonEntryPose, moonReelPose, saloonPose } from '../game/greenhouseEntry';
	import BoardContainer from './BoardContainer.svelte';
	import SaloonDoors from './SaloonDoors.svelte';
	import Cel from './Cel.svelte';

	const props: { elapsed: number; showingGame: boolean; onhurry: () => void } = $props();
	const context = getContext();
	const size = $derived(context.stateLayoutDerived.canvasSizes());
	const pose = $derived(moonEntryPose(props.elapsed));
	const saloon = $derived(saloonPose(props.elapsed));
	const reels = Array.from({ length: BOARD_DIMENSIONS.x }, (_, reel) => reel);
	const boardHeight = SYMBOL_SIZE * BOARD_DIMENSIONS.y;

	// the whole house in the picture to begin with; a tall screen sees its middle
	const unit = $derived(Math.max(size.width / 2240, size.height / 1457));
	const begin = $derived(Math.min(0.8 * size.height, 0.02 * size.height + 938 * unit));
	// eye level comes to the middle of the screen as we walk up
	const eye = $derived(begin + (0.56 * size.height - begin) * Math.min(1, saloon.walk / 9));
	const grow = (distance: number) => unit * distance / Math.max(0.6, distance - saloon.walk);
	const WALL = 15, PORCH = 12.56, LAMPS = 13.5, ROOM = 20;
	const porchAlpha = $derived(Math.max(0, Math.min(1, (PORCH - saloon.walk - 1.1) / 1.6)));
	const skyH = $derived(Math.max(size.height * 0.84, size.width * 711 / 1120) * (1 + 0.012 * saloon.walk));
	const t = $derived(props.elapsed / 1000);
	const lamp = (phase: number) => 0.86 + 0.08 * Math.sin(t * 7.1 + phase) + 0.06 * Math.sin(t * 12.7 + phase * 3);
	// the push of air when the doors fly open sets the lanterns going
	const sway = (phase: number) => 0.035 * Math.sin(t * 2.3 + phase) + 0.16 * saloon.light * Math.sin((props.elapsed - OPEN_AT) / 190) * Math.exp(-Math.max(0, props.elapsed - OPEN_AT) / 700);
	const SAND = 0xa9552b;
	const LANTERNS = [{ x: -459, phase: 0 }, { x: 459, phase: 2.1 }];
</script>

<Container zIndex={90}>
	<!-- takes every click while it plays; one hurries it along -->
	<Graphics eventMode="static" onpointerdown={() => props.onhurry()} draw={(g) => g.clear().rect(0, 0, size.width, size.height).fill({ color: 0x140806, alpha: 0.001 })} />
	<!-- (a container of its own, so that what comes late stays behind the saloon) -->
	<Container label="last sun" eventMode="none">
	{#if props.showingGame && pose.moon > 0}
		<Sprite key="sdSunbeam" anchor={{ x: 0.5, y: 0 }} x={size.width * (0.3 + 0.24 * pose.drift)} y={-size.height * 0.06}
			width={size.height * 0.84} height={size.height * 1.15} blendMode="add" alpha={pose.moon * 0.5} eventMode="none" />
		<MainContainer eventMode="none">
			<BoardContainer>
				{#each reels as reel (reel)}
					{@const light = moonReelPose(props.elapsed, reel)}
					{#if light.intensity > 0}
						<Sprite key="bloomGlow" anchor={0.5} x={getSymbolX(reel)} y={boardHeight * 0.5} width={SYMBOL_SIZE * 1.3} height={boardHeight * 1.1}
							tint={0xffa24f} blendMode="add" alpha={light.intensity * 0.42} />
					{/if}
				{/each}
			</BoardContainer>
		</MainContainer>
	{/if}
	</Container>

	<Container label="saloon" alpha={saloon.alpha} visible={saloon.alpha > 0.002} eventMode="none">
		<Sprite key="sdSaloonSky" anchor={{ x: 0.5, y: 0.94 }} x={size.width / 2} y={eye + size.height * 0.1} width={skyH * 1120 / 711} height={skyH} />
		<!-- the street beside and beyond the house -->
		<Graphics y={eye + size.height * 0.1} draw={(g) => g.clear().rect(0, 0, size.width, size.height).fill({ color: SAND })} />
		<Container x={size.width / 2} y={eye} scale={grow(ROOM)}>
			<Sprite key="sdSaloonInside" x={-493} y={-363} width={986} height={764} tint={saloon.light < 1 ? (Math.round(150 + 105 * saloon.light) * 0x010101) : 0xffffff} />
		</Container>
		<Container x={size.width / 2} y={eye} scale={grow(WALL)}>
			<Sprite key="sdSaloonWall" x={-1120} y={-980} width={2240} height={1470} />
			<!-- the ceiling goes on to where the porch, which grows faster, leaves it -->
			<Graphics draw={(g) => g.clear().rect(-876, -420, 1752, 85).fill({ color: 0x6b3518 })} />
			<Sprite key="bloomGlow" anchor={0.5} y={20} width={420} height={520} tint={0xff9c48} blendMode="add" alpha={0.16 + 0.4 * saloon.light} />
			<SaloonDoors swing={saloon.swing} distance={Math.max(0.6, WALL - saloon.walk)} />
			<!-- the room's light falls out over the boards -->
			<Sprite key="bloomGlow" anchor={0.5} y={196} width={620} height={150} tint={0xffa04d} blendMode="add" alpha={0.55 * saloon.light} />
			{#if saloon.puff > 0 && saloon.puff < 1}
				<Cel key="sdDustLand" t={saloon.puff} anchor={{ x: 0.5, y: 0.86 }} y={214} width={560} height={230} alpha={0.6} />
			{/if}
		</Container>
		<Container x={size.width / 2} y={eye} scale={grow(LAMPS)}>
			{#each LANTERNS as l (l.x)}
				<Container x={l.x} y={-318} rotation={sway(l.phase)}>
					<Sprite key="bloomGlow" anchor={0.5} y={100} width={390} height={360} tint={0xff9a3d} blendMode="add" alpha={0.34 * lamp(l.phase)} />
					<Sprite key="sdLantern" anchor={{ x: 0.5, y: 0 }} width={156 * 222 / 520} height={156} />
					<Cel key="sdFlame" frame={Math.floor(t * 11 + l.phase * 5) % 16} anchor={{ x: 0.5, y: 1 }} y={115} width={23} height={31} blendMode="add" alpha={0.95} />
				</Container>
			{/each}
		</Container>
		<Container x={size.width / 2} y={eye} scale={grow(PORCH)} alpha={porchAlpha} visible={porchAlpha > 0.01}>
			<Sprite key="sdSaloonPorch" x={-1120} y={-980} width={2240} height={1470} />
			{#each [0, 1] as n (n)}
				{@const u = (t * (0.07 + n * 0.03) + 0.2 + n * 0.45) % 1}
				<Sprite key="sdDust" anchor={0.5} x={1300 - 2600 * u} y={350 + n * 60} width={1000} height={118} alpha={0.5 * Math.sin(Math.PI * u)} />
			{/each}
		</Container>
	</Container>
</Container>
