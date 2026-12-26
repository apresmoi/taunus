import { useEffect } from 'react';
import { useCar } from '../cars/car';

/** What the browser's tab says: the page, and which car it is about. */
export function useTitle(page?: string) {
  const { name } = useCar();
  useEffect(() => {
    document.title = page ? `${page} · ${name}` : name;
  }, [page, name]);
}
