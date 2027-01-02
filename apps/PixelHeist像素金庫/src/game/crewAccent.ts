import type { Graphics } from 'pixi.js';
import type { HeroId } from './featureRules';
import { pixelPen } from './heistFx';

// Foot-relative marks, visible only in the held ready stance. Keep the right edge
// inside the crew's existing silhouette budget (75 dots from the anchor).
export function restDetail(g: Graphics, hero: HeroId, step: number) {
	g.clear();
	const box = pixelPen(g, 1);
	const tick = step % 74;
	if (hero === 'hacker') {
		for (let i=0;i<4;i++) box(-31,-91+i*5,2,3,(i+Math.floor(step/3))%4===0 ? 0x49e7fb : 0x741a74);
		if(tick<12) for(let i=0;i<5;i++) box(7+tick-Math.floor(i/2),-120+i,2,1,0xfdfdfd,0.8);
	} else if (hero === 'locksmith') {
		box(-7,-88,3,1,0x49e7fb);
		box(-4,-88,2,1,0xfdfdfd);
		// a glint runs down the key's shank
		if (tick<10) box(24+Math.floor(tick/3),-106+tick,2,2,0xfdfdfd);
	} else {
		for (let i=0;i<3;i++) box(-16+i*2,-59,1,3,(step>>2)%3===i?0xfee9a6:0xfd7c13);
		if (tick<12) for(let i=0;i<5;i++) box(10+tick-Math.floor(i/2),-122+i,2,1,0xfee9a6,0.8);
	}
}

export function crewAccent(g: Graphics, hero: HeroId, step: number) {
	g.clear();
	const box = pixelPen(g, 1);
	const cyan = 0x49e7fb, gold = 0xfedd23, white = 0xfdfdfd;
	if (hero === 'hacker') {
		for (let col = 0; col < 3; col++) {
			const phase = (step + col * 5) % 19;
			if (phase > 11) continue;
			const x = 45 + col * 7;
			const y = -91 - phase * 3;
			for (let i = 0; i < Math.min(4, phase + 1); i++) {
				const w = (col + phase + i) % 3 ? 2 : 4;
				box(x, y + i * 5, w, 3, i === 0 ? white : i === 3 ? 0x01a4f3 : cyan);
			}
		}
	} else if (hero === 'locksmith') {
		const beat = step % 20;
		for (let i = 0; i < 3; i++) {
			const age = beat - i * 3;
			if (age < 0 || age > 6) continue;
			const x = 44 + i * 7 + Math.floor(age / 2);
			const h = 4 + 3 * i;
			const color = age < 3 ? white : cyan;
			box(x, -114 - h, 2, h * 2, color);
			for (const side of [-1, 1]) {
				box(x - 2, -115 + h * side, 2, 3, color);
				box(x - 4, -115 + (h + 3) * side, 2, 3, color);
			}
		}
	} else {
		const beat = step % 17;
		for (const side of [-1, 1]) {
			for (let i = 0; i < 3; i++) {
				const age = beat - i * 2;
				if (age < 0 || age > 5) continue;
				const x = side * (39 + i * 5) + 4;
				const y = -52 - age * 4;
				box(x, y, 2, 6 - age, gold);
				box(x + side * 2, y - 2, 2, 2, 0xfd7c13);
			}
		}
	}
}
