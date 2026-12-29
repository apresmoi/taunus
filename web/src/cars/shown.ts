// As which version, and in which paint, each car is shown. It stays the same from page to page: every address of the
// car gets it, unless that says otherwise.

import { use, useLayoutEffect } from 'react';
import { useLocation, useSearchParams } from 'react-router';
import { create } from 'zustand';
import { askFor, loadFamily, type Sold, soldAs } from '../data/family';
import { useCar } from './car';

/** By the id of the car. Null for the one that greets people, in its own black. */
export const useShown = create<Record<string, Sold | null>>(() => ({}));

/** Pages about the owner's own car, whatever that is shown as elsewhere. */
const AS_IT_IS = ['mine', 'engine', 'inside', 'compare', 'microphones'];
/** Pages without a car to look at. Not every address within them says again how that is shown. */
const WITHOUT_IT = ['data', 'books', 'tune'];

/** As which version, and in which paint, the page has the car. Null for the one that greets people. All other pages will have it like that, too. */
export function useSold(): Sold | null {
  const car = useCar();
  const family = use(loadFamily());
  const [address] = useSearchParams();
  const [, , page = ''] = useLocation().pathname.split('/');
  const before = useShown((all) => all[car.id]);
  const isAsItIs = AS_IT_IS.includes(page);
  const isUnsaid = before !== undefined && WITHOUT_IT.includes(page) && !address.has('as');
  // In the showroom that one stands as Ford sold it, too.
  const asked = page === 'models' ? { ...car, first: false } : car;
  const sold = isAsItIs ? null : isUnsaid ? before : soldAs(family, asked, address);
  useLayoutEffect(() => {
    if (!isAsItIs) setShown(car.id, sold);
  });
  return sold;
}

function setShown(car: string, sold: Sold | null) {
  const now = useShown.getState()[car];
  if (now === undefined || now?.version !== sold?.version || now?.colour !== sold?.colour || now?.trim !== sold?.trim) useShown.setState({ [car]: sold });
}

/** An address of a car, with how that is shown in it. */
export function asShown(address: string): string {
  const [path, search] = address.split('?');
  const sold = useShown.getState()[path.split('/')[1]];
  const asked = new URLSearchParams(search);
  if (!sold || asked.has('as')) return address;
  Object.entries(askFor(sold)).forEach(([key, value]) => asked.set(key, value));
  return `${path}?${asked}`;
}
