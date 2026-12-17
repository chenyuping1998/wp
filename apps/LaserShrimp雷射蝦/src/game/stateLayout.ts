import { createLayout } from 'utils-layout';

export const { stateLayout, stateLayoutDerived } = createLayout({
	backgroundRatio: {
		normal: 2039 / 1000,
		portrait: 1242 / 2208,
	},
	mainSizesMap: {
		desktop: { width: 1422, height: 800 },
		tablet: { width: 1000, height: 1000 },
		landscape: { width: 1600, height: 900 },
		portrait: { width: 800, height: 1422 },
	},
});

export const wordmarkPlacement = () => {
	const layout = stateLayoutDerived.mainLayout();
	const portrait = layout.height > layout.width;
	const width = portrait ? layout.width * .46 : Math.min(330, layout.width * .23);
	const scale = width / 720;
	const x = portrait ? layout.width * .632 : width * .5 + 13;
	const y = portrait ? layout.height * .071 : 261 * scale / 2 + 18;
	return { x, y, width, scale };
};
