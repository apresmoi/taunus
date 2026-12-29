// From one car to another without leaving the page that is open.

import { useLocation, useNavigate, useSearchParams } from 'react-router';
import { cars } from 'virtual:cars';
import { useCar } from '../cars/car';
import type { Car } from '../cars/types';
import { addressOf, type Family, soldAs } from '../data/family';
import { t } from '../lang';
import { pageAt, pagesOf } from './pages';

/** These say as much about another car, and what runs goes on with it. From everywhere else one goes to that car itself. */
const STAYS = /^(run|models|versus|diagnose|data|tune|books)(\/|$)/;

/** Makes the address of a car into that of the page that is open now, if this car has it too. */
export function useSamePage(): (address: string, car: Car) => string {
  const { pathname, search } = useLocation();
  const here = pathname.split('/').slice(2).filter(Boolean).join('/');
  const now = new URLSearchParams(search);
  /** What the address says beside the car, and which goes on being so. */
  const kept = (here ? (here === 'versus' ? ['with', 'paint'] : []) : ['look']).flatMap((name) => (now.has(name) ? [[name, now.get(name)!]] : []));
  return (address, car) => {
    const [path, asked] = address.split('?');
    const page = STAYS.test(here) && pageAt(pagesOf(car, t), here) ? `/${here}` : '';
    const all = new URLSearchParams(asked);
    for (const [name, value] of kept) all.set(name, value);
    return `${path}${page}${all.size ? `?${all}` : ''}`;
  };
}

/** Goes on to the next one of Ford Argentina's versions that one can look at, and after the last to the car that greets people. */
export function useNextCar(family: Family): () => void {
  const car = useCar();
  const [address] = useSearchParams();
  const navigate = useNavigate();
  const to = useSamePage();
  return () => {
    const all = family.versions.filter((version) => version.car && !version.market);
    const shown = soldAs(family, car, address)?.version;
    const next = all[shown ? all.indexOf(shown) + 1 : 0];
    const first = cars.find((one) => one.first)!;
    const [path, its] = next ? [addressOf({ version: next, colour: next.first! }), cars.find(({ id }) => id === next.car)!] : [`/${first.id}`, first];
    navigate(to(path, its), { replace: true });
  };
}
