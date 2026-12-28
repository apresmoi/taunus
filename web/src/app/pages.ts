// The pages that the website has about a car. The build reads this too, for the files of all addresses, so it is given
// its words: `say` is t() of src/lang, or what that says in a language.

import type { Car, Content } from '../cars/types.ts';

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

type Say = (text: string) => string;

/** The most used ones come first: on a narrow window the others wait behind "More". */
const pagesIn = (t: Say): PageEntry[] => [
  { path: '', name: t('3D car'), needs: 'models' },
  { path: 'run', name: t('Running|the page'), needs: 'models' },
  { path: 'plans', name: t('Parts|the page'), needs: 'plans' },
  { path: 'diagnose', name: t('Diagnose'), needs: 'guide' },
  {
    path: 'data',
    name: t('Data'),
    needs: 'answers',
    parts: [
      { path: 'data', name: t('Quick answers'), needs: 'answers' },
      { path: 'books/parts', name: t('Parts catalogue'), needs: 'partsBook' },
      { path: 'books/workshop', name: t('Workshop manual'), needs: 'workshopManual' },
      { path: 'books/owner', name: t("Owner's manual"), needs: 'ownersManual' },
    ],
  },
  { path: 'tune', name: t('Tune-up'), needs: 'tuning' },
  {
    path: 'models',
    name: t('Models'),
    needs: 'models',
    parts: [
      { path: 'models', name: t('All of them'), needs: 'models' },
      { path: 'yours', name: t('Yours, as it is'), needs: 'models' },
    ],
  },
  {
    path: 'mine',
    name: t('My car'),
    needs: 'mine',
    parts: [
      { path: 'mine', name: t('Overview'), needs: 'mine' },
      { path: 'compare', name: t('Against Ford'), needs: 'alignment' },
      { path: 'engine', name: t('Engine bay and noises'), needs: 'scan' },
      { path: 'inside', name: t('Cabin'), needs: 'cabin' },
    ],
  },
];

/** Not in any list, because it is only of use after a new recording. The page with the noises leads there. */
const HIDDEN: Record<string, string> = { microphones: 'mine' };

export function pagesOf({ has, base }: Pick<Car, 'has' | 'base'>, say: Say): PageEntry[] {
  return pagesIn(say).flatMap((page): PageEntry[] => {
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

/** What the website says about itself to search engines, and to those without scripts. */
export const wordsOutside = (t: Say) => ({
  about: t('The Ford Taunus made in Argentina in 3D: every part with its number, what can be wrong and how to find it, the wiring, the tune-up, and the figures from Ford’s books.'),
  needsScripts: t('This website needs JavaScript to show the car.'),
});

/** Where the pages of the earlier website are now, which had one file for each. */
export const MOVED: Record<string, string> = {
  'car.html': '',
  'inside.html': 'inside',
  'book.html': 'books/parts',
  'manual.html': 'books/workshop',
  'owner.html': 'books/owner',
  'tune.html': 'tune',
};
