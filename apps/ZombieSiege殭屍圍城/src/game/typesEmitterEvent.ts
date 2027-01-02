import type { EmitterEventBoard } from '../components/Board.svelte';
import type { EmitterEventBoardBlasts } from '../components/BoardBlasts.svelte';
import type { EmitterEventBoardFrame } from '../components/BoardFrame.svelte';
import type { EmitterEventFreeSpinOutro } from '../components/FreeSpinOutro.svelte';
import type { EmitterEventWin } from '../components/Win.svelte';
import type { EmitterEventWinLines } from '../components/WinLines.svelte';
import type { EmitterEventSound } from '../components/Sound.svelte';
import type { EmitterEventTransition } from '../components/Transition.svelte';
import type { EmitterEventZombieLayer } from '../components/ZombieLayer.svelte';
import type { EmitterEventFreeSpinCounter } from '../components/FreeSpinCounter.svelte';
import type { EmitterEventFreeSpinIntro } from '../components/FreeSpinIntro.svelte';
import type { EmitterEventBackground } from '../components/Background.svelte';

export type EmitterEventGame =
	| EmitterEventBackground
	| EmitterEventBoard
	| EmitterEventBoardBlasts
	| EmitterEventBoardFrame
	| EmitterEventWin
	| EmitterEventWinLines
	| EmitterEventFreeSpinOutro
	| EmitterEventSound
	| EmitterEventTransition
	| EmitterEventZombieLayer
	| EmitterEventFreeSpinCounter
	| EmitterEventFreeSpinIntro;
