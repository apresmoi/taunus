// Ford's bore, stroke and compression ratio give the swept and clearance volumes of one cylinder.
// The pipe lengths follow the centre lines in cars/fitted/engine/exhausts.json.

const STROKE = 0.0794; // m, Ford workshop manual p. 8

export type Variant = '2.0' | '2.3' | '2.3 SP';
export type Build = ReturnType<typeof build>;

/** Metres of the port in the head, which the lengths below don't have. Estimated. */
export const PORT = 0.075;
/** From the plenum under the carburettor to the head, by cylinder: cars/fitted/engine/exhausts.json, as all that follows. */
export const RUNNERS = [0.174, 0.077, 0.088, 0.12];
/**
 * The exhausts that Ford fitted, metres and cubic metres. `pairs` go on from cylinders 1 and 4, and from 2 and 3, to
 * where all have met. On the cast manifold 1 and 4 lead there at once.
 */
export const EXHAUSTS = {
  cast: {
    primaries: [0.35, 0.165, 0.098, 0.16],
    pairs: [0, 0.111],
    pair: 0.04,
    front: 1.227,
    frontBox: 0.0051,
    middle: 1.97,
    rearBox: 0.0039,
    tail: 0.238,
    end: 0.044,
  },
  headers: {
    primaries: [0.417, 0.43, 0.353, 0.28],
    pairs: [0.39, 0.423],
    pair: 0.042,
    front: 0.757,
    frontBox: 0.0051,
    middle: 1.97,
    rearBox: 0.0045,
    tail: 0.238,
    end: 0.049,
  },
};
export function build(variant: Variant = '2.3', year = 1983) {
  const small = variant === '2.0';
  const sp = variant === '2.3 SP';
  const early = year < 1981;
  // Ford owner's manual p. 100 and workshop manual p. 8. Dimensions here and below are metres.
  const bore = small ? (early ? 0.08932 : 0.0893) : 0.096;
  const compression = small ? (early ? 7.5 : 8) : early ? 8.4 : 9;
  const area = (Math.PI * bore * bore) / 4;
  const swept = area * STROKE;
  return {
    variant,
    year,
    bore,
    compression,
    area,
    swept,
    clearance: swept / (compression - 1),
    sp,
    remote: year < 1982,
    // Period regular and premium, estimated RON. Effective venturi areas in m² allow for the booster and shaft.
    octane: small ? 84 : 95,
    throat: small ? 0.00035 : sp ? 0.00097 : 0.00077,
    // Estimated duration ratio for 78BR-6250-A relative to the measured standard profile.
    duration: sp ? 1.032 : 1,
  };
}
