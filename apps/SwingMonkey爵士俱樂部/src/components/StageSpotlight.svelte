<script lang="ts" module>
	type EdgeRect = { x: number; y: number; width: number; height: number };
	export type BackgroundEdges = {
		width: number;
		gutter: number;
		top: number;
		left: EdgeRect[];
		right: EdgeRect[];
	};
</script>

<script lang="ts">
	import { Container, Graphics, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import { notesHeardAt, noteEnergy } from '../game/jazzBand';
	import { BG_CANVAS } from '../game/meshWin/bgProps';
	import { beatsHeard, secondsSinceBeat } from '../game/musicClock';

	type Size = { width: number; height: number };
	type Plate = Size & { x: number; y: number };
	const props: { plate: Plate; viewport: Size; edges: BackgroundEdges } = $props();
	const context = getContext();
	const app = getContextApp();
	const parent = getContextParent();

	const SWEEP_MS = 2350;
	let winAt = -Infinity;
	let strength = 0;
	let hasWin = false;
	let heard: number[] = [];
	let tension = false;

	const winSweep = (amount: number) => {
		if (amount <= 0) return;
		const intensity = Math.min(1, 0.62 + Math.log10(1 + amount / 100) * 0.2);
		if (hasWin) {
			strength = Math.max(strength, intensity);
			return;
		}
		hasWin = true;
		strength = intensity;
		winAt = performance.now();
	};
	const reset = () => {
		hasWin = false;
		heard = [];
		tension = false;
	};
	context.eventEmitter.subscribeOnMount({
		winLinesShow: ({ audible, wins }) => {
			if (!audible) return;
			winSweep(wins.reduce((total, win) => total + win.win, 0));
		},
		backgroundWin: ({ amount }) => winSweep(amount),
		soundJazzNotes: ({ notes }) => {
			heard = [...heard.filter((at) => at > performance.now() - 380), ...notesHeardAt(notes)];
		},
		soundReelTensionStart: () => { tension = true; },
		soundReelTensionStop: () => { tension = false; },
		boardWinAnimCancel: reset,
		soundSpinCut: reset,
	});

	// Bake the light falloff once. Moving and widening these sprites takes no per-frame filters.
	const makeBeam = () => {
		const canvas = document.createElement('canvas');
		canvas.width = 128;
		canvas.height = 256;
		const ctx = canvas.getContext('2d')!;
		const pixels = ctx.createImageData(canvas.width, canvas.height);
		for (let y = 0; y < canvas.height; y++) {
			const along = y / (canvas.height - 1);
			const halfWidth = 0.035 + 0.46 * along;
			const falloff = Math.min(1, along / 0.16, (1 - along) / 0.17) * (0.88 - 0.34 * along);
			for (let x = 0; x < canvas.width; x++) {
				const across = Math.abs(x / (canvas.width - 1) - 0.5) / halfWidth;
				const edge = Math.max(0, 1 - across ** 2) ** 1.7;
				const i = (y * canvas.width + x) * 4;
				pixels.data[i] = pixels.data[i + 1] = pixels.data[i + 2] = 255;
				pixels.data[i + 3] = Math.round(255 * edge * falloff);
			}
		}
		ctx.putImageData(pixels, 0, 0);
		return Texture.from(canvas);
	};

	const makeGlow = () => {
		const canvas = document.createElement('canvas');
		canvas.width = canvas.height = 128;
		const ctx = canvas.getContext('2d')!;
		const glow = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
		glow.addColorStop(0, 'rgba(255,255,255,0.94)');
		glow.addColorStop(0.42, 'rgba(255,255,255,0.56)');
		glow.addColorStop(0.76, 'rgba(255,255,255,0.16)');
		glow.addColorStop(1, 'rgba(255,255,255,0)');
		ctx.fillStyle = glow;
		ctx.fillRect(0, 0, 128, 128);
		return Texture.from(canvas);
	};

	onMount(() => {
		const ticker = app.stateApp.pixiApplication?.ticker;
		if (!ticker) return;
		const beamTexture = makeBeam();
		const glowTexture = makeGlow();
		const root = new Container({ label: 'stage edge lighting', eventMode: 'none' });
		const sides = [-1, 1].map((direction) => {
			const label = direction < 0 ? 'left' : 'right';
			const group = new Container({ label: `stage ${label} lighting` });
			const mask = new Graphics({ label: `stage ${label} mask` });
			const beam = new Sprite({ texture: beamTexture, anchor: { x: 0.5, y: 0 }, blendMode: 'add', label: 'sweeping beam' });
			const reflection = new Sprite({ texture: glowTexture, anchor: 0.5, blendMode: 'add', label: 'stage reflection' });
			const overheadGlow = new Sprite({ texture: glowTexture, anchor: 0.5, blendMode: 'add' });
			const flecks = Array.from({ length: 16 }, (_, i) => {
				const sprite = new Sprite({ texture: glowTexture, anchor: 0.5, tint: 0xffd5a0, blendMode: 'add' });
				const seed = (i * 0.618034 + direction * 0.19 + 1) % 1;
				return { sprite, seed };
			});
			group.addChild(beam, reflection, overheadGlow, ...flecks.map(({ sprite }) => sprite));
			root.addChild(group, mask);
			group.mask = mask;
			return { direction, group, mask, beam, reflection, overheadGlow, flecks };
		});
		parent.parent.addChild(root);

		const [artWidth, artHeight] = BG_CANVAS;
		const started = performance.now();
		let focus = 0;
		let previous = started;
		let lastEdges: BackgroundEdges | undefined;
		const tick = () => {
			const { width, height } = props.viewport;
			const edges = props.edges;
			const { width: sideWidth } = edges;
			root.visible = edges.left.length > 0;
			if (!root.visible) return;
			if (edges !== lastEdges) {
				lastEdges = edges;
				for (const { direction, group, mask } of sides) {
					const isLeft = direction < 0;
					group.x = isLeft ? 0 : width - sideWidth;
					mask.clear();
					for (const rect of isLeft ? edges.left : edges.right) mask.rect(rect.x, rect.y, rect.width, rect.height);
					mask.fill(0xffffff);
				}
			}

			const now = performance.now();
			const dt = Math.min(100, now - previous);
			previous = now;
			const t = (now - started) / 1000;
			const progress = Math.min(1, (now - winAt) / SWEEP_MS);
			const swell = progress < 1 ? Math.sin(Math.PI * progress ** 0.7) ** 2 * strength : 0;
			focus += ((tension ? 1 : 0) - focus) * (1 - Math.exp(-dt / 250));
			const notes = noteEnergy(now, heard, 370);
			const sinceBeat = secondsSinceBeat();
			const strongBeat = Math.floor(beatsHeard()) % 2 === 0;
			const beat = sinceBeat < 0 ? 0 : Math.exp(-sinceBeat * 6) * (strongBeat ? 1 : 0.4);
			const feature = context.stateGame.gameType === 'freegame';
			const art = props.plate;
			const floorY = art.y + art.height * (771 / artHeight);
			const lampY = Math.max(art.y, -height * 0.09) - height * 0.085;
			const unit = Math.min(1.6, art.width / artWidth);

			for (const { direction, beam, reflection, overheadGlow, flecks } of sides) {
				const isLeft = direction < 0;
				const phase = isLeft ? 0.3 : 2.4;
				const swing = Math.sin(t * (feature ? 1.55 : 1.25) + phase);
				const aim = 0.5 + 0.26 * swing * (1 - focus * 0.45);
				const sweep = aim + 0.24 * swell * Math.cos(Math.PI * progress + phase);
				const tipX = sideWidth * Math.max(0.13, Math.min(0.87, sweep));
				const lampX = sideWidth * (isLeft ? 0.24 : 0.76);
				const throwX = tipX - lampX;
				const throwY = floorY - lampY;
				const energy = swell * 0.36 + notes * 0.15 + beat * (0.06 + swell * 0.09) + focus * 0.16;
				const color = feature ? (isLeft ? 0xffb15a : 0xff718c) : (isLeft ? 0xffda96 : 0xffa55f);
				beam.tint = color;
				beam.position.set(lampX, lampY);
				beam.rotation = -Math.atan2(throwX, throwY);
				beam.width = Math.min(sideWidth * (0.96 + swell * 0.23), 510 * unit);
				beam.height = Math.hypot(throwX, throwY);
				beam.alpha = Math.min(0.9, (feature ? 0.47 : 0.40) + 0.06 * swing + energy);

				reflection.tint = color;
				reflection.position.set(tipX, floorY);
				reflection.width = Math.min(sideWidth * (0.86 + swell * 0.22), 440 * unit);
				reflection.height = (78 + 24 * swell) * art.height / artHeight;
				reflection.alpha = 0.27 + energy * 0.95;

				overheadGlow.tint = color;
				overheadGlow.position.set(tipX, edges.top * (0.39 + swing * 0.12));
				overheadGlow.width = sideWidth * 0.95;
				overheadGlow.height = Math.min(height * 0.34, edges.top * 1.15);
				overheadGlow.alpha = (1 - edges.gutter / sideWidth) * (0.31 + energy * 0.73);

				for (const { sprite, seed } of flecks) {
					const rise = (t * (0.034 + 0.027 * seed) + seed) % 1;
					sprite.x = sideWidth * (0.5 + 0.39 * Math.sin(seed * 72 + phase + t * 0.73));
					sprite.y = floorY - height * (0.08 + 0.53 * rise);
					sprite.scale.set((4.5 + 5 * seed + 4 * swell) * unit / 128);
					sprite.alpha = Math.sin(Math.PI * rise) ** 2
						* (0.13 + 0.37 * (1 - Math.min(1, Math.abs(sprite.x - tipX) / (sideWidth * 0.48))) + energy * 0.5);
				}
			}
		};
		tick();
		ticker.add(tick);
		return () => {
			ticker.remove(tick);
			root.destroy({ children: true });
			beamTexture.destroy(true);
			glowTexture.destroy(true);
		};
	});
</script>
