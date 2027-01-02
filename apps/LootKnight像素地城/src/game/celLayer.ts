import { Container, Sprite, type Texture } from 'pixi.js';

type Pose = { flipX?: boolean; flipY?: boolean; scaleX?: number; scaleY?: number; alpha?: number; /** not held to the dot grid (a plate that is being stamped) */ loose?: boolean };

/**
 * Pixel drawings put up anew on every frame: `start`, `put` in drawing order, `finish`. One sprite a drawing, kept and
 * used again, so a board full of lines and coins costs no component and no texture of its own (12-25, WinLines.svelte).
 */
export class CelLayer extends Container {
	private used = 0;
	private readonly find: (key: string) => Texture | undefined;
	private readonly dot: number;

	/** `dot`: one pixel of the art in the parent's units */
	constructor(find: (key: string) => Texture | undefined, dot: number) {
		super();
		this.find = find;
		this.dot = dot;
	}

	start() {
		this.used = 0;
	}

	put(key: string, x: number, y: number, { flipX, flipY, scaleX = 1, scaleY = 1, alpha = 1, loose }: Pose = {}) {
		const texture = this.find(key);
		if (!texture) return;
		let sprite = this.children[this.used] as Sprite | undefined;
		if (!sprite) this.addChild((sprite = new Sprite()));
		this.used++;
		const { dot } = this;
		// a drawing's anchor is the middle of a pixel, half a (stretched) dot in from the point it is put at
		const snap = (value: number, stretch: number) => (loose ? value : Math.round(value / dot) * dot) + (dot / 2) * stretch;
		sprite.texture = texture;
		sprite.anchor.copyFrom(texture.defaultAnchor ?? { x: 0.5, y: 0.5 });
		sprite.position.set(snap(x, scaleX), snap(y, scaleY));
		sprite.scale.set(dot * scaleX * (flipX ? -1 : 1), dot * scaleY * (flipY ? -1 : 1));
		sprite.alpha = alpha;
		sprite.visible = true;
	}

	finish() {
		for (let i = this.used; i < this.children.length; i++) this.children[i].visible = false;
	}

	override destroy() {
		super.destroy({ children: true });
	}
}
