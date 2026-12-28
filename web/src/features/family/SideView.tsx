import type { Drawing, Family, Sold } from '../../data/family';
import styles from './SideView.module.css';

const KINDS = ['paint', 'glass', 'tyre', 'metal', 'orange', 'red', 'clear', 'dark'];

/** A car from the side, in one of its paints, or in another colour that `hex` gives. */
export function SideView({ family, version, colour, hex: other }: Sold & { family: Family; hex?: string }) {
  const { size, areas }: Drawing = family.drawings[`${version.car}/${version.version}`];
  const { hex, second } = family.colours[colour];
  const bands = Object.keys(areas).filter((kind) => !KINDS.includes(kind));
  // The bands belong to Ford's paints.
  const inBand = (kind: string) => other ?? (kind === 'second' ? second : kind === 'stripe' ? version.stripes?.[colour] : kind) ?? '#0d0d0f';
  return (
    <svg className={styles.car} viewBox={`0 0 ${size.join(' ')}`} aria-hidden="true">
      <path d={areas.paint} fill={other ?? hex} />
      {bands.map((kind) => (
        <path key={kind} d={areas[kind]} fill={inBand(kind)} />
      ))}
      {KINDS.slice(1).map((kind) => areas[kind] && <path key={kind} className={styles[kind]} d={areas[kind]} />)}
    </svg>
  );
}
