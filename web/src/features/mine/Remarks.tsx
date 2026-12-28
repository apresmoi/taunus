import styles from './Remarks.module.css';

/** What is different on the owner's own car, beside a text that holds for any Taunus. Nothing where there is nothing to say. */
export function Remarks({ of = [] }: { of?: string[] }) {
  if (!of.length) return null;
  return (
    <aside className={styles.remarks} aria-label="Your car">
      <b>Your car</b>
      {of.map((text) => (
        <p key={text}>{text}</p>
      ))}
    </aside>
  );
}
