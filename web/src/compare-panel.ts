// The panel that compares the car with what Ford built: what is out of line, and what was changed.

import type { Alignment, Change, Line, Reading } from './alignment';
import { make, makeButton, makeLink } from './dom';
import { Folds } from './folds';
import { sources } from './sources';

/** How much of what is out of line to show: none of it, as it is, or more to make it visible. */
const AMOUNTS = [0, 1, 5, 10];
const NAMES = ['As it should be', 'As it is', '× 5', '× 10'];
const START = 5;

const VERDICTS = { fine: 'fine', watch: 'watch it', 'put right': 'put it right' };

export class ComparePanel {
  /** 0 is straight, 1 as the car is, and more exaggerates. */
  onAmount: (amount: number) => void = () => {};
  /** Something was chosen, or the panel went back to the list. */
  onLine: (line: Line | null) => void = () => {};
  onChange: (change: Change) => void = () => {};

  private amount = START;
  private scrolled = 0;
  private readonly folds = new Folds('Out of line');

  constructor(
    private readonly panel: HTMLElement,
    private readonly alignment: Alignment,
    private readonly folder: string,
  ) {}

  showList() {
    const { pieces, lines, changes, unchanged, straight, gaps, note } = this.alignment;
    const groups: [title: string, rows: HTMLElement[]][] = [
      ['Out of line', lines.map((line) => this.lineRow(line))],
      ['Not as Ford fitted it', changes.map((change) => this.changeRow(change))],
      ["Ford's own, though it looks changed", unchanged.map(({ name, why }) => remark(name, why))],
      ['In line', straight.map((reading) => readingView(reading))],
      ["The photos can't tell", gaps.map(({ what, how }) => remark(what, how))],
    ];
    const heat = make('p', 'heat', ...['under 2', '5', '10', '20', 'more mm'].map((text) => make('span', '', text)));
    this.panel.replaceChildren(
      make('h2', '', 'How it stands, and how Ford built it'),
      ...(pieces.length ? [this.amounts(), heat] : []),
      make('div', '', ...groups.filter(([, rows]) => rows.length).map(([title, rows]) => this.folds.group(title, rows))),
      make('p', 'quiet note', note),
    );
    this.panel.scrollTop = this.scrolled;
    this.onLine(null);
    this.onAmount(this.amount);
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

  /** Goes from the list to something in it. */
  private open(show: () => void) {
    this.scrolled = this.panel.scrollTop;
    show();
    this.panel.scrollTop = 0;
  }

  private back(): HTMLElement {
    return makeButton('back', () => this.showList(), '‹ The whole car');
  }

  private showLine(line: Line) {
    this.panel.replaceChildren(
      this.back(),
      make('h2', '', line.title),
      this.amounts(),
      ...(line.piece ? [make('p', 'legend', make('span', 'is', 'as it is'), make('span', 'should', 'as it should be'))] : []),
      ...line.readings.map((reading) => readingView(reading)),
      make('h4', '', 'What it means'),
      make('p', '', line.means),
      make('h4', '', 'How to make sure'),
      make('p', '', line.check),
    );
    this.onLine(line);
  }

  private showChange(change: Change) {
    const content: Node[] = [this.back(), make('h2', '', change.name)];
    if (change.sure === 'likely') content.push(make('p', 'quiet', 'Likely, but the photos alone do not prove it.'));
    content.push(make('h4', '', 'On your car'), ...this.picture(change.picture), make('p', '', change.now));
    content.push(make('h4', '', 'What Ford fitted'), ...this.picture(change.reference), make('p', '', change.ford));
    if (change.reference) content.push(make('p', 'quiet', 'The picture shows an unrestored GT SP of 1983.'));
    if (change.asNew) content.push(make('p', 'quiet', 'The car is shown here as it left the factory.'));
    content.push(...change.catalogue.map(({ page, fig }) => make('p', '', makeLink(`./book.html#${page}/${fig}`, `The parts book, number ${fig}`))));
    content.push(make('h4', '', 'What it means'), make('p', '', change.effect));
    this.panel.replaceChildren(...content);
    this.onChange(change);
  }

  private picture(file?: string): Node[] {
    if (!file) return [];
    const picture = make('img');
    picture.src = `${this.folder}${file}`;
    picture.alt = '';
    return [picture];
  }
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
