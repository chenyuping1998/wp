type Resolve = (value: void | PromiseLike<void>) => void;

export const waitForResolve = (callback: (resolve: Resolve) => void) =>
	new Promise<void>((resolve) => callback(resolve));

export const waitForTimeout = (time: number) =>
	new Promise<void>((resolve) => {
		const timeout = setTimeout(() => {
			clearTimeout(timeout);
			resolve();
		}, time);
	});

/** The answer to a request, or a failure once `ms` have gone by without one. An answer that comes later is dropped. */
export const answered = <T>(request: Promise<T>, ms: number): Promise<T> => {
	let timer: ReturnType<typeof setTimeout>;
	const late = new Promise<never>((_, reject) => {
		timer = setTimeout(() => reject(new Error('no answer from the server')), ms);
	});
	return Promise.race([request, late]).finally(() => clearTimeout(timer));
};

/**
 * Asked once more when the first answer is a failure, all of it within `ms`. Only for a request that may be made twice. One that
 * is never answered is not asked again: the first may still be on its way.
 */
export const answeredInTwo = <T>(request: () => Promise<T>, ms: number, pause = 500): Promise<T> =>
	answered(request().catch(() => waitForTimeout(pause).then(request)), ms);
