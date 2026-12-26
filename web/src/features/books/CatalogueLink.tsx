import { BookLink } from './BookLink';

export function CatalogueLink({ address }: { address: string }) {
  const [page, figure] = address.split('/');
  return <BookLink book="parts" page={Number(page)} figure={figure}>{`Parts catalogue, page ${page}`}</BookLink>;
}
