import { useRef } from 'react';
import { Link } from 'react-router';
import { useCar } from '../../cars/car';
import type { Guide } from '../../data/guide';
import type { Catalogue, Program, Step } from '../../data/tuning';
import { Sources } from '../../features/books/Sources';
import { Picture } from '../../features/photos/Picture';
import { type Book, missingTools, nextStep, stepState } from './log';
import { type Attempt, engineState, type Result, stepNumber } from './readings';
import { ReadingsForm } from './ReadingsForm';
import { SafetyWarnings } from './SafetyWarnings';
import styles from './StepView.module.css';

const STEP_PHOTOS: Record<string, string> = {
  'fuel-safety': 'fuel-hose-cracked',
  preflight: 'oil-cap-breather-missing',
  'oil-pressure': 'oil-gauge-unwired',
  'battery-voltage': 'battery-plus-bare',
  'voltage-drop': 'battery-minus-strands',
};

const MIXTURE_STEPS = new Set(['road-test', 'jets-and-power', 'wideband-install', 'vacuum-idle']);

interface StepViewProps {
  program: Program;
  catalogue: Catalogue;
  steps: Step[];
  guide: Guide;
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
  book,
  step,
  justSaved,
  onRecord,
  onSaved,
}: StepViewProps) {
  const car = useCar();
  const readingsRef = useRef<HTMLElement>(null);
  const stage = program.stages.find((group) => group.steps.includes(step))!;
  const missing = missingTools(book, step);
  const next = nextStep(book, steps);
  const hasHistory = book.history.some((attempt) => attempt.step === step.id);
  const toolName = (id: string) => catalogue.tools.find((tool) => tool.id === id)!.es;
  const photoId = STEP_PHOTOS[step.id];
  const finding = photoId ? guide.findings.find((item) => item.id === photoId) : undefined;

  return (
    <>
      {(justSaved || hasHistory) && (
        <div className={styles.saved}>
          {`${justSaved ? 'Saved · ' : ''}${stepState(book, step)}`}
          {next && next !== step ? (
            <Link to={`/${car.id}/tune/${next.id}`}>{`Next · ${next.title} ›`}</Link>
          ) : (
            <Link to={`/${car.id}/tune/log`}>View readings ›</Link>
          )}
        </div>
      )}

      <div className={styles.eyebrow}>
        {`Step ${stepNumber(steps, step)} / ${steps.length} · ${stage.title}${step.optional ? ' · Optional' : ''}`}
      </div>
      <h1>{step.title}</h1>
      <p className={styles.why}>{step.why}</p>

      <div className={styles.columns}>
        <section className={styles.procedure}>
          <div className={styles.gear}>
            <strong>{`Engine ${engineState(step)}`}</strong>
            <Link to={`/${car.id}/tune/tools-owned`}>{`${step.tools.map(toolName).join(' · ')} ›`}</Link>
            {missing.length > 0 && <p className={styles.missing}>{`Missing · ${missing.map(toolName).join(', ')}`}</p>}
            <button
              type="button"
              className={styles.jump}
              onClick={() => {
                readingsRef.current?.focus({ preventScroll: true });
                readingsRef.current?.scrollIntoView({ block: 'start' });
              }}
            >
              Enter readings ↓
            </button>
          </div>

          <SafetyWarnings book={book} steps={steps} step={step} />

          {step.care && <p className={styles.caution}>{step.care}</p>}

          {car.has.photos && finding && (
            <figure className={styles.figure}>
              <Picture file={`guide/findings/${finding.picture}`} alt={finding.title} />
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
            <Link to={`/${car.id}/tune/mixture`}>Mixture table and jet calculator ›</Link>
          )}

          <details className={styles.about}>
            <summary>About this tune</summary>
            {program.intro.map((text) => (
              <p key={text}>{text}</p>
            ))}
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
