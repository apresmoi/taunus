import type { Finding } from '../../data/mine';
import { t } from '../../lang';
import { Recording } from '../mine/Recording';
import { FindingPicture } from './FindingPicture';

const DOUBTS = {
  photos: { certain: '', likely: t('Likely, but the photos alone do not prove it.'), unsure: t('Not sure: the photos only hint at it.') },
  recordings: { certain: '', likely: t('Likely, but the recordings alone do not prove it.'), unsure: t('Not sure: the recordings only hint at it.') },
};

/** Something that caught the eye in the owner's photos, or the ear in recordings of the engine. */
export function FindingView({ finding }: { finding: Finding }) {
  return (
    <>
      <h2>{finding.title}</h2>
      {finding.sure !== 'certain' && <p className="quiet">{DOUBTS[finding.from ?? 'photos'][finding.sure]}</p>}
      <Recording id={finding.noise} />
      <h4>{t('How to check')}</h4>
      <p>{finding.check}</p>
      <FindingPicture finding={finding} />
      <h4>{finding.from ? t('What the recordings show') : t('What the photos show')}</h4>
      <p>{finding.seen}</p>
      <h4>{t('Why it matters')}</h4>
      <p>{finding.matters}</p>
    </>
  );
}
