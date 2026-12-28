import type { Finding } from '../../data/mine';
import { Recording } from '../mine/Recording';
import { FindingPicture } from './FindingPicture';

function doubt({ sure, from }: Finding): string {
  const source = from ?? 'photos';
  return { certain: '', likely: `Likely, but the ${source} alone do not prove it.`, unsure: `Not sure: the ${source} only hint at it.` }[sure];
}

/** Something that caught the eye in the owner's photos, or the ear in recordings of the engine. */
export function FindingView({ finding }: { finding: Finding }) {
  return (
    <>
      <h2>{finding.title}</h2>
      {finding.sure !== 'certain' && <p className="quiet">{doubt(finding)}</p>}
      <Recording id={finding.noise} />
      <h4>How to check</h4>
      <p>{finding.check}</p>
      <FindingPicture finding={finding} />
      <h4>What the {finding.from ?? 'photos'} show</h4>
      <p>{finding.seen}</p>
      <h4>Why it matters</h4>
      <p>{finding.matters}</p>
    </>
  );
}
