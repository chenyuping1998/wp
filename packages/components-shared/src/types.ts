export type EmitterEventHotKey = { type: 'hotKey'; key: string; action: 'keyUp' | 'keyDown'; /** the keyboard's own repeat of a key that is being held */ repeat?: boolean };
