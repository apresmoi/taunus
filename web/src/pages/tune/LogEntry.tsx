import { stateLabel } from './log';
import { LOCALE, t } from '../../lang';
import type { Step } from '../../data/tuning';
import { type Attempt, displayUnit, displayValue } from './readings';
import styles from './LogEntry.module.css';

interface LogEntryProps {
  step: Step;
  attempt: Attempt;
  draft?: boolean;
}

/** One recorded or in-progress attempt at a tuning step. */
export function LogEntry({ step, attempt, draft = false }: LogEntryProps) {
  const date = new Date(attempt.date).toLocaleString(LOCALE, { dateStyle: 'medium', timeStyle: 'short' });
  const filledReadings = step.readings.filter((reading) => attempt.fields[reading.id]?.values.some(Boolean));
  const selectedOutcomes = step.outcomes.filter((outcome) => attempt.outcomes.includes(outcome.id));

  return (
    <div className={styles.entry}>
      <strong>{`${date} · ${draft ? t('Draft') : stateLabel(attempt.result)}`}</strong>
      {filledReadings.map((reading) => {
        const { values, unit } = attempt.fields[reading.id];
        const text = values
          .map((value) => reading.options?.find((option) => option.id === value)?.label ?? (displayValue(value) || '—'))
          .join(' / ');
        return <p key={reading.id}>{`${reading.name} · ${text} ${displayUnit(step, reading, unit)}`}</p>;
      })}
      {selectedOutcomes.map((outcome) => (
        <p key={outcome.id}>{outcome.when}</p>
      ))}
      {attempt.notes && <p className={styles.notes}>{attempt.notes}</p>}
    </div>
  );
}
