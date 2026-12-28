import { useMemo } from 'react';
import type { Trim, TrimLook } from '../../data/family';
import { LANG, t } from '../../lang';
import { paintCloth } from '../../viewer/look/swatch';
import styles from './Trims.module.css';

interface TrimsProps {
  trims: Trim[];
  chosen: Trim | null;
  onChoose: (trim: Trim) => void;
}

/** The upholsteries of a version, each as a piece of its cloth beside its cover, to choose one. */
export function Trims({ trims, chosen, onChoose }: TrimsProps) {
  if (!trims.length) return null;
  return (
    <div className={styles.trims}>
      <h4>{t('Upholstery')}</h4>
      <div className={styles.pieces} role="group" aria-label={t('Upholstery')}>
        {trims.map((trim) => (
          <button key={trim.code} type="button" className={styles.piece} title={labelOf(trim)} aria-label={labelOf(trim)} aria-pressed={trim.code === chosen?.code} onClick={() => onChoose(trim)}>
            <Cloth cover={trim.looks['seat cover']} cloth={trim.looks['seat cloth']} />
          </button>
        ))}
      </div>
      {chosen && (
        <p className="quiet">
          {chosen.name} ({chosen.code}), {chosen.years}
        </p>
      )}
    </div>
  );
}

function labelOf({ name, en, code, years }: Trim): string {
  return [`${name} (${code})`, LANG === 'en' && en !== name && en, years].filter(Boolean).join(', ');
}

/** A corner of a seat: its cloth, and the cover beside it. */
function Cloth({ cover, cloth }: { cover: TrimLook; cloth: TrimLook }) {
  const picture = useMemo(() => paintCloth(cloth), [cloth]);
  return (
    <span className={styles.cloth} style={{ backgroundColor: cloth.color, backgroundImage: picture && `url(${picture})` }}>
      <span style={{ backgroundColor: cover.color }} />
    </span>
  );
}
