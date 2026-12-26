// Looking for a part in shops and on the web: with which words, where, and what to compare before
// buying. The words and sizes come from docs/search, through tools/search.py.

import { makeCopyButton } from './copy';
import { make, makeButton, makeLink } from './dom';

/** Where to look, and the address of a search there. */
const PLACES: [name: string, address: string][] = [
  ['MercadoLibre', 'https://www.mercadolibre.com.ar/jm/search?as_word='],
  ['Google', 'https://www.google.com/search?q='],
  ['Pictures', 'https://www.google.com/search?udm=2&q='],
];
const CAR = 'Ford Taunus';
const SIZES = { inside: 'Inside', outside: 'Outside', length: 'Length' } as const;
/** What stands before a size, by how surely it is known. */
const SURE = { measured: '', book: '', usual: 'usually ', guess: 'perhaps ' };

interface Size {
  mm: number;
  sure: keyof typeof SURE;
  how: string;
}

/** What is sold by its size, such as a hose. */
type Sizes = Partial<Record<keyof typeof SIZES, Size>> & {
  what: string;
  carries?: string;
  ends?: string;
  /** What to say at the counter. */
  ask?: string;
  compare?: string;
};

interface Entry {
  /** Searches in the words of Argentine sellers, the most exact first, and others for what is found abroad. */
  shops: string[];
  web?: string[];
  numbers?: { number: string }[];
  compare?: string;
  size?: Sizes;
}

export class Search {
  private constructor(
    private readonly entries: Entry[],
    /** Which entry each part has. */
    private readonly parts: Record<string, number>,
  ) {}

  /** `folder` is where tools/search.py put its file. */
  static async load(folder: string): Promise<Search> {
    const response = await fetch(`${folder}search.json`);
    if (!response.ok) throw new Error(`${folder}search.json: ${response.status}`);
    const { entries, parts } = await response.json();
    return new Search(entries, parts);
  }

  /** `node` is the part's in the 3D models, if it has one. A part without words is searched by its name. */
  view({ group, node, id, es: spanish }: { group?: string; node?: string; id: string; es: string }): Node[] {
    const entry = [`${group}:${node}`, node, id].find((name) => name && name in this.parts);
    const { shops, web = [], numbers = [], compare, size }: Entry = entry ? this.entries[this.parts[entry]] : { shops: [`${spanish.split(/[,(]/)[0].trim()} ${CAR}`] };
    const words = [...shops, ...web, ...numbers.map(({ number }) => number)];
    const field = make('input');
    field.type = 'search';
    field.value = words[0];
    field.setAttribute('aria-label', 'Words to search with');
    const links = PLACES.map(([name]) => makeLink('', name));
    const choices = words.slice(1).map((other) => makeButton('', () => {
      field.value = other;
      update();
    }, other));
    const update = () => {
      links.forEach((link, index) => (link.href = PLACES[index][1] + encodeURIComponent(field.value.trim())));
      for (const choice of choices) choice.setAttribute('aria-pressed', String(choice.textContent === field.value));
    };
    field.addEventListener('input', update);
    field.addEventListener('keydown', (event) => {
      if (event.key === 'Enter') links[0].click();
    });
    update();
    return [
      make('h4', '', 'Search for it'),
      make(
        'div',
        'search',
        field,
        make('p', 'places', ...links),
        ...(choices.length ? [make('p', 'choice', make('span', 'quiet', 'Or with '), ...choices)] : []),
        ...(compare ? [make('p', 'quiet', compare)] : []),
      ),
      ...(size ? sizesView(size) : []),
    ];
  }
}

function sizesView({ what, carries, ends, ask, compare, ...sizes }: Sizes): Node[] {
  const lines = (Object.keys(SIZES) as (keyof typeof SIZES)[]).flatMap((key) => {
    const size = sizes[key];
    return size ? [make('li', '', `${SIZES[key]}: `, make('b', '', `${SURE[size.sure]}${size.mm} mm`), make('span', 'quiet', ` ${size.how}`))] : [];
  });
  return [
    make('h4', '', 'What to buy'),
    make('p', '', carries ? `${what}, for ${carries}` : what),
    ...(lines.length ? [make('ul', '', ...lines)] : []),
    ...(ends ? [make('p', '', ends)] : []),
    ...(ask ? [make('p', 'ask', `«${ask}» `, makeCopyButton(ask))] : []),
    ...(compare ? [make('p', '', compare)] : []),
  ];
}
