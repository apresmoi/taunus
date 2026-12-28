import type { CSSProperties } from 'react';
import { type Family, nameOf, type Sold, type Version } from '../../data/family';
import styles from './Swatches.module.css';

interface SwatchesProps {
  family: Family;
  version: Version;
  /** The id of the paint that is shown, if it is on this version. */
  chosen: string | null;
  onChoose: (sold: Sold) => void;
}

/** The paints of a version, to choose one. */
export function Swatches({ family, version, chosen, onChoose }: SwatchesProps) {
  return (
    <div className={styles.swatches} role="group" aria-label={`Colours of the ${version.name}`}>
      {version.colours.map((id) => {
        const colour = family.colours[id];
        const second = colour.second ?? version.stripes?.[id] ?? colour.hex;
        return (
          <button
            key={id}
            type="button"
            className={styles.swatch}
            style={{ '--paint': colour.hex, '--second': second } as CSSProperties}
            title={`${nameOf(colour)}, ${colour.en}`}
            aria-label={`${nameOf(colour)}, ${colour.en}`}
            aria-pressed={id === chosen}
            onClick={() => onChoose({ version, colour: id })}
          />
        );
      })}
    </div>
  );
}
