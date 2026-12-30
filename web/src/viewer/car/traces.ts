// The worker sends load, sinkage and the soil actually under each wheel. Keep the prints
// fixed in world space even if the car slides sideways, turns back or changes camera.
import { Euler, Group, Vector3 } from 'three';
import { halfTrack, wheelbase } from '../../sim/cars';
import { landAt, surfaceAt } from '../../sim/land';
import { along } from '../../sim/road';
import type { Sight } from '../../sim/sight';
import { isLoose, SURFACES } from '../../sim/tyre';
import type { World } from '../world/world';
import { Dust } from './dust';

const WIDTH = 0.145; // Estimated contact width in metres of the 185/70 R13.
const RADIUS = 0.29; // Estimated rolling radius in metres.

export class Traces {
  readonly group = new Group();
  private readonly dust: Dust;
  private readonly orientation = new Euler(0, 0, 0, 'YXZ');
  private readonly point = new Vector3();
  private readonly previous = Array.from({ length: 4 }, () => ({
    x: 0, z: 0, travel: 0, carried: 0, depth: 0, loaded: false, spinning: false,
  }));
  private time = -1;
  private placed = -1;

  constructor(private readonly world: World) {
    this.dust = new Dust(world.phone);
    this.group.add(this.dust.mesh);
  }

  reset() {
    this.world.restoreGrass();
    this.world.prints.reset();
    this.dust.reset();
    this.time = this.placed = -1;
    for (const last of this.previous) {
      last.loaded = last.spinning = false;
      last.carried = last.travel = last.depth = 0;
    }
  }

  /** World coordinates in metres, heading in radians from +Z towards +X. */
  furrow(x: number, z: number, width: number, depth: number, heading: number, length = 0.48) {
    if (width <= 0 || depth <= 0 || length <= 0) return;
    const here = along(x, z);
    if (!isLoose(surfaceAt(here.metres, here.left))) return;
    const dx = Math.sin(heading) * length / 2, dz = Math.cos(heading) * length / 2;
    this.world.prints.add({ x: x - dx, z: z - dz, endX: x + dx, endZ: z + dz, width, depth, slip: 1, travel: 0, body: true });
  }

  follow(sight: Sight) {
    const time = sight.get('time'), placed = sight.get('placed');
    if (time < this.time || placed !== this.placed) this.reset();
    this.placed = placed;
    const elapsed = time - this.time;
    if (!elapsed) return;
    const speed = sight.get('roadSpeed'), yaw = sight.get('yaw');
    const bodyX = sight.get('x'), bodyZ = sight.get('z');
    const { prints } = this.world;
    prints.move(bodyX, bodyZ);
    this.orientation.set(-sight.get('pitch'), yaw, sight.get('roll'));
    for (let i = 0; i < 4; i++) {
      const last = this.previous[i];
      const load = sight.get('wheelLoad', i);
      if (load < 100) {
        last.loaded = last.spinning = false;
        continue;
      }
      const left = i % 2 ? -halfTrack : halfTrack;
      const ahead = (i < 2 ? 0.5 : -0.5) * wheelbase;
      this.point.set(left, sight.get('wheelTravel', i), ahead).applyEuler(this.orientation);
      const x = bodyX + this.point.x, z = bodyZ + this.point.z;
      const length = Math.hypot(x - last.x, z - last.z);
      const contact = last.loaded && elapsed <= 0.3 && length < 9;
      const soil = SURFACES[sight.get('soil', i)];
      const loose = isLoose(soil);
      const depth = loose ? Math.max(.001, sight.get('sink', i)) : 0;
      const rolling = Math.abs(sight.get('wheelSpeed', i)) * RADIUS;
      const slip = Math.min(1, sight.get('tyreSlip', i));
      const spin = Math.min(slip, Math.max(0, (rolling - Math.abs(speed) - .65) / 5));
      const spinning = slip > .24 && Math.abs(speed) < .45 && rolling > 1.6;
      const locked = loose && Math.abs(speed) > 1 && rolling < .21 * Math.abs(speed);
      const heading = yaw + sight.get('wheelSteer', i);
      const width = WIDTH + .044 * slip;
      if (loose) last.carried = soil === 'mud' ? 10 : soil === 'grass' ? 2 : 5;
      if (contact && length >= .052) {
        if (loose || slip > .085 || last.carried > 0) {
          const dirt = !loose && slip <= .085;
          const pressure = Math.min(1, load / 2700);
          const strength = dirt ? Math.min(.87, last.carried * .14) : Math.min(1, (.16 + slip) * pressure);
          prints.add({ x: last.x, z: last.z, endX: x, endZ: z, width, depth, travel: last.travel,
            slip: loose ? slip : strength, locked, dirt });
        }
        if (!loose) last.carried = Math.max(0, last.carried - length);
        last.travel += length;
      } else if ((spinning && !last.spinning) || (loose && (!contact || depth > last.depth + .003))) {
        // A stationary tyre has a contact patch too. Wait for another few millimetres
        // of sinkage before recording another pass over the same spot.
        const dx = Math.sin(heading) * .08, dz = Math.cos(heading) * .08;
        prints.add({ x: x - dx, z: z - dz, endX: x + dx, endZ: z + dz, width, depth, travel: last.travel, slip });
        last.depth = depth;
      }
      if (contact && (slip > .085 || (loose && Math.abs(speed) > 1.2))) {
        const here = along(x, z);
        const damp = landAt(here.metres).damp;
        const dry = Math.min(1, Math.max(0, (.42 - damp) / .26));
        const dust = soil === 'mud' || soil === 'grass' ? 0 : dry * Math.min(1, Math.abs(speed) / 19 + slip);
        const clods = loose && dust <= .045 && spin > .21;
        const strength = clods ? spin : loose ? dust : slip;
        if (strength > .045)
          this.dust.throwFrom(i, time, elapsed, x, here.y, z, heading, speed, loose, strength, spin, clods);
      }
      if (!contact || length >= .052) {
        last.x = x;
        last.z = z;
        last.depth = depth;
      }
      last.loaded = true;
      last.spinning = spinning;
    }
    this.dust.update(time);
    this.time = time;
  }

  dispose() {
    this.dust.dispose();
  }
}
