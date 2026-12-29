<script lang="ts">
	import { type Snippet } from 'svelte';
	import { GlobalStyle } from 'components-ui-html';
	import { Authenticate, LoadI18n } from 'components-shared';
	import Game from '../components/Game.svelte';
	import ReplayModeGuard from '../components/ReplayModeGuard.svelte';
	import IntroFeatures from '../components/ui/IntroFeatures.svelte';
	import { setContext } from '../game/context';
	import { headingFont } from '../game/fonts';
	import { GAME_NAME } from '../game/gameName';
	import { stateI18n, stateUrlDerived } from 'state-shared';

	import messagesMap from '../i18n/messagesMap';

	type Props = { children: Snippet };

	const props: Props = $props();

	// One opening card, not three. IntroFeatures now carries the studio mark, the
	// wordmark, the volatility, what the game does and the tap that starts it, so
	// the separate studio loader is gone from the boot path (the component is left
	// in the tree — restoring it is one import). It skips itself in replay mode.
	let showIntro = $state(true);

	setContext();
	// The page says which language it is in: without it Japanese is set in the system's default Han face, with Chinese punctuation.
	$effect(() => {
		const lang = stateUrlDerived.social() ? 'en' : stateUrlDerived.lang();
		document.documentElement.lang = lang === 'zh' ? 'zh-Hant' : lang;
		// Our face's capitals and figures stand high in their line; the panels' buttons move their words down by this much of
		// the full correction. The system's faces, which draw these languages, need less of it (ui_center_audit.js, 12-24).
		const systemFace = ['zh', 'ja', 'ko', 'hi', 'ru'].includes(lang);
		document.documentElement.style.setProperty('--face-drop', systemFace ? '0.45' : '1');
		// the panels' titles. Not in game/fonts.ts, which is read before the page knows its address: every language got the English
		// face there, and its Ç, Ã and Ę, which that face has not, out of another one in the middle of the word
		document.documentElement.style.setProperty('--lake-heading-font', headingFont('A'));
	});
	// self-check: every translate() printed "Uncompiled message
	// detected" in the console (on the order of 50–100 per page on the package). The catalogues are plain strings and
	// the shared translate() returns them as they are; lingui only warns because no compiler is set.
	stateI18n.i18n.setMessagesCompiler((message: string) => message);
</script>

<svelte:head>
	<title>{GAME_NAME}</title>
</svelte:head>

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
