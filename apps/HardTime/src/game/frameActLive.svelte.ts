import {SvelteSet} from 'svelte/reactivity';
/** Lift the entire live painting, including its changing shadow, past the mask. */
export const liveActCells=new SvelteSet<object>();
