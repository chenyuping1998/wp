<script lang="ts">
	import { type Snippet, onMount } from 'svelte';
	import { GlobalStyle } from 'components-ui-html';
	import { Authenticate, LoadI18n } from 'components-shared';
	import Game from '../components/Game.svelte';
	import StudioLoader from '../components/WildPartyLoader.svelte';
	import { setContext } from '../game/context';
	import { stateI18n } from 'state-shared';

	import messagesMap from '../i18n/messagesMap';

	type Props = { children: Snippet };

	const props: Props = $props();

	setContext();
	// 12-20 (Tan Lines 6db384ef, Fishnet Fatale 13422b1c; preflight A25): every translate() printed "Uncompiled message
	// detected" in the console. The catalogues are plain strings and the shared translate() returns them as they are;
	// lingui only warns because no compiler is set. (`raw`, not `message`: design/check_string_literals.mjs reads a
	// word quoted anywhere in src as a string, and 'message' is one.)
	stateI18n.i18n.setMessagesCompiler((raw: string) => raw);
 onMount(()=>{
  let cleanup:(()=>void)|undefined,disposed=false;
  if(import.meta.env.DEV&&new URLSearchParams(location.search).has('motionqa'))void import('../dev/motionControls').then(({installMotionControls})=>{if(!disposed)cleanup=installMotionControls();});
  return()=>{disposed=true;cleanup?.();};
 });
</script>

<GlobalStyle>
	<Authenticate>
		<LoadI18n {messagesMap}>
			<Game />
		</LoadI18n>
	</Authenticate>
</GlobalStyle>

<!--
	The Stake Engine loader gif used to run here first, and the studio splash only
	appeared once it finished. Removed: it is a second full-screen wait in front of
	a game that already has its own loading screen, and it was pushing the studio
	splash — and everything after it — roughly two seconds later.

	The splash now shows immediately instead of being gated on that gif.
-->
<StudioLoader />

{@render props.children()}
