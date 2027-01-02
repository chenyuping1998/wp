/** Written by design/build_interim_art.py: drawings of each act. bhHouse<tier>_<act><n> on the cell's centre, bhWolf_<clip><n> on his feet. */
export const HOUSE_FRAMES = { build: 12, shake: 8, fall: 14, win: 16 } as const;
export const WOLF_FRAMES = { idle: 8, inhale: 14, blow: 16, huffed: 16, laugh: 16, howl: 18 } as const;
export type HouseAct = keyof typeof HOUSE_FRAMES;
export type WolfClip = keyof typeof WOLF_FRAMES;
