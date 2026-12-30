// What one hears of the place beside the car: wind in the leaves, insects, birds, dogs in the village, and the car itself
// thrown back by house fronts and rock. All levels, calls and distances are estimated, in metres and seconds.

const turn = 2 * Math.PI;
const rate = 16000;
const speedOfSound = 343;

/** What lies beside the car, as far as one hears it. */
export interface Around {
  /** Metres to the left of the middle of the road. */
  left: number;
  hasHouses: boolean;
  hasRock: boolean;
  hasWoods: boolean;
}

export class Countryside {
  private readonly leaves: GainNode;
  private readonly insects: GainNode;
  private readonly calls: GainNode;
  private readonly echo: GainNode;
  private readonly path: DelayNode;
  private next = 0;
  private seed = 1429;

  private random() {
    this.seed = (Math.imul(1664525, this.seed) + 1013904223) >>> 0;
    return this.seed / 4294967296;
  }

  constructor(
    private readonly context: AudioContext,
    motor: AudioNode,
    destination: AudioNode,
  ) {
    const channel = () => {
      const gain = new GainNode(context, { gain: 0 });
      gain.connect(destination);
      return gain;
    };
    this.leaves = channel();
    this.insects = channel();
    this.calls = channel();
    this.echo = channel();
    this.path = new DelayNode(context, { maxDelayTime: 0.25, delayTime: 0.04 });
    motor
      .connect(this.path)
      .connect(new BiquadFilterNode(context, { frequency: 2600, Q: 0.47 }))
      .connect(this.echo);
    const wind = context.createBuffer(1, rate * 4, rate),
      song = context.createBuffer(1, rate * 3, rate);
    const air = wind.getChannelData(0),
      buzz = song.getChannelData(0);
    let low = 0,
      high = 0;
    for (let i = 0; i < air.length; i++) {
      const noise = this.random() * 2 - 1;
      low += 0.045 * (noise - low);
      high += 0.48 * (noise - high);
      const time = i / rate;
      air[i] = (0.76 * low + 0.24 * high) * (0.75 + 0.17 * Math.sin((turn * time) / 4) + 0.08 * Math.sin(turn * time));
      if (i < buzz.length) {
        const pulse = 0.5 + 0.5 * Math.sin(turn * time * 71 + 2 * Math.sin(turn * time * 3));
        buzz[i] =
          (0.6 + 0.4 * Math.sin((turn * time) / 3)) *
          pulse *
          (0.34 * noise + 0.34 * Math.sin(turn * time * 4740 + 3 * Math.sin(turn * time * 29)));
      }
    }
    this.play(wind, this.leaves, true);
    this.play(song, this.insects, true);
  }

  private play(buffer: AudioBuffer, channel: GainNode, loop = false) {
    const source = this.context.createBufferSource();
    source.buffer = buffer;
    source.loop = loop;
    source.connect(channel);
    source.start();
  }

  private call(dog: boolean) {
    const sound = this.context.createBuffer(1, rate, rate);
    const samples = sound.getChannelData(0);
    const pitch = 0.86 + 0.28 * this.random();
    for (let i = 0; i < (dog ? 2 : 3); i++) {
      const start = Math.floor(rate * (dog ? 0.41 : 0.217) * i);
      const length = dog ? 0.25 : 0.104 + this.random() * 0.091;
      let phase = 0;
      for (let j = 0; j < length * rate; j++) {
        const age = j / (length * rate);
        const frequency = dog ? 198 - 86 * age + this.random() * 35 : 2170 + 409 * i + 750 * Math.sin(age * 4.2);
        phase += (turn * pitch * frequency) / rate;
        const voice = dog
          ? 0.38 * Math.sin(phase * 2) + 0.26 * Math.sin(phase * 4) + 0.18 * Math.sin(phase * 5) + 0.19 * (this.random() - 0.5)
          : 0.33 * Math.sin(phase);
        samples[start + j] = voice * Math.min(1, age * 14) * (1 - age) ** 1.7;
      }
    }
    this.play(sound, this.calls);
  }

  /** Null is the workshop, where it falls silent. */
  hear(around: Around | null, speed: number, cabin: boolean) {
    const now = this.context.currentTime;
    const { left, hasHouses: street, hasRock: cut, hasWoods: grove } = around ?? { left: 0, hasHouses: false, hasRock: false, hasWoods: false };
    const level = around === null ? 0 : cabin ? 0.034 : 1;
    this.leaves.gain.setTargetAtTime(level * (0.004 + 0.00016 * Math.min(38, Math.abs(speed))) * (grove ? 1.6 : 1), now, 0.22);
    this.insects.gain.setTargetAtTime(level * (street ? 0.00021 : 0.0013), now, 0.31);
    this.calls.gain.setTargetAtTime(level * 0.004, now, 0.08);
    if (level && now >= this.next) {
      this.call(street);
      this.next = now + 3 + 7 * this.random();
    }
    const wall = street ? 7.2 - Math.abs(left) : 7.8 - left;
    const distance = Math.max(1, Math.min(38, wall));
    this.path.delayTime.setTargetAtTime((2 * distance) / speedOfSound, now, 0.065);
    this.echo.gain.setTargetAtTime(street || cut ? (level * 0.91) / (2 + distance) : 0, now, 0.09);
  }
}
