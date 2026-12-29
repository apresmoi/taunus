import { t } from '../../lang';
import { use, useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router';
import { Lost } from '../../app/Lost';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { perCar, useCar } from '../../cars/car';
import { loadGuide } from '../../data/guide';
import { loadMine } from '../../data/mine';
import { loadTuning, type Step } from '../../data/tuning';
import { classes } from '../../ui/classes';
import tabs from '../../ui/Tabs.module.css';
import { nextStep, openTuningLog, useTuningLog } from './log';
import { Overview } from './Overview';
import { LogView } from './LogView';
import { MixtureView } from './MixtureView';
import { StepIndex } from './StepIndex';
import { StepView } from './StepView';
import { ToolsView } from './ToolsView';
import styles from './TunePage.module.css';
import { Worksheet } from './Worksheet';

const NARROW_WORKSHOP = '(max-width: 850px)';

const SECTIONS = [
  { id: '', label: t('Home|tune-up') },
  { id: 'steps', label: t('Steps') },
  { id: 'tools-owned', label: t('What I have') },
  { id: 'mixture', label: t('Mixture') },
  { id: 'log', label: t('Readings') },
] as const;

const loadTunePage = perCar(async (car) => {
  const [tuning, guide, mine] = await Promise.all([loadTuning(car), loadGuide(car), loadMine(car)]);
  openTuningLog(tuning.steps, tuning.catalogue.tools, car.has.mine);
  return { tuning, guide, mine };
});

let nextSaveToken = 0;

function readSaveToken(state: unknown): number | null {
  if (typeof state !== 'object' || state === null || !('savedToken' in state)) return null;
  return typeof state.savedToken === 'number' ? state.savedToken : null;
}

function subscribeNarrow(listener: () => void): () => void {
  const media = matchMedia(NARROW_WORKSHOP);
  media.addEventListener('change', listener);
  return () => media.removeEventListener('change', listener);
}

function isNarrowWorkshop(): boolean {
  return matchMedia(NARROW_WORKSHOP).matches;
}

/** Step-by-step engine tuning workshop, tool checklist, mixture table and readings log. */
export function TunePage() {
  const car = useCar();
  if (!car.has.tuning) return <Lost />;
  return <TuneWorkspace />;
}

function TuneWorkspace() {
  const car = useCar();
  const { section: rawSection } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { tuning, guide, mine } = use(loadTunePage(car));
  const { program, catalogue, steps } = tuning;

  const book = useTuningLog((state) => state.book);
  const warning = useTuningLog((state) => state.warning);
  const record = useTuningLog((state) => state.record);
  const setOwned = useTuningLog((state) => state.setOwned);
  const restore = useTuningLog((state) => state.restore);

  const narrow = useSyncExternalStore(subscribeNarrow, isNarrowWorkshop);
  const asideRef = useRef<HTMLElement>(null);
  const mainRef = useRef<HTMLElement>(null);
  const calculatorRef = useRef<HTMLElement>(null);
  const previousSectionRef = useRef<string | null>(null);
  const [saved, setSaved] = useState<{ stepId: string; beforeKey: string; token: number } | null>(null);

  const id = rawSection ?? '';
  const showList = narrow && id === 'steps';
  const activeSection =
    id === '' || id === 'tools-owned' || id === 'mixture' || id === 'log' ? id : id === 'calculator' ? 'mixture' : 'steps';
  const isPendingSave = saved !== null && location.key === saved.beforeKey;
  const isCommittedSave = saved !== null && readSaveToken(location.state) === saved.token;
  const justSaved = isPendingSave || isCommittedSave;
  const currentStep =
    activeSection === 'steps' && !showList
      ? (isPendingSave ? steps.find((step) => step.id === saved.stepId) : undefined) ??
        steps.find((step) => step.id === id) ??
        nextStep(book, steps) ??
        steps[0]
      : undefined;

  useTitle(t('Tune-up'));

  useEffect(() => {
    let printing = false;
    let previousColorScheme = '';
    let previousBackground = '';
    let previousOverflow = '';
    const beforePrint = () => {
      if (printing) return;
      printing = true;
      previousColorScheme = document.documentElement.style.colorScheme;
      previousBackground = document.body.style.background;
      previousOverflow = document.body.style.overflow;
      document.documentElement.style.colorScheme = 'light';
      document.body.style.background = 'white';
      document.body.style.overflow = 'visible';
    };
    const afterPrint = () => {
      if (!printing) return;
      printing = false;
      document.documentElement.style.colorScheme = previousColorScheme;
      document.body.style.background = previousBackground;
      document.body.style.overflow = previousOverflow;
    };
    window.addEventListener('beforeprint', beforePrint);
    window.addEventListener('afterprint', afterPrint);
    return () => {
      window.removeEventListener('beforeprint', beforePrint);
      window.removeEventListener('afterprint', afterPrint);
      afterPrint();
    };
  }, []);

  useEffect(() => {
    const arriving = previousSectionRef.current === null;
    const stayingOnMixture = previousSectionRef.current === 'mixture' && activeSection === 'mixture';
    previousSectionRef.current = activeSection;

    if ((id === 'calculator' || location.hash === '#calculator') && stayingOnMixture) {
      calculatorRef.current?.scrollIntoView();
      return;
    }

    // Whoever has only just arrived keeps the focus where the browser puts it.
    const opened = showList ? asideRef.current?.querySelector('a') : mainRef.current;
    if (!arriving) opened?.focus({ preventScroll: true });
    if (mainRef.current) mainRef.current.scrollTop = 0;
    asideRef.current?.querySelector('[aria-current]')?.scrollIntoView({ block: 'nearest' });
    if (id === 'calculator' || location.hash === '#calculator') {
      calculatorRef.current?.scrollIntoView();
    }
  }, [id, location.hash, location.key, activeSection, showList]);

  const handleSaved = (step: Step) => {
    const token = ++nextSaveToken;
    setSaved({ stepId: step.id, beforeKey: location.key, token });
    // Keep the completed check in view even if we arrived via the default "next" step.
    navigate(`/${car.id}/tune/${step.id}`, { replace: true, state: { savedToken: token } });
  };

  return (
    <div className={classes(styles.page, showList && styles.showList)}>
      <TopBar>
        <nav className={classes(tabs.tabs, styles.sections)} aria-label={t('Engine tuning')}>
          {SECTIONS.map((item) => (
            <Link
              key={item.id}
              to={`/${car.id}/tune${item.id && '/' + item.id}`}
              aria-current={activeSection === item.id ? 'page' : undefined}
            >
              {item.label}
            </Link>
          ))}
        </nav>
        <button type="button" className={styles.print} onClick={() => window.print()}>
          {id ? t('Print steps') : t('Print overview')}
        </button>
      </TopBar>

      <p className={styles.storage} role="status">
        {warning}
      </p>

      {!id ? (
        <main ref={mainRef} className={classes(styles.main, styles.overview)} tabIndex={-1}>
          <Overview tuning={tuning} book={book} onOwnedChange={setOwned} />
        </main>
      ) : (
        <>
          <div className={styles.workshop}>
            <StepIndex program={program} steps={steps} book={book} current={currentStep} asideRef={asideRef} />
            <main ref={mainRef} className={styles.main} tabIndex={-1}>
              {currentStep && (
                <StepView
                  program={program}
                  catalogue={catalogue}
                  steps={steps}
                  guide={guide}
                  mine={mine}
                  book={book}
                  step={currentStep}
                  justSaved={justSaved}
                  onRecord={record}
                  onSaved={() => handleSaved(currentStep)}
                />
              )}
              {activeSection === 'tools-owned' && (
                <ToolsView catalogue={catalogue} steps={steps} book={book} onOwnedChange={setOwned} />
              )}
              {activeSection === 'mixture' && <MixtureView mixture={program.mixture} calculatorRef={calculatorRef} />}
              {activeSection === 'log' && (
                <LogView steps={steps} tools={catalogue.tools} book={book} onRestore={restore} />
              )}
            </main>
          </div>

          <Worksheet program={program} catalogue={catalogue} steps={steps} book={book} />
        </>
      )}
    </div>
  );
}
