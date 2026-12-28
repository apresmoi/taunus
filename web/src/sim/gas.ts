// The ideal gas law gives density and sound speed for a mixture of air, petrol and exhaust.
// Isentropic nozzle flow reaches its limit when the throat goes sonic. The heat capacity fits are estimates.

import type { Gas } from './types';

export const AIR_OUTSIDE = 101325; // Pa
/** Kilograms of air that burn one of petrol. */
export const STOICHIOMETRIC = 14.6;
/** Joules in a kilogram of petrol vapour. */
export const HEAT_OF_PETROL = 43.5e6;

/** J/(kg K) of air, petrol vapour and burnt gas. */
const [R_AIR, R_FUEL, R_BURNT] = [287, 73, 290];

export function gasConstant({ fuel, burnt }: Gas): number {
  return R_AIR + (R_FUEL - R_AIR) * fuel + (R_BURNT - R_AIR) * burnt;
}

/** The ratio of its heat capacities, which falls as it gets hot and as it burns. */
export function gammaOf({ temperature, fuel, burnt }: Gas): number {
  const fresh = 1.426 - 9e-5 * temperature - 0.8 * fuel;
  const hot = 1.338 - 6e-5 * temperature + 1e-8 * temperature * temperature;
  return Math.max(1.14, fresh + (hot - fresh) * burnt);
}

export function densityOf(gas: Gas): number {
  return gas.pressure / (gasConstant(gas) * gas.temperature);
}

export function speedOfSound(gas: Gas): number {
  return Math.sqrt(gammaOf(gas) * gasConstant(gas) * gas.temperature);
}

/**
 * Kilograms a second through an opening of so many square metres, its losses already taken off. Negative when it flows
 * back. It can't be faster than sound, so below some pressure it no longer gets more.
 */
export function massFlow(area: number, from: Gas, to: Gas): number {
  if (from.pressure < to.pressure) return -massFlow(area, to, from);
  if (area <= 0) return 0;
  const gamma = gammaOf(from);
  const choked = (2 / (gamma + 1)) ** (gamma / (gamma - 1));
  const ratio = Math.max(to.pressure / from.pressure, choked);
  const speed = Math.sqrt(Math.max(0, ((2 * gamma) / (gamma - 1)) * (ratio ** (2 / gamma) - ratio ** ((gamma + 1) / gamma))));
  return (area * from.pressure * speed) / Math.sqrt(gasConstant(from) * from.temperature);
}
