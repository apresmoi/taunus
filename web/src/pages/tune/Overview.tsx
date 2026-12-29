import { Link } from 'react-router';
import { useCar } from '../../cars/car';
import type { Step, Tuning } from '../../data/tuning';
import { FILES, figure, t } from '../../lang';
import { type Book, nextStep, readySteps, stepState, stopOutcome } from './log';
import styles from './Overview.module.css';

const reasons: Record<string, string> = {
  'safe-to-run': t('Check the fuel lines before cranking because a split hose can spray petrol onto the engine.'),
  'engine-health': t('Compare compression across the cylinders because no adjustment can seal a worn valve.'),
  electrics: t('Check the battery and alternator because low voltage can weaken the spark.'),
  ignition: t('Check the spark and its timing because late ignition costs power and fuel.'),
  'air-and-cylinders': t('Find air leaks before adjusting the mixture or the idle will change as soon as you seal them.'),
  'fuel-supply': t('Check pump pressure and float level because a low bowl can starve the engine under load.'),
  'carburettor-idle': t('Set the mixture with the engine warm so the choke does not mask a lean idle.'),
  'road-and-verification': t('Test under load because a flat spot on acceleration can go unnoticed at idle.'),
};

interface OverviewProps {
  tuning: Tuning;
  book: Book;
  onOwnedChange: (owned: string[]) => void;
}

export function Overview({ tuning, book, onOwnedChange }: OverviewProps) {
  const car = useCar();
  const { steps, program, catalogue } = tuning;
  const path = `/${car.id}/tune/`;
  const pending = (step: Step) => !['Good', 'Skipped'].includes(stepState(book, step));
  const ready = readySteps(book, steps);
  const repairs = steps.filter((step) => stepState(book, step) === 'Needs work');
  const next = nextStep(book, steps) ?? steps.find(pending);
  const started = book.history.length > 0 || Object.keys(book.drafts).length > 0;
  const progress = (checks: Step[]) => t('{done} of {all} steps passed', {
    done: figure(checks.filter((step) => stepState(book, step) === 'Good').length),
    all: figure(checks.length),
  });

  return (
    <div className={styles.overview}>
      <section className={styles.intro}>
        <div>
          <p className={styles.engine}>
            {t('2.3 SP · Two-barrel Solex')} · <Link to={`/${car.id}/data`}>{t('Other engines')}</Link>
          </p>
          <h1>{t('Tune-up')}</h1>
          <p>{t('The aim is an engine that starts first time, idles evenly, pulls cleanly and uses less fuel. Work in order because you can’t set the carburettor properly if air leaks in or the spark comes late.')}</p>
          <Link className={styles.start} to={path + (next?.id ?? 'log')}>
            {!next ? t('Review readings') : started
              ? t('Continue with step {number}: {title}', { number: figure(steps.indexOf(next) + 1), title: next.title })
              : t('Start|tune-up')}
            <span aria-hidden="true">→</span>
          </Link>
          {repairs.length > 0 && (
            <div className={styles.repairs}>
              <strong>{t('Needs work')}</strong>
              {repairs.map((step) => {
                const last = book.history.find((attempt) => attempt.step === step.id);
                const finding = stopOutcome(book, step) ?? step.outcomes.find((outcome) => last?.outcomes.includes(outcome.id));
                return (
                  <p key={step.id}>
                    <Link to={path + step.id}>{step.title}</Link>{' '}
                    {finding ? `${finding.when} ${finding.next}` : last?.notes}
                  </p>
                );
              })}
            </div>
          )}
        </div>
        <img src={FILES + 'pictures/tune/engine.webp'} width="480" height="320" alt="" />
      </section>
      <p className={styles.safety}>
        <strong>{t('Before starting')}</strong>{' '}
        {t('Fix any petrol leaks before cranking. Keep hands clear of the fan. Never run the engine in a closed garage.')}
      </p>
      <div className={styles.columns}>
        <section>
          <h2>{t('Steps')} <small>{progress(steps)}</small></h2>
          <ol className={styles.path}>
            {program.stages.map((stage, index) => {
              const target = stage.steps.find((step) => stopOutcome(book, step)) ??
                stage.steps.find(pending) ?? stage.steps[0];
              return (
                <li key={stage.id}>
                  <Link to={path + target.id} aria-current={next && stage.steps.includes(next) ? 'step' : undefined}>
                    <span className={styles.number}>{figure(index + 1)}</span>
                    <img src={FILES + 'pictures/tune/' + stage.id + '.webp'} width="168" height="112" alt="" />
                    <div>
                      <h3>{stage.title}</h3>
                      <p>{reasons[stage.id]}</p>
                      <small>{progress(stage.steps)}</small>
                    </div>
                  </Link>
                </li>
              );
            })}
          </ol>
        </section>
        <section className={styles.tools}>
          <h2>{t('Ready now')}</h2>
          {ready.map((step) => <Link key={step.id} to={path + step.id}>{step.title} ›</Link>)}
          {!ready.length && <p>{!next ? t('No pending checks.') : stopOutcome(book, next)
            ? t('Clear the safety stop first.') : t('Check the tools and earlier steps first.')}</p>}
          <h2><Link to={path + 'tools-owned'}>{t('What I have')} ›</Link></h2>
          <p>{t('Tick what you have. The numbers show which stages need each tool.')}</p>
          {catalogue.tools.map((tool) => {
            const stages = program.stages.flatMap((stage, index) =>
              stage.steps.some((step) => step.tools.includes(tool.id)) ? [figure(index + 1)] : []);
            if (!stages.length) return null;
            const owned = book.owned.includes(tool.id);
            return (
              <label key={tool.id}>
                <input type="checkbox" checked={owned} onChange={() => onOwnedChange(
                  owned ? book.owned.filter((id) => id !== tool.id) : [...book.owned, tool.id],
                )} />
                {tool.name}
                <small>{stages.length === program.stages.length ? t('All stages') : stages.join(', ')}</small>
              </label>
            );
          })}
        </section>
      </div>
    </div>
  );
}
