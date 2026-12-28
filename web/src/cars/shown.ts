// As which version, and in which paint, each car is shown. It stays the same from page to page: every address of the
// car gets it, unless that says otherwise.

import { create } from 'zustand';
import type { Sold } from '../data/family';

/** By the id of the car. Null for the one that greets people, in its own black. */
export const useShown = create<Record<string, Sold | null>>(() => ({}));

export function setShown(car: string, sold: Sold | null) {
  const now = useShown.getState()[car];
  if (now?.version !== sold?.version || now?.colour !== sold?.colour) useShown.setState({ [car]: sold });
}

/** An address of a car, with how that is shown in it. */
export function asShown(address: string): string {
  const [path, search] = address.split('?');
  const sold = useShown.getState()[path.split('/')[1]];
  const asked = new URLSearchParams(search);
  if (!sold || asked.has('as')) return address;
  asked.set('as', sold.version.id);
  asked.set('colour', sold.colour);
  return `${path}?${asked}`;
}
