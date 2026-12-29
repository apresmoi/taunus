// Somebody who knows how to drive, for whoever has only a keyboard or two thumbs: they work the clutch, change gears and,
// if asked, follow the road. They have the same pedals as anybody else, and can stall it, too.

import { type Machine, neededChoke } from '../sim/machine';
import { along, at, lane, length, route } from '../sim/road';
import type { Controls } from '../sim/types';

export interface Wishes {
  /** From 0 to 1, and from -1 to the left to 1. */
  throttle: number;
  brake: number;
  steering: number;
  /** Null leaves it to the driver which one is best. */
  gear: Controls['gear'] | null;
  /** Whether they keep the car in its lane by themselves. */
  steers: boolean;
  /** They go so many metres a second, or slower where the bends ask for it, and stay where they are at 0. Null leaves that to the person. */
  pace: number | null;
}
export const NO_WISHES: Wishes = { throttle: 0, brake: 0, steering: 0, gear: 'N', steers: false, pace: null };

const RPM = 30 / Math.PI;
const EVERY = 1 / 200; // seconds from one look to the next
const [BITE_FROM, BITE_TO] = [0.78, 0.25]; // of the pedal's way, between which the clutch slips
const PRESS = 9; // ways of a pedal in a second
const GRIP = 6.5; // m/s² sideways that a careful driver doesn't go beyond, with a keyboard
const COMFORT = 2.6; // m/s² with which they brake before a bend
const IDLE = 700;
const PULLS = 1050; // rpm from which on the engine takes the car along in any gear
const CALMLY = 0.4; // of the pedal's way, for somebody who only wants to show something

const CAUGHT = 480; // rpm above which it runs by itself
/** How one starts it: first as it is, then with some gas, and if it has drowned, with the pedal down to let the petrol out. By seconds from the first turn on. */
const STARTING = {
  warm: [[0, 0], [2.2, 0.25], [4.2, 1], [8, 0.3]],
  /** The choke does it, and gas would only spoil that. */
  cold: [[0, 0], [5, 0.15], [7.5, 1]],
};
const COLD = 313; // kelvins of the water
const GIVES_UP = 11;
const NEARLY = 0.045; // radians between the car and the road
const DEAD = 60; // rpm below which it has stalled, and they turn the key again
/** An engine that dies again so soon has drowned, or is too cold. They go on where the pedal is down. */
const DROWNED = { within: 2, below: 300, from: { warm: 4.2, cold: 5 } };

/** An engine that idles chokes on all of the pedal at once: they push it down as the revs rise, so far at least, and all the way from so many rpm on. */
const TAKES = { atLeast: 0.25, all: 1900 };

type Doing = 'drive' | 'change' | 'bite';

export class Driver {
  wishes: Wishes = NO_WISHES;
  private doing: Doing = 'drive';
  /** The gear that they are changing to. */
  private goal: Controls['gear'] = 'N';
  private since = 0;
  private waited = 0;
  /** How far the clutch has gripped, from 0 to 1. */
  private grip = 0;
  private steering = 0;
  /** Seconds since they began to start the engine. Null if they don't. */
  private starting: number | null = null;
  /** Seconds since it caught, as long as they listen whether it goes on. */
  private caught: number | null = null;
  /** Steers against what is left over in a long bend. */
  private lean = 0;
  /** The direction in which they hold the car while nobody asks for another: the road slopes to its edges, and would lead it off. */
  private course: number | null = null;
  /** Seconds that the car has stood against something, or lain on its roof. */
  private trapped = 0;
  /** Whether they have tried to start it for long enough. */
  private gaveUp = false;

  constructor(private readonly machine: Machine) {}

  /** Somebody who takes over with the same wishes, in this car or in another. What the one before them remembers of the road is wrong anywhere else. */
  relieve(machine = this.machine): Driver {
    const next = new Driver(machine);
    next.wishes = this.wishes;
    if (this.starting !== null) next.startUp();
    return next;
  }

  /** Turns the key until the engine runs. */
  startUp() {
    this.starting = 0;
    this.caught = null;
    this.gaveUp = false;
  }

  step(dt: number) {
    if ((this.waited += dt) < EVERY) return;
    const time = this.waited;
    this.waited = 0;
    this.since += time;
    const { machine, wishes } = this;
    const { controls, engine, car, spec } = machine;
    this.trapped = car.yy < 0 || (car.crashed && Math.abs(car.speed) < 0.7) ? this.trapped + time : 0;
    if (this.trapped >= 2) {
      controls.key = 'off';
      controls.throttle = 0;
      controls.clutch = controls.brake = 1;
      this.caught = this.starting = null;
      return;
    }
    let { throttle: wanted, brake } = wishes.pace === null ? wishes : this.paceOf(wishes.pace);
    this.steer(time);
    const rpm = engine.motion.speed * RPM;
    const speed = Math.abs(car.speed);
    if (this.starting !== null) return this.start(rpm, time);
    if (this.caught !== null && (this.caught += time) > DROWNED.within) this.caught = null;
    if (this.caught !== null && rpm < DROWNED.below && controls.key === 'on') this.starting = DROWNED.from[this.heat];
    const isWrongWay = wishes.gear === 'R' ? car.speed > 0.5 : wishes.gear !== 'N' && wanted > 0.02 && car.speed < -0.5;
    if (isWrongWay) [wanted, brake] = [0, Math.max(brake, 0.45)];
    // Without a foot on any pedal it shall not go on backwards.
    else if (wishes.gear === null && car.speed < -0.5) brake = Math.max(brake, 0.3);
    if (rpm < DEAD && controls.key === 'on' && wanted > 0.02 && !this.gaveUp) this.starting = 0;
    // Nobody lets it roll away.
    if (speed < 0.3 && wanted < 0.02 && !controls.handbrake) brake = Math.max(brake, 0.25);
    // They push the knob in as it gets warm.
    if (controls.choke) controls.choke = Math.min(controls.choke, neededChoke(machine.cooling.water));
    /** Of the engine, if it were joined to what turns behind it. */
    const revsIn = (gear: Controls['gear']) => Math.abs(car.drive.output * spec.ratios[numberOf(gear) + 1]) * RPM;
    // They ease off while the rear wheels spin.
    const spin = ((car.wheels[2].speed + car.wheels[3].speed) / 2) * car.wheels[2].radius - car.speed;
    const takes = clamp(TAKES.atLeast + ((1 - TAKES.atLeast) * (rpm - IDLE)) / (TAKES.all - IDLE), TAKES.atLeast, 1);
    const throttle = Math.min(wanted * clamp(1.25 - 0.25 * Math.abs(spin), 0.25, 1), takes);
    controls.brake = towards(controls.brake, brake, PRESS * time);

    if (brake > 0.6 && wishes.gear === null) {
      // In an emergency both feet go down, or it stalls as soon as the wheels lock.
      controls.clutch = 1;
      controls.throttle = 0;
      if (speed < 1) this.goal = controls.gear = 'N';
      return this.begin(controls.gear === 'N' ? 'drive' : 'bite');
    }
    if (this.doing !== 'change') {
      const isTooSlow = wishes.pace !== null && wishes.gear !== null && numberOf(wishes.gear) > 1 && revsIn(wishes.gear) < PULLS;
      this.goal = isWrongWay ? 'N' : wishes.gear === null || isTooSlow ? this.bestGear(wanted, brake, revsIn, controls.gear) : wishes.gear;
      if (this.goal !== controls.gear) this.begin('change');
    }
    if (this.doing === 'change') {
      const gear = this.goal;
      // Off the throttle and down with the clutch, the lever, and for a lower gear a little gas meanwhile
      controls.clutch = towards(controls.clutch, 1, PRESS * time);
      controls.throttle = gear !== 'N' && Math.min(revsIn(gear), 4500) > rpm + 150 && speed > 3 ? 0.18 : 0;
      if (controls.clutch < 0.95) return;
      controls.gear = gear;
      if (gear === 'N') return this.begin('drive');
      if (car.drive.gear === numberOf(gear)) this.begin('bite');
      return;
    }
    if (controls.gear === 'N') {
      controls.clutch = towards(controls.clutch, 0, PRESS * time);
      controls.throttle = towards(controls.throttle, throttle, PRESS * time);
      this.grip = 0;
      return;
    }
    const slip = Math.abs(rpm - revsIn(controls.gear));
    if (this.doing === 'bite') {
      // It is let in as fast as the engine bears it.
      const launch = 1150 + 2100 * throttle;
      const starts = speed < 4 || revsIn(controls.gear) < 900;
      this.grip += starts ? time * clamp((rpm - (launch - 250)) / 500, -2.5, 1.1) : time * 5;
      if (rpm < IDLE) this.grip -= 6 * time;
      this.grip = clamp(this.grip, starts && throttle < 0.02 ? 0 : 0.12, 1);
      if (slip < 90 && revsIn(controls.gear) > 750) this.begin('drive');
      controls.clutch = BITE_FROM + (BITE_TO - BITE_FROM) * this.grip;
      controls.throttle = towards(controls.throttle, starts ? Math.max(throttle, 0) : throttle, 5 * time);
      return;
    }
    controls.clutch = towards(controls.clutch, 0, PRESS * time);
    controls.throttle = towards(controls.throttle, throttle, PRESS * time);
    this.grip = 1;
    // Before it stalls
    if (revsIn(controls.gear) < (brake > 0.2 ? 1150 : 820) && (rpm < IDLE || throttle < 0.3)) {
      this.grip = 0;
      this.begin('bite');
      controls.clutch = 1;
    }
  }

  private start(rpm: number, time: number) {
    const { controls } = this.machine;
    this.starting! += time;
    controls.choke = neededChoke(this.machine.cooling.water);
    const isOver = rpm > CAUGHT || this.starting! > GIVES_UP;
    controls.key = isOver ? 'on' : 'start';
    controls.gear = 'N';
    controls.clutch = 1;
    controls.throttle = isOver ? 0 : STARTING[this.heat].findLast(([from]) => from <= this.starting!)![1];
    if (!isOver) return;
    this.gaveUp = this.starting! > GIVES_UP;
    this.caught = this.gaveUp ? null : 0;
    this.starting = null;
  }

  private get heat(): 'warm' | 'cold' {
    return this.machine.cooling.water < COLD ? 'cold' : 'warm';
  }

  private begin(doing: Doing) {
    this.doing = doing;
    this.since = 0;
    if (doing === 'bite') this.grip = 0.12;
  }

  private bestGear(throttle: number, brake: number, revsIn: (gear: Controls['gear']) => number, now: Controls['gear']): Controls['gear'] {
    const { car, spec } = this.machine;
    const top = spec.ratios.length - 2;
    if (car.speed < -0.5 || (Math.abs(car.speed) < 0.8 && throttle < 0.02)) return 'N';
    if (now === 'N' || now === 'R') {
      if (throttle < 0.02 && Math.abs(car.speed) < 2) return 'N';
      for (let gear = top; gear > 1; gear--) if (revsIn(named(gear)) > 1500) return named(gear);
      return '1';
    }
    const gear = numberOf(now);
    const revs = revsIn(now);
    const up = 2500 + 2900 * throttle ** 1.4;
    const down = 1150 + 1900 * throttle ** 1.6 + 500 * brake;
    if (this.doing === 'drive' && this.since > 0.5) {
      if (revs > up && gear < top && revsIn(named(gear + 1)) > 1150) return named(gear + 1);
      if (revs < down && gear > 1 && revsIn(named(gear - 1)) < 4700) return named(gear - 1);
    }
    return now;
  }

  /** What the pedals have to do so that it is as fast as it should be, and as the road ahead allows. The person can still press on. */
  private paceOf(most: number): Pick<Wishes, 'throttle' | 'brake'> {
    const { machine: { car }, wishes: { gear, steers, throttle, brake } } = this;
    const speed = gear === 'R' ? -car.speed : car.speed;
    if (!most) return { throttle, brake: Math.abs(speed) > 0.1 ? Math.max(brake, 0.3) : brake };
    let wanted = most;
    if (steers) {
      const { metres } = along(car.x, car.z);
      wanted = Math.min(most, at(metres).speed);
      for (let ahead = 5; ahead < 160; ahead += 5) wanted = Math.min(wanted, Math.sqrt(Math.min(most, at((metres + ahead) % length).speed) ** 2 + 2 * COMFORT * ahead));
    }
    const error = wanted - speed;
    return {
      throttle: Math.max(throttle, clamp(0.12 + error * 0.22, 0, steers ? 0.85 : CALMLY) * Number(error > -0.6)),
      brake: Math.max(brake, throttle ? 0 : clamp((-error - 1) * 0.16, 0, 0.7)),
    };
  }

  /** The way that the car points to, or that of the road if that is nearly the same. */
  private straightOn(): number {
    const { car } = this.machine;
    if (car.road !== route) return car.yaw;
    const off = along(car.x, car.z).heading - car.yaw;
    const nearest = off - Math.PI * Math.round(off / Math.PI); // in either direction
    return Math.abs(nearest) < NEARLY ? car.yaw + nearest : car.yaw;
  }

  private steer(time: number) {
    const { machine: { controls, car }, wishes: { steers, steering } } = this;
    const lock = car.lock;
    if (steers) {
      // They look at a spot in their lane, the farther ahead the faster they are.
      const { metres, left } = along(car.x, car.z);
      const far = 5 + 0.8 * Math.max(car.speed, 0);
      const spot = at((metres + far) % length, lane);
      const [dx, dz] = [spot.x - car.x, spot.z - car.z];
      const side = dx * Math.cos(car.yaw) - dz * Math.sin(car.yaw);
      const ahead = dx * Math.sin(car.yaw) + dz * Math.cos(car.yaw);
      this.lean = clamp(this.lean + ((lane - left) * 0.02 * time * Number(car.speed > 3)) / (1 + (car.speed * car.speed) / 25), -0.02, 0.02);
      const angle = Math.atan2(2 * 2.5781 * side, side * side + ahead * ahead) + this.lean;
      this.steering = towards(this.steering, clamp(-angle / lock, -1, 1), 2.4 * time);
    } else {
      // As far as the tyres bear it at this speed: a key knows nothing between not at all and all the way.
      const most = Math.min(1, (Math.atan((2.5781 * GRIP) / Math.max(car.speed * car.speed, 1)) + 0.012) / lock);
      if (steering || car.speed < -0.3) this.course = null;
      else if (Math.abs(this.steering) < 0.04) this.course ??= this.straightOn();
      const hold = this.course === null ? 0 : clamp(-(1.1 * (this.course - car.yaw) - 0.16 * car.yawRate) / lock, -0.12, 0.12);
      const goal = clamp(steering, -1, 1) * most + hold;
      const back = Math.abs(goal) < Math.abs(this.steering);
      this.steering = towards(this.steering, goal, (back ? 3.2 : 1.5 + 0.9 * most) * time);
    }
    controls.steering = this.steering;
  }
}

function numberOf(gear: Controls['gear']): number {
  return gear === 'N' ? 0 : gear === 'R' ? -1 : Number(gear);
}

function named(gear: number): Controls['gear'] {
  return String(gear) as Controls['gear'];
}

function towards(now: number, goal: number, most: number): number {
  return now + clamp(goal - now, -most, most);
}

function clamp(value: number, from: number, to: number): number {
  return Math.min(to, Math.max(from, value));
}
