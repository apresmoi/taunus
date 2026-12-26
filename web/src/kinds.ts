// Parts that are the same thing in several places, such as the four pistons, and their names.

import type { CarPart } from './car-scene';

/** Puts parts with the same id together, under the part of the name that they share. */
export function groupEqual(parts: CarPart[]): { name: string; parts: CarPart[] }[] {
  const kinds = new Map<string, CarPart[]>();
  for (const part of parts) {
    const kind = `${part.id}: ${kindOf(part.name)}`;
    kinds.set(kind, [...(kinds.get(kind) ?? []), part]);
  }
  return [...kinds.values()].map((equal) => ({ name: sharedName(equal.map(({ name }) => name)), parts: equal }));
}

/** What a part is, without where it is: "Main bearing" for "Main bearing 3, lower half". No two hoses are equal. */
function kindOf(name: string): string {
  return / to /.test(name) ? name : name.split(',')[0].replace(/ \d+$/, '');
}

/** "Piston" for "Piston, cylinder 1" and "Piston, cylinder 2". */
function sharedName([first, ...others]: string[]): string {
  const words = first.split(' ');
  const shared = words.filter((_, i) => others.every((other) => words.slice(0, i + 1).every((word, k) => bare(other.split(' ')[k]) === bare(word))));
  if (others.length && shared.at(-1) === 'cylinder') shared.pop();
  return bare(shared.join(' ')) || first;
}

function bare(word = ''): string {
  return word.replace(/[,:]$/, '');
}

/** A part's name without what tells it apart from its equals: "Spark plug lead" for "Spark plug lead, cylinder 2". */
export function shortName(name: string): string {
  return name.split(/,|:| \(| with | for /)[0];
}
