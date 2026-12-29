// The thread that draws the cloths of the seats.

import { type ClothPictures, weave } from './weaves';

export interface Order {
  /** Comes back with the pictures. */
  key: string;
  name: string;
  inks: string[];
  pixels: number;
}
export type Woven = { key: string } & ClothPictures;

self.onmessage = ({ data: { key, name, inks, pixels } }: MessageEvent<Order>) => {
  const pictures = weave(name, inks, pixels);
  (self as unknown as Worker).postMessage({ key, ...pictures } satisfies Woven, [pictures.colors.buffer, pictures.slopes.buffer]);
};
