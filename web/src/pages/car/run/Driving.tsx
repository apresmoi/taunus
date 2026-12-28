import { type PointerEvent, useEffect, useRef, useState } from 'react';
import { useStore } from 'zustand';
import { figure, localised, type Named, t } from '../../../lang';
import { NO_WISHES, type Wishes } from '../../../running/driver';
import type { Sight } from '../../../sim/sight';
import type { Controls } from '../../../sim/types';
import { Choice, Menu, Switch } from '../../../ui/Menu';
import { Segments } from '../../../ui/Segments';
import type { CarViewer } from '../../../viewer/car/car-viewer';
import type { Gear } from '../../../viewer/car/drive';
import type { Seat } from '../../../viewer/car/ride';
import type { Running } from '../../../viewer/car/running';
import { Note } from '../Dock';
import { useViewer } from '../viewer';
import styles from './Driving.module.css';
import { Revs } from './Revs';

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
const TOOT = 450; // milliseconds
const SIGNALS: Record<string, Controls['indicators']> = { KeyZ: 'left', KeyX: 'right', KeyB: 'both' };
/** The cam behind the steering wheel puts the stalk back, once the front wheels have been turned so far and come back by so much: radians, estimated. */
const CAM = { turned: 0.05, back: 0.025 };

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
  /** The gear that they have chosen themselves. Null leaves that to the driver in the car. */
  gear: Gear | null = null;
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

  /** Chooses a gear, or leaves that to the driver. */
  choose(gear: Gear | null) {
    this.gear = gear;
    const { running } = this.viewer;
    const { wishes } = running.state.getState();
    if (wishes.pace !== null) running.drive({ steers: false, pace: null });
    running.drive({ gear });
  }

  /** One gear up or down from the one that is in. */
  shift(by: 1 | -1) {
    const { gears } = this.viewer.scene;
    const order = ['R', ...gears.filter((gear) => gear !== 'R')] as Gear[];
    const now = this.gear ?? gearIn(this.viewer.running.last);
    this.choose(order[Math.max(0, Math.min(order.length - 1, order.indexOf(now) + by))]);
  }

  /** How far the wheel has been turned towards the side that is signalled. */
  private farthest = 0;

  /** Whoever comes out of a corner has the stalk put back. */
  private cancel(sight: Sight) {
    const { running } = this.viewer;
    const { indicators } = running.state.getState().controls;
    const side = indicators === 'left' ? 1 : indicators === 'right' ? -1 : 0;
    const turned = side * sight.get('rack');
    this.farthest = side ? Math.max(this.farthest, turned) : 0;
    if (this.farthest > CAM.turned && turned < this.farthest - CAM.back) running.set({ indicators: 'off' });
  }

  /** Looks at everything once for each picture. */
  look(sight: Sight, seconds: number) {
    const { held, touch, viewer: { running } } = this;
    this.cancel(sight);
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
    const back = this.gear === null && !gas && brake > 0 && (this.waited > PATIENCE || speed < -STANDS);
    const next: Partial<Wishes> = back
      ? { throttle: BACK * brake, brake: 0, steering, gear: 'R' }
      : { throttle: gas, brake, steering, gear: this.gear };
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
      if (pedal) {
        hands.held.add(pedal);
        // Whoever steps on the gas wants to go.
        if (pedal === 'gas' && !event.repeat && running.state.getState().controls.key === 'off') running.startUp();
      } else if (event.repeat) return;
      else if (event.code === 'Space') running.set({ handbrake: 1 });
      else if (event.code === 'KeyC') running.sit(SEATS[(SEATS.findIndex(({ value }) => value === running.state.getState().seat) + 1) % SEATS.length].value);
      else if (event.code === 'KeyR') running.putBack();
      else if (event.code === 'KeyE') hands.shift(1);
      else if (event.code === 'KeyQ') hands.shift(-1);
      else if (event.code === 'KeyH') running.set({ horn: true });
      else if (event.code in SIGNALS) switchSignal(running, SIGNALS[event.code]);
      else if (event.code === 'KeyL') running.set({ headlamps: running.state.getState().controls.headlamps === 'off' ? 'dipped' : 'off' });
      else return;
      event.preventDefault();
    }, { signal });
    window.addEventListener('keyup', (event) => {
      if (KEYS[event.code]) hands.held.delete(KEYS[event.code]);
      if (event.code === 'KeyH') running.set({ horn: false });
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
      <Lever hands={hands} />
      <Revs />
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
      <Switches />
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

/** The gear that is in now. */
function gearIn(sight: Sight | null): Gear {
  const now = sight?.get('gear') ?? 0;
  return now === 0 ? 'N' : now < 0 ? 'R' : (String(now) as Gear);
}

/** Whether a key belongs to what one writes in, or moves something with. */
function isTyping(target: EventTarget | null): boolean {
  return target instanceof HTMLElement && target.closest('input, textarea, select, [role="slider"]') !== null;
}

const OFTEN = 6; // pictures from one figure to the next

/** Kilometres an hour. */
function Speed() {
  const { running } = useViewer();
  const speed = useRef<HTMLElement>(null);
  useEffect(() => {
    let count = 0;
    return running.watch((sight) => {
      if (count++ % OFTEN === 0) speed.current!.textContent = figure(Math.round(Math.abs(sight.get('roadSpeed')) * 3.6));
    });
  }, [running]);
  return (
    <span className={styles.speed}>
      <strong ref={speed}>0</strong> km/h
    </span>
  );
}

/** The gear that is in, and all of them to choose from. The driver works the clutch in any case. */
function Lever({ hands }: { hands: Hands }) {
  const { running, scene } = useViewer();
  const { wishes } = useStore(running.state);
  const [now, setNow] = useState<Gear>('N');
  useEffect(() => running.watch((sight) => setNow(gearIn(sight))), [running]);
  const byHand = hands.gear !== null && wishes.pace === null;
  return (
    <Menu name={<span className={styles.gear}>{now}</span>} label={t('Gear')} lit={byHand}>
      <Switch on={!byHand} onSwitch={() => hands.choose(null)} note={t('or Q and E')}>
        {t('They change by themselves')}
      </Switch>
      {scene.gears.map((gear) => (
        <Switch key={gear} on={byHand && hands.gear === gear} onSwitch={() => hands.choose(gear)}>
          {gear}
        </Switch>
      ))}
    </Menu>
  );
}

/** Switches the turn signals of a side on, or off again. */
function switchSignal(running: Running, side: Controls['indicators']) {
  running.set({ indicators: running.state.getState().controls.indicators === side ? 'off' : side });
}

/** What else there is to switch on the dashboard. */
export function Switches() {
  const { running } = useViewer();
  const { controls: { headlamps, wipers, horn, indicators } } = useStore(running.state);
  const signals = [
    { side: 'left', name: t('Turn signal, left'), note: 'Z' },
    { side: 'right', name: t('Turn signal, right'), note: 'X' },
    { side: 'both', name: t('Hazard lights'), note: 'B' },
  ] as const;
  return (
    <Menu name={t('Lights, horn')} lit={headlamps !== 'off' || wipers || indicators !== 'off'}>
      {signals.map(({ side, name, note }) => (
        <Switch key={side} on={indicators === side} onSwitch={() => switchSignal(running, side)} note={note}>
          {name}
        </Switch>
      ))}
      <Switch on={headlamps === 'dipped'} onSwitch={(on) => running.set({ headlamps: on ? 'dipped' : 'off' })} note="L">
        {t('Low beam')}
      </Switch>
      <Switch on={headlamps === 'main'} onSwitch={(on) => running.set({ headlamps: on ? 'main' : 'off' })}>
        {t('High beam')}
      </Switch>
      <Switch on={wipers} onSwitch={(on) => running.set({ wipers: on })}>
        {t('Wipers')}
      </Switch>
      <Switch
        on={horn}
        note="H"
        onSwitch={() => {
          running.set({ horn: true });
          setTimeout(() => running.set({ horn: false }), TOOT);
        }}
      >
        {t('Horn')}
      </Switch>
    </Menu>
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
