import { figure, t } from '../../lang';
import { type RefObject, useEffect, useRef } from 'react';
import { Link } from 'react-router';
import { useCar } from '../../cars/car';
import type { Guide } from '../../data/guide';
import type { Mixture, Outcome, Reading, Step } from '../../data/tuning';
import { Sources } from '../../features/books/Sources';
import { classes } from '../../ui/classes';
import {
  actionLocks,
  choiceWarning,
  limitsFor,
  matchedOutcomes,
  readingFeedback,
  toggleChoice,
  windowFor,
} from './interpret';
import type { Book } from './log';
import { LogEntry } from './LogEntry';
import {
  type Attempt,
  blankAttempt,
  convertFieldUnit,
  isSpreadComputed,
  orderedReadings,
  type Result,
  syncSpread,
  unitsOf,
  updateNumberField,
} from './readings';
import styles from './ReadingsForm.module.css';
import { VacuumNeedle } from './VacuumNeedle';

interface ReadingsFormProps {
  step: Step;
  guide: Guide;
  mixture: Mixture;
  book: Book;
  sectionRef: RefObject<HTMLElement | null>;
  onRecord: (attempt: Attempt, result?: Result) => void;
  onSaved: () => void;
}

/** Readings inputs, live feedback, outcome explanations, notes and verdict buttons for one step. */
export function ReadingsForm({ step, guide, mixture, book, sectionRef, onRecord, onSaved }: ReadingsFormProps) {
  const attempt = book.drafts[step.id] ?? blankAttempt(step);
  const selectedRef = useRef<HTMLDivElement>(null);
  const scrollSelectedOnRender = useRef(false);
  const matched = matchedOutcomes(step, attempt);
  const selectedOutcomes = step.outcomes.filter((outcome) => attempt.outcomes.includes(outcome.id));
  const locks = actionLocks(step, attempt);
  const spreadComputed = isSpreadComputed(step, attempt);
  const history = book.history.filter((item) => item.step === step.id);

  useEffect(() => {
    if (!scrollSelectedOnRender.current) return;
    scrollSelectedOnRender.current = false;
    // Keep the chosen dial on screen along with its explanation. Links can follow below.
    selectedRef.current?.querySelector('p')?.scrollIntoView({ block: 'nearest' });
  }, [attempt]);

  const updateDraft = (next: Attempt) => {
    onRecord(syncSpread(step, next));
  };

  const finish = (result: Result) => {
    onRecord(syncSpread(step, attempt), result);
    onSaved();
  };

  const handleChoice = (reading: Reading, slotIndex: number, optionId: string) => {
    const next = toggleChoice(step, attempt, reading.id, slotIndex, optionId);
    if (reading.id === 'needle' && next.fields[reading.id].values[slotIndex]) {
      scrollSelectedOnRender.current = true;
    }
    updateDraft(next);
  };

  const handleOutcomeToggle = (outcomeId: string, checked: boolean) => {
    const remaining = attempt.outcomes.filter((id) => id !== outcomeId);
    const outcomes = checked ? [...remaining, outcomeId] : remaining;
    updateDraft({ ...attempt, outcomes });
  };

  return (
    <section ref={sectionRef} className={styles.readings} tabIndex={-1}>
      <h2>{t('Readings')}</h2>
      {orderedReadings(step).map((reading) => (
        <ReadingField
          key={reading.id}
          step={step}
          reading={reading}
          attempt={attempt}
          mixture={mixture}
          readOnly={reading.id === 'spread' && spreadComputed}
          onChangeNumber={(index, value) => {
            const nextField = updateNumberField(attempt.fields[reading.id], index, value);
            updateDraft({ ...attempt, fields: { ...attempt.fields, [reading.id]: nextField } });
          }}
          onChangeUnit={(nextUnit) => {
            const nextField = convertFieldUnit(step, reading, attempt.fields[reading.id], nextUnit);
            updateDraft({ ...attempt, fields: { ...attempt.fields, [reading.id]: nextField } });
          }}
          onToggleChoice={(slotIndex, optionId) => handleChoice(reading, slotIndex, optionId)}
        />
      ))}

      <div ref={selectedRef} className={styles.selected} aria-live="polite">
        {selectedOutcomes.map((outcome) => (
          <OutcomeExplanation key={outcome.id} outcome={outcome} guide={guide} />
        ))}
      </div>

      <details className={styles.other}>
        <summary>{t('Compare all outcomes')}</summary>
        {step.outcomes.map((outcome) => (
          <div key={outcome.id}>
            <label className={styles.tick}>
              <input
                type="checkbox"
                checked={attempt.outcomes.includes(outcome.id)}
                disabled={matched.includes(outcome.id)}
                onChange={(event) => handleOutcomeToggle(outcome.id, event.target.checked)}
              />
              {outcome.when}
            </label>
            <OutcomeExplanation outcome={outcome} guide={guide} />
          </div>
        ))}
      </details>

      <label className={styles.noteLabel}>
        {t('Notes')}
        <textarea
          rows={2}
          placeholder={t('Conditions, changes or symptoms')}
          value={attempt.notes}
          onChange={(event) => onRecord({ ...attempt, notes: event.target.value })}
        />
      </label>

      <h3>{t('Save this check')}</h3>
      <div className={styles.actions}>
        <button type="button" className={styles.pass} disabled={locks.good} onClick={() => finish('Good')}>
          {t('Good')}
        </button>
        <button type="button" className={styles.repair} onClick={() => finish('Needs work')}>
          {t('Needs work')}
        </button>
        <button type="button" disabled={locks.save} onClick={() => finish('To do')}>
          {t('Save pending')}
        </button>
        <button type="button" disabled={locks.skip} onClick={() => finish('Skipped')}>
          {t('Skip')}
        </button>
      </div>

      {history.length > 0 && (
        <>
          <h3>{t('Earlier checks')}</h3>
          {history.map((item, index) => (
            <LogEntry key={`${item.date}-${index}`} step={step} attempt={item} />
          ))}
        </>
      )}
    </section>
  );
}

interface ReadingFieldProps {
  step: Step;
  reading: Reading;
  attempt: Attempt;
  mixture: Mixture;
  readOnly: boolean;
  onChangeNumber: (index: number, value: string) => void;
  onChangeUnit: (unit: string) => void;
  onToggleChoice: (slotIndex: number, optionId: string) => void;
}

function ReadingField({
  step,
  reading,
  attempt,
  mixture,
  readOnly,
  onChangeNumber,
  onChangeUnit,
  onToggleChoice,
}: ReadingFieldProps) {
  const field = attempt.fields[reading.id];
  const scale = unitsOf(step, reading);
  const unitNames = Object.keys(scale);
  const feedbackRef = useRef<HTMLDivElement>(null);
  const scrollFeedback = useRef(false);

  const { notes, outside } = reading.options
    ? { notes: [choiceWarning(reading, attempt)], outside: reading.id === 'movement' }
    : readingFeedback(step, reading, attempt, mixture);
  const feedbackText = notes.join(' · ');
  const limits = limitsFor(reading, attempt, mixture);
  const activeRow = reading.id === 'lambda' ? windowFor(mixture, attempt) : undefined;
  const isNeedle = reading.id === 'needle';

  useEffect(() => {
    if (!scrollFeedback.current) return;
    scrollFeedback.current = false;
    if (feedbackText) feedbackRef.current?.scrollIntoView({ block: 'nearest' });
  }, [feedbackText]);

  return (
    <div className={styles.field}>
      <div className={styles.fieldTitle}>
        <strong>{reading.name}</strong>
        {unitNames.length > 1 ? (
          <select
            aria-label={t('{name} unit', { name: reading.name })}
            value={field.unit}
            onChange={(event) => onChangeUnit(event.target.value)}
          >
            {unitNames.map((unit) => (
              <option key={unit} value={unit}>
                {unit}
              </option>
            ))}
          </select>
        ) : (
          reading.unit && <span className="quiet">{reading.unit}</span>
        )}
      </div>

      <div className={reading.options ? styles.observation : styles.numbers}>
        {field.values.map((value, index) => {
          const slotLabel =
            reading.scope === 'single' ? '' : reading.scope === 'cylinder'
              ? t('Cyl. {n}', { n: figure(index + 1) })
              : t('Barrel {n}', { n: figure(index + 1) });
          if (reading.options) {
            return (
              <div key={index} className={styles.slot}>
                {slotLabel}
                <div className={isNeedle ? styles.patterns : styles.choices}>
                  {reading.options.map((option) => (
                    <button
                      key={option.id}
                      type="button"
                      aria-pressed={value === option.id}
                      onClick={() => onToggleChoice(index, option.id)}
                    >
                      {isNeedle && <VacuumNeedle pattern={option.id} />}
                      {option.label}
                    </button>
                  ))}
                </div>
              </div>
            );
          }
          return (
            <label key={index}>
              {slotLabel}
              <input
                inputMode="decimal"
                autoComplete="off"
                value={value}
                readOnly={readOnly}
                aria-label={`${reading.name} ${slotLabel}`.trim()}
                onChange={(event) => {
                  scrollFeedback.current = true;
                  onChangeNumber(index, event.target.value);
                }}
              />
            </label>
          );
        })}
      </div>

      <div ref={feedbackRef} className={classes(styles.feedback, outside && styles.outside)} aria-live="polite">
        {feedbackText}
      </div>

      <div className={styles.reference}>
        {limits.map((limit) => (
          <p key={limit.label}>
            {limit.label}
            {' · '}
            <Sources of={[limit.source]} />
          </p>
        ))}
        {activeRow && (
          <>
            <p>{`${activeRow.speed} · ${activeRow.circuit}`}</p>
            <p>{activeRow.check}</p>
          </>
        )}
      </div>
    </div>
  );
}

function OutcomeExplanation({ outcome, guide }: { outcome: Outcome; guide: Guide }) {
  const car = useCar();
  return (
    <div className={outcome.stop ? styles.caution : styles.meaning}>
      <strong>{outcome.stop ? t('Stop. {next}', { next: outcome.next }) : outcome.means}</strong>
      <p>{outcome.stop ? outcome.means : outcome.next}</p>
      <div className={styles.related}>
        {outcome.problems.map((id) => (
          <Link key={`problem-${id}`} to={`/${car.id}/diagnose/${id}`} target="_blank" rel="noreferrer">
            {guide.problems.find((problem) => problem.id === id)?.name ?? id}
          </Link>
        ))}
        {outcome.parts.map((id) => (
          <Link key={`part-${id}`} to={`/${car.id}/?part=${id}`} target="_blank" rel="noreferrer">
            {guide.parts.find((part) => part.id === id)?.name ?? id}
          </Link>
        ))}
      </div>
    </div>
  );
}
