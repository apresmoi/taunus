// The pages that the website has about a car.

import type { Car, Content } from '../cars/types';

export interface PageEntry {
  /** After the car in the address. */
  path: string;
  name: string;
  /** What it cannot do without. */
  needs: Content;
  /** Pages of its own that are found on it. */
  parts?: PageEntry[];
  /** The car that has it, if that is another one. */
  at?: string;
}

/** The most used ones come first: on a narrow window the others wait behind "More". */
const PAGES: PageEntry[] = [
  { path: '', name: '3D car', needs: 'models' },
  { path: 'plans', name: 'Parts', needs: 'plans' },
  { path: 'diagnose', name: 'Diagnose', needs: 'guide' },
  {
    path: 'data',
    name: 'Data',
    needs: 'answers',
    parts: [
      { path: 'data', name: 'Quick answers', needs: 'answers' },
      { path: 'books/parts', name: 'Parts catalogue', needs: 'partsBook' },
      { path: 'books/workshop', name: 'Workshop manual', needs: 'workshopManual' },
      { path: 'books/owner', name: "Owner's manual", needs: 'ownersManual' },
    ],
  },
  { path: 'tune', name: 'Tune-up', needs: 'tuning' },
  { path: 'models', name: 'Models', needs: 'models' },
  {
    path: 'mine',
    name: 'My car',
    needs: 'mine',
    parts: [
      { path: 'mine', name: 'Overview', needs: 'mine' },
      { path: 'compare', name: 'Against Ford', needs: 'alignment' },
      { path: 'engine', name: 'Engine bay and noises', needs: 'scan' },
      { path: 'inside', name: 'Cabin', needs: 'cabin' },
    ],
  },
];

/** Not in any list, because it is only of use after a new recording. The page with the noises leads there. */
const HIDDEN: Record<string, string> = { microphones: 'mine' };

export function pagesOf({ has, base }: Pick<Car, 'has' | 'base'>): PageEntry[] {
  return PAGES.flatMap((page): PageEntry[] => {
    if (has[page.needs]) return [{ ...page, parts: page.parts?.filter(({ needs }) => has[needs]) }];
    // The parts are the same as those of the car that it shares them with, and only laid out for that one.
    return page.needs === 'plans' && base ? [{ ...page, at: base }] : [];
  });
}

/** The page that an address is on, by what comes after the car in it. */
export function pageAt(pages: PageEntry[], path: string): PageEntry | undefined {
  const [first = ''] = path.split('/');
  const isAt = (page: PageEntry) => page.path.split('/')[0] === first;
  return pages.find((page) => (first in HIDDEN ? page.path === HIDDEN[first] : isAt(page) || page.parts?.some(isAt)));
}

/** Where the pages of the earlier website are now, which had one file for each. */
export const MOVED: Record<string, string> = {
  'car.html': '',
  'inside.html': 'inside',
  'book.html': 'books/parts',
  'manual.html': 'books/workshop',
  'owner.html': 'books/owner',
  'tune.html': 'tune',
};
