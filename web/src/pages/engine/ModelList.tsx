import { t } from '../../lang';
import { type ReactNode, useLayoutEffect, useRef } from 'react';
import { useCover } from '../../ui/covers';
import styles from './EnginePage.module.css';

interface ModelListProps<Entry> {
  label: 'Parts' | 'Noises';
  entries: Entry[];
  chosen?: Entry | null;
  onChoose: (entry: Entry) => void;
  onPoint?: (entry: Entry | null) => void;
  /** Stands below the list. */
  children?: ReactNode;
}

export function ModelList<Entry extends { name: string }>({ label, entries, chosen, onChoose, onPoint, children }: ModelListProps<Entry>) {
  const cover = useCover(label === 'Parts' ? 'left' : undefined);
  const current = useRef<HTMLButtonElement>(null);
  useLayoutEffect(() => {
    current.current?.scrollIntoView({ block: 'nearest', inline: 'center' });
  }, [chosen]);

  return (
    <nav ref={cover} className={styles.list} aria-label={label === 'Parts' ? t('Parts') : t('Noises')} onPointerLeave={() => onPoint?.(null)}>
      {entries.map((entry, index) => (
        <button
          key={index}
          type="button"
          aria-current={entry === chosen || undefined}
          ref={entry === chosen ? current : undefined}
          onClick={() => onChoose(entry)}
          onPointerEnter={(event) => {
            if (event.pointerType === 'mouse') onPoint?.(entry);
          }}
        >
          {entry.name}
        </button>
      ))}
      {children}
    </nav>
  );
}
