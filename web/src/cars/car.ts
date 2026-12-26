// The car that the pages are about, and its files.

import { createContext, useContext } from 'react';
import type { Car } from './types';

export const CarContext = createContext<Car | null>(null);

/** The car in the address. */
export function useCar(): Car {
  const car = useContext(CarContext);
  if (!car) throw new Error('There is no car around this component');
  return car;
}

/** The address of one of a car's files. */
export function fileOf({ id }: Car, file: string): string {
  return `${import.meta.env.BASE_URL}cars/${id}/${file}`;
}

/** Makes something out of a car's files, once for each car. After a failure it can be tried again. */
export function perCar<T>(make: (car: Car) => Promise<T>): (car: Car) => Promise<T> {
  const made = new Map<string, Promise<T>>();
  return (car) => {
    const before = made.get(car.id);
    if (before) return before;
    const promise = make(car);
    made.set(car.id, promise);
    promise.catch(() => made.delete(car.id));
    return promise;
  };
}
