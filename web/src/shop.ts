// What shops in Argentina sell for this car, as tools/shop.py prepared it.

import { makeCopyButton } from './copy';
import { make, makeLink } from './dom';

/** How surely something is for this car, as the owner reads it. */
const FITS = { certain: 'Fits', likely: 'Should fit', ask: 'Compare first' };
const DAY = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });

/** A part as the guide, the catalogue or a 3D model knows it. */
interface Known {
  /** Its name in the guide. */
  id?: string;
  /** Its places in Ford's catalogue. */
  catalogue?: { page: number; fig: string }[];
}

interface Ware {
  code: string;
  /** Empty when the shop does not say. */
  maker: string;
  name: string;
  fits: keyof typeof FITS;
  /** What speaks for it, and what to compare before buying. */
  why: string;
  sizes: Record<string, string>;
  shop: string;
  url: string;
  /** The day its page was read, as 2026-12-24. */
  seen: string;
  photo?: string;
  /** The parts of the guide it replaces. */
  for: string[];
  /** Where it is in Ford's catalogue: the page of the drawing and the number on it, as 156/9. */
  places: string[];
}

export class Shop {
  private constructor(
    private readonly wares: Ware[],
    private readonly folder: string,
  ) {}

  /** `folder` is where tools/shop.py put its files. */
  static async load(folder: string): Promise<Shop> {
    const response = await fetch(`${folder}shop.json`);
    if (!response.ok) throw new Error(`${folder}shop.json: ${response.status}`);
    return new Shop(await response.json(), folder);
  }

  /** Everything that replaces a part, the surest first. */
  waresFor({ id = '', catalogue = [] }: Known): Ware[] {
    const places = catalogue.map(({ page, fig }) => `${page}/${fig}`);
    return this.wares.filter((ware) => ware.for.includes(id) || ware.places.some((place) => places.includes(place)));
  }

  /** The same to look at. */
  offers(part: Known): HTMLElement[] {
    return this.waresFor(part).map((ware) => this.offer(ware));
  }

  /** One line that unfolds. */
  private offer(ware: Ware): HTMLElement {
    const summary = make(
      'summary',
      '',
      make('span', '', make('b', '', [ware.maker, ware.code].filter(Boolean).join(' ')), make('br'), ware.name),
      make('small', ware.fits, FITS[ware.fits]),
    );
    if (ware.photo) {
      const photo = make('img');
      photo.src = `${this.folder}${ware.photo}`;
      photo.alt = '';
      photo.loading = 'lazy';
      summary.prepend(photo);
    }
    const sizes = Object.entries(ware.sizes).map(([what, size]) => make('li', '', `${what}: `, make('b', '', size)));
    return make(
      'details',
      'ware',
      summary,
      make('p', '', ware.why),
      ...(sizes.length ? [make('ul', '', ...sizes)] : []),
      make('p', 'quiet', makeLink(ware.url, ware.shop), `, read on ${DAY.format(new Date(`${ware.seen}T12:00`))}. `),
      makeCopyButton(ware.code, `Copy ${ware.code}`),
    );
  }
}
