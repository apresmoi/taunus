import { classes } from './classes';
import styles from './Segments.module.css';

/** Buttons in a row, one of which is on. */
export function Segments<Value extends string | number>({ label, options, value, onChange, className }: {
  label: string;
  options: readonly { value: Value; name: string }[];
  value: Value | null;
  onChange: (value: Value) => void;
  className?: string;
}) {
  return (
    <div className={classes(styles.segments, className)} role="group" aria-label={label}>
      {options.map((option) => (
        <button key={option.value} type="button" aria-pressed={option.value === value} onClick={() => onChange(option.value)}>
          {option.name}
        </button>
      ))}
    </div>
  );
}
