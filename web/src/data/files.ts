// How the website gets its files.

import { MARKS } from 'virtual:marks';
import { FILES } from '../lang';

/** Fetches a file of the website, whose address begins with FILES. What the browser has of it is as good as new, because the address changes with what is in it. */
export function fetchFile(url: string, options?: RequestInit): Promise<Response> {
  const mark = MARKS[url.slice(FILES.length)];
  return mark ? fetch(`${url}?${mark}`, { cache: 'force-cache', ...options }) : fetch(url, options);
}

/** Has the browser fetch files that are likely to be wanted soon, once it has nothing better to do, unless somebody pays for each megabyte. */
export function fetchLater(urls: string[]) {
  const { connection } = navigator as { connection?: { saveData?: boolean; type?: string } };
  if (connection?.saveData || connection?.type === 'cellular') return;
  for (const url of urls) fetchFile(url, { priority: 'low' }).then((response) => response.arrayBuffer()).catch(() => {}); // or else when it is wanted
}
