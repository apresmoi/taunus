// A value as it is shown: large as the book prints it, then converted, and what to know about it.

import { make } from '../dom';
import type { Note, Value } from './manual';

export function amounts({ printed, converted }: Value): HTMLElement {
  const [first, ...others] = printed;
  const amount = make('span', 'amount', make('b', '', first));
  if (converted) amount.append(' ', convertedText(converted));
  if (others.length) amount.append(' ', make('span', 'also', others.join(', ')));
  return amount;
}

/** Everywhere in the manual this sign and colour mean: not from the book. */
export function convertedText(text: string): HTMLElement {
  const converted = make('span', 'converted', `≈ ${text}`);
  converted.title = 'Converted. The book does not print this.';
  return converted;
}

/** What is not certain, and what is different on this car. A note that was `said` just before is not repeated. */
export function remarks({ note, doubt }: Value, said: Note[]): HTMLElement[] {
  const remarks: HTMLElement[] = [];
  if (doubt) remarks.push(make('span', 'doubt', make('b', '', 'Not certain. '), `${doubt}.`));
  if (note) remarks.push(make('span', 'own', make('b', '', 'On this car. '), said.includes(note) ? 'As said above.' : `${note.text}.`));
  return remarks;
}

/** The heading of a list of values, with what the colour means if it is there. */
export function valuesHeading(values: Value[]): HTMLElement {
  const heading = make('h3', 'values', make('span', '', 'Values'));
  if (values.some(({ converted }) => converted)) heading.append(make('span', 'converted', '≈ converted'));
  return heading;
}

/** The same for a whole page, with the way to the drawing that shows it. */
export function noteView({ text, catalogue }: Note): HTMLElement {
  const note = make('p', 'own', make('b', '', 'On this car. '), `${text}. `);
  if (catalogue) note.append(catalogueLink(catalogue));
  return note;
}

export function catalogueLink(address: string): HTMLAnchorElement {
  const link = make('a', '', `Parts catalogue, page ${address.split('/')[0]}`);
  link.href = `./book.html#${address}`;
  return link;
}
