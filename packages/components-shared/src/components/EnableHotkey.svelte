<script lang="ts">
	import { onMount } from 'svelte';

	import { getContextEventEmitter } from 'utils-event-emitter';

	import { listenToKeys } from '../keyboard';
	import type { EmitterEventHotKey } from '../types';

	const context = getContextEventEmitter<EmitterEventHotKey>();
	const PREVENT_DEFAULT_KEYS = ['Space', 'ArrowUp', 'ArrowDown'];
	const EXCLUDED_TAGS = ['input', 'textarea', 'select'];

	onMount(() =>
		listenToKeys({
			accepts: (e) => !EXCLUDED_TAGS.includes((e.target as HTMLElement | null)?.tagName?.toLowerCase() ?? ''),
			down: (key, e) => {
				if (PREVENT_DEFAULT_KEYS.includes(key)) e.preventDefault();
				context.eventEmitter.broadcast({ type: 'hotKey', key, action: 'keyDown', repeat: e.repeat });
			},
			up: (key, e) => {
				if (PREVENT_DEFAULT_KEYS.includes(key)) e?.preventDefault();
				context.eventEmitter.broadcast({ type: 'hotKey', key, action: 'keyUp' });
			},
		}),
	);
</script>
