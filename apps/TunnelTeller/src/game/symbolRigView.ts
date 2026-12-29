import { Container, Rectangle, Sprite, Texture } from 'pixi.js';
import { RigActs, type ActKind, type Draw } from './symbolRig';
import { SYMBOL_RIG } from './symbolRigData';

const acts = new RigActs(SYMBOL_RIG);
/** the atlas page cut into its frames, once per loaded page */
const cuts = new WeakMap<Texture, Map<string, { part: Texture; edge: Texture | null }>>();
const cut = (page: Texture, f: string) => {
	let m = cuts.get(page);
	if (!m) cuts.set(page, (m = new Map()));
	let t = m.get(f);
	if (!t) {
		const [x, y, w, h, ex, ey, ew, eh] = SYMBOL_RIG.frames[f];
		const at = (a: number, b: number, c: number, d: number) => new Texture({ source: page.source, frame: new Rectangle(a, b, c, d) });
		m.set(f, (t = { part: at(x, y, w, h), edge: ew ? at(ex, ey, ew, eh) : null }));
	}
	return t;
};

/** where a printed word's part is against its place at rest (cells) */
export type LabelMove = { x: number; y: number; r: number; sx: number; sy: number };

/** One symbol acting: its parts as sprites, all cream cut edges under all parts. Sprites are reused between frames. */
export class SymbolRigView {
	readonly view = new Container({ label: 'symbol-rig' });
	private readonly edges = new Container();
	private readonly parts = new Container();
	private readonly page: Texture;

	constructor(page: Texture) {
		this.page = page;
		this.view.addChild(this.edges, this.parts);
	}

	/** `size` = the drawn width of a cell plate */
	pose(name: string, kind: ActKind, ms: number, size: number) {
		const draws = acts.draw(name, kind, ms);
		const k = size / SYMBOL_RIG.cell;
		let e = 0;
		let p = 0;
		const set = (layer: Container, i: number, texture: Texture, d: Draw, scale: number) => {
			let s = layer.children[i] as Sprite | undefined;
			if (!s) layer.addChild((s = new Sprite({ anchor: 0.5 })));
			s.visible = true;
			s.texture = texture;
			s.position.set(d.x * size, d.y * size);
			s.rotation = d.r;
			s.scale.set(d.sx * scale, d.sy * scale);
		};
		for (const d of draws) {
			const t = cut(this.page, d.f);
			if (d.edge && t.edge) set(this.edges, e++, t.edge, d, k * 2);
			set(this.parts, p++, t.part, d, k);
		}
		for (; e < this.edges.children.length; e++) this.edges.children[e].visible = false;
		for (; p < this.parts.children.length; p++) this.parts.children[p].visible = false;
	}

	destroy() {
		this.view.destroy({ children: true });
	}
}

/** how the part under a printed word has moved (LABEL_PART), null at rest */
export const labelMove = (part: string, name: string, kind: ActKind, ms: number): LabelMove | null => {
	const d = acts.draw(name, kind, ms).find((q) => q.f === part);
	if (!d) return null;
	const [k, n] = part.split('.');
	const [x, y] = SYMBOL_RIG.sym[k].parts[n];
	return { x: d.x - x, y: d.y - y, r: d.r, sx: d.sx, sy: d.sy };
};
/** a part's place at rest (cells) */
export const labelPlace = (part: string) => {
	const [k, n] = part.split('.');
	const [x, y] = SYMBOL_RIG.sym[k].parts[n];
	return { x, y };
};
