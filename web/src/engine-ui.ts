// The controls that only the engine page has: the two looks and the noises.

import { makeButton } from './dom';
import type { Rect } from './flying';
import { type Noise, placeInWords } from './noises';
import type { Look } from './scene';
import { Side } from './side';
import { find, mark, Ui } from './ui';

export class EngineUi extends Ui {
  readonly tags = find('#tags');
  readonly side = new Side<'guide' | 'parts' | 'noises'>();

  onLook: (look: Look) => void = () => {};
  onNoise: (index: number) => void = () => {};
  /** Asks for the diagnosis of the chosen noise. */
  onCause: () => void = () => {};

  private noiseNames: HTMLButtonElement[] = [];
  private readonly audio = find<HTMLAudioElement>('#noise audio');

  constructor(photos: string) {
    super(photos);
    const looks = [...document.querySelectorAll<HTMLButtonElement>('[data-look]')];
    for (const button of looks) {
      button.addEventListener('click', () => {
        for (const other of looks) other.setAttribute('aria-pressed', String(other === button));
        this.onLook(button.dataset.look as Look);
      });
    }
    find('#noise-cause').addEventListener('click', () => this.onCause());
  }

  override modelArea(): Rect {
    return this.side.leftOf(super.modelArea());
  }

  listNoises(noises: Noise[]) {
    this.noiseNames = noises.map(({ name }, index) => makeButton('', () => this.onNoise(index), name));
    find('#noises').append(...this.noiseNames);
  }

  /** Describes a noise next to the model, or clears the description. `guided` if the guide covers it. */
  describeNoise(noise: Noise | null, index: number, audio: string, guided: boolean) {
    mark(this.noiseNames, index);
    document.body.classList.toggle('about-noise', noise !== null);
    this.audio.pause();
    if (!noise) return;
    this.audio.src = audio;
    find('#noise .fold').textContent = noise.name;
    find('#noise-what').textContent = noise.description;
    find('#noise-where').textContent = placeInWords(noise);
    find('#noise-causes').textContent = noise.candidates.join('. ') || 'The engine as a whole.';
    find('#noise-check').textContent = noise.wouldConfirm || 'Nothing to check.';
    find('#noise-cause').hidden = !guided;
    find('#noise').scrollTop = 0;
  }
}
