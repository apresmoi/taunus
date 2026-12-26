// What stands beside the cover and the catalogue's own explanations: how to use the book for this car.

import { make } from '../dom';
import { pageLink } from '../reader/page-link';
import type { Car } from './book';

const MONTH = new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric' });

export function about(car: Car, open: (page: number) => void): HTMLElement {
  const link = (page: number) => pageLink(`./book.html#${page}`, `See page ${page}`, () => open(page));
  return make(
    'div',
    'about',
    make('p', '', `Every number in it has been compared with this car: a ${car.name} with the 2.3 SP engine, five speeds, power steering and air conditioning, black inside. The plate in the engine bay says that it was built in ${MONTH.format(new Date(car.year, car.month - 1))}. Many parts changed in April of that year. `, link(15)),
    make(
      'ul',
      'key',
      make('li', 'yes', make('b', '', 'Fits. '), 'The catalogue lists this number for a car like this one.'),
      make('li', 'depends', make('b', '', 'Depends. '), 'Something has to be looked up on the car first. The reason is beside the number.'),
      make('li', 'no', make('b', '', 'Other versions '), 'are for other cars and years. They are folded away.'),
    ),
    make('h3', '', 'On the printed pages'),
    make('p', '', '74/80 is from 1974 to 1980, 82/ from 1982 on, and 81/3-83 from 1981 to March 1983. Model 2 is the four-door saloon, 4 the coupé. C/M is a manual gearbox, C/A an automatic one, D/P power steering and A/A air conditioning. ', link(3)),
  );
}
