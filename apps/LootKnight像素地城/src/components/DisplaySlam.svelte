<script lang="ts">
	/**
	 * A word in the display face that comes down letter by letter: each falls, lands flat, springs up past its height and
	 * stands. Afterwards a hop runs through the word now and then, and it stands still between. x, y: its middle; `t` seconds
	 * since it began to fall (below 0: nothing yet).
	 */
	import { getContextParent } from 'pixi-svelte';
	import { DISPLAY_CAPS, DisplayLine, type DisplayLineStyle } from '../game/displayText';

	type Props = DisplayLineStyle & { text: string; x?: number; y?: number; t: number; /** seconds between two letters */ step?: number };
	const props: Props = $props();
	const FALL = 0.13;
	const HOP_EVERY = 2.8;
	const HOP = 0.3;

	const line = new DisplayLine();
	getContextParent().addToParent(line);
	$effect.pre(() => {
		const { t, step = 0.055, ...style } = props;
		line.set(style.text, style.x ?? 0, style.y ?? 0, style);
		const size = style.size ?? 1;
		const tall = DISPLAY_CAPS * size;
		const { letters } = line;
		line.visible = t >= 0;
		const rest = t - letters.length * step - 0.5;
		letters.forEach((letter, i) => {
			const own = t - i * step;
			let up = 0;
			let high = 1;
			if (own < FALL) up = Math.round(70 * (1 - (Math.max(0, own) / FALL) ** 2));
			else if (own < FALL + 0.05) high = 0.68;
			else if (own < FALL + 0.11) high = 1.16;
			else if (own < FALL + 0.17) high = 0.94;
			else if (rest > 0) {
				const hop = (rest % HOP_EVERY) - i * 0.05;
				if (hop > 0 && hop < HOP) up = Math.round(5 * size * 0.6 * Math.sin((hop / HOP) * Math.PI));
			}
			for (const sprite of [letter.ink, letter.face]) {
				sprite.visible = own >= 0;
				sprite.scale.y = high;
				sprite.y = letter.y + Math.round(tall * (1 - high)) - up;
			}
		});
	});
</script>
