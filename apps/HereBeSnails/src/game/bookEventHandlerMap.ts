import { beastHandlers } from './handlers/beasts';
import { boardHandlers } from './handlers/board';
import { featureHandlers } from './handlers/features';
import type { BookEvent, HandlersOf } from './typesBookEvent';

/** what every event of a round does, in three parts: the board and the money, the beasts, the features */
export const bookEventHandlerMap: HandlersOf<BookEvent['type']> = { ...boardHandlers, ...beastHandlers, ...featureHandlers };
