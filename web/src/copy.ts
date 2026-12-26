// A button that copies a part number.

import { make, makeButton } from './dom';

export function makeCopyButton(text: string, label = 'Copy'): HTMLButtonElement {
  const button = makeButton('copy', async () => {
    const copied = await copy(text, button);
    button.textContent = copied ? 'Copied' : 'Select it';
    button.classList.toggle('done', copied);
    setTimeout(() => {
      button.textContent = label;
      button.classList.remove('done');
    }, 1600);
  }, label);
  button.setAttribute('aria-label', `Copy ${text}`);
  return button;
}

async function copy(text: string, button: HTMLButtonElement): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    // Browsers only allow the above on https and localhost. The field has to be beside the button: while
    // a dialog is open, nothing outside it can be selected.
    const field = make('textarea');
    field.value = text;
    field.style.position = 'fixed';
    field.style.opacity = '0';
    button.after(field);
    field.select();
    const copied = document.execCommand('copy');
    field.remove();
    return copied;
  }
}
