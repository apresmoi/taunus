// The parts book: the groups of the catalogue, a drawing, and the parts that are on it. It fills any
// element it is given, wide or narrow, so it can be a page of its own or stand beside the 3D model.

import { makeButton } from '../dom';
import type { Place, Viewer } from '../reader/address';
import type { Callout } from '../reader/drawing';
import { Frame } from '../reader/frame';
import type { Shop } from '../shop';
import { about } from './about';
import './book.css';
import type { Book, Part, Section } from './book';
import { Contents, firstPage } from './contents';
import { PartsList } from './parts-list';

const COVER = 1; // the page to show before anything is chosen

export class BookViewer implements Viewer {
  onMove: Viewer['onMove'] = () => {};

  private readonly frame: Frame;
  private readonly contents: Contents;
  private readonly parts: PartsList;

  private section: Section | undefined;
  private page = 0;
  private chosen: Part[] = [];
  /** The number that was clicked or linked to. Not every one has a part to it. */
  private figure: string | undefined;

  constructor(
    element: HTMLElement,
    private readonly book: Book,
    shop: Shop,
  ) {
    this.contents = new Contents(book, shop);
    this.parts = new PartsList(book, shop);
    this.frame = new Frame(element, 'catalogue', this.contents.element, 'Groups');
    this.frame.onBack = () => this.close();
    this.frame.drawing.onChoose = (callout) => this.chooseCallout(callout);
    this.contents.onChoose = (place) => this.move(place);
    this.parts.onChoose = (part) => this.choosePart(part);
    this.parts.onPage = (page) => this.move({ page });
    this.open(null);
  }

  /** Shows a page with a number on it, or the groups. Unlike what is clicked, this does not call onMove. */
  open(place: Place | null) {
    if (!place || !this.book.hasPage(place.page)) {
      this.frame.show('contents');
      this.section = undefined;
      this.chosen = [];
      this.contents.mark(undefined);
      this.showPage(COVER);
      this.showAbout('Ford’s parts catalogue', 'For the Taunus made in Argentina, 1974 to 1983');
      return;
    }
    this.frame.show('page');
    const section = this.book.sectionOf(place.page);
    const chosen = section && place.figure ? this.book.partsAt(section, place.figure) : [];
    // A number in a printed list is easier to find on the drawing.
    const onDrawing = chosen[0] && this.book.drawingOf(chosen[0], place.page);
    const page = onDrawing ?? (chosen.length && section ? firstPage(section) : place.page);

    if (section !== this.section || !section) this.showSection(section, page);
    this.showPage(page);
    this.choose(chosen, place.figure, true);
  }

  /** Takes the viewer away. */
  destroy() {
    this.frame.destroy();
  }

  private move(place: Place) {
    this.open(place);
    this.tell();
  }

  /** On a narrow screen the groups and the drawing take turns. */
  private close() {
    this.frame.show('contents');
    this.onMove(null);
  }

  private tell() {
    this.onMove({ page: this.page, figure: this.figure || undefined });
  }

  private showSection(section: Section | undefined, page: number) {
    this.section = section;
    this.chosen = [];
    this.contents.mark(section);
    if (!section) {
      this.showAbout(`Page ${page}`, 'The numbers on this page have not been read.');
      return;
    }
    if (!section.parts.length) {
      this.showAbout(section.name, '');
      return;
    }
    this.frame.title(section.name, `${section.code} · ${section.spanish}`);
    this.parts.show(section);
    this.frame.putBeside(this.parts.element);
  }

  private showAbout(heading: string, subheading: string) {
    this.frame.title(heading, subheading);
    this.frame.putBeside(about(this.book.car, (page) => this.move({ page })));
  }

  private showPage(page: number) {
    const drawings = this.section?.drawings ?? [];
    const lists = this.section?.lists ?? [];
    const buttons = drawings.map((drawing, index) => this.pageButton(drawing, page, drawings.length > 1 ? `Drawing ${index + 1}` : 'Drawing'));
    if (lists.includes(page)) {
      if (this.section!.parts.length) buttons.push(this.pageButton(page, page, `List, page ${page}`));
      else buttons.push(...lists.map((list) => this.pageButton(list, page, `Page ${list}`)));
    }
    this.frame.putOver(buttons.length > 1 ? buttons : []);
    if (page !== this.page) {
      this.page = page;
      this.frame.drawing.show(this.book.picture(page), this.book.calloutsOn(page), `Page ${page} of the catalogue${this.section ? `: ${this.section.name}` : ''}`);
    }
  }

  private pageButton(page: number, open: number, label: string): HTMLButtonElement {
    const button = makeButton('', () => {
      this.showPage(page);
      this.choose(this.chosen, this.figure, false);
      this.tell();
    }, label);
    button.setAttribute('aria-pressed', String(page === open));
    return button;
  }

  private chooseCallout({ label, leadsTo }: Callout) {
    if (leadsTo) {
      this.move({ page: leadsTo });
      return;
    }
    if (!this.section) return;
    this.frame.divider.makeRoom();
    this.choose(this.book.partsAt(this.section, label), label, true);
    this.tell();
  }

  private choosePart(part: Part | null) {
    const chosen = part ? [part] : [];
    const drawing = part && this.book.drawingOf(part, this.page);
    if (drawing) this.showPage(drawing);
    this.choose(chosen, part?.figure, false);
    this.tell();
  }

  private choose(parts: Part[], figure: string | undefined, follow: boolean) {
    this.chosen = parts;
    this.figure = figure;
    this.parts.choose(parts, follow);
    // "27-29" marks all three numbers, but a click on one of them only that.
    const numbers = parts.flatMap((part) => part.numbers);
    this.frame.drawing.mark(figure && (!parts.length || numbers.includes(figure)) ? [figure] : numbers);
    const unknown = figure && !parts.length && this.section?.parts.length;
    this.frame.say(unknown ? `The printed list has no number ${figure}.` : '');
  }
}
