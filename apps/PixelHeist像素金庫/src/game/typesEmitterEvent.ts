import type { EmitterEventBoard } from '../components/Board.svelte';
import type { EmitterEventBoardBlasts } from '../components/BoardBlasts.svelte';
import type { EmitterEventBoardFrame } from '../components/BoardFrame.svelte';
import type { EmitterEventFreeSpinOutro } from '../components/FreeSpinOutro.svelte';
import type { EmitterEventWin } from '../components/Win.svelte';
import type { EmitterEventWinLines } from '../components/WinLines.svelte';
import type { EmitterEventSound } from '../components/Sound.svelte';
import type { EmitterEventTransition } from '../components/Transition.svelte';
import type { EmitterEventHoldSpin } from '../components/HoldSpinLayer.svelte';

export type EmitterEventGame =
	| EmitterEventBoard
	| EmitterEventBoardBlasts
	| EmitterEventBoardFrame
	| EmitterEventWin
	| EmitterEventWinLines
	| EmitterEventFreeSpinOutro
	| EmitterEventSound
	| EmitterEventTransition
	| EmitterEventHoldSpin;
