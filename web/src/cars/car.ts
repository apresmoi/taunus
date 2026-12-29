// The car that the pages are about, and its files.

import { createContext, useContext } from 'react';
import { cars } from 'virtual:cars';
import { readable } from '../data/readable';
import { FILES } from '../lang';
import type { Car } from './types';

export const CarContext = createContext<Car | null>(null);

/** The car in the address. */
export function useCar(): Car {
  const car = useContext(CarContext);
  if (!car) throw new Error('There is no car around this component');
  return car;
}

/** The owner's own car. Only the website on the owner's computer has anything about that. */
export const ownCar = cars.find(({ has }) => has.mine);

/** The folders with what a car shares with its base: see LENT in types.ts. */
const SHARED = /^(guide|circuits|search|shop|tuning|private\/books)\//;

/** The address of one of a car's files. */
export function fileOf({ id, base }: Car, file: string): string {
  return `${FILES}cars/${base && SHARED.test(file) ? base : id}/${file}`;
}

/** Makes something out of a car's files, once for each car, or once for all that share these files. After a failure it can be tried again. */
export function perCar<T>(make: (car: Car) => Promise<T>, { isShared = false } = {}): (car: Car) => Promise<T> {
  const made = new Map<string, Promise<T>>();
  return (car) => {
    const id = (isShared && car.base) || car.id;
    const before = made.get(id);
    if (before) return before;
    const promise = readable(make(car));
    made.set(id, promise);
    promise.catch(() => made.delete(id));
    return promise;
  };
}
