import { boardHandlers } from './handlers/board';
import { featureHandlers } from './handlers/features';
import { lakeHandlers } from './handlers/lake';
import type { BookEvent, HandlersOf } from './typesBookEvent';

/** what every event of a round does, in three parts: the board and the money, the lake over it, the features */
export const bookEventHandlerMap: HandlersOf<BookEvent['type']> = { ...boardHandlers, ...lakeHandlers, ...featureHandlers };
