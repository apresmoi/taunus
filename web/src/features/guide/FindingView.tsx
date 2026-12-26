import type { Finding } from '../../data/guide';
import { Picture } from '../photos/Picture';

const DOUBT = { certain: '', likely: 'Likely, but the photos alone do not prove it.', unsure: 'Not sure: the photos only hint at it.' };

/** Something that caught the eye in the owner's photos. */
export function FindingView({ finding }: { finding: Finding }) {
  return (
    <>
      <h2>{finding.title}</h2>
      {DOUBT[finding.sure] && <p className="quiet">{DOUBT[finding.sure]}</p>}
      <Picture file={`guide/findings/${finding.picture}`} />
      <h4>What the photos show</h4>
      <p>{finding.seen}</p>
      <h4>Why it matters</h4>
      <p>{finding.matters}</p>
      <h4>How to check</h4>
      <p>{finding.check}</p>
    </>
  );
}
