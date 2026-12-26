// The panel that lays the car over what Ford built: what is out of line, and what was changed.

import type { Alignment, Change, Line, Reading } from './alignment';
import type { FordPart } from './car-scene';
import { make, makeBookLink, makeButton, makePicture } from './dom';
import { Folds } from './folds';
import { here } from './here';
import { sources } from './sources';

/** How much of what is out of line to show: none of it, as it is, or more to make it visible. */
const AMOUNTS = [0, 1, 5, 10];
const NAMES = ['As it should be', 'As it is', '× 5', '× 10'];
const START = 5;
const OUT = 'Out of line';
const OTHER = 'Not as Ford fitted it';
const FINE = 'In line';

const VERDICTS = { fine: 'fine', watch: 'watch it', 'put right': 'put it right' };

/** What to show on the car. */
export interface Shown {
  lines: Line[];
  changes: Change[];
  readings: Reading[];
  /** Whether it is a single thing that was chosen, and not all of a kind. */
  single: boolean;
}

export class ComparePanel {
  /** 0 is straight, 1 as the car is, and more exaggerates. */
  onAmount: (amount: number) => void = () => {};
  onShow: (shown: Shown) => void = () => {};
  /** What Ford fitted, as it is laid over the car. */
  fordsFor: (change: Change) => FordPart[] = () => [];

  private amount = START;
  private scrolled = 0;
  private readonly folds = new Folds(OUT);

  constructor(
    private readonly panel: HTMLElement,
    private readonly alignment: Alignment,
    private readonly folder: string,
  ) {
    this.folds.onFold = () => this.showUnfolded();
  }

  showList() {
    const { lines, changes, unchanged, straight, gaps, note } = this.alignment;
    const groups: [title: string, rows: HTMLElement[]][] = [
      [OUT, lines.map((line) => this.lineRow(line))],
      [OTHER, changes.map((change) => this.changeRow(change))],
      ["Ford's own, though it looks changed", unchanged.map(({ name, why }) => remark(name, why))],
      [FINE, straight.map((reading) => this.readingRow(reading))],
      ["The photos can't tell", gaps.map(({ what, how }) => remark(what, how))],
    ];
    this.panel.replaceChildren(
      make('h2', '', "Your car over Ford's"),
      this.amounts(),
      legend(),
      make('div', '', ...groups.filter(([, rows]) => rows.length).map(([title, rows]) => this.folds.group(title, rows))),
      make('p', 'quiet note', note),
    );
    this.panel.scrollTop = this.scrolled;
    this.showUnfolded();
    this.onAmount(this.amount);
  }

  /** What is on the list is on the car as well. */
  private showUnfolded() {
    const { lines, changes, straight } = this.alignment;
    const all = <T>(title: string, list: T[]) => (this.folds.isOpen(title) ? list : []);
    this.onShow({ lines: all(OUT, lines), changes: all(OTHER, changes), readings: all(FINE, straight), single: false });
  }

  /** Goes to what a part of the 3D models is about, if there is something. */
  showAbout(node: string): boolean {
    const { pieces, lines, changes } = this.alignment;
    const holds = ({ piece, nodes = [] }: Line) => nodes.includes(node) || pieces.some((other) => other.id === piece && !other.still && other.nodes.includes(node));
    const line = this.folds.isOpen(OUT) && lines.find(holds);
    const change = this.folds.isOpen(OTHER) && changes.find(({ nodes, asNew }) => !asNew && nodes.includes(node));
    if (change) this.open(() => this.showChange(change));
    else if (line) this.open(() => this.showLine(line));
    return Boolean(change || line);
  }

  /** The switch between the car as it is and as it should be. */
  private amounts(): HTMLElement {
    const buttons = AMOUNTS.map((amount, index) =>
      makeButton('', () => {
        this.amount = amount;
        mark();
        this.onAmount(amount);
      }, NAMES[index]),
    );
    const mark = () => buttons.forEach((button, index) => button.setAttribute('aria-pressed', String(AMOUNTS[index] === this.amount)));
    mark();
    const group = make('div', 'amounts', ...buttons);
    group.setAttribute('role', 'group');
    group.setAttribute('aria-label', 'How much of the difference to show');
    return group;
  }

  private lineRow(line: Line): HTMLElement {
    const row = makeButton('row', () => this.open(() => this.showLine(line)), make('span', '', line.title));
    row.append(make('small', line.level, line.far));
    return row;
  }

  private changeRow(change: Change): HTMLElement {
    const row = makeButton('row', () => this.open(() => this.showChange(change)), make('span', '', change.name));
    if (change.verdict !== 'fine') row.append(make('small', change.verdict === 'put right' ? 'urgent' : '', VERDICTS[change.verdict]));
    return row;
  }

  private readingRow(reading: Reading): HTMLElement {
    const row = makeButton('row', () => this.open(() => this.showReading(reading)), make('span', '', reading.what));
    row.append(make('small', '', reading.now.split(' ± ')[0]));
    return row;
  }

  /** Goes from the list to something in it. */
  open(show: () => void) {
    this.scrolled = this.panel.scrollTop;
    show();
    this.panel.scrollTop = 0;
  }

  private back(): HTMLElement {
    return makeButton('back', () => this.showList(), '‹ The whole car');
  }

  showLine(line: Line) {
    this.panel.replaceChildren(
      this.back(),
      make('h2', '', line.title),
      this.amounts(),
      legend(),
      ...line.readings.map((reading) => readingView(reading)),
      make('h4', '', 'What it means'),
      make('p', '', line.means),
      make('h4', '', 'How to make sure'),
      make('p', '', line.check),
    );
    this.onShow({ lines: [line], changes: [], readings: [], single: true });
  }

  private showReading(reading: Reading) {
    this.panel.replaceChildren(this.back(), make('h2', '', 'In line'), this.amounts(), legend(), readingView(reading));
    this.onShow({ lines: [], changes: [], readings: [reading], single: true });
  }

  showChange(change: Change) {
    const content: Node[] = [this.back(), make('h2', '', change.name)];
    if (change.sure === 'likely') content.push(make('p', 'quiet', 'Likely, but the photos alone do not prove it.'));
    const fords = this.fordsFor(change);
    if (fords.length) content.push(legend());
    content.push(make('h4', '', 'On your car'), ...this.picture(change.picture), make('p', '', change.now));
    content.push(make('h4', '', 'What Ford fitted'), ...this.picture(change.reference), make('p', '', change.ford));
    if (change.reference && here.photos) content.push(make('p', 'quiet', 'The picture shows an unrestored GT SP of 1983.'));
    if (change.asNew) content.push(make('p', 'quiet', 'The car is shown here as it left the factory.'));
    if (fords.length) {
      content.push(
        make(
          'details',
          'quiet',
          make('summary', '', 'How sure is the blue part?'),
          ...fords.map(({ name, exact, source }) => make('p', '', make('b', '', `${name}. `), exact === 'estimated' ? 'Partly estimated: ' : '', source)),
        ),
      );
    }
    content.push(...change.catalogue.map(({ page, fig }) => make('p', '', makeBookLink(`./book.html#${page}/${fig}`, `Ford's parts book, page ${page}, number ${fig}`))));
    content.push(make('h4', '', 'What it means'), make('p', '', change.effect));
    this.panel.replaceChildren(...content);
    this.onShow({ lines: [], changes: [change], readings: [], single: true });
  }

  private picture(file?: string): Node[] {
    return file ? makePicture(`${this.folder}${file}`) : [];
  }
}

function legend(): HTMLElement {
  return make('p', 'legend', make('span', 'is', 'your car'), make('span', 'should', 'as Ford built it'), make('span', 'fine', 'in line'));
}

/** Something to read, with no more to it. */
function remark(what: string, text: string): HTMLElement {
  return make('div', 'reading', make('b', '', what), make('p', 'quiet', text));
}

function readingView({ what, now, should, source, measured, known }: Reading): HTMLElement {
  return make(
    'div',
    'reading',
    make('p', '', what),
    make('p', '', make('b', '', now), make('span', 'quiet', should ? ` · should be ${should}` : ' · Ford gives no figure')),
    make(
      'details',
      'quiet',
      make('summary', '', 'How do we know?'),
      make('p', '', make('b', '', 'Yours. '), measured),
      make('p', '', make('b', '', "Ford's. "), known, known && ' ', 'From ', ...sources(source), '.'),
    ),
  );
}
