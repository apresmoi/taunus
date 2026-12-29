// Keeps what something is like at a moment, with all that it consists of, to make it so again later: the engine of a car
// that has crashed goes on as it ran before that.

type Thing = Record<string, unknown>;

/** Returns how to make them again what they are now. What is in `apart` stays as it will be then. */
export function remember(things: object[], apart: object[]): () => void {
  const seen = new Set<object>(apart);
  const ways: (() => void)[] = [];
  const visit = (one: unknown) => {
    if (typeof one !== 'object' || one === null || seen.has(one)) return;
    seen.add(one);
    if (one instanceof Float64Array || one instanceof Float32Array) {
      const copy = one.slice();
      ways.push(() => one.set(copy));
    } else if (Array.isArray(one)) {
      const copy = [...one];
      ways.push(() => one.splice(0, one.length, ...copy));
      copy.forEach(visit);
    } else if (one instanceof Set) {
      const copy = [...one];
      ways.push(() => {
        one.clear();
        for (const each of copy) one.add(each);
      });
    } else {
      const copy = { ...one } as Thing;
      ways.push(() => Object.assign(one, copy));
      Object.values(copy).forEach(visit);
    }
  };
  things.forEach(visit);
  return () => {
    for (const way of ways) way();
  };
}
