import type { ReactNode } from 'react';
import type { Value } from './manual';
import styles from './Manual.module.css';
import reader from './Reader.module.css';

export function Converted({ text }: { text: string }) {
  return <span className={styles.converted} title="Converted. The book does not print this.">≈ {text}</span>;
}

export function Amount({ value: { printed, converted } }: { value: Value }) {
  const [first, ...others] = printed;
  return (
    <span className={styles.amount}>
      <b>{first}</b>
      {converted && <> <Converted text={converted} /></>}
      {others.length > 0 && <> <span className={styles.also}>{others.join(', ')}</span></>}
    </span>
  );
}

export function Remarks({ value: { note, doubt }, repeated }: { value: Value; repeated: boolean }) {
  return (
    <>
      {doubt && <span className={reader.doubt}><b>Not certain. </b>{doubt}.</span>}
      {note && <span className={styles.own}><b>On this car. </b>{repeated ? 'As said above.' : `${note.text}.`}</span>}
    </>
  );
}

export function ValuesHeading({ values }: { values: Value[] }) {
  return (
    <h3 className={styles.values}>
      <span>Values</span>
      {values.some(({ converted }) => converted) && <span className={styles.converted}>≈ converted</span>}
    </h3>
  );
}

export function OtherValues({ values, open, children }: { values: Value[]; open?: boolean; children: ReactNode }) {
  if (!values.length) return null;
  const kinds = [...new Set(values.map(({ applies }) => applies.replace(' only', ' engine')))];
  return (
    <details open={open}>
      <summary className={reader.summary}>Not for this car: {values.length} for the {kinds.join(' and the ')}</summary>
      {children}
    </details>
  );
}
