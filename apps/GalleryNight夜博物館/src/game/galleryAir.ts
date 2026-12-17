import { Container, Sprite, Texture } from 'pixi.js';
import { SCENE_FLOOR, type CeilingPlacement } from './sceneFloor';

let lightTexture: Texture | undefined;
const softLight = () => {
	if (lightTexture) return lightTexture;
	const canvas = document.createElement('canvas');
	canvas.width = canvas.height = 128;
	const ctx = canvas.getContext('2d')!;
	const ramp = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
	ramp.addColorStop(0, '#ffffff');
	ramp.addColorStop(0.21, 'rgba(255,255,255,0.65)');
	ramp.addColorStop(0.59, 'rgba(255,255,255,0.17)');
	ramp.addColorStop(1, 'rgba(255,255,255,0)');
	ctx.fillStyle = ramp;
	ctx.fillRect(0, 0, 128, 128);
	return (lightTexture = Texture.from(canvas));
};

const TAU = Math.PI * 2;
const frac = (n: number) => n - Math.floor(n);

/** Dust visible in the chandelier's warm light or the atrium's cool moonlight. */
export function createGalleryAir(scene: 'mg' | 'fg') {
	const architecture = new Container({ label: 'gallery:architectural-light' });
	const room = new Container({ label: 'gallery-air' });
	const feature = scene === 'fg';
	const origin = feature ? { x: 1161.5, y: 70 } : { x: 1280, y: 205 };
	const makeLight = (color: number, parent = room) => {
		const sprite = new Sprite({ texture: softLight(), anchor: 0.5, tint: color, blendMode: 'add' });
		parent.addChild(sprite);
		return sprite;
	};
	const color = feature ? 0x9fbaff : 0xffcb80;
	const halo = makeLight(color);
	halo.setSize(feature ? 250 : 390, feature ? 235 : 320);
	const shaft = makeLight(feature ? 0xc4c1ff : 0xffdc9b);
	shaft.setSize(feature ? 170 : 280, 595);
	const floor = makeLight(feature ? 0xb5c7ff : 0xffbd75);
	floor.setSize(feature ? 620 : 490, feature ? 185 : 150);
	const reflections = Array.from({ length: 3 }, (_, i) => {
		const beam = makeLight(i === 1 ? color : feature ? 0xc7b8ff : 0xffd69a);
		beam.setSize(38 + 13 * i, 210 + 52 * i);
		beam.rotation = feature ? 0.63 : -0.29 + 0.17 * i;
		return beam;
	});
	const motes = Array.from({ length: 24 }, (_, i) => {
		const sprite = makeLight(i % 3 ? color : 0xffead3);
		const size = 4.5 + 5.5 * frac((i + 1) * 0.236);
		sprite.setSize(size, size);
		return {
			sprite,
			phase: frac((i + 1) * 0.618),
			lane: 2 * frac((i + 1) * 0.414) - 1,
			life: 3.6 + 3 * frac((i + 1) * 0.732),
		};
	});

	const bays = [-1, 1].map((side) => ({
		side,
		wash: makeLight(side < 0 || feature ? 0x9fc8ff : 0xffc36e, architecture),
		facets: Array.from({ length: 5 }, (_, i) =>
			makeLight(i % 2 || feature ? 0xa8c7ff : 0xffdb93, architecture)),
	}));
	for (const bay of bays) {
		bay.wash.setSize(415, 600);
		bay.facets.forEach((facet, i) => facet.setSize(17 + i * 4, 135 + i * 33));
	}
	const update = (t: number, placement: CeilingPlacement | undefined, landingAge: number) => {
		const swing = Math.sin(t * 1.9) * 0.1 + Math.sin(t * 0.8) * 0.035;
		const touch = landingAge >= 0 && landingAge < 0.8 ? Math.sin(Math.PI * landingAge / 0.8) ** 2 : 0;
		const breathe = 0.5 + 0.5 * Math.sin(t * 1.55);
		const scale = placement?.scale ?? 1;
		for (const bay of bays) {
			const { side, wash, facets } = bay;
			// The reflected light fans across separate wall bays on the sides of the reel housing.
			const sweep = Math.sin(t * (feature ? 0.53 : 0.91) + (side > 0 ? 0.6 : 2));
			const crest = 0.56 + 0.44 * Math.sin(t * 1.41 + side);
			const x = 960 + side * 655 + 74 * sweep;
			const y = (feature ? 545 : 473) + 89 * sweep;
			wash.position.set(x, y);
			wash.rotation = side * (0.23 + 0.16 * sweep);
			wash.alpha = 0.09 + 0.14 * crest + 0.19 * touch;
			facets.forEach((facet, i) => {
				const ribbon = Math.sin(t * (1.2 + 0.1 * i) + i * 0.71 + side);
				facet.position.set(x + (i - 2) * (33 + 9 * sweep) + 20 * ribbon, y + i * 28 + 65 * ribbon);
				facet.rotation = side * (0.24 + i * 0.09) + sweep * 0.27;
				facet.alpha = (0.12 + 0.31 * touch) * (0.25 + 0.75 * Math.max(0, ribbon));
			});
		}
		room.position.set(origin.x * scale + (placement?.x ?? 0), origin.y * scale + (placement?.y ?? 0));
		// The mobile fixture scales down to fit the header. Keep the air readable around it.
		room.scale.set(Math.max(scale, feature ? 0.7 : 0.58));
		halo.position.set(swing * 55, 12);
		halo.alpha = 0.16 + 0.105 * breathe + 0.11 * touch;
		shaft.position.set((feature ? -48 : 0) + swing * 120, 190);
		shaft.rotation = (feature ? 0.26 : 0) + swing;
		shaft.alpha = (feature ? 0.205 : 0.15) + 0.11 * breathe + 0.09 * touch;
		// Keep the reflection on the floor plane when the fixture is moved into
		// the portrait header. It trails the source's sway above the board.
		const drift = Math.sin(t * 1.9 - 0.55);
		floor.position.set((feature ? -150 : -34) + drift * 72, (SCENE_FLOOR - room.y - 42) / room.scale.y);
		floor.rotation = (feature ? -0.22 : 0) + 0.06 * drift;
		floor.alpha = (feature ? 0.16 : 0.1) + 0.1 * breathe + 0.065 * touch;
		// A bank of staggered reflections travels with the source. The lower ends
		// stay in the same bay as the fixture when it moves to the phone header.
		reflections.forEach((beam, i) => {
			const sweep = frac(t / (4.8 + 0.72 * i) + i * 0.31);
			beam.x = (i - 1) * 78 + (sweep - 0.5) * (feature ? 210 : 172);
			beam.y = 96 + i * 44 + sweep * 75;
			beam.alpha = Math.sin(Math.PI * sweep) ** 3 * (0.14 + 0.14 * breathe + 0.19 * touch);
		});
		for (const { sprite, phase, lane, life } of motes) {
			const u = frac(t / life + phase);
			const drift = Math.sin(t * 1.8 + phase * TAU) * (10 + u * 20);
			sprite.x = lane * (32 + 125 * u) + drift + u * shaft.x;
			sprite.y = 24 + 350 * u - 13 * Math.sin(t + phase * TAU);
			sprite.alpha = Math.sin(Math.PI * u) ** 2 * (0.42 + 0.24 * breathe + 0.24 * touch);
		}
	};
	return { architecture, room, update };
}
