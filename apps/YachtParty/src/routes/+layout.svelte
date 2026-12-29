<script lang="ts">
	import { type Snippet } from 'svelte';
	import { GlobalStyle } from 'components-ui-html';
	import { Authenticate, LoadI18n } from 'components-shared';
	import AuthenticatedRound from '../components/AuthenticatedRound.svelte';
	import Game from '../components/Game.svelte';
	import WildPartyLoader from '../components/WildPartyLoader.svelte';
	import { setContext } from '../game/context';

	import messagesMap from '../i18n/messagesMap';
	import { stateI18n } from 'state-shared';

	type Props = { children: Snippet };

	const props: Props = $props();

	setContext();
	// 12-08 (package QA): every translate() printed "Uncompiled message detected" (hundreds per load). The catalogues are
	// plain strings and the shared translate() returns them as they are; lingui only warns because no compiler is set.
	// A pass-through compiler gives the same strings without the warning (no ICU in these catalogues; this game only).
	stateI18n.i18n.setMessagesCompiler((message: string) => message);
</script>

<GlobalStyle>
	<Authenticate>
		<AuthenticatedRound>
		<LoadI18n {messagesMap}>
			<Game />
		</LoadI18n>
		</AuthenticatedRound>
	</Authenticate>
</GlobalStyle>

<!--
	The Stake Engine splash that used to gate this has been removed at
	certification's request. The loader below is our own studio logo and stays.
-->
<WildPartyLoader />

{@render props.children()}
