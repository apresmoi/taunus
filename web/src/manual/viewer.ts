// A manual: its chapters and a search, a page of the book, and beside it what was taken from
// that page. Like the parts book it fills any element it is given.

import { make, makeButton } from '../dom';
import type { Place, Viewer } from '../reader/address';
import { Frame } from '../reader/frame';
import { about } from './about';
import { Contents } from './contents';
import { type Manual, nameOf, type Page } from './manual';
import './manual.css';
import { PagePanel } from './page-panel';

export class ManualViewer implements Viewer {
  onMove: Viewer['onMove'] = () => {};

  private readonly frame: Frame;
  private readonly contents: Contents;
  private readonly panel: PagePanel;
  private page: Page | undefined;

  constructor(
    element: HTMLElement,
    private readonly manual: Manual,
  ) {
    this.contents = new Contents(manual);
    this.panel = new PagePanel(manual);
    this.frame = new Frame(element, 'manual', this.contents.element, 'Contents');
    this.frame.onBack = () => {
      this.frame.show('contents');
      this.onMove(null);
    };
    this.contents.onChoose = ({ page, item, figure }) => {
      if (figure) {
        this.move({ page: page.number, figure });
        return;
      }
      this.show(page);
      if (item) this.panel.show(page, item);
      this.frame.drawing.outline(item && 'places' in item ? item.places : []);
      this.onMove({ page: page.number });
    };
    this.panel.onPlace = (place) => this.move(place);
    this.panel.onValue = ({ places }) => {
      this.frame.divider.makeRoom();
      this.frame.drawing.outline(places);
    };
    document.addEventListener('keydown', this.onKey);
    this.open(null);
  }

  /** Shows a page, and a picture on it. Null shows the contents. */
  open(place: Place | null) {
    const page = place && this.manual.page(place.page);
    if (!page) {
      this.frame.show('contents');
      this.contents.mark(undefined);
      const { cover, book } = this.manual;
      this.showPicture(cover);
      this.frame.title(book.title, book.subtitle);
      this.frame.putBeside(about(book));
      return;
    }
    this.show(page);
    const illustration = place.figure && page.illustrations.find(({ number }) => number === place.figure);
    if (illustration) this.frame.drawing.look(illustration.area);
  }

  destroy() {
    document.removeEventListener('keydown', this.onKey);
    this.frame.destroy();
  }

  private move(place: Place) {
    this.open(place);
    this.onMove(place);
  }

  private show(page: Page) {
    this.frame.show('page');
    this.contents.mark(page);
    if (page !== this.page) this.panel.show(page);
    this.showPicture(page);
    const { sections } = page;
    this.frame.title(sections.map(({ name }) => name).join(', '), `${sections.at(-1)!.chapter} · page ${page.number}`);
    this.frame.putBeside(this.panel.element);
  }

  private showPicture(page: Page) {
    const turnTo = (label: string, sign: string, step: 1 | -1) => {
      const next = this.manual.beside(page, step);
      const button = makeButton('', () => next && this.move({ page: next.number }), sign);
      button.setAttribute('aria-label', label);
      button.disabled = !next;
      return button;
    };
    const turn = makeButton('', () => this.frame.drawing.turnPage(), '↻');
    turn.setAttribute('aria-label', 'Turn the picture');
    turn.title = 'Turn the picture';
    this.frame.putOver([turnTo('Previous page', '‹', -1), make('span', '', nameOf(page)), turnTo('Next page', '›', 1), turn]);
    if (page !== this.page) this.frame.drawing.show(this.manual.picture(page), [], `${this.manual.book.title}, ${nameOf(page)}`);
    this.page = page;
  }

  /** The arrow keys turn the pages, unless something is being typed or the manual is not on the screen. */
  private readonly onKey = (event: KeyboardEvent) => {
    const step = ({ ArrowLeft: -1, ArrowRight: 1 } as const)[event.key];
    const elsewhere = (event.target as Element).closest?.('input') || !this.frame.isVisible;
    const page = step && !elsewhere && !event.altKey && !event.metaKey && !event.ctrlKey && this.page && this.manual.beside(this.page, step);
    if (page) this.move({ page: page.number });
  };
}
