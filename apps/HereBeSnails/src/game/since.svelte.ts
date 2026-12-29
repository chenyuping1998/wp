/**
 * Seconds since `count()` last changed, for a component's own short moves: Infinity until it changes for the first time and
 * again once `lasts()` seconds have gone by. Frames are only asked for while something moves.
 */
export const sinceChange = (count: () => unknown, lasts: () => number) => {
	let since = $state(Infinity);
	let known = count();
	$effect(() => {
		const next = count();
		if (next === known) return;
		known = next;
		const start = performance.now();
		since = 0;
		let raf = requestAnimationFrame(function tick(now) {
			since = Math.max(0, now - start) / 1000;
			if (since > lasts()) since = Infinity;
			else raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
	return () => since;
};
