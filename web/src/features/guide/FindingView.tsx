import type { Finding } from '../../data/guide';
import { FindingPicture } from './FindingPicture';

const DOUBT = { certain: '', likely: 'Likely, but the photos alone do not prove it.', unsure: 'Not sure: the photos only hint at it.' };

/** Something that caught the eye in the owner's photos, or the ear in recordings of the engine. */
export function FindingView({ finding }: { finding: Finding }) {
  return (
    <>
      <h2>{finding.title}</h2>
      {DOUBT[finding.sure] && <p className="quiet">{DOUBT[finding.sure]}</p>}
      <FindingPicture finding={finding} />
      <h4>What the {finding.from ?? 'photos'} show</h4>
      <p>{finding.seen}</p>
      <h4>Why it matters</h4>
      <p>{finding.matters}</p>
      <h4>How to check</h4>
      <p>{finding.check}</p>
    </>
  );
}
