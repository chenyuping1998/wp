import type { RawSymbol } from './types';

// Keep a partly exposed top tile mounted; BoardMask clips the visible fraction.
export const getBoardSymbolTop = (contentOffset: number, symbolSize: number) => -contentOffset - symbolSize / 2;

/** The stopped strip already has one real top-padding symbol. Larger rises
 * need extra inter-spin preview cells above it, never evaluated as outcomes.
 * The next authoritative reveal removes these without changing book positions.
 */
export function getExpansionPreview(contentOffset: number, symbolSize: number, reelIndex: number, padding: RawSymbol[], removed: readonly string[]) {
 const count = Math.max(0, Math.ceil(contentOffset / symbolSize) - 1);
 const ordinary = padding.filter(s => /^[HL]/.test(s.name) && !removed.includes(s.name));
 return Array.from({ length: count }, (_, index) => ({
  y: -(index + 1.5) * symbolSize,
  rawSymbol: ordinary[(reelIndex * 3 + index) % ordinary.length] ?? { name: 'H1' } as RawSymbol,
 }));
}
