// Where something is written or was seen, in words and with links to the pages.

import { makeBookLink, makeLink } from './dom';
import { here } from './here';

const KNOWN: Record<string, string> = {
  general: 'general workshop knowledge',
  photos: 'your photos',
  noises: 'your recordings',
  reference: 'an unrestored GT SP of 1983',
  symmetry: 'the other side, which has to match',
  straightness: 'the parts it is bolted to, which have to line up',
};

/** Drawings that stand beside the circuits: their files, and what they are. */
const DRAWINGS: Record<string, [file: string, name: string]> = {
  diagram: ['club-general-diagram', "Ford's general diagram"],
  'german diagram': ['german-tc2-heater-wipers-heated-window', 'a German diagram'],
};

export function sources(list: string[]): (Node | string)[] {
  return list.flatMap((source, index) => [index ? ', ' : '', view(source)]);
}

function view(source: string): Node | string {
  const [, book, page] = source.match(/^(.+) (\d+)$/) ?? [];
  if (book === 'manual') return makeBookLink(`./manual.html#${page}`, `the manual, page ${page}`);
  if (book === 'catalogue') return makeBookLink(`./book.html#${page}`, `the parts book, page ${page}`);
  if (book === "owner's manual") return makeBookLink(`./owner.html#${page}`, `the owner's manual, page ${page}`);
  if (source in DRAWINGS) {
    const [file, name] = DRAWINGS[source];
    return here.photos ? makeLink(`${import.meta.env.BASE_URL}circuits/${file}.webp`, name) : name;
  }
  if (source.startsWith('https://')) return makeLink(source, new URL(source).hostname.replace('www.', ''));
  return KNOWN[source] ?? source;
}
