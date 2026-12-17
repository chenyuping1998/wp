import type { EmitterEventBoard } from '../components/Board.svelte';
import type { EmitterEventBoardFrame } from '../components/BoardFrame.svelte';
import type { EmitterEventFreeSpinIntro } from '../components/FreeSpinIntro.svelte';
import type { EmitterEventFreeSpinCounter } from '../components/FreeSpinCounter.svelte';
import type { EmitterEventFreeSpinOutro } from '../components/FreeSpinOutro.svelte';
import type { EmitterEventWin } from '../components/Win.svelte';
import type { EmitterEventSound } from '../components/Sound.svelte';
import type { EmitterEventTransition } from '../components/Transition.svelte';
import type { EmitterEventWinLines } from '../components/WinLines.svelte';
import type { EmitterEventLaser } from '../components/Lasers.svelte';
import type { EmitterEventCast } from '../components/Shrimp.svelte';
import type { EmitterEventScoreBank } from '../components/ScoreBank.svelte';

export type EmitterEventGame =
	| EmitterEventBoard
	| EmitterEventBoardFrame
	| EmitterEventFreeSpinIntro
	| EmitterEventFreeSpinCounter
	| EmitterEventFreeSpinOutro
	| EmitterEventWin
	| EmitterEventSound
	| EmitterEventTransition
	| EmitterEventWinLines
	| EmitterEventLaser
	| EmitterEventCast
	| EmitterEventScoreBank;
