// Out on the road: loads the world around the car, and carries the camera along with it. That sits behind the car, at the
// wheel, or beside the road, where it waits for the car to pass.

import { MathUtils, Matrix4, Quaternion, Vector3 } from 'three';
import type { Around } from '../../running/place';
import type { Ground } from '../../sim/car';
import { halfTrack, wheelbase } from '../../sim/cars';
import { landAt } from '../../sim/land';
import { along, bridge, lane, position, relief, route, type Spot, standing, village } from '../../sim/road';
import { nearby } from '../../sim/scenery';
import { AT, type Field, Sight, WIDTH } from '../../sim/sight';
import { stage } from '../../sim/stage';
import type { Trial } from '../../sim/trial';
import type { Orbit, Side } from '../camera/orbit';
import { Traces } from './traces';
import { World } from '../world/world';
import type { CarScene } from './car-scene';

const { clamp, degToRad, lerp } = MathUtils;
const TURN = 2 * Math.PI;

/** `tyre` is close to one of the wheels, and goes along with the car. `blow` is where something stands in its way in a crash test. */
export type Seat = 'behind' | 'wheel' | 'roadside' | 'tyre' | 'blow';
/** From where one sees the blow. */
export type Angle = 'side' | 'front' | 'above';

/** Where somebody of middle height has their eyes. The headrest and the steering wheel say where the head is. */
const EYES = new Vector3(0.365, 1.115, -0.2);
const FROM_BEHIND = { target: new Vector3(0, 0.5, 0.2), azimuth: Math.PI, polar: degToRad(80), distance: 7 };
const FIELDS = { behind: degToRad(62), wheel: degToRad(74), tyre: degToRad(50), blow: degToRad(42) };
/** Of the blow, from the side that the sun lights. */
const ANGLES: Record<Angle, { azimuth: number; polar: number; distance: number }> = {
  side: { azimuth: Math.PI / 2, polar: degToRad(82), distance: 9 },
  front: { azimuth: degToRad(28), polar: degToRad(78), distance: 8.5 },
  above: { azimuth: degToRad(75), polar: degToRad(28), distance: 10 },
};
/** Once the car has gone past, the look goes along with it, this far behind its middle, and catches up with it within so many seconds. */
const PAST = { behind: 0.2, seconds: 0.09 };
/** Seconds in which the camera behind the car comes round after it, rises with it, and leans after the road. */
const LAGS = { heading: 0.28, level: 0.16, slope: 0.6 };
/** Of the nodding and swaying of the body the driver's neck takes this share, and gives it up in so many seconds. */
const NECK = { share: 0.7, seconds: 0.45 };
const LOWEST = 0.35; // metres of the camera above the ground
/** Beside the road: metres from its middle, above the ground, and ahead of the car, more so when that is fast. */
const BESIDE = { left: 5.6, up: [0.55, 1.75], ahead: 26, seconds: 2.1, gone: 75 };
const CLEAR = 3.4; // metres from a tree
const FILLS = 0.62; // of the picture's width that the car takes from there, at most

export class Ride {
  seat: Seat = 'behind';
  private heading = 0;
  private level = 0;
  private slope = 0;
  private isNew = true;
  /** Where the camera stands beside the road, and which of the spots it is. */
  private readonly spot = new Vector3();
  private spots = 0;
  private readonly neck = { pitch: 0, roll: 0 };

  readonly traces: Traces;
  private constructor(private scene: CarScene, private orbit: Orbit, readonly world: World) {
    this.traces = new Traces(world);
    world.group.add(this.traces.group);
  }

  static async load(scene: CarScene, orbit: Orbit, onProgress: (share: number) => void, signal: AbortSignal): Promise<Ride> {
    const world = scene.prepareWorld(World);
    await world.load(onProgress, signal);
    signal.throwIfAborted();
    return new Ride(scene, orbit, world);
  }

  /** Goes on with another car, seen by another camera from the same place. */
  moveTo(scene: CarScene, orbit: Orbit) {
    this.scene.rig.matrix.identity();
    this.scene = scene;
    this.orbit = orbit;
  }

  readonly road = route;

  /** What is to be seen of a car that stands somewhere on the road with nobody in it. */
  parked(spot: Spot): Sight {
    const { x, z, heading } = standing(spot);
    const [one, two, three, four] = [1, -1].flatMap((front) => [halfTrack, -halfTrack].map((left) => {
      const under: Ground = { height: 0, nx: 0, ny: 1, nz: 0, surface: 'asphalt' };
      const ahead = (front * wheelbase) / 2;
      route(x + left * Math.cos(heading) + ahead * Math.sin(heading), z - left * Math.sin(heading) + ahead * Math.cos(heading), under);
      return under.height;
    }));
    const row = new Float32Array(WIDTH);
    const known: Partial<Record<Field, number>> = { placed: 1, x, z, yaw: heading, y: (one + two + three + four) / 4, pitch: (one + two - three - four) / (2 * wheelbase), roll: (one + three - two - four) / (4 * halfTrack), handbrake: 1 };
    for (const [field, value] of Object.entries(known) as [Field, number][]) row[AT[field]] = value;
    return new Sight(row);
  }

  /** Where the car is along the road and beside it, and which way that goes there. */
  location(sight: Sight) {
    return along(sight.get('x'), sight.get('z'));
  }

  /** What lies beside it there, for whoever listens. */
  around(sight: Sight): Around {
    const { metres, left } = this.location(sight);
    const sides = [landAt(metres).left, landAt(metres).right];
    return { left, hasHouses: sides[0].verge === 'yard', hasRock: sides.some(({ verge }) => verge === 'rock'), hasWoods: sides.some(({ field }) => field === 'woods') };
  }

  sit(seat: Seat) {
    this.seat = seat;
    this.isNew = true;
    if (seat === 'behind') this.orbit.standBeside(FROM_BEHIND, FIELDS.behind);
    else if (seat === 'tyre') this.orbit.standAt(this.beside.at, this.beside.radius, this.beside.side, FIELDS.tyre);
    else if (seat === 'wheel') this.orbit.sit(EYES, { azimuth: Math.PI, polar: degToRad(85) }, FIELDS.wheel);
    else if (seat === 'blow') this.watchBlow(this.angle);
    else this.orbit.sit(new Vector3(), { azimuth: 0, polar: Math.PI / 2 }, degToRad(40));
  }

  /** Goes along beside a wheel, and looks at so many metres around `at`. */
  sitBeside(at: Vector3, radius: number, side: Side) {
    this.beside = { at, radius, side };
    this.sit('tyre');
  }

  private beside = { at: new Vector3(), radius: 1, side: { azimuth: 0, polar: 0 } };

  private angle: Angle = 'side';
  /** Where the blow comes, which way the road goes there, and how far past that the look has gone. */
  private readonly blow = { x: 0, y: 0, z: 0, heading: 0, along: 0 };

  /** Puts what a crash test is made with at a station of the road, or takes it away. */
  stage(trial: Trial | null, station = 0) {
    this.world.stage(trial && stage(trial, station).things);
    if (!trial) return;
    const { x, z, heading, metres } = position(station, lane);
    Object.assign(this.blow, { x, y: relief(metres, lane), z, heading, along: 0 });
  }

  /** Metres from the car's bumper to that. */
  toBlow(sight: Sight): number {
    return Math.max(0, Math.hypot(sight.get('x') - this.blow.x, sight.get('z') - this.blow.z) - 2.5);
  }

  /** Looks at where that stands. */
  watchBlow(angle: Angle) {
    this.angle = angle;
    const { azimuth, polar, distance } = ANGLES[angle];
    const { heading } = this.blow;
    const isLitFromLeft = this.world.sun.dot(new Vector3(Math.cos(heading), 0, -Math.sin(heading))) > 0;
    this.orbit.standBeside({ target: new Vector3(0, 0.75, 0), azimuth: isLitFromLeft ? azimuth : -azimuth, polar, distance }, FIELDS.blow);
  }

  private goToBlow(sight: Sight, seconds: number) {
    const { blow, wanted } = this;
    const [sine, cosine] = [Math.sin(blow.heading), Math.cos(blow.heading)];
    const past = Math.max(0, (sight.get('x') - blow.x) * sine + (sight.get('z') - blow.z) * cosine + PAST.behind);
    blow.along = lerp(past, blow.along, Math.exp(-seconds / PAST.seconds));
    wanted.makeRotationY(blow.heading).setPosition(blow.x + blow.along * sine, blow.y, blow.z + blow.along * cosine);
  }

  private readonly wanted = new Matrix4();
  private readonly back = new Matrix4();

  /** How often the car has been put down somewhere. */
  private placed = -1;

  /** Puts the camera where it belongs at this moment, after the scene has moved. */
  follow(sight: Sight, seconds: number) {
    const { scene, wanted } = this;
    this.world.setCar(sight.get('x'), sight.get('z'), sight.get('roadSpeed'));
    this.traces.follow(sight);
    if (sight.get('placed') !== this.placed) this.sit(this.seat);
    this.placed = sight.get('placed');
    if (this.seat === 'behind') this.goBehind(sight, seconds);
    else if (this.seat === 'roadside') this.watchFrom(sight);
    else if (this.seat === 'wheel') return this.look(seconds);
    else if (this.seat === 'blow') this.goToBlow(sight, seconds);
    else wanted.copy(scene.standing);
    scene.rig.matrix.copy(this.back.copy(scene.standing).invert()).multiply(wanted);
    scene.rig.updateMatrixWorld(true);
  }

  private goBehind(sight: Sight, seconds: number) {
    const { scene, wanted } = this;
    const { elements: standing } = scene.standing;
    const [x, z, yaw] = [sight.get('x'), sight.get('z'), sight.get('yaw')];
    const slope = Math.asin(clamp(standing[9], -1, 1));
    if (this.isNew) [this.heading, this.level, this.slope, this.isNew] = [yaw, standing[13], slope, false];
    this.heading = yaw - nearest(yaw - this.heading) * Math.exp(-seconds / LAGS.heading);
    this.level = lerp(standing[13], this.level, Math.exp(-seconds / LAGS.level));
    this.slope = lerp(slope, this.slope, Math.exp(-seconds / LAGS.slope));
    wanted.makeRotationY(this.heading).multiply(this.back.makeRotationX(-this.slope)).setPosition(x, this.level, z);
    // Behind a crest the road would hide everything. The camera itself may be that of a car which nobody has seen yet.
    const eye = this.orbit.eye.applyMatrix4(wanted);
    const { metres, left } = along(eye.x, eye.z);
    const lack = relief(metres, left) + LOWEST - eye.y;
    if (lack > 0) wanted.elements[13] += lack;
  }

  private watchFrom(sight: Sight) {
    const { spot, orbit, wanted } = this;
    const middle = new Vector3(sight.get('x'), sight.get('y') + 0.7, sight.get('z'));
    const [speed, here] = [sight.get('roadSpeed'), along(middle.x, middle.z)];
    const away = middle.distanceTo(spot);
    const isPast = new Vector3(Math.sin(sight.get('yaw')), 0, Math.cos(sight.get('yaw'))).dot(middle.clone().sub(spot)) * Math.sign(speed || 1) > 0;
    if (this.isNew || (isPast && away > BESIDE.gone) || away > 400) {
      this.isNew = false;
      this.spots++;
      const ahead = here.metres + Math.sign(speed || 1) * (BESIDE.ahead + BESIDE.seconds * Math.abs(speed));
      // Keep the lens on the road side of the parapet, rail or village trees.
      const narrow = [bridge, village].some(([from, to]) => ahead > from - 15 && ahead < to + 15);
      const left = (this.spots % 2 ? 1 : -1) * (narrow ? 3.94 : BESIDE.left);
      const { x, z, metres } = [0, 4, -4, 8, -8, 12, 16].map((step) => position(ahead + step, left)).find(isOpen) ?? position(ahead, left);
      const [low, high] = BESIDE.up;
      spot.set(x, relief(metres, left) + (this.spots % 3 ? high : low), z);
    }
    wanted.lookAt(spot, middle, UP).setPosition(spot);
    // It zooms in on the car, as somebody with a film camera does.
    orbit.setWidth(2 * Math.atan(4.4 / FILLS / 2 / Math.max(middle.distanceTo(spot), 3)));
  }

  private readonly nod = new Quaternion();
  private readonly sway = new Quaternion();

  /** The head goes along with the body, but the neck keeps it steady. */
  private look(seconds: number) {
    const { scene, neck } = this;
    const { elements: ground } = scene.ground.matrix;
    // How the body leans against the road under it
    const [pitch, roll] = [-ground[9], ground[4]];
    if (this.isNew) [neck.pitch, neck.roll, this.isNew] = [pitch, roll, false];
    neck.pitch = lerp(pitch, neck.pitch, Math.exp(-seconds / NECK.seconds));
    neck.roll = lerp(roll, neck.roll, Math.exp(-seconds / NECK.seconds));
    this.nod.setFromAxisAngle(ACROSS, NECK.share * (pitch - neck.pitch));
    this.sway.setFromAxisAngle(AHEAD, -NECK.share * (roll - neck.roll));
    const turned = this.wanted.makeRotationFromQuaternion(this.nod.multiply(this.sway));
    // About the eyes, not about the road
    turned.setPosition(EYES.clone().sub(EYES.clone().applyMatrix4(turned)));
    scene.rig.matrix.copy(this.back.copy(scene.ground.matrixWorld).invert()).multiply(turned);
    scene.rig.updateMatrixWorld(true);
  }

  dispose() {
    this.scene.rig.matrix.identity();
    this.traces.dispose();
    this.world.dispose();
  }
}

/** Whether no tree and no pole is so close to a spot beside the road that it hides half of what goes by. */
function isOpen({ x, z, metres }: { x: number; z: number; metres: number }): boolean {
  return nearby(metres).every((thing) => thing.top - thing.bottom < 1 || Math.hypot(thing.x - x, thing.z - z) > CLEAR);
}

const UP = new Vector3(0, 1, 0);
const ACROSS = new Vector3(1, 0, 0);
const AHEAD = new Vector3(0, 0, 1);

/** The same angle, less than half a turn away from none. */
function nearest(angle: number): number {
  return angle - TURN * Math.round(angle / TURN);
}
