<script lang="ts">
	import { type Snippet } from 'svelte';
	import { GlobalStyle } from 'components-ui-html';
	import { Authenticate, LoadI18n } from 'components-shared';
	import Game from '../components/Game.svelte';
	import ReplayModeGuard from '../components/ReplayModeGuard.svelte';
	import IntroFeatures from '../components/ui/IntroFeatures.svelte';
	import WildPartyLoader from '../components/WildPartyLoader.svelte';
	import { setContext } from '../game/context';

	import messagesMap from '../i18n/messagesMap';

	type Props = { children: Snippet };

	const props: Props = $props();

	// One opening card, not three. IntroFeatures now carries the studio mark, the
	// wordmark, the volatility, what the game does and the tap that starts it, so
	// the separate studio loader is gone from the boot path (the component is left
	// in the tree — restoring it is one import). It skips itself in replay mode.
	let showIntro = $state(true);

	setContext();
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

<!--
	12-12: the vendor's own Silverstars splash comes back in front of everything (black card, star + 777 +
	SILVERSTARS STUDIO, 1.6 s then fades), same component as Volt / Fang / Mummy. It is NOT the Stake Engine
	loader that certification asked to remove — that one stays out. z-index 999 sits over the intro card (70),
	which is already loading underneath.
-->
<WildPartyLoader />

{@render props.children()}
