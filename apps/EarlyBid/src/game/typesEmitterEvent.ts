import type { EmitterEventBoard } from '../components/Board.svelte';
import type { EmitterEventBoardFrame } from '../components/BoardFrame.svelte';
import type { EmitterEventFeatureCard } from '../components/FreeSpinIntro.svelte';
import type { EmitterEventFeatureTotal } from '../components/FreeSpinOutro.svelte';
import type { EmitterEventNotice } from '../components/Notice.svelte';
import type { EmitterEventWin } from '../components/Win.svelte';
import type { EmitterEventWinLines } from '../components/WinLines.svelte';
import type { EmitterEventSound } from '../components/Sound.svelte';
import type { EmitterEventTransition } from '../components/Transition.svelte';
import type { EmitterEventScatterBurst } from '../components/ScatterBurst.svelte';

export type EmitterEventGame =
	| EmitterEventBoard
	| EmitterEventBoardFrame
	| EmitterEventFeatureCard
	| EmitterEventFeatureTotal
	| EmitterEventNotice
	| EmitterEventWin
	| EmitterEventWinLines
	| EmitterEventSound
	| EmitterEventTransition
	| EmitterEventScatterBurst;
