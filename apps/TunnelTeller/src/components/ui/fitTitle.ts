// 12-11: a panel heading that is one long word (VOITTOTAULUKKO, GEWINNTABELLE) cannot wrap, so on a phone it ran
// under the close button that now sits inside the panel's top-right corner. Shrink the heading's font until its
// widest line fits the heading's content box (padding excluded), never below half the stylesheet size (only the longest French word on a 320-wide phone gets near that).
// Refits only when the heading's width changes, so the shrink itself (which changes its height) cannot loop.
export function fitTitle(node: HTMLElement, _text?: unknown) {
	let lastWidth = -1;
	const widest = () => {
		const r = document.createRange();
		r.selectNodeContents(node);
		let w = 0;
		for (const q of r.getClientRects()) w = Math.max(w, q.width);
		return w;
	};
	const fit = () => {
		node.style.removeProperty('font-size');
		const cs = getComputedStyle(node);
		const avail = node.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
		const base = parseFloat(cs.fontSize);
		if (!(avail > 0) || !(base > 0)) return;
		let size = base;
		while (widest() > avail + 0.5 && size > base * 0.5) {
			size -= 1;
			node.style.setProperty('font-size', `${size}px`, 'important');
		}
	};
	const ro = new ResizeObserver(() => {
		if (node.clientWidth === lastWidth) return;
		lastWidth = node.clientWidth;
		fit();
	});
	ro.observe(node);
	document.fonts?.ready.then(() => fit());
	return {
		update() {
			fit();
		},
		destroy() {
			ro.disconnect();
		},
	};
}
