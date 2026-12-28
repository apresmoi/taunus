import { Failure } from '../app/Failed';
import { Loading } from '../app/Loading';
import { t } from '../lang';

export function ViewerMessage({ failure, progress = 0, cabin = false }: { failure?: string; progress?: number; cabin?: boolean }) {
  if (failure) return <Failure>{failure}</Failure>;
  const percent = Math.round(progress * 100);
  const loading = percent ? t('Loading the model… {share}%', { share: percent }) : cabin ? t('Loading the cabin…') : t('Loading the model…');
  return <Loading progress={progress}>{percent === 100 ? t('Preparing the model…') : loading}</Loading>;
}
