import { fetchFile } from '../../data/files';

/** A model file with download progress, until its page is left. */
export async function download(url: string, signal: AbortSignal, onProgress: (loaded: number, total: number) => void): Promise<ArrayBuffer> {
  const response = await fetchFile(url, { signal });
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  const total = Number(response.headers.get('Content-Length'));
  if (!response.body || !total) return response.arrayBuffer();

  const reader = response.body.getReader();
  const chunks: Uint8Array<ArrayBuffer>[] = [];
  let loaded = 0;
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      chunks.push(value);
      loaded += value.byteLength;
      onProgress(loaded, total);
    }
  } finally {
    reader.releaseLock();
  }
  return new Blob(chunks).arrayBuffer();
}
