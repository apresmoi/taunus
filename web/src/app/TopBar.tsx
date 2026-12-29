import { type ReactNode, useEffect, useRef } from 'react';
import { Link, useLocation } from 'react-router';
import { ownCar, useCar } from '../cars/car';
import { asShown, useShown } from '../cars/shown';
import { Finder } from '../features/find/Finder';
import { inOther, LANG, t } from '../lang';
import { classes } from '../ui/classes';
import { useCover } from '../ui/covers';
import { Menu, useCloseMenu } from '../ui/Menu';
import { Tabs } from '../ui/Tabs';
import type { Edge } from '../viewer/covers';
import { Icon } from './Icon';
import { type PageEntry, pageAt, pagesOf } from './pages';
import { Switcher } from './Switcher';
import styles from './TopBar.module.css';

const IN_REACH = 4; // pages at the foot of a narrow window, before "More"

interface TopBarProps {
  /** What the page itself puts there, in a second row. */
  children?: ReactNode;
  /** Set to 'top' where nothing may lie behind it, not even behind a single row. */
  edge?: Edge;
}

/**
 * The row along the top, which is the same on every page: which Taunus it is, the pages, and the search. On a narrow
 * window the pages are at its foot, where a thumb gets at them.
 */
export function TopBar({ children, edge }: TopBarProps) {
  const car = useCar();
  const { pathname } = useLocation();
  const pages = pagesOf(car, t, ownCar);
  const here = pathname.split('/').slice(2).join('/');
  const page = pageAt(pages, here);
  const parts = page?.parts ?? [];
  const addressOf = ({ path, at = car.id }: PageEntry) => asShown(`/${at}/${path}`);
  useShown((all) => all[car.id]); // every address goes along with it
  const rows = parts.length > 1 || children ? 2 : 1;
  const names = useRef<HTMLElement>(null);
  // In a narrow window not all of them are in sight.
  useEffect(() => {
    names.current!.querySelector('[aria-current]')?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  }, [page?.path]);
  return (
    <>
      <header className={styles.bar} ref={useCover(edge ?? (rows > 1 ? 'top' : undefined))} data-rows={rows}>
        <div className={styles.first}>
          <Switcher />
          <nav className={styles.pages} aria-label={t('Pages')} ref={names}>
            {pages.map((one) => (
              <Link key={one.path} to={addressOf(one)} aria-current={one === page ? 'page' : undefined}>
                {one.name}
              </Link>
            ))}
          </nav>
          <Finder />
          <OtherLanguage className={styles.language}>{LANG === 'es' ? 'EN' : 'ES'}</OtherLanguage>
        </div>
        {rows > 1 && (
          <div className={styles.second}>
            {parts.length > 1 && (
              <Tabs
                className={children ? styles.neighbours : undefined}
                label={page!.name}
                tabs={parts.map((part) => ({ to: addressOf(part), name: part.name }))}
              />
            )}
            {children}
          </div>
        )}
      </header>
      <nav className={styles.foot} aria-label={t('Pages')} ref={useCover('bottom')}>
        {pages.slice(0, IN_REACH).map((one) => (
          <Link key={one.path} to={addressOf(one)} aria-current={one === page ? 'page' : undefined}>
            <Icon name={one.path || 'car'} />
            {one.name}
          </Link>
        ))}
        <Menu name={<><Icon name="more" />{t('More')}</>} lit={pages.indexOf(page!) >= IN_REACH} align="right">
          <More pages={pages.slice(IN_REACH)} addressOf={addressOf} />
          <OtherLanguage>
            <Icon name="language" />
            {LANG === 'es' ? 'In English' : 'En castellano'}
          </OtherLanguage>
        </Menu>
      </nav>
    </>
  );
}

/** Leads to the same page in the other language, which is a website of its own. */
function OtherLanguage({ className, children }: { className?: string; children: ReactNode }) {
  const here = useLocation();
  const [lang, name] = LANG === 'es' ? ['en', 'This page in English'] : ['es', 'Esta página en castellano'];
  return (
    <a className={className} href={inOther(here)} lang={lang} hrefLang={lang} title={name} aria-label={name}>
      {children}
    </a>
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
