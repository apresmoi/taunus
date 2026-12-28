import { figure, t } from '../../lang';
import type { ReactNode } from 'react';
import type { Value } from './manual';
import styles from './Manual.module.css';
import reader from './Reader.module.css';

export function Converted({ text }: { text: string }) {
  return <span className={styles.converted} title={t('Converted. The book does not print this.')}>≈ {text}</span>;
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
      {doubt && <span className={reader.doubt}><b>{t('Not certain.')} </b>{doubt}.</span>}
      {note && <span className={styles.own}><b>{t('On this car.')} </b>{repeated ? t('As said above.') : `${note.text}.`}</span>}
    </>
  );
}

export function ValuesHeading({ values }: { values: Value[] }) {
  return (
    <h3 className={styles.values}>
      <span>{t('Values')}</span>
      {values.some(({ converted }) => converted) && <span className={styles.converted}>{t('≈ converted')}</span>}
    </h3>
  );
}

export function OtherValues({ values, open, children }: { values: Value[]; open?: boolean; children: ReactNode }) {
  if (!values.length) return null;
  const kinds = [...new Set(values.map(({ applies }) => {
    const size = applies.match(/^(?:solo )?(\d\S*)(?: only)?$/)?.[1]; // "2.0 only"
    return size ? t('{size} engine', { size }) : applies;
  }))];
  return (
    <details open={open}>
      <summary className={reader.summary}>{t('Not for this car: {count} for the {kinds}', { count: figure(values.length), kinds: kinds.join(` ${t('and the')} `) })}</summary>
      {children}
    </details>
  );
}
