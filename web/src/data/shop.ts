// What shops in Argentina sell for this car, as tools/shop.py prepared it.

import { fileOf, perCar } from '../cars/car';
import { loadTexts } from './json';

export interface Ware {
  code: string;
  /** Empty when the shop does not say. */
  maker: string;
  name: string;
  /** How surely it is for this car. */
  fits: 'certain' | 'likely' | 'ask';
  /** What speaks for it, and what to compare before buying. */
  why: string;
  sizes: { what: string; size: string }[];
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

export const loadShop = perCar(async (car) => (car.has.shop ? loadTexts<Ware[]>(fileOf(car, 'shop/shop.json')) : []), { isShared: true });

/** Everything that replaces a part, the surest first. It is known by its id in the guide or by its places in Ford's catalogue. */
export function waresFor(wares: Ware[], { id = '', catalogue = [] }: { id?: string; catalogue?: { page: number; fig: string }[] }): Ware[] {
  const places = catalogue.map(({ page, fig }) => `${page}/${fig}`);
  return wares.filter((ware) => ware.for.includes(id) || ware.places.some((place) => places.includes(place)));
}
