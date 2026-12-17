/** The card's reaction cue. Changing seq restarts the frame sequence. */
export type CardClip = 'idle' | 'win_big' | 'watch' | 'enter';
export type CardAct = { clip: CardClip; seq: number };

