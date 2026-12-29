<script lang="ts">
	import { type Snippet } from 'svelte';
	import { GlobalStyle } from 'components-ui-html';
	import { Authenticate, LoadI18n } from 'components-shared';
	import Game from '../components/Game.svelte';
	import ReplayModeGuard from '../components/ReplayModeGuard.svelte';
	import IntroFeatures from '../components/ui/IntroFeatures.svelte';
	import { setContext } from '../game/context';
	import { stateI18n } from 'state-shared';

	import messagesMap from '../i18n/messagesMap';

	type Props = { children: Snippet };

	const props: Props = $props();

	// One opening card, not three. IntroFeatures now carries the studio mark, the
	// wordmark, the volatility, what the game does and the tap that starts it, so
	// the separate studio loader is gone from the boot path (the component is left
	// in the tree — restoring it is one import). It skips itself in replay mode.
	let showIntro = $state(true);

	setContext();
	// 12-09 (ported from Starboard Sweetheart's package QA via Tunnel Teller 12-08): every translate() printed
	// "Uncompiled message detected" (hundreds per load). The catalogues are plain strings and the shared translate()
	// returns them as they are; lingui only warns because no compiler is set. A pass-through compiler gives the same
	// strings without the warning.
	stateI18n.i18n.setMessagesCompiler((message: string) => message);
</script>

<GlobalStyle>
	<Authenticate>
		<ReplayModeGuard>
			<LoadI18n {messagesMap}>
				<Game />
			</LoadI18n>
		</ReplayModeGuard>
	</Authenticate>
</GlobalStyle>

<!--
	No platform splash in front of this. Stake's certification notes are explicit
	that the Stake Engine splash must be removed while your own studio logo stays —
	two different things, easy to delete both by accident. The studio mark is
	inside IntroFeatures. LoaderStakeEngine is out of the boot path AND
	static/stake-engine-loader.gif is deleted — the checklist line is "does not
	CONTAIN the Stake Engine Loader", and an asset left in static/ still lands in
	build/ and is still served. Keeping it "so restoring it is one line" is
	precisely what that line forbids (approval-guidelines.md, PreChecks).
-->
{#if showIntro}
	<IntroFeatures onclose={() => (showIntro = false)} />
{/if}

{@render props.children()}
