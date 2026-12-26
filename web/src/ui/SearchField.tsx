import type { ComponentProps } from 'react';
import { classes } from './classes';
import styles from './SearchField.module.css';

/** `label` says what to type, to those who can't see it. */
export function SearchField({ label, className, ...others }: { label: string } & ComponentProps<'input'>) {
  return <input type="search" aria-label={label} className={classes(styles.field, className)} {...others} />;
}
