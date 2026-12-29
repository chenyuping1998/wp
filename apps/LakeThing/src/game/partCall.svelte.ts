/** A blow on the wall that the parts under it answer: the cells of this reel play their drawn act once (components/SymbolSprite.svelte).
 *  `seq` counts the blows */
export const partCall = $state({ reel: -1, seq: 0 });
export const callParts = (reel: number) => {
	partCall.reel = reel;
	partCall.seq += 1;
};
