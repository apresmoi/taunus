import { type MouseEvent, type ReactNode, useContext } from 'react';
import { Link } from 'react-router';
import { useCar } from '../../cars/car';
import { BookSheetContext } from './BookSheet';
import { addressOf, type BookName, BOOKS } from './places';

/** Leads to a page of a book, which opens over this page. Only its words are left where the books are missing. */
export function BookLink({ book, page, figure, children }: { book: BookName; page: number; figure?: string; children: ReactNode }) {
  const car = useCar();
  const open = useContext(BookSheetContext);
  if (!car.has[BOOKS[book].needs]) return <>{children}</>;
  return (
    <Link
      to={addressOf(car, book, { page, figure })}
      onClick={(event) => {
        if (!open || wantsNewWindow(event)) return;
        event.preventDefault();
        open(book, { page, figure });
      }}
    >
      {children}
    </Link>
  );
}

function wantsNewWindow(event: MouseEvent): boolean {
  return event.metaKey || event.ctrlKey || event.shiftKey || event.altKey;
}
