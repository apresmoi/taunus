/**
 * A promise that says what has become of it, so that React reads it at once when that is there. Of any other one it only
 * knows after it has waited for it, and hides the page for that moment.
 */
export function readable<T>(promise: Promise<T>): Promise<T> {
  const say = (what: object) => void Object.assign(promise, what); // and returns nothing: what waits for a failed promise fails, too
  say({ status: 'pending' });
  promise.then(
    (value) => say({ status: 'fulfilled', value }),
    (reason) => say({ status: 'rejected', reason }),
  );
  return promise;
}
