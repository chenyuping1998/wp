import type { JamJar } from './typesBookEvent';

/** The jars that go off, all together (handlers/lake.ts jamBurst). `at`: when this phase began, `seconds`: how long it is */
export const jamShow = $state({
	jars: [] as JamJar[],
	phase: 'off' as 'off' | 'swell' | 'show' | 'spray' | 'grow',
	at: 0,
	seconds: 1,
});
