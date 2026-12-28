// Linear interpolation of the lift trace in engine.json gives each valve position.
// The local slope converts spring force to cam torque, and the exposed curtain sets the flow area.

import type { Motion, Faults } from './types';

const SEAT_FORCE = 220; // N, estimated
const SPRING_RATE = 32000; // N/m, estimated

// engine.json, motion.valves. Lift in mm every two crank degrees from 160 before full lift.
const curve = new Float64Array([
  0.0, 0.0, 0.0001, 0.0005, 0.0016, 0.004, 0.008, 0.0144, 0.0234, 0.0358, 0.0521, 0.0726, 0.098, 0.1286, 0.165, 0.2074, 0.2563, 0.312, 0.3748,
  0.4448, 0.5224, 0.6077, 0.7008, 0.8019, 0.9109, 1.0279, 1.1528, 1.2857, 1.4263, 1.5747, 1.7305, 1.8937, 2.0639, 2.2409, 2.4244, 2.6142, 2.8098,
  3.0109, 3.2171, 3.428, 3.6431, 3.8621, 4.0844, 4.3096, 4.5371, 4.7665, 4.9973, 5.2289, 5.4608, 5.6925, 5.9234, 6.1531, 6.3809, 6.6064, 6.829,
  7.0483, 7.2636, 7.4745, 7.6805, 7.8811, 8.0758, 8.2642, 8.4458, 8.6202, 8.787, 8.9457, 9.0961, 9.2377, 9.3702, 9.4933, 9.6067, 9.7101, 9.8033,
  9.8861, 9.9583, 10.0196, 10.07, 10.1093, 10.1374, 10.1544, 10.16, 10.1544, 10.1374, 10.1093, 10.07, 10.0196, 9.9583, 9.8861, 9.8033, 9.7101,
  9.6067, 9.4933, 9.3702, 9.2377, 9.0961, 8.9457, 8.787, 8.6202, 8.4458, 8.2642, 8.0758, 7.8811, 7.6805, 7.4745, 7.2636, 7.0483, 6.829, 6.6064,
  6.3809, 6.1531, 5.9234, 5.6925, 5.4608, 5.2289, 4.9973, 4.7665, 4.5371, 4.3096, 4.0844, 3.8621, 3.6431, 3.428, 3.2171, 3.0109, 2.8098, 2.6142,
  2.4244, 2.2409, 2.0639, 1.8937, 1.7305, 1.5747, 1.4263, 1.2857, 1.1528, 1.0279, 0.9109, 0.8019, 0.7008, 0.6077, 0.5224, 0.4448, 0.3748, 0.312,
  0.2563, 0.2074, 0.165, 0.1286, 0.098, 0.0726, 0.0521, 0.0358, 0.0234, 0.0144, 0.008, 0.004, 0.0016, 0.0005, 0.0001, 0.0, 0.0,
]);
const centres = [474, 294, 654, 114, 252, 72, 432, 612];
export function valves(motion: Motion, dt: number, duration: number, faults: Faults) {
  let moment = 0;
  for (let i = 0; i < 8; i++) {
    const position = 80 + ((((motion.camshaft - centres[i] - (duration > 1 ? (i < 4 ? 0 : -6) : 0) + 1080) % 720) - 360) * 0.5) / duration;
    const sample = Math.floor(position);
    const lift =
      position >= 0 && sample < curve.length - 1
        ? Math.max(0, curve[sample] + (curve[sample + 1] - curve[sample]) * (position - sample) - (faults.lifterPlay?.[i % 4] ?? 0)) * 0.001
        : 0;
    const valveSpeed = (lift - motion.lift[i]) / dt;
    motion.valveSpeed[i] = valveSpeed;
    motion.lift[i] = lift;
    // Estimated seat force in N and spring rate in N/m. The cam turns at half engine speed. What the spring turns it
    // back with only depends on the slope of the cam there, in metres for a radian of the crankshaft.
    if (lift > 0) moment += ((SEAT_FORCE + SPRING_RATE * lift) * 2 * (curve[sample + 1] - curve[sample]) * 0.0005 * 180) / (Math.PI * duration);
  }
  return moment;
}

// Curtain flow gives way to throat flow as the valve rises. Diameters from engine.json, parts.
export function opening(lift: number, inlet: boolean) {
  const diameter = inlet ? 0.0446 : 0.0381;
  return (Math.PI * diameter * lift * (inlet ? 0.7 : 0.71)) / (1 + (2.1 * lift) / diameter);
}
