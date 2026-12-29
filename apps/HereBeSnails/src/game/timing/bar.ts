/** The bet bar: Spin's shell. Not a beat of the show (nothing waits for it). No runtime imports: plain node loads this file. */
export const SHELL = {
	/** seconds a turn takes while the reels run, and on the way back to its rest */
	turn: 5,
	home: 1.7,
	/** it draws itself in while it turns, or its mouth would sweep over the buttons beside it, and springs out when it is home */
	drawnIn: 0.93,
	in: 0.16,
	out: 0.32,
} as const;
