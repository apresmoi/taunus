import { useEffect, useEffectEvent, useState } from 'react';
import { useLocation, useParams } from 'react-router';
import { useStore } from 'zustand';
import { t } from '../../../lang';
import { Choice, Menu } from '../../../ui/Menu';
import { isNarrow } from '../../../ui/narrow';
import { Segments } from '../../../ui/Segments';
import { Dock, Note, Reset } from '../Dock';
import { useGo, useViewer } from '../viewer';
import { Accelerator } from './Accelerator';
import { Bang } from './Bang';
import { BeforeDriving, Driving, Switches } from './Driving';
import { FaultPanel } from './FaultPanel';
import { Gears } from './Gears';
import { Ignition } from './Ignition';
import { Pace } from './Pace';
import { Places } from './Places';
import { Readings } from './Readings';
import { Revs } from './Revs';
import styles from './Run.module.css';
import { SYSTEMS } from './systems';
import { SYSTEM_VIEWS, VIEWS } from './views';
import { Volume } from './Volume';

/** Where one sees something go bang, the best place first. */
const SEEN_AT = { backfire: ['engine', 'mixture'], afterfire: ['exhaust', 'engine'] };

/** The car while it runs: its key and its pedal, what to look at, what is wrong with it, and what one can measure. */
export function Run() {
  const viewer = useViewer();
  const { running } = viewer;
  const go = useGo();
  const params = useParams();
  const view = [...VIEWS, ...SYSTEM_VIEWS].find(({ id }) => id === (params.view ?? '')) ?? VIEWS[0];
  const { life, faults, hasSound, place } = useStore(running.state);
  const isOnRoad = view.id === 'road';
  const system = SYSTEMS.find(({ id }) => id === view.id);
  // Whoever comes from the diagnosis has already chosen what is wrong with it.
  const { state: arrival } = useLocation();
  const [panels, setPanels] = useState<('faults' | 'readings')[]>(arrival?.start && !isNarrow() ? ['faults'] : []);
  const [again, setAgain] = useState(0);
  const wrong = Object.keys(faults).length;
  /** On a narrow window there is only room for one of them. */
  const toggle = (panel: 'faults' | 'readings') => setPanels((open) => (open.includes(panel) ? open.filter((other) => other !== panel) : [...(isNarrow() ? [] : open), panel]));

  const start = useEffectEvent(() => {
    // The browser lets it be heard only as long as the click is fresh.
    if (arrival?.start && navigator.userActivation?.isActive) running.startUp();
  });
  useEffect(() => start(), []);
  useEffect(() => view.show(viewer) ?? undefined, [viewer, view, again]);
  useEffect(() => () => viewer.scene.openUp(null), [viewer]);
  const look = (id: string) => go(['run', id].filter(Boolean).join('/'), { replace: true });

  return (
    <>
      {panels.includes('faults') && <FaultPanel onClose={() => toggle('faults')} />}
      {panels.includes('readings') && <Readings onClose={() => toggle('readings')} />}
      <Dock
        above={
          <>
            {isOnRoad && <BeforeDriving />}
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
            <Bang onLook={(kind) => SEEN_AT[kind].includes(view.id) || look(SEEN_AT[kind][0])} />
            {view.id === 'gearbox' && <Gears />}
            {system && <Places key={system.id + again} system={system} />}
            <Note className={styles.views}>
              <Segments label={t('Look at')} options={VIEWS.map(({ id, name }) => ({ value: id, name }))} value={view.id} onChange={look} />
              <Menu name={SYSTEM_VIEWS.includes(view) ? view.name : t('Systems at work')} lit={SYSTEM_VIEWS.includes(view)}>
                {SYSTEM_VIEWS.map(({ id, name }) => (
                  <Choice key={id} onChoose={() => look(id)}>
                    {name}
                  </Choice>
                ))}
              </Menu>
            </Note>
          </>
        }
      >
        <Ignition />
        {isOnRoad ? (
          <Driving />
        ) : (
          <>
            <Accelerator />
            <Revs />
            <Switches />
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
        <Reset onReset={() => setAgain(again + 1)} />
      </Dock>
    </>
  );
}
