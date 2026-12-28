import { figure, t } from '../../lang';
import type { RefObject } from 'react';
import { Link } from 'react-router';
import { useCar } from '../../cars/car';
import type { Program, Step } from '../../data/tuning';
import { stateLabel, type Book, countReadySteps, nextStep, stepState } from './log';
import { stepNumber } from './readings';
import styles from './StepIndex.module.css';

interface StepIndexProps {
  program: Program;
  steps: Step[];
  book: Book;
  current?: Step;
  asideRef: RefObject<HTMLElement | null>;
}

/** Sidebar listing every stage and tuning step with its current state. */
export function StepIndex({ program, steps, book, current, asideRef }: StepIndexProps) {
  const car = useCar();
  const next = nextStep(book, steps);
  const done = steps.filter((step) => stepState(book, step) === 'Good').length;

  return (
    <aside ref={asideRef} className={styles.aside} aria-label={t('Steps')}>
      <header className={styles.header}>
        <h2>
          {t('Engine tune')}
          <small>{t('{done} / {all} good', { done: figure(done), all: figure(steps.length) })}</small>
        </h2>
        <p className="quiet">{t('For the 2.3 SP with the two-barrel Solex. For another engine compare the figures under Data.')}</p>
        <progress className={styles.progress} max={steps.length} value={done} aria-label={t('Steps marked good')} />
        <Link to={`/${car.id}/tune/tools-owned`}>{`${countReadySteps(book, steps)} ›`}</Link>
        {next && next !== current && (
          <Link className={styles.nextLink} to={`/${car.id}/tune/${next.id}`}>
            {t('Next · {title} ›', { title: next.title })}
          </Link>
        )}
      </header>
      <div className={styles.stages}>
        {program.stages.map((stage) => (
          <div key={stage.id}>
            <h3>{stage.title}</h3>
            {stage.steps.map((step) => {
              const state = stepState(book, step);
              const status = stateLabel(state);
              const label = step === next ? t('Next · {status}', { status }) : status;
              const sublabel = `${label}${step.optional ? ` · ${t('Optional')}` : ''}${book.drafts[step.id] ? ` · ${t('Draft')}` : ''}`;
              return (
                <Link
                  key={step.id}
                  to={`/${car.id}/tune/${step.id}`}
                  className={styles.step}
                  data-state={state}
                  aria-current={step === current ? 'step' : undefined}
                >
                  <span className={styles.index}>{stepNumber(steps, step)}</span>
                  <span>
                    {step.title}
                    <small>{sublabel}</small>
                  </span>
                </Link>
              );
            })}
          </div>
        ))}
      </div>
    </aside>
  );
}
