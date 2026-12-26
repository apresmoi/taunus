// What was taken from a page: its values, its procedures step by step, faults with their causes, and
// what its pictures show.

import { make, makeButton } from '../dom';
import type { Place } from '../reader/address';
import { pageLink } from '../reader/page-link';
import type { Fault, Illustration, Manual, Note, Page, Procedure, Value } from './manual';
import { amounts, convertedText, noteView, remarks, valuesHeading } from './value-view';

export class PagePanel {
  readonly element = make('div', 'panel');

  /** Another page, or a picture on this one, was asked for. */
  onPlace: (place: Place) => void = () => {};
  /** The place where the page prints a value was asked for. */
  onValue: (value: Value) => void = () => {};

  constructor(private readonly manual: Manual) {}

  /** `chosen` is brought into view. */
  show(page: Page, chosen?: Value | Procedure | Fault) {
    const views = new Map<Value | Procedure | Fault, HTMLElement>();
    const view = <Item extends Value | Procedure | Fault>(items: Item[], make: (item: Item) => HTMLElement) =>
      items.map((item) => {
        const element = make(item);
        views.set(item, element);
        return element;
      });
    const said = [...page.notes];
    const valueRow = (value: Value) => {
      const row = this.valueRow(value, said);
      if (value.note) said.push(value.note);
      return row;
    };
    const ours = view(page.values.filter(({ elsewhere }) => !elsewhere), valueRow);
    const others = view(page.values.filter(({ elsewhere }) => elsewhere), valueRow);
    const procedures = view(page.procedures, (procedure) => this.procedure(procedure));
    const faults = view(page.faults, faultView);

    const content: HTMLElement[] = [...page.notes.map(noteView)];
    if (page.summary) content.push(make('p', 'summary', page.summary));
    if (ours.length) content.push(valuesHeading(page.values), table(ours));
    if (others.length) content.push(folded(others, page));
    content.push(...procedures);
    if (faults.length) content.push(make('h3', '', 'What you may notice'), make('ul', 'faults', ...faults));
    if (page.illustrations.length) {
      content.push(make('h3', '', 'Pictures'), ...page.illustrations.map((illustration) => this.illustration(illustration)));
    }
    if (page.doubts.length) {
      content.push(make('h3', '', 'Not certain'), ...page.doubts.map((doubt) => make('p', 'doubt', `${doubt}.`)));
    }
    this.element.replaceChildren(...content);
    this.element.scrollTop = 0;

    const found = chosen && views.get(chosen);
    if (!found) return;
    found.classList.add('chosen');
    const fold = found.closest('details');
    if (fold) fold.open = true;
    const [panel, place] = [this.element.getBoundingClientRect(), found.getBoundingClientRect()];
    this.element.scrollTop = place.top - panel.top - Math.max(Math.min((panel.height - place.height) / 2, 90), 12);
  }

  private valueRow(value: Value, said: Note[]): HTMLElement {
    const { name, applies, places } = value;
    const only = applies.includes(' and ') || !applies ? '' : `For the ${applies}`;
    const title = make('th', '', name, ...(only ? [make('small', '', only)] : []), ...remarks(value, said));
    title.scope = 'row';
    const show = makeButton('show', () => this.onValue(value), amounts(value));
    show.title = 'Show it on the page';
    return make('tr', '', title, make('td', '', places.length ? show : amounts(value)));
  }

  private procedure({ page, name, steps, before, after }: Procedure): HTMLElement {
    const link = (number: number, text: string) => make('p', 'goes-on', pageLink(`${this.manual.address}#${number}`, text, () => this.onPlace({ page: number })));
    const list = make('ol', '', ...steps.map((step) => make('li', '', ...this.withLinks(step, page))));
    const procedure = make('section', 'procedure', make('h3', '', name));
    if (before) procedure.append(link(before, `‹ Begins on page ${before}`));
    procedure.append(list);
    if (after) procedure.append(link(after, `Continues on page ${after} ›`));
    return procedure;
  }

  /** The text of a step, with converted values marked and its figures as links. */
  private withLinks(text: string, page: Page): (Node | string)[] {
    return text.split(/(\{[^}]*\}|\bFigs?\. \d+(?:(?:, | and |, and |–)\d+)*)/).flatMap<Node | string>((piece, index) => {
      if (!(index % 2)) return [piece];
      if (piece.startsWith('{')) return [convertedText(piece.slice(1, -1))];
      return piece.split(/(\d+)/).map((part, place) => {
        const illustration = place % 2 ? this.manual.illustration(part, page.number) : undefined;
        if (!illustration) return part;
        const target = { page: illustration.page.number, figure: part };
        return pageLink(`${this.manual.address}#${target.page}/${part}`, part, () => this.onPlace(target));
      });
    });
  }

  private illustration({ page, number, shows }: Illustration): HTMLElement {
    return makeButton('illustration', () => this.onPlace({ page: page.number, figure: number }), make('b', '', number ? `Fig. ${number}` : 'Picture'), make('span', '', shows));
  }
}

function table(rows: HTMLElement[]): HTMLElement {
  return make('table', '', make('tbody', '', ...rows));
}

/** Values for the 2.0 engine or the other carburettor. */
function folded(rows: HTMLElement[], page: Page): HTMLElement {
  const kinds = [...new Set(page.values.filter(({ elsewhere }) => elsewhere).map(({ applies }) => applies.replace(' only', ' engine')))];
  return make('details', '', make('summary', '', `Not for this car: ${rows.length} for the ${kinds.join(' and the ')}`), table(rows));
}

function faultView({ notice, cause, remedy }: Fault): HTMLElement {
  const fault = make('li', '', make('b', '', notice), make('p', '', make('span', 'quiet', 'Cause: '), cause));
  if (remedy) fault.append(make('p', '', make('span', 'quiet', 'Remedy: '), remedy));
  return fault;
}
