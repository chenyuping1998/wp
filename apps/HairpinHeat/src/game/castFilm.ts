import { Container, RenderTexture, type Renderer } from 'pixi.js';
import { CastSpine43 } from './castSpine43';
import type { CastLoaded, CastWho } from './castRig43';

/**
 * 12-26 (castSet.ts): a side figure's rig drawn into one texture, posed at an exact second of a clip. The duel and lap
 * reels tint, grey, fade and shadow their figure as ONE picture, as they did with the drawn sheets: ~20 overlapping
 * layers would show through each other. The anchor is the drawn sheets' (a point between the soles, on the ground line).
 */
/** skeleton units covered: toward the board (rig -x) / away / above / below the feet (the furthest clip shown here, plus room) */
const BOX: Record<CastWho, { toward: number; away: number; top: number; below: number }> = {
	driver: { toward: 440, away: 300, top: 1400, below: 12 },
	// her flag flies to the right, over her folded arm
	rival: { toward: 380, away: 360, top: 1400, below: 12 },
};
/** texture px per skeleton unit (the drawn sheets had 0.506) */
const PX = 0.6;
/** the rest drawing's height in the v25 sheet (px x units per px): the height the reels scale their figure by */
const REST_UNITS: Record<CastWho, number> = { driver: 678 * 1.9759, rival: 658 * 2.0356 };
/** the v25 sheets' anchor in rig units (castBigTimeline fit) */
const ANCHOR: Record<CastWho, { x: number; y: number }> = { driver: { x: -8, y: -2 }, rival: { x: -19, y: 0 } };

export class CastFilm {
	readonly texture: RenderTexture;
	/** the feet in the texture (sprite anchor) */
	readonly anchor: { x: number; y: number };
	/** the standing figure's height in texture px (scale = wanted height / rest) */
	readonly rest: number;
	private readonly rig: CastSpine43;
	private readonly root = new Container();
	private last = '';

	constructor(who: CastWho, loaded: CastLoaded, private readonly renderer: Renderer, label: string) {
		const box = BOX[who];
		const foot = ANCHOR[who];
		this.anchor = { x: (box.toward + foot.x) / (box.toward + box.away), y: (box.top - foot.y) / (box.top + box.below) };
		this.rest = REST_UNITS[who] * PX;
		this.rig = new CastSpine43(loaded.rig, loaded.data, loaded.texture, label);
		this.rig.view.scale.set(PX);
		this.rig.view.position.set(box.toward * PX, box.top * PX);
		this.root.addChild(this.rig.view);
		this.texture = RenderTexture.create({ width: Math.ceil((box.toward + box.away) * PX), height: Math.ceil((box.top + box.below) * PX), resolution: 1 });
		this.pose('idle', 0);
	}

	seconds(clip: string) {
		return this.rig.clipSeconds(clip);
	}

	/** draw the figure `t` s into `clip`; past its end it idles on from idle t = 0 (each big move ends there) */
	pose(clip: string, t: number) {
		const end = this.rig.clipSeconds(clip);
		const [name, at] = clip !== 'idle' && t >= end ? ['idle', t - end] : [clip, t];
		const idle = this.rig.clipSeconds('idle');
		const time = name === 'idle' && idle > 0 ? at % idle : at;
		const key = `${name}@${time.toFixed(4)}`;
		if (key === this.last) return;
		this.last = key;
		this.rig.poseAt(name, time);
		this.renderer.render({ container: this.root, target: this.texture, clear: true, clearColor: [0, 0, 0, 0] });
	}

	destroy() {
		this.rig.destroy();
		this.root.destroy({ children: true });
		this.texture.destroy(true);
	}
}
