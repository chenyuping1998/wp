/**
 * The framed cards as Spine 4.3 skeletons (2026-11-23): design/qa_symbols/
 * build_symbol_spine.mjs writes static/assets/symbolSpine/<id>.json (weighted
 * body mesh on itemBase / itemMid / itemTop / look, soft props on bone chains
 * with physics, clips win / idle / land) and index.json. The textures are the
 * cut parts already in static/assets/artBriefSymbols, one per attachment name.
 * ArtBriefSymbol plays these when the card has one and falls back to its pixi
 * part stack when it does not. Parsed once per card; one skeleton per cell.
 */
import { handheldTexture } from './handheldAssets';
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
			await Promise.all([...new Set(pathOf.values())].map(async (f) => files.set(f, await Assets.load<Texture>(handheldTexture(`${root()}artBriefSymbols/${f}.png`)))));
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

export const makeSymbolPlayer = (e: Entry, label: string) => new CastSpine43(e.json, e.data, (n) => e.textures.get(n), label);
