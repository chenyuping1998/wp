<script lang="ts">
	// NOT USED since 12-16 (GameUI.svelte is back on the shared UiFadeContainer). The bet bar on uiShow / uiHide, as a cut (12-14, hand-drawn pass: the shared UiFadeContainer faded it over
	// 0.4 s, the last alpha fade left after a transition). The bar is there or it is not; whoever awaits uiHide /
	// uiShow still waits the same 0.4 s, so no beat moves. This app's own file: the shared package is not touched.
	import type { Snippet } from 'svelte';
	import { onDestroy } from 'svelte';
	import { Container } from 'pixi-svelte';
	import { getContext } from 'components-ui-pixi/src/context';

	const props: { children: Snippet } = $props();
	const context = getContext();
	/** what the shared fade took (svelte's Tween default) */
	const HELD_MS = 400;

	let show = $state(true);
	const timers = new Set<ReturnType<typeof setTimeout>>();
	const held = () =>
		new Promise<void>((resolve) => {
			const id = setTimeout(() => {
				timers.delete(id);
				resolve();
			}, HELD_MS);
			timers.add(id);
		});
	onDestroy(() => timers.forEach((id) => clearTimeout(id)));

	context.eventEmitter.subscribeOnMount({
		uiShow: async () => {
			if (show === false) {
				show = true;
				await held();
			}
		},
		uiHide: async () => {
			if (show === true) {
				show = false;
				await held();
			}
		},
	});
</script>

<!-- always mounted (as the shared container was, `persistent`): hidden, it neither draws nor takes a click -->
<Container visible={show}>
	{@render props.children()}
</Container>
