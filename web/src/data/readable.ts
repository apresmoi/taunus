/**
 * A promise that says what has become of it, so that React reads it at once when that is there. Of any other one it only
 * knows after it has waited for it, and hides the page for that moment.
 */
export function readable<T>(promise: Promise<T>): Promise<T> {
  Object.assign(promise, { status: 'pending' });
  promise.then(
    (value) => Object.assign(promise, { status: 'fulfilled', value }),
    (reason) => Object.assign(promise, { status: 'rejected', reason }),
  );
  return promise;
}
