// A button that opens a short list of choices.

import { make, makeButton } from './dom';

export class Menu {
  private readonly button: HTMLButtonElement;
  private readonly choices: HTMLElement;

  constructor(place: HTMLElement) {
    this.button = place.querySelector('button')!;
    this.choices = make('div', 'choices');
    this.choices.hidden = true;
    place.append(this.choices);
    this.button.setAttribute('aria-haspopup', 'true');
    this.button.setAttribute('aria-expanded', 'false');
    this.button.addEventListener('click', () => this.show(Boolean(this.choices.hidden)));
    document.addEventListener('pointerdown', (event) => {
      if (!place.contains(event.target as Node)) this.show(false);
    });
    place.addEventListener('keydown', (event) => {
      if (event.key !== 'Escape') return;
      this.show(false);
      this.button.focus();
    });
  }

  show(open: boolean) {
    this.choices.hidden = !open;
    this.button.setAttribute('aria-expanded', String(open));
  }

  /** Adds a choice. The menu stays open after it is taken if `stays`, for switches. */
  add(name: string, note: string, onChoose: () => void, stays = false): HTMLButtonElement {
    const choice = makeButton('', () => {
      if (!stays) this.show(false);
      onChoose();
    }, name, ...(note ? [make('span', 'quiet', note)] : []));
    this.choices.append(choice);
    return choice;
  }

  /** Lights the button up while something in the menu is switched on. */
  mark(on: boolean) {
    this.button.classList.toggle('on', on);
  }
}
