import { t } from '../../lang';
import { Link } from 'react-router';
import { useCar } from '../../cars/car';
import type { Step } from '../../data/tuning';
import { type Book, pendingRequirements, stopOutcome } from './log';
import styles from './SafetyWarnings.module.css';

interface SafetyWarningsProps {
  book: Book;
  steps: Step[];
  step: Step;
}

/** Active safety stops across the program and earlier checks needed before this step. */
export function SafetyWarnings({ book, steps, step }: SafetyWarningsProps) {
  const car = useCar();
  const stops = steps
    .map((other) => ({ other, outcome: stopOutcome(book, other) }))
    .filter((item): item is { other: Step; outcome: NonNullable<typeof item.outcome> } => Boolean(item.outcome));
  const pending = pendingRequirements(book, steps, step);

  return (
    <div className={styles.warnings}>
      {stops.map(({ other, outcome }) => (
        <p key={other.id} className={styles.caution}>
          {t('Stop · {step}. {next}', {
            step: <Link to={`/${car.id}/tune/${other.id}`}>{other.title}</Link>,
            next: outcome.next,
          })}
        </p>
      ))}
      {pending.length > 0 && (
        <div className={styles.before}>
          {t('Check first')}
          {pending.map((other) => (
            <Link key={other.id} to={`/${car.id}/tune/${other.id}`}>
              {`${other.title} ›`}
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
