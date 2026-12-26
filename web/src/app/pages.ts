// The pages that the website has about a car.

import type { Car, Content } from '../cars/types';

export interface PageEntry {
  /** After the car in the address. */
  path: string;
  name: string;
  /** What it cannot do without. */
  needs: Content;
  /** Pages of its own under it. */
  parts?: string[];
}

const PAGES: PageEntry[] = [
  { path: '', name: 'Car', needs: 'models', parts: ['plans', 'diagnose', 'compare'] },
  { path: 'engine', name: 'Engine', needs: 'scan' },
  { path: 'inside', name: 'Inside', needs: 'cabin' },
  { path: 'books', name: 'Books', needs: 'partsBook', parts: ['books/parts', 'books/workshop', 'books/owner'] },
  { path: 'tune', name: 'Tune', needs: 'tuning' },
];

export function pagesOf({ has }: Pick<Car, 'has'>): PageEntry[] {
  return PAGES.filter(({ needs }) => has[needs]);
}
