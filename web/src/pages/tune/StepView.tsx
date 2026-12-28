import { figure, inShops, t } from '../../lang';
import { useRef } from 'react';
import { Link } from 'react-router';
import { useCar } from '../../cars/car';
import type { Guide } from '../../data/guide';
import type { Mine } from '../../data/mine';
import type { Catalogue, Program, Step } from '../../data/tuning';
import { Sources } from '../../features/books/Sources';
import { FindingPicture } from '../../features/guide/FindingPicture';
import { Remarks } from '../../features/mine/Remarks';
import { classes } from '../../ui/classes';
import { stateLabel, type Book, missingTools, nextStep, stepState } from './log';
import { type Attempt, engineState, type Result, stepNumber } from './readings';
import { ReadingsForm } from './ReadingsForm';
import { SafetyWarnings } from './SafetyWarnings';
import styles from './StepView.module.css';

const MIXTURE_STEPS = new Set(['road-test', 'jets-and-power', 'wideband-install', 'vacuum-idle']);

interface StepViewProps {
  program: Program;
  catalogue: Catalogue;
  steps: Step[];
  guide: Guide;
  mine: Mine;
  book: Book;
  step: Step;
  justSaved: boolean;
  onRecord: (attempt: Attempt, result?: Result) => void;
  onSaved: () => void;
}

/** One tuning step: status banner, procedure instructions, warnings and readings form. */
export function StepView({
  program,
  catalogue,
  steps,
  guide,
  mine,
  book,
  step,
  justSaved,
  onRecord,
  onSaved,
}: StepViewProps) {
  const car = useCar();
  const readingsRef = useRef<HTMLElement>(null);
  const stage = program.stages.find((group) => group.steps.includes(step))!;
  const status = stateLabel(stepState(book, step));
  const missing = missingTools(book, step);
  const next = nextStep(book, steps);
  const hasHistory = book.history.some((attempt) => attempt.step === step.id);
  const toolName = (id: string) => inShops(catalogue.tools.find((tool) => tool.id === id)!);
  const { notes, findings } = mine;
  const finding = findings.find(({ id }) => id === notes.tuning.findings?.[step.id]);

  return (
    <>
      {(justSaved || hasHistory) && (
        <div className={styles.saved}>
          {justSaved ? t('Saved · {status}', { status }) : status}
          {next && next !== step ? (
            <Link to={`/${car.id}/tune/${next.id}`}>{t('Next · {title} ›', { title: next.title })}</Link>
          ) : (
            <Link to={`/${car.id}/tune/log`}>{t('View readings ›')}</Link>
          )}
        </div>
      )}

      <div className={styles.eyebrow}>
        {t('Step {step} / {all} · {stage}', {
          step: stepNumber(steps, step),
          all: figure(steps.length),
          stage: stage.title,
        })}
        {step.optional && ` · ${t('Optional')}`}
      </div>
      <h1>{step.title}</h1>
      <p className={styles.why}>{step.why}</p>

      <div className={styles.columns}>
        <section className={styles.procedure}>
          <div className={styles.gear}>
            <strong>{t('Engine {state}', { state: engineState(step) })}</strong>
            <Link to={`/${car.id}/tune/tools-owned`}>{`${step.tools.map(toolName).join(' · ')} ›`}</Link>
            {missing.length > 0 && <p className={styles.missing}>{t('Missing · {tools}', { tools: missing.map(toolName).join(', ') })}</p>}
            <button
              type="button"
              className={styles.jump}
              onClick={() => {
                readingsRef.current?.focus({ preventScroll: true });
                readingsRef.current?.scrollIntoView({ block: 'start' });
              }}
            >
              {t('Enter readings ↓')}
            </button>
          </div>

          <SafetyWarnings book={book} steps={steps} step={step} />

          {step.care && <p className={styles.caution}>{step.care}</p>}

          <Remarks of={notes.tuning.steps?.[step.id]} />

          {finding && (
            <figure className={classes(styles.figure, finding.from === 'recordings' && styles.drawn)}>
              <FindingPicture finding={finding} />
              <figcaption>{finding.title}</figcaption>
            </figure>
          )}

          <ol className={styles.instructions}>
            {step.instructions.map((text) => (
              <li key={text}>{text}</li>
            ))}
          </ol>

          <p className={styles.reference}>
            <Sources of={step.sources} />
          </p>

          {MIXTURE_STEPS.has(step.id) && (
            <Link to={`/${car.id}/tune/mixture`}>{t('Mixture table and jet calculator ›')}</Link>
          )}

          <details className={styles.about}>
            <summary>{t('About this tune')}</summary>
            {program.intro.map((text) => (
              <p key={text}>{text}</p>
            ))}
            <Remarks of={notes.tuning.intro} />
          </details>
        </section>

        <ReadingsForm
          key={step.id}
          step={step}
          guide={guide}
          mixture={program.mixture}
          book={book}
          sectionRef={readingsRef}
          onRecord={onRecord}
          onSaved={onSaved}
        />
      </div>
    </>
  );
}
