import { t } from '../../lang';
import { useEffect, useRef } from 'react';

// Needle angles in degrees from vertical. These show motion, not a calibrated reading.
const PATTERNS: Record<string, [seconds: number, angles: number[]]> = {
  steady: [1, [18, 18]],
  'steady-low': [1, [-42, -42]],
  'regular-flick': [0.85, [18, 18, 18, -32, 18, 18, 18]],
  'irregular-flick': [2.8, [18, 18, -22, 18, 18, 18, 18, 18, 18, -48, 18, -14, 18, 18, 18, 18]],
  'slow-drift': [3.4, [8, 20, 27, 20, 8, -5, -12, -5, 8]],
  'fast-vibration': [2, flutter(false)],
  smooths: [2, flutter(true)],
  'snap-rebounds': [2.5, [18, 18, 18, -108, -90, 78, 34, 18, 18, 18]],
  'held-fall': [4, [18, 18, -10, -18, -32, -50, -68, -80, -80, 18]],
};

const TICKS = Array.from({ length: 31 }, (_, index) => ({
  angle: index * 8 - 120,
  length: index % 5 ? 4 : 9,
}));

function flutter(reverse: boolean): number[] {
  const angles = Array.from({ length: 33 }, (_, index) => 16 + (index % 2 ? 1 : -1) * index);
  return reverse ? angles.reverse() : angles;
}

/** Animated vacuum gauge dial showing a needle motion pattern. */
export function VacuumNeedle({ pattern }: { pattern: string }) {
  const hand = useRef<SVGPathElement>(null);
  const [seconds, angles] = PATTERNS[pattern] ?? PATTERNS.steady;

  useEffect(() => {
    const element = hand.current;
    if (!element) return;
    const frames = angles.map((angle) => ({ transform: `rotate(${angle}deg)` }));
    element.style.transform = frames[0].transform;
    if (angles.length <= 2 || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const animation = element.animate(frames, { duration: seconds * 1000, iterations: Infinity });
    return () => animation.cancel();
  }, [seconds, angles]);

  return (
    <svg viewBox="0 0 100 90" aria-hidden="true">
      <path fill="#111214" stroke="#85878a" strokeWidth="2" d="M15 82a48 48 0 1 1 70 0Z" />
      <g stroke="#ededeb" strokeWidth="1.5">
        {TICKS.map((tick) => (
          <path key={tick.angle} transform={`rotate(${tick.angle} 50 50)`} d={`M50 8v${tick.length}`} />
        ))}
      </g>
      <text x="50" y="73" textAnchor="middle" fill="#b1b4b8" fontSize="12">
        {t('VAC')}
      </text>
      <path
        ref={hand}
        fill="var(--accent)"
        d="M49 10h2l2 46h-6Z"
        style={{ transformOrigin: '50px 50px', transform: `rotate(${angles[0]}deg)` }}
      />
      <circle cx="50" cy="50" r="5" fill="#ededeb" />
    </svg>
  );
}
