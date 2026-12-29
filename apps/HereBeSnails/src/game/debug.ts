/** The probes on `window` that design/qa_tools read, with ?hmdebug=1 and only in dev: in a build this is `false`, and all of them are gone. */
export const debugging = import.meta.env.DEV && typeof window !== 'undefined' && /[?&]hmdebug=1(&|$)/.test(window.location.search);
