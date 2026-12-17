import { Container, Graphics, Sprite, Texture } from 'pixi.js';
import type { SceneItem } from './sceneEvents';

let glowTexture: Texture | undefined;

const softGlow = () => {
	if (glowTexture) return glowTexture;
	const canvas = document.createElement('canvas');
	canvas.width = canvas.height = 96;
	const ctx = canvas.getContext('2d')!;
	const gradient = ctx.createRadialGradient(48, 48, 0, 48, 48, 48);
	gradient.addColorStop(0, '#fff');
	gradient.addColorStop(0.47, 'rgba(255,255,255,0.36)');
	gradient.addColorStop(1, 'rgba(255,255,255,0)');
	ctx.fillStyle = gradient;
	ctx.fillRect(0, 0, 96, 96);
	return (glowTexture = Texture.from(canvas));
};

const frac = (n: number) => n - Math.floor(n);

/** Steam at the street vent and colored reflections from the moving train and rooftop lights. */
export function createSprayAir(scene: 'mg' | 'fg') {
	const room = new Container({ label: 'spray-air' });
	const rooftop = scene === 'fg';
	const sprite = (tint: number, blendMode: 'normal' | 'add') => {
		const item = new Sprite({ texture: softGlow(), tint, blendMode, anchor: 0.5 });
		room.addChild(item);
		return item;
	};
	const reflections = [
		sprite(rooftop ? 0xff52c6 : 0xffa971, 'add'),
		sprite(rooftop ? 0x3ee8e7 : 0x6ee9da, 'add'),
		sprite(rooftop ? 0x5797ff : 0xffc984, 'add'),
	];
	const exhaust = Array.from({ length: rooftop ? 4 : 8 }, (_, i) => ({
		puff: sprite(rooftop ? 0xcca5f5 : 0xbdc7d8, 'normal'),
		phase: frac((i + 1) * 0.618),
	}));

	const trainLights = [
		sprite(rooftop ? 0x73b3ff : 0xffb95e, 'add'),
		sprite(rooftop ? 0x52f8d9 : 0xfedf8e, 'add'),
	];
	for (const light of trainLights) {
		light.label = 'spray:train-light';
		light.setSize(rooftop ? 310 : 460, rooftop ? 175 : 250);
		light.rotation = -0.19;
	}
	const gust = new Graphics({ label: 'spray:street-gust' });
	room.addChild(gust);
	const scraps = Array.from({ length: 12 }, (_, i) => ({
		side: i % 2 === 0 ? -1 : 1,
		phase: frac(i * 0.618),
		life: 3.2 + i % 5 * 0.76,
		size: 2.4 + i % 4 * 1.8,
		color: (rooftop ? [0xc7c6f9, 0x889ad9, 0xf2a0dc] : [0xffdfad, 0xa76d5b, 0xe2eee0])[i % 3],
	}));

	const update = (t: number, landingAge: number, train: readonly SceneItem[]) => {
		const aftershock = landingAge >= 0 && landingAge < 0.55
			? Math.sin(Math.PI * landingAge / 0.55) ** 2 : 0;
		for (const [i, reflection] of reflections.entries()) {
			const u = frac(t / (5.4 + i * 0.85) + i * 0.34);
			const side = i === 1 ? -1 : 1;
			// The third reflection lives in the header so it stays visible in a portrait crop.
			reflection.x = i === 2 ? 990 + (u - 0.5) * 580 : 960 + side * (435 + 220 * u);
			reflection.y = i === 2 ? 84 + 52 * u : (rooftop ? 890 : 796) + 58 * u;
			reflection.rotation = i === 2 ? -0.09 : side * 0.15;
			reflection.setSize(i === 2 ? 260 : 420, i === 2 ? 76 : 170);
			reflection.alpha = Math.sin(Math.PI * u) ** 3 * (0.31 + 0.19 * aftershock);
		}
		for (const [i, light] of trainLights.entries()) {
			const car = train[i % Math.max(1, train.length)];
			if (!car) { light.alpha = 0; continue; }
			const vertices = car.vertices;
			const x = (vertices[0] + vertices[2] + vertices[4] + vertices[6]) / 4 + (rooftop ? i * 140 - 60 : 0);
			light.position.set(x, rooftop ? 649 + i * 67 : 440 + i * 84);
			const fade = Math.min(1, Math.max(0, x / 150, 0), Math.max(0, (1920 - x) / 150));
			light.alpha = car.alpha * fade * (rooftop ? 0.50 : 0.61);
		}
		gust.clear();
		for (const scrap of scraps) {
			const u = frac(t / scrap.life + scrap.phase);
			const wind = Math.sin(t * 1.8 + scrap.phase * 6.28);
			const x = 960 + scrap.side * (816 - u * 273) + 19 * wind;
			const y = (rooftop ? 943 : 970) - u * (145 + 160 * scrap.phase) + 32 * Math.sin(u * 7 + scrap.phase);
			const fold = Math.cos(t * 6.6 + scrap.phase * 9);
			const width = scrap.size * fold;
			const dy = 1.9 + scrap.size * 0.45;
			const alpha = Math.sin(Math.PI * u) ** 2 * (0.64 + aftershock * 0.21);
			gust.poly([x - width, y - dy, x + width, y, x + 0.4 * width, y + dy, x - 0.6 * width, y + 1])
				.fill({ color: scrap.color, alpha });
		}

		for (const { puff, phase } of exhaust) {
			const u = frac(t / (2.4 + phase * 1.3) + phase);
			puff.x = (rooftop ? 1340 : 502) - (rooftop ? 92 : 145) * u + 26 * Math.sin(t * 1.5 + phase * 6);
			puff.y = (rooftop ? 975 : 1012) - (135 + 100 * phase) * u;
			puff.setSize(28 + 146 * u, 26 + 82 * u);
			puff.alpha = Math.sin(Math.PI * u) ** 2 * (rooftop ? 0.17 : 0.29);
		}
	};
	return { room, update };
}
