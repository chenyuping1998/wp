export type SumoAction = 'punch' | 'jab' | 'celebrate' | 'acknowledge' | 'tease' | 'hold' | 'shiko' | 'salt' | 'ready' | 'readyUp';
export type SumoFrameMove = 'shiko' | 'salt' | 'cheer' | 'pump';
/** frames: a hand-drawn move (CastFrames) plays instead of the skeleton; release: the cheer is asked to
 * return to rest (same serial, so the drawing player is not restarted) */
export type SumoPerformance = { animation: string; loop: boolean; duration?: number; serial: number; frames?: SumoFrameMove; release?: boolean };

/** Finish punches, coalesce rewards, and ignore low-priority reactions during
 * feature performances. Line replays never request a character reaction.
 *
 * Review 2026-11-19 ("character animations could be improved"), then Stone after front v25
 * (「慶祝那些還是原本的動作有點不搭」): every reward reaction is now DRAWN (CastFrames), the skeleton keeps
 * the idle, the anticipation weave and the cued medallion throw:
 * - 'shiko' (big win) and 'salt' (FS trigger, dohyo rise): one-shot drawn moves.
 * - 'hold' -> the drawn cheer loop for as long as the big-win plaque is up; release() (winHide) sends it
 *   back to rest the short way.
 * - 'jab' (2x-15x win) and 'celebrate' -> the drawn win pump.
 * A drawn move is never cut mid-drawing: a shiko, salt, cheer or cued punch asked for meanwhile waits and
 * starts when it ends (latest, highest wins); a pump or celebrate asked for meanwhile is dropped.
 * A cued punch (medallion throw) is never cut either: any reward asked for meanwhile, the pump included,
 * waits for it like before the drawn moves. */
const DRAWN: Partial<Record<SumoAction, SumoFrameMove>> = { shiko: 'shiko', salt: 'salt', hold: 'cheer', jab: 'pump', celebrate: 'pump' };
const RANK: Partial<Record<SumoAction, number>> = { shiko: 4, salt: 4, hold: 3, punch: 2 };
const AFTER_PUNCH: Partial<Record<SumoAction, number>> = { ...RANK, jab: 1, celebrate: 1 };

export function createSumoMotionDirector(changed: (performance: SumoPerformance) => void) {
	// queue: what starts when the running drawn move or punch ends; normally one action, or a big win's
	// shiko followed by its cheer (both asked for at once while something else was still playing)
	let active: SumoAction | null = null, queue: SumoAction[] = [], releasing = false, serial = 0;
	// 11-24 (Stone 「右邊角色平常動作銜接再順一點」): a win's reveal and its collection each asked for the sway, half a
	// second apart, so a mid win went sway / idle / sway / idle / pump (design/qa/review_1124b probe_mg). A sway
	// asked for within ACK_GAP_MS of the last one ending is let go: he stays settled until the next real beat.
	const ACK_GAP_MS = 1200;
	const now = () => (globalThis.performance?.now?.() ?? Date.now());
	let ackEndedAt = -Infinity;
	const wait = (action: SumoAction, rank: Partial<Record<SumoAction, number>>) => {
		const r = rank[action] ?? 0;
		if (r <= 0) return;
		if (action === 'hold' && queue.at(-1) === 'shiko') queue.push('hold');
		else if (!queue.length || r >= (rank[queue[0]] ?? 0)) queue = [action];
	};
	const emit = (keepSerial = false) => {
		const frames = active ? DRAWN[active] : undefined;
		changed({
			animation: frames ? 'idle' : active === 'acknowledge' || active === 'tease' ? 'idle_weave' : active === 'readyUp' ? 'ready_up' : active ?? 'idle',
			// 'ready' holds the crouch for as long as the reels run; 'ready_up' stands him up once they have stopped
			loop: active === null || !!frames || active === 'ready',
			// 0.8 -> 1.0 s with the longer mixes in and out (sumoMotionScene), so the sway still reaches its full swing
			duration: active === 'acknowledge' ? 1 : active === 'tease' ? 1.2 : undefined,
			serial: keepSerial ? serial : ++serial,
			frames, release: releasing,
		});
	};
	const drawnRunning = () => !!(active && DRAWN[active]);
	return {
		request(action: SumoAction) {
			if (action === active && !releasing) return;
			// the plaque's cheer is already this big win's answer: a stomp asked for meanwhile would play after it
			if (action === 'shiko' && (active === 'hold' || queue.includes('hold'))) return;
			// the medallion throw leaves on the transition's clock (TransitionAnimation THROW_RELEASE_MS), so the
			// punch must not wait: it cuts a pump (a soft reaction) and a cheer already on its way back to rest
			if (action === 'punch' && active && (DRAWN[active] === 'pump' || (active === 'hold' && releasing))) {
				active = 'punch'; releasing = false; emit(); return;
			}
			if (drawnRunning()) { wait(action, RANK); return; }
			if (active === 'punch') { wait(action, AFTER_PUNCH); return; }
			if (DRAWN[action]) { active = action; releasing = false; emit(); return; }
			if (action === 'punch') { active = 'punch'; emit(); return; }
			// 'ready' (review 2026-11-26): the crouch while the reels run, the lowest beat of all. It never waits and never
			// cuts anything (it may only follow its own stand-up); anything else (a punch, a pump, a sway) takes over from
			// it. 'readyUp' (the reels have stopped) only ever follows 'ready'.
			if (action === 'ready' && active && active !== 'readyUp') return;
			if (action === 'readyUp') { if (active === 'ready') { active = 'readyUp'; emit(); } return; }
			if (active === 'acknowledge' || active === 'tease') return;
			if (action === 'acknowledge' && now() - ackEndedAt < ACK_GAP_MS) return;
			active = action; emit();
		},
		release() {
			// the plaque has gone: a big win's queued stomp and cheer are stale
			queue = queue.filter(a => a !== 'hold' && a !== 'shiko');
			if (active === 'hold' && !releasing) { releasing = true; emit(true); }
		},
		complete(completedSerial: number) {
			if (completedSerial !== serial) return;
			if (active === 'acknowledge') ackEndedAt = now();
			active = queue.shift() ?? null; releasing = false; emit();
		},
		reset() { active = null; queue = []; releasing = false; emit(); },
		/** the next thing to play is another drawn move (a big win's shiko -> cheer): the two meet on the same
		 * rest drawing, so the player swaps straight across instead of fading through the skeleton */
		nextDrawn() { return !!(queue[0] && DRAWN[queue[0]]); },
	};
}
