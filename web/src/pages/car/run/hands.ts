// What somebody does to drive, with keys, fingers or a gamepad. The driver in the car works clutch and gears.

import { useEffect, useEffectEvent, useState } from 'react';
import { t } from '../../../lang';
import { NO_WISHES, type Wishes } from '../../../running/driver';
import type { Sight } from '../../../sim/sight';
import type { Controls } from '../../../sim/types';
import type { Gear } from '../../../viewer/car/drive';
import type { Seat } from '../../../viewer/car/ride';
import type { Running } from '../../../viewer/car/running';
import { useViewer } from '../viewer';

export const SEATS: { value: Seat; name: string }[] = [
  { value: 'behind', name: t('From behind') },
  { value: 'wheel', name: t('At the wheel') },
  { value: 'roadside', name: t('From the roadside') },
];

type Pedal = 'gas' | 'brake' | 'left' | 'right';
const KEYS: Record<string, Pedal> = { ArrowUp: 'gas', KeyW: 'gas', ArrowDown: 'brake', KeyS: 'brake', ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right' };
const STANDS = 0.4; // m/s below which the brake becomes the way back
const PATIENCE = 0.3; // seconds that one has to hold it for that
const BACK = 0.45; // of the pedal's way
const SIGNALS: Record<string, Controls['indicators']> = { KeyZ: 'left', KeyX: 'right', KeyB: 'both' };
/** The cam behind the steering wheel puts the stalk back, once the front wheels have been turned so far and come back by so much: radians, estimated. */
const CAM = { turned: 0.05, back: 0.025 };

/** What fingers on the screen and a gamepad ask for, from 0 to 1, and from -1 on the left to 1. */
interface Touch {
  gas: number;
  brake: number;
  steering: number;
}

export class Hands {
  readonly held = new Set<Pedal>();
  private readonly touch: Touch = { gas: 0, brake: 0, steering: 0 };
  /** The gear that they have chosen themselves. Null leaves that to the driver in the car. */
  gear: Gear | null = null;
  private waited = 0;
  private last = '';
  private pressed = false;

  constructor(private readonly running: Running) {}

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
    const { running } = this;
    const { wishes } = running.state.getState();
    if (wishes.pace !== null) running.drive({ steers: false, pace: null });
    running.drive({ gear });
  }

  /** One gear up or down from the one that is in. */
  shift(by: 1 | -1) {
    const { gears } = this.running;
    const order = ['R', ...gears.filter((gear) => gear !== 'R')] as Gear[];
    const now = this.gear ?? gearIn(this.running.last);
    this.choose(order[Math.max(0, Math.min(order.length - 1, order.indexOf(now) + by))]);
  }

  /** How far the wheel has been turned towards the side that is signalled. */
  private farthest = 0;

  /** Whoever comes out of a corner has the stalk put back. */
  private cancel(sight: Sight) {
    const { running } = this;
    const { indicators } = running.state.getState().controls;
    const side = indicators === 'left' ? 1 : indicators === 'right' ? -1 : 0;
    const turned = side * sight.get('rack');
    this.farthest = side ? Math.max(this.farthest, turned) : 0;
    if (this.farthest > CAM.turned && turned < this.farthest - CAM.back) running.set({ indicators: 'off' });
  }

  /** Looks at everything once for each picture. */
  look(sight: Sight, seconds: number) {
    const { held, touch, running } = this;
    this.cancel(sight);
    const pad = this.pad();
    const gas = Math.max(Number(held.has('gas')), touch.gas, pad.gas);
    const brake = Math.max(Number(held.has('brake')), touch.brake, pad.brake);
    const steering = Math.max(-1, Math.min(1, Number(held.has('right')) - Number(held.has('left')) + touch.steering + pad.steering));
    const { wishes, trouble } = running.state.getState();
    // After a crash whoever steps on the gas once more wants to go on.
    if (gas > 0.5 && !this.pressed && trouble === 'stuck') running.putBack();
    this.pressed = gas > 0.5;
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

/** Lets somebody drive as long as it is on the page. `onNext` puts them into another car. */
export function useHands(onNext: () => void): Hands {
  const { running } = useViewer();
  const [hands] = useState(() => new Hands(running));
  const change = useEffectEvent(onNext);
  useEffect(() => {
    const stop = new AbortController();
    const { signal } = stop;
    window.addEventListener('keydown', (event) => {
      if (event.ctrlKey || event.metaKey || event.altKey || isTyping(event.target)) return;
      const { controls, seat, trouble } = running.state.getState();
      const pedal = KEYS[event.code];
      if (pedal) {
        hands.held.add(pedal);
        // Whoever steps on the gas wants to go.
        if (pedal === 'gas' && !event.repeat && controls.key === 'off' && !trouble) running.startUp();
      } else if (event.repeat) return;
      else if (event.code === 'Space') running.set({ handbrake: 1 });
      else if (event.code === 'KeyC') running.sit(SEATS[(SEATS.findIndex(({ value }) => value === seat) + 1) % SEATS.length].value);
      else if (event.code === 'KeyN') change();
      else if (event.code === 'KeyR' || (event.code === 'Enter' && trouble)) running.putBack();
      else if (event.code === 'KeyE') hands.shift(1);
      else if (event.code === 'KeyQ') hands.shift(-1);
      else if (event.code === 'KeyH') running.set({ horn: true });
      else if (event.code in SIGNALS) switchSignal(running, SIGNALS[event.code]);
      else if (event.code === 'KeyL') running.set({ headlamps: controls.headlamps === 'off' ? 'dipped' : 'off' });
      else return;
      event.preventDefault();
      // Or the button that was clicked last would be marked, and the space bar would press it again.
      if (document.activeElement instanceof HTMLElement) document.activeElement.blur();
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
  return hands;
}

/** Switches the turn signals of a side on, or off again. */
export function switchSignal(running: Running, side: Controls['indicators']) {
  running.set({ indicators: running.state.getState().controls.indicators === side ? 'off' : side });
}

/** The gear that is in now. */
export function gearIn(sight: Sight | null): Gear {
  const now = sight?.get('gear') ?? 0;
  return now === 0 ? 'N' : now < 0 ? 'R' : (String(now) as Gear);
}

/** Somebody else drives, who follows the road at up to so many m/s, or the person does again. */
export const BY_ITSELF: Partial<Wishes> = { ...NO_WISHES, gear: null, steers: true, pace: 36 };
export const BY_HAND: Partial<Wishes> = { ...NO_WISHES, gear: null };

/** Whether a key belongs to what one writes in, or moves something with. */
function isTyping(target: EventTarget | null): boolean {
  return target instanceof HTMLElement && target.closest('input, textarea, select, [role="slider"]') !== null;
}
