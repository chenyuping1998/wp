import type { EmitterEventBoard } from '../components/Board.svelte';
import type { EmitterEventBoardFrame } from '../components/BoardFrame.svelte';
import type { EmitterEventFreeSpinIntro } from '../components/FreeSpinIntro.svelte';
import type { EmitterEventFreeSpinCounter } from '../components/FreeSpinCounter.svelte';
import type { EmitterEventFreeSpinOutro } from '../components/FreeSpinOutro.svelte';
import type { EmitterEventWin } from '../components/Win.svelte';
import type { EmitterEventWinLines } from '../components/WinLines.svelte';
import type { EmitterEventSound } from '../components/Sound.svelte';
import type { EmitterEventTransition } from '../components/Transition.svelte';
import type { EmitterEventScatterBurst } from '../components/ScatterBurst.svelte';
import type { EmitterEventFeatureReels } from '../components/FeatureReels.svelte';
import type { EmitterEventHeroLayer } from '../components/HeroLayer.svelte';
import type { EmitterEventZombieLayer } from '../components/ZombieLayer.svelte';
// 12-12: Loot Knight's SLASH meter (SlashMeter.svelte) left with its art; the handlers still say hide
type EmitterEventSlashMeter =
	| { type: 'slashMeterShow'; points: number }
	| { type: 'slashMeterHide' }
	| { type: 'slashMeterAdd'; positions: { reel: number; row: number }[]; points: number; full: boolean }
	| { type: 'slashUnlock'; added: number; after: number }
	| { type: 'slashSpinStart'; kills: number; count: number };
import type { EmitterEventScatterFly } from '../components/ScatterFly.svelte';

export type EmitterEventGame =
	| EmitterEventBoard
	| EmitterEventBoardFrame
	| EmitterEventWin
	| EmitterEventWinLines
	| EmitterEventFreeSpinIntro
	| EmitterEventFreeSpinCounter
	| EmitterEventFreeSpinOutro
	| EmitterEventSound
	| EmitterEventTransition
	| EmitterEventScatterBurst
	| EmitterEventFeatureReels
	| EmitterEventHeroLayer
	| EmitterEventZombieLayer
	| EmitterEventSlashMeter
	| EmitterEventScatterFly;
