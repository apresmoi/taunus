import { useState } from 'react';
import { t } from '../../lang';
import { Segments } from '../../ui/Segments';
import { inDaylight, type Light, lightAt, middleOf, toHex } from './photo';
import styles from './FromPhoto.module.css';
import { PhotoDialog } from './PhotoDialog';

interface Spot {
  /** In shares of the photo. */
  x: number;
  y: number;
  light: Light;
}

const MOST = 5; // spots of the paint

/** Takes the colour of a car's paint out of a photo of it. */
export function ColourFromPhoto({ onChoose, onClose }: { onChoose: (hex: string) => void; onClose: () => void }) {
  const [taking, setTaking] = useState<'paint' | 'white'>('paint');
  const [spots, setSpots] = useState<Spot[]>([]);
  const [white, setWhite] = useState<Spot | null>(null);
  const colour = spots.length ? toHex(inDaylight(middleOf(spots.map(({ light }) => light)), white?.light ?? null)) : null;
  return (
    <PhotoDialog
      title={t('The colour of your paint')}
      help={taking === 'paint' ? t('Touch the paint in several places where the light on it is even, not where it shines or mirrors something.') : t('Touch something white in the same light: the number plate, a wall, a sheet of paper.')}
      marks={[...spots.map((spot) => ({ ...spot, kind: styles.spot })), ...(white ? [{ ...white, kind: styles.white }] : [])].map(({ x, y, kind }, index) => (
        <i key={index} className={kind} style={{ left: `${x * 100}%`, top: `${y * 100}%` }} />
      ))}
      onPhoto={() => {
        setSpots([]);
        setWhite(null);
      }}
      onPoint={(photo, x, y, first) => {
        const spot = { x: x / photo.width, y: y / photo.height, light: lightAt(photo, x, y) };
        if (taking === 'white') setWhite(spot);
        else setSpots((before) => [...(first ? before.slice(-MOST + 1) : before.slice(0, -1)), spot]);
      }}
      onClose={onClose}
    >
      {() => (
        <>
          <Segments label={t('What you touch')} options={[{ value: 'paint', name: t('Paint') }, { value: 'white', name: t('Something white') }]} value={taking} onChange={setTaking} />
          {colour && <span className={styles.colour} style={{ background: colour }} />}
          <button type="button" className={styles.use} disabled={!colour} onClick={() => onChoose(colour!)}>
            {t('Paint the car with it')}
          </button>
        </>
      )}
    </PhotoDialog>
  );
}
