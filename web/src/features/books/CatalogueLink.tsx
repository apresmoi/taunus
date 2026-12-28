import { t } from '../../lang';
import { BookLink } from './BookLink';

export function CatalogueLink({ address }: { address: string }) {
  const [page, figure] = address.split('/');
  return <BookLink book="parts" page={Number(page)} figure={figure}>{t('Parts catalogue, page {page}', { page })}</BookLink>;
}
