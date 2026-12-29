import { centres, weight } from './castFollow';
/**
 * The cast's hand-drawn acts on a bendable mesh (game/flowWarp.ts, 12-24): what CastAlchemy drew as a Sprite, with the
 * same anchor / scale / rotation / position handles, plus `setWarp`. One texture at a time; a drawing with no warp is
 * one quad unless it has secondary motion.
 */
import { Mesh, MeshGeometry, Texture, type DestroyOptions } from 'pixi.js';
import type { Warp } from './flowWarp';

const build = (cols: number, rows: number) => {
	const nx = cols + 1;
	const uvs = new Float32Array(nx * (rows + 1) * 2);
	for (let r = 0; r <= rows; r++)
		for (let c = 0; c <= cols; c++) {
			uvs[(r * nx + c) * 2] = c / cols;
			uvs[(r * nx + c) * 2 + 1] = r / rows;
		}
	const indices = new Uint32Array(cols * rows * 6);
	let k = 0;
	for (let r = 0; r < rows; r++)
		for (let c = 0; c < cols; c++) {
			const a = r * nx + c;
			indices.set([a, a + 1, a + nx, a + 1, a + nx + 1, a + nx], k);
			k += 6;
		}
	const geometry = new MeshGeometry({ positions: new Float32Array(nx * (rows + 1) * 2), uvs, indices });
	// One way of drawing for every size, as in WarpSprite. By default pixi batches only meshes of up to 100 points, so a
	// change of grid also changed the way: when that fell on a frame that rebuilt the draw list, pixi added the mesh by its
	// old way and updated it by the new one, threw (undefined.setTexture) and never drew again: a black screen (12-29).
	geometry.batchMode = 'batch';
	return geometry;
};

export class DrawnMesh extends Mesh<MeshGeometry> {
	private cols = 1;
	private rows = 1;
	private ax = 0;
	private ay = 0;
	private laid = '';
	/** one geometry per grid size, kept for the mesh's life: an act goes through a handful of sizes many times over */
	private geos = new Map<string, MeshGeometry>();
	/** the Sprite's anchor: the rig origin in the drawing, as fractions of its size */
	readonly anchor = {
		set: (x: number, y: number) => {
			this.ax = x;
			this.ay = y;
			this.pivot.set(x * this.texture.width, y * this.texture.height);
		},
	};

	constructor() {
		super({ geometry: build(1, 1), texture: Texture.EMPTY });
		this.geos.set('1x1', this.geometry);
	}

	/** bend the drawing on show (null: as drawn). Call after `texture` and `anchor` are set for the frame. */
	setWarp(warp: Warp | null, drawing: string, dy: number) {
		const w = this.texture.width;
		const h = this.texture.height;
		const usable = warp && warp.grid.tw === w && warp.grid.th === h ? warp : null;
		const centre = centres[drawing];
		const [cx, cy, rx = 30, ry = 18] = centre ?? [0, 0];
		const c = usable ? usable.grid.cols : centre ? 20 : 1;
		const r = usable ? usable.grid.rows : centre ? 40 : 1;
		const sig = `${dy.toFixed(3)}:${this.texture.uid}:${c}x${r}:${usable ? usable.amount.toFixed(4) : 0}`;
		if (sig === this.laid) return;
		this.laid = sig;
		if (c !== this.cols || r !== this.rows) {
			const key = `${c}x${r}`;
			let geo = this.geos.get(key);
			if (!geo) this.geos.set(key, (geo = build(c, r)));
			this.geometry = geo;
			// pixi tells two geometries apart only by their length, and not at all on a frame that rebuilds the list
			const group = this.parentRenderGroup;
			if (group) group.structureDidChange = true;
			this.cols = c;
			this.rows = r;
		}
		const pos = this.geometry.positions;
		const nx = c + 1;
		const d = usable?.grid.d;
		const k = usable?.amount ?? 0;
		for (let j = 0; j <= r; j++)
			for (let i = 0; i <= c; i++) {
				const v = (j * nx + i) * 2;
				pos[v] = (i / c) * w + (d ? d[v] * k : 0);
				pos[v + 1] = (j / r) * h + (d ? d[v + 1] * k : 0);
				if (centre) pos[v + 1] += dy * weight(((100 * i) / c - cx) / rx, ((200 * j) / r - cy) / ry);
			}
		this.geometry.getBuffer('aPosition').update();
		this.pivot.set(this.ax * w, this.ay * h);
	}

	override destroy(options?: DestroyOptions) {
		const all = [...this.geos.values()];
		this.geos.clear();
		super.destroy(options);
		for (const geo of all) geo.destroy();
	}
}
