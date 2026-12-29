/**
 * hud/meter_holder.png (2026-11-14 art) and its ten sockets [x, y, w, h] in art px (manifest_1123.json `sockets`),
 * with hud/meter_pip_lit.png / meter_pip_unlit.png in them.
 *
 * The EXTRA LAP meter (SlashMeter.svelte), and since 12-11 also the loading bar (LoadingScreen.svelte) and the two
 * volume sliders (MummyBar.svelte): bars the player sees are this painted holder, never pixi round rects
 * (house-rules D8, preflight A21 — Tunnel Teller v22 "Low quality assets").
 */
export const HOLDER_ART = { w: 1561, h: 198 } as const;
export const PIP_ART = { w: 112, h: 117 } as const;
export const METER_SOCKETS = [
	[81, 39, 112, 117], [211, 39, 111, 117], [339, 39, 112, 117], [470, 39, 111, 117], [599, 39, 111, 117],
	[728, 39, 111, 117], [858, 39, 111, 117], [987, 39, 111, 117], [1116, 39, 111, 117], [1246, 39, 111, 117],
] as const;

/** the socket indices 0..9, for {#each} (a literal `{ length: 10 }` inside {#each} trips design/check_undefined_refs.mjs) */
export const SOCKET_INDICES = METER_SOCKETS.map((_, i) => i);

/** the holder drawn `w` wide with its top-left at (x, y): its height, and each socket's centre and pip size */
export const meterGeom = (x: number, y: number, w: number) => {
	const k = w / HOLDER_ART.w;
	const s0 = METER_SOCKETS[0];
	return {
		k,
		h: HOLDER_ART.h * k,
		pipW: PIP_ART.w * k,
		pipH: PIP_ART.h * k,
		pipX: (i: number) => x + (METER_SOCKETS[i][0] + METER_SOCKETS[i][2] / 2) * k,
		pipY: y + (s0[1] + s0[3] / 2) * k,
	};
};

/** how lit socket i is (0..1) for a 0..100 value spread over the ten sockets: each socket fills over its 10 % */
export const socketFill = (i: number, value: number) => Math.max(0, Math.min(1, (value - i * 10) / 10));
