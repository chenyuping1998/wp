import type { EmitterEventBoard } from '../components/Board.svelte';
import type { EmitterEventBoardFrame } from '../components/BoardFrame.svelte';
import type { EmitterEventFeatureCard } from '../components/FeatureCard.svelte';
import type { EmitterEventFeatureTotal } from '../components/FeatureTotal.svelte';
import type { EmitterEventSceneCover } from '../components/SceneCover.svelte';
import type { EmitterEventWarmUp } from '../components/WarmUp.svelte';
import type { EmitterEventSound } from '../components/Sound.svelte';
import type { EmitterEventWin } from '../components/Win.svelte';

/** each part of the show declares its own events beside the component that takes them */
export type EmitterEventGame =
	| EmitterEventBoard
	| EmitterEventBoardFrame
	| EmitterEventWin
	| EmitterEventFeatureCard
	| EmitterEventFeatureTotal
	| EmitterEventSceneCover
	| EmitterEventWarmUp
	| EmitterEventSound;
