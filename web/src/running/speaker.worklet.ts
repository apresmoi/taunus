// The loudspeaker's end of the car's thread: it keeps a little sound in stock, and asks for more in time.

import { type Heard, type Hunger, PLACE_NAMES, type Sound } from './orders';

declare const currentTime: number;
declare function registerProcessor(name: string, made: unknown): void;
declare class AudioWorkletProcessor {
  readonly port: MessagePort;
}

const ROOM = 24000; // frames, for each place
const STOCK = 3600; // frames that are kept ready: 75 ms
const REPORT = 25; // blocks from one word to the page to the next
const FADE = 0.996; // of what was heard last, if there is nothing left

class Speaker extends AudioWorkletProcessor {
  private readonly stock = PLACE_NAMES.map(() => new Float32Array(ROOM));
  private readonly last = new Float32Array(PLACE_NAMES.length);
  private written = 0;
  private played = 0;
  /** Frames that were asked for and are not here yet. */
  private ordered = 0;
  private blocks = 0;
  private car: MessagePort | null = null;

  constructor() {
    super();
    this.port.onmessage = ({ data }: MessageEvent<{ car: MessagePort }>) => {
      this.car = data.car;
      this.car.onmessage = ({ data: { frames, sound } }: MessageEvent<Sound>) => this.store(frames, sound);
    };
  }

  private store(frames: number, sound: Float32Array) {
    this.stock.forEach((row, k) => {
      for (let i = 0; i < frames; i++) row[(this.written + i) % ROOM] = sound[k * frames + i];
    });
    this.written += frames;
    this.ordered -= frames;
  }

  process(_: Float32Array[][], outputs: Float32Array[][]): boolean {
    const frames = outputs[0][0].length;
    const ready = Math.min(frames, this.written - this.played);
    outputs.forEach(([output], k) => {
      const row = this.stock[k];
      for (let i = 0; i < ready; i++) output[i] = row[(this.played + i) % ROOM];
      if (ready) this.last[k] = output[ready - 1];
      for (let i = ready; i < frames; i++) output[i] = this.last[k] *= FADE;
    });
    this.played += ready;
    const room = STOCK - (this.written - this.played) - this.ordered;
    if (this.car && room >= 480) {
      const wanted = room - (room % 480);
      this.ordered += wanted;
      this.car.postMessage({ room: wanted } satisfies Hunger);
    }
    if (this.blocks++ % REPORT === 0) this.port.postMessage({ frame: this.played, time: currentTime } satisfies Heard);
    return true;
  }
}

registerProcessor('speaker', Speaker);
