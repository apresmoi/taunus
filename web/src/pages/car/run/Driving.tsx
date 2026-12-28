import { type PointerEvent, useEffect, useRef, useState } from 'react';
import { useStore } from 'zustand';
import { figure, localised, type Named, t } from '../../../lang';
import { NO_WISHES, type Wishes } from '../../../running/driver';
import type { Sight } from '../../../sim/sight';
import { Choice, Menu } from '../../../ui/Menu';
import { Segments } from '../../../ui/Segments';
import type { CarViewer } from '../../../viewer/car/car-viewer';
import type { Seat } from '../../../viewer/car/ride';
import { Note } from '../Dock';
import { useViewer } from '../viewer';
import styles from './Driving.module.css';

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
const SEATS: { value: Seat; name: string }[] = [
  { value: 'behind', name: t('From behind') },
  { value: 'wheel', name: t('At the wheel') },
  { value: 'roadside', name: t('From the roadside') },
];
const BY_ITSELF: Partial<Wishes> = { ...NO_WISHES, gear: null, steers: true, pace: 36 };

type Pedal = 'gas' | 'brake' | 'left' | 'right';
const KEYS: Record<string, Pedal> = { ArrowUp: 'gas', KeyW: 'gas', ArrowDown: 'brake', KeyS: 'brake', ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right' };
const STANDS = 0.4; // m/s below which the brake becomes the way back
const PATIENCE = 0.3; // seconds that one has to hold it for that
const BACK = 0.45; // of the pedal's way

/** What fingers on the screen and a gamepad ask for, from 0 to 1, and from -1 on the left to 1. */
interface Touch {
  gas: number;
  brake: number;
  steering: number;
}

/** Passes on what somebody does with keys, fingers or a gamepad. The driver in the car works clutch and gears. */
class Hands {
  readonly held = new Set<Pedal>();
  private readonly touch: Touch = { gas: 0, brake: 0, steering: 0 };
  private waited = 0;
  private last = '';

  constructor(private readonly viewer: CarViewer) {}

  /** A finger does something. */
  press(what: keyof Touch, share: number) {
    this.touch[what] = share;
  }

  private pad(): Touch {
    const pad = navigator.getGamepads?.().find((one) => one?.mapping === 'standard');
    if (!pad) return { gas: 0, brake: 0, steering: 0 };
    const steering = Math.abs(pad.axes[0]) < 0.08 ? 0 : pad.axes[0];
    return { gas: pad.buttons[7].value, brake: pad.buttons[6].value, steering };
  }

  /** Looks at everything once for each picture. */
  look(sight: Sight, seconds: number) {
    const { held, touch, viewer: { running } } = this;
    const pad = this.pad();
    const gas = Math.max(Number(held.has('gas')), touch.gas, pad.gas);
    const brake = Math.max(Number(held.has('brake')), touch.brake, pad.brake);
    const steering = Math.max(-1, Math.min(1, Number(held.has('right')) - Number(held.has('left')) + touch.steering + pad.steering));
    const { wishes } = running.state.getState();
    if (gas || brake || steering) {
      // Whoever touches the wheel takes over.
      if (wishes.pace !== null || wishes.steers) running.drive({ steers: false, pace: null });
    } else if (wishes.pace !== null) return;
    const speed = sight.get('roadSpeed');
    this.waited = brake && !gas && speed < STANDS ? this.waited + seconds : 0;
    const back = !gas && brake > 0 && (this.waited > PATIENCE || speed < -STANDS);
    const next: Partial<Wishes> = back
      ? { throttle: BACK * brake, brake: 0, steering, gear: 'R' }
      : { throttle: gas, brake, steering, gear: null };
    const said = JSON.stringify(next);
    if (said === this.last) return;
    this.last = said;
    running.drive(next);
  }
}

/** The car on the road: from where one sees it, who drives it, and how fast it is. */
export function Driving() {
  const viewer = useViewer();
  const { running } = viewer;
  const { seat, wishes, controls: { key } } = useStore(running.state);
  const [hands] = useState(() => new Hands(viewer));
  const drivesItself = wishes.steers && wishes.pace !== null;

  useEffect(() => {
    const stop = new AbortController();
    const { signal } = stop;
    window.addEventListener('keydown', (event) => {
      if (event.ctrlKey || event.metaKey || event.altKey || isTyping(event.target)) return;
      const pedal = KEYS[event.code];
      if (pedal) hands.held.add(pedal);
      else if (event.repeat) return;
      else if (event.code === 'Space') running.set({ handbrake: 1 });
      else if (event.code === 'KeyC') running.sit(SEATS[(SEATS.findIndex(({ value }) => value === running.state.getState().seat) + 1) % SEATS.length].value);
      else if (event.code === 'KeyR') running.putBack();
      else return;
      event.preventDefault();
    }, { signal });
    window.addEventListener('keyup', (event) => {
      if (KEYS[event.code]) hands.held.delete(KEYS[event.code]);
      if (event.code !== 'Space' || isTyping(event.target)) return;
      running.set({ handbrake: 0 });
      event.preventDefault();
    }, { signal });
    window.addEventListener('blur', () => hands.held.clear(), { signal });
    let last = 0;
    const unwatch = running.watch((sight) => {
      const time = sight.get('time');
      hands.look(sight, Math.max(0, time - last));
      last = time;
    });
    return () => {
      stop.abort();
      unwatch();
    };
  }, [running, hands]);

  return (
    <>
      <Speed />
      <Segments label={t('Where you look from')} options={SEATS} value={seat} onChange={(next) => running.sit(next)} />
      <button
        type="button"
        aria-pressed={drivesItself}
        onClick={() => {
          running.drive(drivesItself ? { ...NO_WISHES, gear: null } : BY_ITSELF);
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
      </Menu>
      <Thumbs hands={hands} />
    </>
  );
}

/** Whether a key belongs to what one writes in, or moves something with. */
function isTyping(target: EventTarget | null): boolean {
  return target instanceof HTMLElement && target.closest('input, textarea, select, [role="slider"]') !== null;
}

const OFTEN = 6; // pictures from one figure to the next

/** Kilometres an hour, and the gear that is in. */
function Speed() {
  const { running } = useViewer();
  const speed = useRef<HTMLElement>(null);
  const gear = useRef<HTMLElement>(null);
  useEffect(() => {
    let count = 0;
    return running.watch((sight) => {
      if (count++ % OFTEN) return;
      speed.current!.textContent = figure(Math.round(Math.abs(sight.get('roadSpeed')) * 3.6));
      const now = sight.get('gear');
      gear.current!.textContent = now === 0 ? 'N' : now < 0 ? 'R' : String(now);
    });
  }, [running]);
  return (
    <span className={styles.speed}>
      <strong ref={speed}>0</strong> km/h
      <span ref={gear} className={styles.gear} title={t('Gear')}>
        N
      </span>
    </span>
  );
}

/** On a touch screen: the left thumb steers, the right one has the pedals. */
function Thumbs({ hands }: { hands: Hands }) {
  const wheel = useRef<HTMLDivElement>(null);
  const from = useRef(0);
  const pedal = (which: 'gas' | 'brake') => ({
    onPointerDown: (event: PointerEvent<HTMLButtonElement>) => {
      event.currentTarget.setPointerCapture(event.pointerId);
      hands.press(which, 1);
    },
    onPointerUp: () => hands.press(which, 0),
    onPointerCancel: () => hands.press(which, 0),
  });
  const turn = (way: number) => {
    const steering = Math.max(-1, Math.min(1, way));
    hands.press('steering', steering);
    wheel.current!.style.setProperty('--turn', `${steering * 90}deg`);
  };
  return (
    <div className={styles.thumbs}>
      <div
        ref={wheel}
        className={styles.wheel}
        role="slider"
        aria-label={t('Steering wheel')}
        aria-valuenow={0}
        tabIndex={-1}
        onPointerDown={(event) => {
          event.currentTarget.setPointerCapture(event.pointerId);
          from.current = event.clientX;
        }}
        onPointerMove={(event) => event.buttons > 0 && turn((event.clientX - from.current) / 70)}
        onPointerUp={() => turn(0)}
        onPointerCancel={() => turn(0)}
      >
        <svg viewBox="0 0 100 100" aria-hidden="true">
          <circle cx="50" cy="50" r="44" />
          <circle cx="50" cy="52" r="12" />
          <path d="M7 44c14 1 24 4 32 7M93 44c-14 1-24 4-32 7M50 64v30" />
        </svg>
      </div>
      <div className={styles.pedals}>
        <button type="button" className={styles.brake} {...pedal('brake')}>
          {t('Brake')}
        </button>
        <button type="button" className={styles.gas} {...pedal('gas')}>
          {t('Gas')}
        </button>
      </div>
    </div>
  );
}

/** What to do with which key, until somebody has driven a little, and how far the road is. */
export function BeforeDriving() {
  const { running } = useViewer();
  const { loading, life, wishes, crashed } = useStore(running.state);
  const [hasDriven, setHasDriven] = useState(false);
  if (!hasDriven && life === 'awake' && (wishes.throttle > 0.5 || wishes.pace !== null)) setHasDriven(true);
  if (loading !== null) {
    return (
      <Note>
        <p>{t('The road is being laid… {share}%', { share: Math.round(loading * 100) })}</p>
      </Note>
    );
  }
  if (crashed) {
    return (
      <Note>
        <p>
          <strong>{t('That was a crash.')}</strong>
        </p>
        <button type="button" onClick={() => running.putBack()}>
          {t('Mend it and go on')}
        </button>
      </Note>
    );
  }
  if (hasDriven) return null;
  return (
    <Note className={styles.keys}>
      <p>
        <kbd>↑</kbd> {t('gas')} <kbd>↓</kbd> {t('brake, and back')} <kbd>←</kbd>
        <kbd>→</kbd> {t('steer')} <kbd>{t('Space')}</kbd> {t('handbrake')} <kbd>C</kbd> {t('camera')} <kbd>R</kbd> {t('back on the road')}
      </p>
    </Note>
  );
}
