import { type ReactNode, useState } from 'react';
import { Link, useLocation } from 'react-router';
import { useCar } from '../cars/car';
import { classes } from '../ui/classes';
import { useCover } from '../ui/covers';
import { isNarrow } from '../ui/narrow';
import type { Edge } from '../viewer/covers';
import { pagesOf } from './pages';
import styles from './TopBar.module.css';

interface TopBarProps {
  children?: ReactNode;
  /** Can place it otherwise than over the whole width of the window. */
  className?: string;
  /** Set to 'top' where nothing may lie behind it. */
  edge?: Edge;
}

/** The row along the top: the pages, and after them what a page puts there itself. */
export function TopBar({ children, className, edge }: TopBarProps) {
  return (
    <div className={classes(styles.bar, className)} ref={useCover(edge)}>
      <Pages />
      {children}
    </div>
  );
}

/** On a narrow window the other pages wait behind the name of this one. */
function Pages() {
  const car = useCar();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const [, , here = ''] = pathname.split('/');
  const pages = pagesOf(car);
  const current = pages.find(({ path, parts = [] }) => path === here || parts.includes(here));
  return (
    <div className={styles.place}>
      <nav className={classes(styles.pages, open && styles.open)} aria-label="Pages">
        {pages.map((page) => (
          <Link
            key={page.path}
            to={`/${car.id}/${page.path}`}
            aria-current={page === current ? 'page' : undefined}
            onClick={(event) => {
              if (page !== current || !isNarrow()) return setOpen(false);
              event.preventDefault();
              setOpen(!open);
            }}
          >
            {page.name}
          </Link>
        ))}
      </nav>
    </div>
  );
}
