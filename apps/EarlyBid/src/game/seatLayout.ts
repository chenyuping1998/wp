import { SEAT_ART } from './artMetrics';
import { SEAT_ROW, SYMBOL_SIZE } from './constants';

/** how a bidder sits in its box, shared by the row of seats (Seats.svelte) and the swan's close-up (SwanCloseUp.svelte) */
const K = SYMBOL_SIZE / SEAT_ART.size;
/** the bust is as wide as it was drawn for: 384 px of the 460 px seat */
export const BIRD = 384 * K;
/** the birds stand a little under the top edge of their rail */
export const FLOOR = -SEAT_ROW + (SEAT_ART.railTop + 18) * K;
/** how far each sits up behind its raised paddle, so that the eyes clear the top edge */
export const LIFT = [22, 26, 20, 15, 12];
/** and how much further while the numbers have stepped forward */
export const LIFT_READ = 13;
