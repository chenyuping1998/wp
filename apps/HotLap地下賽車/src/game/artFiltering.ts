import { Texture, type TextureSource } from 'pixi.js';

// Filter the downscaled artwork consistently across sprite / Spine swaps.
function filterPage(source: TextureSource | undefined) {
	if (!source || source.autoGenerateMipmaps) return;
	const size = Math.max(source.pixelWidth, source.pixelHeight);
	if (size < 192) return;
	source.autoGenerateMipmaps = true;
	source.mipLevelCount = Math.floor(Math.log2(size)) + 1;
	source.style.mipmapFilter = 'linear';
	source.unload();
}

export function filterBoard(assets?: Record<string, unknown>) {
	for (const [key, asset] of Object.entries(assets ?? {})) {
		if (/^gb(H[1-4]|L[1-5]|W(Jade)?|S|FrameBg|FrameEdge)$/.test(key) && asset instanceof Texture)
			filterPage(asset.source);
	}
}

export function filterRig(slots: readonly { getAttachment(): unknown }[]) {
	for (const slot of slots) {
		const attachment = slot.getAttachment() as { region?: { texture?: { texture?: Texture } } } | null;
		filterPage(attachment?.region?.texture?.texture?.source);
	}
}
