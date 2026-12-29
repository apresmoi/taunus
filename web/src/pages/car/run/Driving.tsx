import { useState } from 'react';
import { useStore } from 'zustand';
import { localised, type Named, t } from '../../../lang';
import { Choice, Menu } from '../../../ui/Menu';
import { Segments } from '../../../ui/Segments';
import { Note } from '../Dock';
import { useViewer } from '../viewer';
import { Credits } from './Credits';
import styles from './Driving.module.css';
import { BY_HAND, BY_ITSELF, SEATS } from './hands';

/** The places along the road, by their names in sim/road.ts. */
const PLACES = localised<Named & { id: string; at: number }>([
  { id: 'ruta', at: 20, name: 'Open road', es: 'ruta abierta' },
  { id: 'mill', at: 605, name: 'Windmill', es: 'molino' },
  { id: 'hills', at: 1980, name: 'The climb', es: 'la subida' },
  { id: 'bridge', at: 3480, name: 'Bridge', es: 'puente' },
  { id: 'rail', at: 3860, name: 'Railway crossing', es: 'paso a nivel' },
  { id: 'village', at: 4005, name: 'Village', es: 'pueblo' },
  { id: 'gravel', at: 4420, name: 'Gravel road', es: 'camino de ripio' },
]);

/** In the bar while the car is on the road: from where one sees it, who drives it, and where to. */
export function Driving() {
  const { running } = useViewer();
  const { seat, wishes, controls: { key } } = useStore(running.state);
  const drivesItself = wishes.steers && wishes.pace !== null;
  const [isAsked, setIsAsked] = useState(false);
  return (
    <>
      <Segments label={t('Where you look from')} options={SEATS} value={seat} onChange={(next) => running.sit(next)} />
      <button
        type="button"
        aria-pressed={drivesItself}
        onClick={() => {
          running.drive(drivesItself ? BY_HAND : BY_ITSELF);
          if (key === 'off') running.startUp();
        }}
      >
        {t('Drives by itself')}
      </button>
      <Menu name={t('Go to')}>
        {PLACES.map(({ id, at, name }) => (
          <Choice key={id} onChoose={() => running.goOut(at)}>
            {name}
          </Choice>
        ))}
        <Choice onChoose={() => setIsAsked(true)}>
          <small className="quiet">{t('Who made the countryside')}</small>
        </Choice>
      </Menu>
      {isAsked && <Credits onClose={() => setIsAsked(false)} />}
    </>
  );
}

const KEYS = [
  { keys: ['↑'], name: t('gas') },
  { keys: ['↓'], name: t('brake, and back') },
  { keys: ['←', '→'], name: t('steer') },
  { keys: [t('Space')], name: t('handbrake') },
  { keys: ['Q', 'E'], name: t('gears') },
  { keys: ['C'], name: t('camera') },
  { keys: ['N'], name: t('another car') },
  { keys: ['R'], name: t('back on the road') },
];

/** What to do with which key, until somebody has driven a little. `covered` is where something else lies there. */
export function KeysToDrive({ covered }: { covered: boolean }) {
  const { running } = useViewer();
  const { life, wishes, trouble, loading } = useStore(running.state);
  const [hasDriven, setHasDriven] = useState(false);
  if (!hasDriven && life === 'awake' && (wishes.throttle > 0.5 || wishes.pace !== null)) setHasDriven(true);
  if (hasDriven || covered || trouble || loading !== null) return null;
  return (
    <Note className={styles.keys}>
      <p>
        {KEYS.map(({ keys, name }) => (
          <span key={name}>
            {keys.map((key) => (
              <kbd key={key}>{key}</kbd>
            ))}
            {name}
          </span>
        ))}
      </p>
    </Note>
  );
}
