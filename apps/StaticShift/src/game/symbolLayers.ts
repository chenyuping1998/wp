/**
 * Review 2026-11-13 ("The symbols are not of satisfactory quality"): every
 * symbol is a framed card, and on a settled board the frame never moves — only
 * what is inside it. RadioSymbolArt draws such a card in three layers:
 *   ground  the field colour (a flat rect) or, for the Scatter, its star plate
 *   sub     the figure/object keyed off that field; idle moves and the mesh
 *           articulation (radioSymbolMotion.ts) act on this layer only, masked
 *           to the window so nothing slides over the frame
 *   over    the frame (Wild: + WILD ribbon; Scatter: the SCATTER ribbon)
 * The reels' full card (gbH1...) is exactly ground + sub + over, so spin -> idle
 * cannot pop. Built by design/審核修正_20261113/收圖_B/build_game_B.py; window =
 * the frame's inner edge as fractions of the card [left, top, right, bottom].
 */
export type SymbolLayers = {
  sub: string;
  over: string;
  ground?: number;
  plate?: string;
  window?: [number, number, number, number];
};

export const SYMBOL_LAYERS: Record<string, SymbolLayers> = {
  H1: { sub: 'gbH1Sub', over: 'ssSymFrameHi', ground: 0xb14436, window: [0.0518, 0.0526, 0.9482, 0.9474] },
  H2: { sub: 'gbH2Sub', over: 'ssSymFrameHi', ground: 0xb1ca7a, window: [0.0518, 0.0526, 0.9482, 0.9474] },
  H3: { sub: 'gbH3Sub', over: 'ssSymFrameHi', ground: 0x7b8daf, window: [0.0518, 0.0526, 0.9482, 0.9474] },
  H4: { sub: 'gbH4Sub', over: 'ssSymFrameHi', ground: 0x3d7f86, window: [0.0518, 0.0526, 0.9482, 0.9474] },
  P: { sub: 'gbPSub', over: 'ssSymFrameHi', ground: 0x574585, window: [0.0518, 0.0526, 0.9482, 0.9474] },
  W: { sub: 'gbWSub', over: 'ssSymWOver', ground: 0xf3b02d, window: [0.0518, 0.0526, 0.9482, 0.9474] },
  L1: { sub: 'gbL1Sub', over: 'ssSymFrameLo', ground: 0x272a3a, window: [0.0534, 0.0534, 0.9466, 0.9458] },
  L2: { sub: 'gbL2Sub', over: 'ssSymFrameLo', ground: 0x272a3d, window: [0.0534, 0.0534, 0.9466, 0.9458] },
  L3: { sub: 'gbL3Sub', over: 'ssSymFrameLo', ground: 0x262837, window: [0.0534, 0.0534, 0.9466, 0.9458] },
  L4: { sub: 'gbL4Sub', over: 'ssSymFrameLo', ground: 0x2b2d3c, window: [0.0534, 0.0534, 0.9466, 0.9458] },
  L5: { sub: 'gbL5Sub', over: 'ssSymFrameLo', ground: 0x282a39, window: [0.0534, 0.0534, 0.9466, 0.9458] },
  S: { sub: 'gbSSub', over: 'ssSymSOver', plate: 'ssSymSPlate' },
};
