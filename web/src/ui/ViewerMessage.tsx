import { Failure } from '../app/Failed';
import { Loading } from '../app/Loading';

export function ViewerMessage({ failure, progress = 0, cabin = false }: { failure?: string; progress?: number; cabin?: boolean }) {
  if (failure) return <Failure>{failure}</Failure>;
  const percent = Math.round(progress * 100);
  const loading = percent ? `Loading the model… ${percent}%` : `Loading the ${cabin ? 'cabin' : 'model'}…`;
  return <Loading progress={progress}>{percent === 100 ? 'Preparing the model…' : loading}</Loading>;
}
