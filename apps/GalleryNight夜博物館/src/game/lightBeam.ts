/**
 * A beam of the lamp's light (2026-12-25, user: strengthen the conversion with the effects library): a cone that widens from
 * the glass to the wall and ends in a round spot, with the lamp's own folds of light running down it. It was a row of
 * blurred dots, which read as a thin white line.
 * Picture: gn_beam.webp, repeats along its length (design/build_unveil_fx.py, Effekseer CC0 samples).
 */
import { Assets, Mesh, MeshGeometry, Texture } from 'pixi.js';

type Pt = { x: number; y: number };

const SLICES = 14;
/** the last part of the cone closes round: the spot seen at a slant */
const CAP = 0.2;

let picture: Texture = Texture.EMPTY;
let loading: Promise<void> | null = null;
export const loadBeam = () =>
	(loading ??= Assets.load<Texture>(`${import.meta.env.BASE_URL}assets/sprites/wildAlchemyFx/gn_beam.webp`).then((texture) => {
		texture.source.style.addressMode = 'repeat';
		picture = texture;
	}));

export class LightBeam {
	readonly mesh: Mesh<MeshGeometry>;
	private readonly positions = new Float32Array((SLICES + 1) * 4);
	private readonly uvs = new Float32Array((SLICES + 1) * 4);

	constructor(tint = 0xffffff) {
		const indices = new Uint32Array(SLICES * 6);
		for (let i = 0; i < SLICES; i++) indices.set([i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2], i * 6);
		const geometry = new MeshGeometry({ positions: this.positions, uvs: this.uvs, indices });
		// its corners move every frame: drawn from its own buffers, not copied into the sprites' batch
		geometry.batchMode = 'no-batch';
		this.mesh = new Mesh({ geometry, texture: picture });
		this.mesh.tint = tint;
		this.mesh.blendMode = 'add';
		this.mesh.visible = false;
		// whoever clears the layer destroys the mesh; its own geometry goes with it
		(this.mesh as unknown as { once: (event: 'destroyed', done: () => void) => void }).once('destroyed', () => geometry.destroy(true));
	}

	/**
	 * `w0`, `w1`: half its width at the glass and at the wall; `run`: how far the light has run down it (1 = one repeat of
	 * the picture); `scale`: px of beam to one repeat.
	 */
	draw(from: Pt, to: Pt, w0: number, w1: number, run: number, alpha: number, scale: number) {
		const dx = to.x - from.x;
		const dy = to.y - from.y;
		const len = Math.hypot(dx, dy);
		this.mesh.visible = alpha > 0.003 && len > 2;
		if (!this.mesh.visible) return;
		if (this.mesh.texture !== picture) this.mesh.texture = picture;
		const nx = -dy / len;
		const ny = dx / len;
		for (let i = 0; i <= SLICES; i++) {
			// closer together at the round end
			const f = 1 - (1 - i / SLICES) ** 1.6;
			const over = Math.max(0, (f - (1 - CAP)) / CAP);
			const half = (w0 + (w1 - w0) * f) * Math.sqrt(Math.max(0, 1 - over * over));
			const x = from.x + dx * f;
			const y = from.y + dy * f;
			this.positions.set([x + nx * half, y + ny * half, x - nx * half, y - ny * half], i * 4);
			const v = (len * f) / scale - run;
			// the closing end cuts the picture, it does not squeeze it
			const cut = half / Math.max(1e-3, w0 + (w1 - w0) * f) / 2;
			this.uvs.set([0.5 - cut, v, 0.5 + cut, v], i * 4);
		}
		this.mesh.geometry.getBuffer('aPosition').update();
		this.mesh.geometry.getBuffer('aUV').update();
		this.mesh.alpha = alpha;
	}

	destroy() {
		this.mesh.destroy();
	}
}
