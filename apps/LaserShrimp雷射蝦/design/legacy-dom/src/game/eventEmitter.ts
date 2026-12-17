import { createEventEmitter } from 'utils-event-emitter';
import type { EmitterEventUi } from 'components-ui-pixi';
import type { EmitterEventHotKey } from 'components-shared';

export type EmitterEvent = EmitterEventUi | EmitterEventHotKey;
export const { eventEmitter } = createEventEmitter<EmitterEvent>();
