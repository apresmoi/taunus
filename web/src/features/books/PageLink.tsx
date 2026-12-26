import type { ReactNode } from 'react';
import { Link } from 'react-router';
import { useCar } from '../../cars/car';
import { addressOf, type BookName, type Place } from './places';

interface PageLinkProps {
  book: BookName;
  place: Place;
  onMove: (place: Place) => void;
  children: ReactNode;
}

/** Stay in this reader, even in a sheet, unless a new tab was requested. */
export function PageLink({ book, place, onMove, children }: PageLinkProps) {
  return (
    <Link
      to={addressOf(useCar(), book, place)}
      onClick={(event) => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        onMove(place);
      }}
    >
      {children}
    </Link>
  );
}
