// The thread that unpacks the models.

import { type Corners, type EdgePlan, type Plan, unpack, type Unpacked, unpackEdges } from './unpack';

/** Something to unpack, by a number that comes back with the result. */
export type Job = { number: number; packed: ArrayBuffer } & ({ plan: Plan } | { edges: EdgePlan });
export type Done = { number: number; result: Unpacked | Corners } | { number: number; failure: string };

const post = (done: Done, transfer: Transferable[] = []) => (self as unknown as Worker).postMessage(done, transfer);

self.onmessage = async ({ data }: MessageEvent<Job>) => {
  const { number, packed } = data;
  try {
    if ('edges' in data) {
      const result = await unpackEdges(packed, data.edges);
      return post({ number, result }, [result.corners.buffer, result.first.buffer]);
    }
    const result = await unpack(packed, data.plan);
    const { values, firstPlace, corners, first, shade } = result;
    post({ number, result }, [values.buffer, firstPlace.buffer, corners.buffer, first.buffer, ...(shade ? [shade.corners.buffer, shade.first.buffer] : [])]);
  } catch (error) {
    post({ number, failure: String(error) });
  }
};
