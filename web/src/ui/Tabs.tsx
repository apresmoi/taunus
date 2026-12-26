import { NavLink } from 'react-router';
import { classes } from './classes';
import styles from './Tabs.module.css';

export interface Tab {
  /** Its address. */
  to: string;
  name: string;
  /** Whether it is only on at just this address, and not at those under it. */
  exact?: boolean;
}

/** Links in a row, the one that is open marked. */
export function Tabs({ label, tabs, className }: { label: string; tabs: Tab[]; className?: string }) {
  return (
    <nav className={classes(styles.tabs, className)} aria-label={label}>
      {tabs.map(({ to, name, exact }) => (
        <NavLink key={to} to={to} end={exact}>
          {name}
        </NavLink>
      ))}
    </nav>
  );
}
