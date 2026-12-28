import { t } from '../../lang';
import { useRef, useState } from 'react';
import { Link } from 'react-router';
import { useCar } from '../../cars/car';
import type { Step, Tool } from '../../data/tuning';
import { type Book, downloadBook } from './log';
import { LogEntry } from './LogEntry';
import styles from './LogView.module.css';

interface LogViewProps {
  steps: Step[];
  tools: Tool[];
  book: Book;
  onRestore: (raw: string, steps: Step[], tools: Tool[]) => void;
}

/** Recorded readings log with JSON export, import and print actions. */
export function LogView({ steps, tools, book, onRestore }: LogViewProps) {
  const car = useCar();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [status, setStatus] = useState('');

  const drafts = new Set(Object.values(book.drafts));
  const all = [...drafts, ...book.history].sort((first, second) => Date.parse(second.date) - Date.parse(first.date));

  const handleFileChange = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const selected = event.target.files?.[0];
    if (!selected) return;
    try {
      onRestore(await selected.text(), steps, tools);
      setStatus(t('File loaded.'));
    } catch {
      setStatus(t('Could not load this file. Choose a Taunus readings file.'));
    }
    event.target.value = '';
  };

  return (
    <section className={styles.narrow}>
      <h1>{t('Readings')}</h1>
      <p className={styles.lead}>{t('Saved in this browser. Loading a file adds readings and uses its tool list.')}</p>
      <div className={styles.actions}>
        <button type="button" onClick={() => downloadBook(book)}>
          {t('Save file')}
        </button>
        <button type="button" onClick={() => fileInputRef.current?.click()}>
          {t('Load file')}
        </button>
        <button type="button" onClick={() => window.print()}>
          {t('Print steps')}
        </button>
      </div>
      <p role="status">{status}</p>
      <input
        ref={fileInputRef}
        type="file"
        accept="application/json,.json"
        hidden
        onChange={handleFileChange}
      />

      {all.length === 0 ? (
        <p className="quiet">{t('No checks recorded yet.')}</p>
      ) : (
        all.map((attempt, index) => {
          const step = steps.find((candidate) => candidate.id === attempt.step)!;
          return (
            <div key={`${attempt.step}-${attempt.date}-${index}`}>
              <h3>
                <Link to={`/${car.id}/tune/${step.id}`}>{`${step.title} ›`}</Link>
              </h3>
              <LogEntry step={step} attempt={attempt} draft={drafts.has(attempt)} />
            </div>
          );
        })
      )}
    </section>
  );
}
