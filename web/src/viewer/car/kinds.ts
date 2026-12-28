// Parts that are the same thing in several places, such as the four pistons, and their names.

import { english, type Named } from '../../lang';

/** Puts parts with the same id together, under the part of the name that they share. */
export function groupEqual<Part extends Named & { id: string }>(parts: Part[]): { name: string; parts: Part[] }[] {
  const kinds = new Map<string, Part[]>();
  for (const part of parts) {
    const kind = `${part.id}: ${kindOf(english(part))}`;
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
  if (others.length && /^cyl?ind(er|ro)$/.test(shared.at(-1)!)) shared.pop();
  return bare(shared.join(' ')) || first;
}

function bare(word = ''): string {
  return word.replace(/[,:]$/, '');
}

/** A part's name without what tells it apart from its equals: "Spark plug lead" for "Spark plug lead, cylinder 2". */
export function shortName(name: string): string {
  return name.split(/,|:| \(| with | for | con | para /)[0];
}
