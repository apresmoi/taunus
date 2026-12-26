// What is known about a part, on a card beside the model.

import { make, makeBookLink, makeButton } from './dom';
import type { Guide, GuidePart, Problem } from './guide';
import type { Search } from './search';
import type { Shop } from './shop';
import { sources } from './sources';

/** What the guide knows about a part, or as much of it as there is. */
export type PartInfo = Pick<GuidePart, 'id' | 'name' | 'es'> &
  Partial<GuidePart> & {
    /** Its node in the 3D models, and the group that this is in. */
    node?: string;
    group?: string;
    /** Where the size of its 3D model comes from. */
    size?: string;
  };

export interface Action {
  name: string;
  run: () => void;
}

export class PartCard {
  onProblem: (problem: Problem) => void = () => {};
  onClose: () => void = () => {};

  constructor(
    private readonly card: HTMLElement,
    private readonly guide: Guide,
    private readonly shop: Shop,
    private readonly search: Search,
  ) {}

  /**
   * Describes a part, or takes the card away. `actions` is what can be done with it on the model, and
   * `connected` leads to the parts that it is connected with.
   */
  show(part: PartInfo | null, actions: Action[] = [], connected: Action[] = []) {
    document.body.classList.toggle('about-part', part !== null);
    if (!part) return;
    const close = makeButton('close', () => this.onClose(), '×');
    close.setAttribute('aria-label', 'Close');
    const content: Node[] = [
      close,
      make('h2', '', part.name),
      make('p', 'quiet', part.es),
    ];
    if (actions.length) {
      content.push(make('p', 'actions', ...actions.map(({ name, run }) => makeButton('', run, name))));
    }
    if (part.does) content.push(make('p', '', part.does));
    if (part.where) content.push(make('p', '', part.where));
    content.push(...this.search.view(part));
    if (connected.length) {
      content.push(make('h4', '', 'Connected with'), ...connected.map(({ name, run }) => makeButton('row', run, name)));
    }

    if (part.values?.length) {
      const lines = part.values.map(({ what, value, source }) =>
        make('li', '', `${what}: `, make('b', '', value), ' (', ...sources([source]), ')'),
      );
      content.push(make('h4', '', 'Good to know'), make('ul', '', ...lines));
    }
    const problems = this.guide.problemsWith(part);
    if (problems.length) {
      content.push(
        make('h4', '', 'Can be behind'),
        ...problems.map((problem) => makeButton('row', () => this.onProblem(problem), problem.name)),
      );
    }
    const pages = [
      ...(part.catalogue ?? []).map(({ page, fig }) => makeBookLink(`./book.html#${page}/${fig}`, `Ford's parts book, page ${page}, number ${fig}`)),
      ...(part.manual ?? []).map((page) => makeBookLink(`./manual.html#${page}`, `Workshop manual, page ${page}`)),
    ];
    if (pages.length) content.push(make('h4', '', 'Look it up'), ...pages.map((link) => make('p', '', link)));
    const offers = this.shop.offers(part);
    if (offers.length) content.push(make('h4', '', 'In the shops'), ...offers);
    if (part.size) content.push(make('p', 'quiet size', part.size));
    this.card.replaceChildren(...content);
    this.card.scrollTop = 0;
  }
}
