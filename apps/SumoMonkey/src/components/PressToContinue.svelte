<script lang="ts">
	import { MainContainer, OnPressFullScreen } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import PromptTag from './PromptTag.svelte';
	import { SYMBOL_SIZE } from '../game/constants';

	import { getContext } from '../game/context';

	type Props = {
		onpress: () => void;
		position?: 'bottom' | 'betweenBoardAndBottom';
		// false: still skippable, but no prompt — for beats that move on by
		// themselves, where "press to continue" would be a false instruction
		showLabel?: boolean;
	};

	const props: Props = $props();
	const context = getContext();


	const yPosition = $derived.by(() => {
		if (props.position !== 'betweenBoardAndBottom') {
			// Off the very edge: anchored flush on it, the stroke and the letters'
			// feet were cut by the bottom of the screen.
			return context.stateLayoutDerived.mainLayout().height - 22;
		}
		const board = context.stateGameDerived.boardLayout();
		const main = context.stateLayoutDerived.mainLayout();
		return (board.y + board.height * 0.5 + main.height) * 0.5;
	});
</script>

{#if props.showLabel !== false}
<!-- on the painted tag, in ink (2026-11-23): cream letters with a hairline edge read hollow -->
<MainContainer alignVertical="bottom">
	<PromptTag x={context.stateLayoutDerived.mainLayout().width * 0.5} y={yPosition - SYMBOL_SIZE * 0.5} />
</MainContainer>
{/if}
<OnHotkey hotkey="Space" onpress={() => props.onpress()} />
<!-- Enter too: Stake asked Deadwood Express (2026-10-04) for click-anywhere /
     Enter on every press-to-continue screen, after an intro that could not be
     passed in a small pop-out window -->
<OnHotkey hotkey="Enter" onpress={() => props.onpress()} />
<OnPressFullScreen onpress={() => props.onpress()} />
