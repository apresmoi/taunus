// Needle angles in degrees from vertical. These show motion, not a calibrated reading.
const patterns: Record<string, [seconds: number, angles: number[]]> = {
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

function flutter(reverse: boolean) {
  const angles = Array.from({ length: 33 }, (_, i) => 16 + (i % 2 ? 1 : -1) * i);
  return reverse ? angles.reverse() : angles;
}

export function gauge(id: string) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 100 90');
  svg.setAttribute('aria-hidden', 'true');
  const ticks = Array.from({ length: 31 }, (_, i) =>
    `<path transform="rotate(${i * 8 - 120} 50 50)" d="M50 8v${i % 5 ? 4 : 9}" />`);
  svg.innerHTML = `<path fill="#111214" stroke="#85878a" stroke-width="2" d="M15 82a48 48 0 1 1 70 0Z"/>
    <g stroke="#ededeb" stroke-width="1.5">${ticks.join('')}</g>
    <text x="50" y="73" text-anchor="middle" fill="#b1b4b8" font-size="12">VAC</text>
    <path fill="var(--accent)" d="M49 10h2l2 46h-6Z"/>
    <circle cx="50" cy="50" r="5" fill="#ededeb"/>`;
  const hand = svg.querySelector<SVGPathElement>('path[fill="var(--accent)"]')!;
  hand.style.transformOrigin = '50px 50px';
  const [seconds, angles] = patterns[id];
  const frames = angles.map(angle => ({ transform: `rotate(${angle}deg)` }));
  hand.style.transform = frames[0].transform;
  if (angles.length > 2 && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    hand.animate(frames, { duration: seconds * 1000, iterations: Infinity });
  }
  return svg;
}
