<script lang="ts">
	// Mount first inside her SpineProvider: see castMotion.ts. `mix` = seconds the next clip takes to take her over.
	import { onDestroy, untrack } from 'svelte';
	import { getContextSpine } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { CastMotion } from '../game/castMotion';
	import { bloomBoard } from '../game/bloomBoard.svelte';
	import type { Talk } from '../game/castFaces';
	import type { HostessId } from '../game/hostessPlay.svelte';
	import { musicClock } from '../game/musicClock';
	import { shocks } from '../game/recoil.svelte';

	const props: { hostess: HostessId; mix?: number; /** written by HostessVoice */ talk?: Talk; onready?: (motion: CastMotion) => void } = $props();
	const context = getContext();
	const motion = new CastMotion(getContextSpine(), untrack(() => props.hostess), () => props.mix ?? 0.4);
	untrack(() => { if (props.talk) motion.talk = props.talk; });
	motion.blows = () => shocks;
	motion.beats = () => { const b = musicClock.beatsAt(); return b !== null && b >= 0 ? b : null; };
	// the further the cylinder has turned, the more of the music is in her
	$effect(() => { motion.groove = context.stateGame.gameType === 'freegame' ? Math.min(1.45, 0.9 + 0.12 * bloomBoard.cylinder.multiplier) : 0.7; });
	untrack(() => props.onready?.(motion));
	onDestroy(() => motion.destroy());
</script>
