/**
 * The framed cards as Spine 4.3 skeletons (2026-11-23, acts rewritten 2026-12-25): design/qa_symbols/
 * build_gallery_symbols.mjs writes static/assets/symbolSpine/<id>.json (weighted meshes on itemBase / itemMid /
 * itemTop / look and on each card's own loose parts, clips win / idle / land, every frame keyed: no physics) and
 * index.json. The textures are the cut parts already in static/assets/artBriefSymbols, one per attachment path.
 * ArtBriefSymbol plays these when the card has one and falls back to its pixi part stack when it does not. Parsed
 * once per card; one skeleton per cell that is acting.
 */
import { Assets, type Texture } from 'pixi.js';
import { CastSpine43, readCastData, type CastRig } from './castSpine43';

type Entry = { json: CastRig; data: ReturnType<typeof readCastData>; textures: Map<string, Texture>; clips: Record<string, number> };
type Index = { symbols: Record<string, { file: string; clips: Record<string, number> }> };

const root = () => `${import.meta.env.BASE_URL}assets/`;
let index: Promise<Index | null> | null = null;
const cache = new Map<string, Promise<Entry | null>>();

const loadIndex = () =>
	(index ??= fetch(`${root()}symbolSpine/index.json`)
		.then((r) => (r.ok ? (r.json() as Promise<Index>) : null))
		.catch(() => null));

export function loadSymbolSpine(id: string): Promise<Entry | null> {
	let p = cache.get(id);
	if (!p) {
		p = (async () => {
			const idx = await loadIndex();
			const meta = idx?.symbols[id];
			if (!meta) return null;
			const r = await fetch(`${root()}symbolSpine/${meta.file}`);
			if (!r.ok) return null;
			const json = (await r.json()) as CastRig & { skins: { attachments: Record<string, Record<string, { path?: string }>> }[] };
			// attachment name → its image (a glow copy is named <part>_glow and draws <part>)
			const pathOf = new Map<string, string>();
			for (const slot of Object.values(json.skins[0].attachments)) for (const [name, att] of Object.entries(slot)) pathOf.set(name, att.path ?? name);
			const files = new Map<string, Texture>();
			await Promise.all([...new Set(pathOf.values())].map(async (f) => files.set(f, await Assets.load<Texture>(`${root()}artBriefSymbols/${f}.png`))));
			const textures = new Map<string, Texture>();
			for (const [name, f] of pathOf) textures.set(name, files.get(f)!);
			return { json, data: readCastData(json), textures, clips: meta.clips };
		})().catch((e) => {
			console.error(`Symbol Spine ${id} failed`, e);
			return null;
		});
		cache.set(id, p);
	}
	return p;
}

// 2026-12-25: every stop puts up to 36 cards on stage for 0.6 s, and each of them used to be built (a skeleton and
// 8 to 20 meshes with their buffers) and thrown away again. They are kept and lent out; the shelf holds a few of each
// card, the rest of a crowded board is built as before.
const SHELF = 6;
const shelf = new Map<string, CastSpine43[]>();
/** card px (512) the window opens above its frame's top edge in a win: a quarter of a card over the card itself */
const RISE = 230;

/** `polygon` = the frame's window in card px (512), empty for a card without one */
export const borrowSymbolActor = (id: string, entry: Entry, polygon: number[]): CastSpine43 => {
	const kept = shelf.get(id)?.pop();
	if (kept) return kept;
	const player = new CastSpine43(entry.json, entry.data, (n) => entry.textures.get(n), `sym-spine-${id}`);
	// the skeleton's origin is the card's centre
	player.view.position.set(256, 256);
	const still = entry.json.wildAlchemy.still ?? ['plate', 'frame'];
	if (polygon.length) player.clipAllBut(still, polygon.map((v) => v - 256), still.includes('frameTop') ? RISE : 0);
	return player;
};
export const returnSymbolActor = (id: string, player: CastSpine43) => {
	const row = shelf.get(id) ?? [];
	shelf.set(id, row);
	if (row.length >= SHELF) return player.destroy();
	player.rest();
	row.push(player);
};
