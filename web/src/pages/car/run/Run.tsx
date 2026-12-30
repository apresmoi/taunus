import { useEffect, useEffectEvent, useState } from 'react';
import { useLocation, useParams } from 'react-router';
import { useStore } from 'zustand';
import { useNextCar } from '../../../app/same-page';
import { t } from '../../../lang';
import { Choice, Menu } from '../../../ui/Menu';
import { isNarrow } from '../../../ui/narrow';
import { Segments } from '../../../ui/Segments';
import { Dock, Note, Reset } from '../Dock';
import { useGo, useViewer } from '../viewer';
import { Accelerator } from './Accelerator';
import { Bang } from './Bang';
import { useCalm } from './calm';
import { BlowSeen, CrashTest, Outcome } from './Crashing';
import { Driving, KeysToDrive } from './Driving';
import { FaultPanel } from './FaultPanel';
import { Gears } from './Gears';
import { useHands } from './hands';
import { Ignition } from './Ignition';
import { Instruments } from './Instruments';
import { NowIn } from './NowIn';
import { Pace } from './Pace';
import { Places } from './Places';
import { Prompt } from './Prompt';
import { Readings } from './Readings';
import { Revs } from './Revs';
import styles from './Run.module.css';
import { Switches } from './Switches';
import { SYSTEMS } from './systems';
import { Thumbs } from './Thumbs';
import { Tyres } from './Tyres';
import { SYSTEM_VIEWS, VIEWS } from './views';
import { Volume } from './Volume';

/** Where one sees something go bang, the best place first. */
const SEEN_AT = { backfire: ['engine', 'mixture'], afterfire: ['exhaust', 'engine'] };

/** The car while it runs. One comes here to drive it, and can look into it as well, change what is wrong with it, and measure. */
export function Run() {
  const viewer = useViewer();
  const { running } = viewer;
  const go = useGo();
  const params = useParams();
  const view = [...VIEWS, ...SYSTEM_VIEWS].find(({ id }) => id === (params.view ?? '')) ?? VIEWS[0];
  const { life, faults, hasSound, place, trial } = useStore(running.state);
  const isOnRoad = view === VIEWS[0];
  const system = SYSTEMS.find(({ id }) => id === view.id);
  const { state: arrival } = useLocation();
  const wrong = Object.keys(faults).length;
  // Whoever comes from the diagnosis has already chosen what is wrong with it.
  const [panels, setPanels] = useState<('faults' | 'readings')[]>(wrong && !isNarrow() ? ['faults'] : []);
  const [again, setAgain] = useState(0);
  /** On a narrow window there is only room for one of them. */
  const toggle = (panel: 'faults' | 'readings') => setPanels((open) => (open.includes(panel) ? open.filter((other) => other !== panel) : [...(isNarrow() ? [] : open), panel]));

  const start = useEffectEvent(() => {
    // Whoever goes out on the road wants to drive. The browser lets it be heard only as long as the click is fresh.
    const isWanted = isOnRoad || arrival?.start;
    if (isWanted && running.state.getState().controls.key === 'off' && navigator.userActivation?.isActive) running.startUp();
  });
  useEffect(() => start(), [isOnRoad]);
  useEffect(() => view.show(viewer) ?? undefined, [viewer, view, again]);
  useEffect(() => () => viewer.scene.openUp(null), [viewer]);
  const look = (id: string) => go(['run', id].filter(Boolean).join('/'), { replace: true });

  return (
    <>
      {panels.includes('faults') && <FaultPanel onClose={() => toggle('faults')} />}
      {panels.includes('readings') && <Readings onClose={() => toggle('readings')} />}
      {isOnRoad ? <OnTheRoad beside={panels.includes('readings')} busy={panels.length > 0} /> : place === 'road' && <Instruments beside={panels.includes('readings')} />}
      <Dock
        above={
          <>
            {isOnRoad && <KeysToDrive covered={panels.length > 0 || trial !== null} />}
            {isOnRoad && <BlowSeen />}
            {!isOnRoad && place === 'road' && (
              <Note>
                <p>{t('It is out on the road, and drives by itself.')}</p>
                <button type="button" onClick={() => running.comeBack()}>
                  {t('Back to the workshop')}
                </button>
              </Note>
            )}
            {life === null && !isOnRoad && view.id !== 'gearbox' && (
              <Note className={styles.hint}>
                <p>{t('Turn the key: click for a start, or hold it as in the car. Nothing here is a recording. Gas, sparks, petrol and iron are worked out as they happen.')}</p>
              </Note>
            )}
            {life && !hasSound && (
              <Note>
                <p>{t('This browser gives it no sound.')}</p>
              </Note>
            )}
            {/* An engine that a crash stops can spit, too. That needs no words. */}
            {(!isOnRoad || wrong > 0) && <Bang onLook={(kind) => SEEN_AT[kind].includes(view.id) || look(SEEN_AT[kind][0])} />}
            {view.id === 'gearbox' && <Gears />}
            {system && <Places key={system.id + again} system={system} />}
            {!isOnRoad && (
              <Note className={styles.views}>
                <Segments label={t('Look at')} options={VIEWS.map(({ id, name }) => ({ value: id, name }))} value={view.id} onChange={look} />
                <Menu name={SYSTEM_VIEWS.includes(view) ? view.name : t('Systems at work')} lit={SYSTEM_VIEWS.includes(view)}>
                  <Views of={SYSTEM_VIEWS} onLook={look} />
                </Menu>
              </Note>
            )}
          </>
        }
      >
        <Ignition />
        {isOnRoad ? (
          <>
            <Driving />
            <Switches />
            <Tyres />
            <CrashTest />
            <Menu name={t('Look inside')}>
              <Views of={[...VIEWS.slice(1), ...SYSTEM_VIEWS]} onLook={look} />
            </Menu>
          </>
        ) : (
          <>
            <Accelerator />
            {place === 'workshop' && <Revs />}
            <Switches />
            <Tyres />
            <Pace />
          </>
        )}
        <button type="button" aria-pressed={panels.includes('faults')} onClick={() => toggle('faults')}>
          {wrong ? t('Faults: {n}', { n: wrong }) : t('Faults')}
        </button>
        <button type="button" aria-pressed={panels.includes('readings')} onClick={() => toggle('readings')}>
          {t('Measure')}
        </button>
        {hasSound && <Volume slim={isOnRoad} />}
        {isOnRoad ? <Reset label={t('Back on the road (R)')} onReset={() => running.putBack()} /> : <Reset onReset={() => setAgain(again + 1)} />}
      </Dock>
    </>
  );
}

function Views({ of, onLook }: { of: typeof VIEWS; onLook: (id: string) => void }) {
  return of.map(({ id, name }) => (
    <Choice key={id} onChoose={() => onLook(id)}>
      {name}
    </Choice>
  ));
}

/** What lies over the road: the instruments, what there is to do before one can go on, and a wheel and pedals for fingers. */
function OnTheRoad({ beside, busy }: { beside: boolean; busy: boolean }) {
  const { running, family } = useViewer();
  const { place, trial } = useStore(running.state);
  const hands = useHands(useNextCar(family));
  useCalm(running, !busy && !trial);
  return (
    <>
      {place === 'road' && !trial?.end && <Instruments hands={hands} beside={beside} />}
      <Outcome />
      <Prompt />
      <NowIn />
      {place === 'road' && !trial && !(busy && isNarrow()) && <Thumbs hands={hands} />}
    </>
  );
}
