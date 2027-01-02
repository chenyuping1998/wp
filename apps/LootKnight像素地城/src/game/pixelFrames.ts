/**
 * The interface's plates for the menus (design/build_ui_kit.py) as root custom properties: `--pl-card` is a whole
 * border-image, corners as they are and edges repeated. The box gives its own border width, the corner's dots (kitPlates.ts)
 * times its page's `--d`, css pixels to the dot: `border: calc(var(--d) * 16) solid transparent; border-image: var(--pl-card)`.
 * Imported by components/ui/Modals.svelte and IntroFeatures.svelte.
 */
import { assetSrc } from './htmlActs';
import { KIT_PLATES } from './kitPlates';

if (typeof document !== 'undefined') {
	const root = document.documentElement.style;
	const folder = assetSrc('lkUiKit').replace(/kit\.json$/, '');
	root.setProperty('--d', '2px');
	// the board's own cells and the paved road
	for (const [name, key] of [['high', 'lkCellHigh'], ['low', 'lkCellLow'], ['special', 'lkCellSpecial']]) root.setProperty(`--lk-cell-${name}`, `url("${assetSrc(key)}")`);
	root.setProperty('--lk-road', `url("${assetSrc('bbCardW')}")`);
	for (const [plate, [across, down]] of Object.entries(KIT_PLATES)) {
		// (fetched now, 9 KB in all: a menu opened for the first time had its words up before its frame)
		new Image().src = `${folder}${plate}.png`;
		const name = plate.replace('pl_', '--pl-').replaceAll('_', '-');
		root.setProperty(name, `url("${folder}${plate}.png") ${down} ${across} fill repeat`);
	}
}
