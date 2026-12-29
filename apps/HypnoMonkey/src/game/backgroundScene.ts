import { BufferImageSource, Container, Mesh, MeshGeometry, Rectangle, Sprite, Texture } from 'pixi.js';
import { BACKGROUND_SIZE, cloudPosition, ease, mixTint } from './backgroundMotion';
import { circusPropPose, circusBuntingPose, circusLightPose } from './circusBackgroundMotion';
import { PROPS } from './propsRow';

const TAU = Math.PI * 2;
const BUNTING_COLUMNS = 33;
const BUNTING_ROWS = 9;
const BALLOON_COLUMNS = 13;
const BALLOON_ROWS = 21;

function cloth(texture: Texture, columns: number, rows: number, label: string) {
	const positions = new Float32Array(columns * rows * 2);
	const uvs = new Float32Array(positions.length);
	const indices = new Uint32Array((columns - 1) * (rows - 1) * 6);
	let offset = 0;
	for (let row = 0; row < rows; row++) {
		for (let column = 0; column < columns; column++) {
			const index = row * columns + column;
			uvs[index * 2] = column / (columns - 1);
			uvs[index * 2 + 1] = row / (rows - 1);
			if (row < rows - 1 && column < columns - 1) {
				indices.set([index, index + 1, index + columns, index + 1, index + columns + 1, index + columns], offset);
				offset += 6;
			}
		}
	}
	const geometry = new MeshGeometry({ positions, uvs, indices });
	const mesh = new Mesh({ texture, geometry });
	mesh.label = label;
	return { mesh, geometry, positions, uvs };
}

/** One small soft light texture shared by ground shadows and theatre lamps. */
function createFalloffTexture() {
	const size = 48;
	const pixels = new Uint8Array(size * size * 4);
	for (let y = 0; y < size; y++) {
		for (let x = 0; x < size; x++) {
			const distance = Math.hypot((x + .5) / size * 2 - 1, (y + .5) / size * 2 - 1);
			const alpha = Math.round(255 * (1 - ease(distance)) ** 1.45);
			pixels.set([alpha, alpha, alpha, alpha], (y * size + x) * 4);
		}
	}
	return new Texture({ source: new BufferImageSource({ resource: pixels, width: size, height: size, alphaMode: 'premultiplied-alpha' }) });
}

/** The outdoor canvas and indoor stage retain their own painted backgrounds. */
export function createBackgroundScene(textures: Record<string, Texture>) {
	const root = new Container({ label: 'Hypno circus / fixed architecture', eventMode: 'none' });
	const day = new Sprite(textures.mgBgBase);
	const stage = new Sprite(textures.mgBgFree);
	for (const sprite of [day, stage]) {
		sprite.width = BACKGROUND_SIZE.width;
		sprite.height = BACKGROUND_SIZE.height;
		root.addChild(sprite);
	}
	stage.alpha = 0;

	// 12-09 overhaul: the moving pieces of the new backgrounds (design/art-1209/install/build_bg.py).
	// Day: three clouds drift across the sky, a bunch of balloons bobs above the ticket wagon.
	// Big top: two spotlight beams sweep from the canopy, a string of bulbs replaces the bunting.
	const clouds = ([['mgBgCloud1', 260, .075, .17, 1], ['mgBgCloud2', 1180, .135, .125, .72], ['mgBgCloud3', 1760, .045, .09, 1.35]] as const).map(([key, start, y, width, speed]) => {
		const sprite = new Sprite({ texture: textures[key], anchor: .5, label: 'Drifting cloud' });
		root.addChild(sprite);
		return { sprite, start, y, width, speed };
	});
	const floatBalloons = new Sprite({ texture: textures.mgBgBalloonsFloat, anchor: { x: .5, y: .1 }, label: 'Balloon bunch over the wagon' });
	root.addChild(floatBalloons);
	const beams = (['mgBgBeamL', 'mgBgBeamR'] as const).map((key, i) => {
		const sprite = new Sprite({ texture: textures[key], anchor: { x: i ? .78 : .22, y: .02 }, blendMode: 'add', label: 'Big-top spotlight beam' });
		root.addChild(sprite);
		return sprite;
	});

	const falloff = createFalloffTexture();
	const pool = (label: string, tint: number, blendMode: 'normal' | 'add') => {
		const sprite = new Sprite({ texture: falloff, label, tint, blendMode, anchor: .5 });
		root.addChild(sprite);
		return sprite;
	};
	const lights = [
		pool('West stage footlight', 0xffc371, 'add'),
		pool('East stage footlight', 0xd291f4, 'add'),
		pool('Warm canopy light', 0xffcb83, 'add'),
	];
	const signShadow = pool('Sign contact shadow', 0x563520, 'normal');
	const balloonShadow = pool('Balloon contact shadow', 0x563520, 'normal');

	const bunting = cloth(textures.mgBgCloud, BUNTING_COLUMNS, BUNTING_ROWS, 'Cloth pennants / fixed rope');
	root.addChild(bunting.mesh);
	const bulbs = cloth(textures.mgBgBulbs, BUNTING_COLUMNS, BUNTING_ROWS, 'Big-top bulb string / fixed ties');
	root.addChild(bulbs.mesh);
	const sign = new Container({ label: 'Rotating spiral sign' });
	root.addChild(sign);
	// The face rotates at its own axle while the painted wooden stand stays fixed.
	const source = textures.mgBgTourist;
	const faceEnd = .48;
	const faceTop = .026;
	const faceTexture = new Texture({ source: source.source, frame: new Rectangle(0, source.height * faceTop, source.width, source.height * (faceEnd - faceTop)) });
	const standTexture = new Texture({ source: source.source, frame: new Rectangle(0, source.height * faceEnd, source.width, source.height * (1 - faceEnd)) });
	const stand = new Sprite({ texture: standTexture, anchor: { x: .5, y: 1 } });
	stand.width = PROPS.signWidth;
	stand.height = 280 * (1 - faceEnd);
	sign.addChild(stand);
	const face = new Sprite({ texture: faceTexture, anchor: .5 });
	face.width = PROPS.signWidth;
	face.height = 280 * (faceEnd - faceTop);
	face.position.set(0, -stand.height - face.height / 2);
	sign.addChild(face);

	const balloons = cloth(textures.mgBgIcecream, BALLOON_COLUMNS, BALLOON_ROWS, 'Wind in balloons / fixed sandbag');
	root.addChild(balloons.mesh);

	let elapsed = 0;
	let nightness = 0;
	let target = 0;
	let reduced = false;
	let disposed = false;
	let burstAge = 2;
	let energy = 1;
	let focused = false;
	let accentAge = .85;
	let accentStrength = 0;
	let signRotation = 0;
	let balloonRotation = 0;
	let buntingRotation = 0;

	let viewWidth = BACKGROUND_SIZE.width as number;
	let viewHeight = BACKGROUND_SIZE.height as number;
	let left = 0;
	let top = 0;
	let ground = 1000;
	let signX = 200;
	let balloonX = 280;
	let propScale = 1;
	let bannerWidth = 1650;
	let bannerHeight = 145;
	let bulbHeight = 145;
	let balloonFloatX = 120;
	let balloonFloatY = 200;
	let portrait = false;

	function wavePennants(time: number, string = bunting, height = bannerHeight, swing = 1) {
		const wind = circusBuntingPose(time * 1.8) / .008;
		for (let i = 0; i < string.uvs.length; i += 2) {
			const u = string.uvs[i];
			const v = string.uvs[i + 1];
			// Weight starts below the sagging rope and goes to zero at the two ties.
			const tieHeight = .13 + .28 * Math.sin(Math.PI * u);
			const clothWeight = ease((v - tieHeight) / .48) * Math.sin(Math.PI * u) ** .55;
			const wave = Math.sin(time * (2.65 - nightness * .5) - u * 13 + nightness * 1.4);
			const fold = Math.sin(time * 5.05 + u * 23 + v * 3);
			string.positions[i] = (u - .5) * bannerWidth + clothWeight * height * swing * (.085 * wave + .032 * wind);
			string.positions[i + 1] = v * height + clothWeight * height * swing * (.155 * wave + .049 * fold);
		}
		string.geometry.getBuffer('aPosition').update();
		if (string === bunting) buntingRotation = wind;
	}

	function swayBalloons(time: number, ring: number) {
		const width = PROPS.balloonWidth * propScale;
		const height = PROPS.balloonHeight * propScale;
		const drift = Math.sin(time * 1.64 + .7) * .106 + Math.sin(time * 2.86) * .034;
		balloonRotation = drift + ring * .13;
		for (let i = 0; i < balloons.uvs.length; i += 2) {
			const u = balloons.uvs[i];
			const v = balloons.uvs[i + 1];
			// The bag and the knots at the base do not move. The cords and top
			// drift together. A second small phase gives the balloons some give.
			const weight = ease((.86 - v) / .86);
			const stretch = Math.sin(time * 2.1 + u * 3.2 - v * 2) * .045;
			balloons.positions[i] = (u - .5) * width + weight * height * (balloonRotation + (u - .5) * stretch);
			balloons.positions[i + 1] = (v - 1) * height + weight * height * (Math.sin(time * 2.43 + u * 4.2) * .034 + ring * .023);
		}
		balloons.geometry.getBuffer('aPosition').update();
	}

	function lightStage(time: number, accent: number) {
		const footWidth = viewWidth * (portrait ? .30 : .21);
		const footHeight = viewHeight * (portrait ? .115 : .18);
		for (let i = 0; i < lights.length; i++) {
			const sprite = lights[i];
			const pulse = circusLightPose(time * 1.6, i);
			if (i === 2) {
				sprite.position.set(left + viewWidth * (.15 + .07 * Math.sin(time * .87)), top + viewHeight * (portrait ? .139 : .18));
				sprite.width = viewWidth * (portrait ? .43 : .27);
				sprite.height = viewHeight * .215;
			} else {
				const path = Math.sin(time * (.97 + i * .24) + i * 2.1);
				// Both floor throws stay away from the landscape cast. Portrait
				// has a full open floor beneath the reels.
				const center = portrait ? [.24, .74][i] : [.095, .185][i];
				sprite.position.set(left + viewWidth * (center + (portrait ? .09 : .07) * path), ground - footHeight * .31);
				sprite.width = footWidth * (1 + .13 * path);
				sprite.height = footHeight;
			}
			const concentration = .32 + energy * .68;
			const stageLight = nightness * (pulse.alpha * .55 + accent * .18);
			// The plaza gets one warm reflection on impact. The three moving
			// lights belong to the indoor stage, with their own idle cycle.
			const plazaReflection = i === 0 ? (1 - nightness) * accent * .16 : 0;
			sprite.alpha = (stageLight + plazaReflection) * concentration * (reduced ? .36 : 1);
			sprite.visible = sprite.alpha > .001;
		}
	}

	function update(seconds: number) {
		if (disposed) return;
		const dt = Math.min(.1, Math.max(0, seconds));
		energy += ((focused ? .22 : 1) - energy) * (1 - Math.exp(-dt * 8));
		if (!reduced) {
			elapsed += dt * energy;
			burstAge = Math.min(2, burstAge + dt);
			accentAge = Math.min(.85, accentAge + dt);
		}
		nightness += Math.sign(target - nightness) * Math.min(Math.abs(target - nightness), dt / .7);
		stage.alpha = nightness;
		const time = reduced ? 0 : elapsed;
		const response = reduced ? 0 : Math.sin(burstAge * 12) * Math.exp(-burstAge * 3.6);
		const accent = reduced ? 0 : Math.sin(Math.PI * accentAge / .85) * accentStrength;
		face.rotation = circusPropPose(time * 2.45, reduced ? 2 : burstAge).signRotation % TAU;
		signRotation = face.rotation;
		sign.position.set(signX, ground);
		sign.scale.set(propScale);

		balloons.mesh.position.set(balloonX, ground);
		bunting.mesh.tint = mixTint(0xffffff, 0xffdbbe, nightness * .5);
		balloons.mesh.tint = mixTint(0xffffff, 0xffe1bb, nightness * .45);
		sign.tint = mixTint(0xffffff, 0xffe6ca, nightness * .45);
		bunting.mesh.alpha = 1 - nightness;
		bulbs.mesh.alpha = nightness;
		if (bunting.mesh.alpha > .001) wavePennants(time);
		if (bulbs.mesh.alpha > .001) wavePennants(time, bulbs, bulbHeight, .45);
		bulbs.mesh.tint = mixTint(0xffffff, 0xfff0c4, .5 + .5 * Math.sin(time * 2.2));
		for (const cloud of clouds) {
			const w = viewWidth * cloud.width * (portrait ? 1.6 : 1);
			cloud.sprite.width = w;
			cloud.sprite.height = w * cloud.sprite.texture.height / cloud.sprite.texture.width;
			cloud.sprite.position.set(cloudPosition(time * cloud.speed, cloud.start, w), top + viewHeight * cloud.y);
			cloud.sprite.alpha = 1 - nightness;
		}
		floatBalloons.position.set(balloonFloatX, balloonFloatY + Math.sin(time * .9) * 7 + response * 10);
		floatBalloons.rotation = Math.sin(time * .7 + .4) * .045 + response * .06;
		floatBalloons.alpha = 1 - nightness;
		beams.forEach((beam, i) => {
			beam.rotation = (i ? -1 : 1) * (.2 + .13 * Math.sin(time * .42 + i * 1.9)); // time stands still when reduced
			beam.alpha = nightness * (.2 + .08 * Math.sin(time * 1.3 + i) + accent * .2);
			beam.visible = beam.alpha > .001;
		});
		swayBalloons(time, response);
		lightStage(time, accent);
	}

	function setBounds(width: number, height: number, figureHeight = height * .65, groundY = height * .87, clearLeft = 0) {
		const scale = Math.max(width / BACKGROUND_SIZE.width, height / BACKGROUND_SIZE.height);
		root.scale.set(scale);
		root.position.set((width - BACKGROUND_SIZE.width * scale) / 2, (height - BACKGROUND_SIZE.height * scale) / 2);
		viewWidth = width / scale;
		viewHeight = height / scale;
		left = -root.x / scale;
		top = -root.y / scale;
		portrait = width < height;
		ground = (groundY - root.y) / scale;
		propScale = figureHeight * PROPS.size / (PROPS.balloonHeight * scale);
		bannerWidth = viewWidth * (portrait ? .91 : .96);
		// strings keep their painted proportions (the 12-09 strings are long and shallow)
		bannerHeight = Math.min(bannerWidth * textures.mgBgCloud.height / textures.mgBgCloud.width, viewHeight * (portrait ? .105 : .142));
		bulbHeight = Math.min(bannerWidth * textures.mgBgBulbs.height / textures.mgBgBulbs.width, viewHeight * (portrait ? .105 : .142));
		bunting.mesh.position.set(left + viewWidth / 2, top + viewHeight * (portrait ? .036 : .012));
		bulbs.mesh.position.set(left + viewWidth / 2, top + viewHeight * (portrait ? .036 : .012));
		const floatHeight = viewHeight * (portrait ? .1 : .2);
		floatBalloons.height = floatHeight;
		floatBalloons.width = floatHeight * textures.mgBgBalloonsFloat.width / textures.mgBgBalloonsFloat.height;
		balloonFloatX = left + viewWidth * (portrait ? .1 : .055);
		balloonFloatY = top + viewHeight * (portrait ? .1 : .17);
		beams.forEach((beam, i) => {
			beam.height = viewHeight * (portrait ? .62 : .95);
			beam.width = beam.height * beam.texture.width / beam.texture.height;
			beam.position.set(left + viewWidth * (i ? .84 : .16), top - viewHeight * .01);
		});

		if (clearLeft > 0) {
			const signWidth = PROPS.signWidth * propScale;
			const balloonWidth = PROPS.balloonWidth * propScale;
			const gap = PROPS.gap * balloonWidth;
			signX = left + clearLeft / scale + gap + signWidth / 2;
			balloonX = signX + signWidth / 2 + gap + balloonWidth / 2;
		} else {
			signX = left + Math.min(160, viewWidth * .12);
			balloonX = left + viewWidth - Math.min(190, viewWidth * .13);
		}
		signShadow.position.set(signX, ground);
		signShadow.width = 110 * propScale;
		signShadow.height = 29 * propScale;
		signShadow.alpha = .27;
		balloonShadow.position.set(balloonX, ground);
		balloonShadow.width = 94 * propScale;
		balloonShadow.height = 32 * propScale;
		balloonShadow.alpha = .28;
		update(0);
	}

	setBounds(BACKGROUND_SIZE.width, BACKGROUND_SIZE.height);
	return {
		root,
		update,
		setBounds,
		setNight(value: boolean) { target = value ? 1 : 0; },
		setReducedMotion(value: boolean) { reduced = value; update(0); },
		setFocus(value: boolean) { focused = value; },
		accent(strength = .4) {
			if (disposed || reduced) return;
			accentAge = 0;
			accentStrength = Math.max(0, Math.min(1, strength));
		},
		burstProps() {
			if (disposed || reduced || burstAge < 2) return false;
			burstAge = 0;
			update(0);
			return true;
		},
		snapshot() {
			return {
				elapsed, nightness, burstAge, reduced, energy,
				architecture: { x: day.x, y: day.y, rotation: day.rotation },
				faceRotation: signRotation, balloonRotation, buntingRotation,
				bunting: Array.from(bunting.positions),
				balloons: Array.from(balloons.positions),
				lights: lights.map(light => ({ x: light.x, y: light.y, alpha: light.alpha })),
				props: [280, 300].map(height => ({ height: height * propScale * root.scale.y, groundY: root.y + ground * root.scale.y })),
			};
		},
		destroy() {
			if (disposed) return;
			disposed = true;
			root.destroy({ children: true });
			bunting.geometry.destroy();
			bulbs.geometry.destroy();
			balloons.geometry.destroy();
			faceTexture.destroy();
			standTexture.destroy();
			falloff.destroy(true);
		},
	};
}
