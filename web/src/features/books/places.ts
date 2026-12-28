// The books, and how an address says what one of them shows: books/parts/242/3 is page 242 with number 3 on it,
// and books/workshop/50/24 is page 50 with figure 24.

import { t } from '../../lang';
import type { Car, Content } from '../../cars/types';

export const BOOKS = {
  parts: { name: t('Parts catalogue'), short: t('Parts'), needs: 'partsBook' },
  workshop: { name: t('Workshop manual'), short: t('Workshop'), needs: 'workshopManual' },
  owner: { name: t("Owner's manual"), short: t("Owner's"), needs: 'ownersManual' },
} as const satisfies Record<string, { name: string; short: string; needs: Content }>;

export type BookName = keyof typeof BOOKS;

/** A page, and something on it. */
export interface Place {
  page: number;
  figure?: string;
}

/** Null is a book's contents. */
export function addressOf({ id }: Car, book: BookName, place: Place | null): string {
  return ['', id, 'books', book, place?.page, place?.figure && encodeURIComponent(place.figure)].filter((part) => part !== undefined).join('/');
}

/** What the page and the figure in an address stand for. */
export function placeIn({ page, figure }: { page?: string; figure?: string }): Place | null {
  return page && /^\d+$/.test(page) ? { page: Number(page), figure } : null;
}
