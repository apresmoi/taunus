import type { ReactNode } from 'react';
import { Link, useLocation } from 'react-router';
import { useCar } from '../cars/car';
import { asShown, useShown } from '../cars/shown';
import { Finder } from '../features/find/Finder';
import { classes } from '../ui/classes';
import { useCover } from '../ui/covers';
import { Menu, useCloseMenu } from '../ui/Menu';
import { Tabs } from '../ui/Tabs';
import type { Edge } from '../viewer/covers';
import { Icon } from './Icon';
import { type PageEntry, pageAt, pagesOf } from './pages';
import styles from './TopBar.module.css';

const IN_REACH = 4; // pages at the foot of a narrow window, before "More"

interface TopBarProps {
  /** What the page itself puts there, in a second row. */
  children?: ReactNode;
  /** Set to 'top' where nothing may lie behind it. */
  edge?: Edge;
}

/**
 * The row along the top, which is the same on every page: which car it is, the pages, and the search. On a narrow
 * window the pages are at its foot, where a thumb gets at them.
 */
export function TopBar({ children, edge }: TopBarProps) {
  const car = useCar();
  const { pathname } = useLocation();
  const pages = pagesOf(car);
  const here = pathname.split('/').slice(2).join('/');
  const page = pageAt(pages, here);
  const parts = page?.parts ?? [];
  const addressOf = ({ path, at = car.id }: PageEntry) => asShown(`/${at}/${path}`);
  const sold = useShown((all) => all[car.id]);
  const [name, years] = sold ? [sold.version.name, sold.version.years] : [car.name.replace(/ coupé| saloon/, ''), car.year];
  return (
    <>
      <header className={styles.bar} ref={useCover(edge)} data-rows={parts.length > 1 || children ? 2 : 1}>
        <Link to={asShown(`/${car.id}`)} className={styles.name} title="To the whole car">
          {name.startsWith('Taunus') ? name : `Taunus ${name}`} <span>{years}</span>
        </Link>
        <nav className={styles.pages} aria-label="Pages">
          {pages.map((one) => (
            <Link key={one.path} to={addressOf(one)} aria-current={one === page ? 'page' : undefined}>
              {one.name}
            </Link>
          ))}
        </nav>
        <Finder key={car.id} />
        {(parts.length > 1 || children) && (
          <div className={styles.second}>
            {parts.length > 1 && <Tabs label={page!.name} tabs={parts.map((part) => ({ to: addressOf(part), name: part.name }))} />}
            {children}
          </div>
        )}
      </header>
      <nav className={styles.foot} aria-label="Pages" ref={useCover('bottom')}>
        {pages.slice(0, IN_REACH).map((one) => (
          <Link key={one.path} to={addressOf(one)} aria-current={one === page ? 'page' : undefined}>
            <Icon name={one.path || 'car'} />
            {one.name}
          </Link>
        ))}
        {pages.length > IN_REACH && (
          <Menu name={<><Icon name="more" />More</>} lit={pages.indexOf(page!) >= IN_REACH} align="right">
            <More pages={pages.slice(IN_REACH)} addressOf={addressOf} />
          </Menu>
        )}
      </nav>
    </>
  );
}

function More({ pages, addressOf }: { pages: PageEntry[]; addressOf: (page: PageEntry) => string }) {
  const close = useCloseMenu();
  return pages.map((page) => (
    <div key={page.path} className={classes(page.parts && styles.group)}>
      <Link to={addressOf(page)} onClick={close}>
        <Icon name={page.path} />
        {page.name}
      </Link>
      {page.parts?.slice(1).map((part) => (
        <Link key={part.path} to={addressOf(part)} onClick={close} className={styles.part}>
          {part.name}
        </Link>
      ))}
    </div>
  ));
}
