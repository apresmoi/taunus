// How links say what a book should show: book.html#242/3 is page 242 with number 3, and manual.html#50/24
// is page 50 with figure 24.

/** A page, and something on it. */
export interface Place {
  page: number;
  figure?: string;
}

/** What shows a book. */
export interface Viewer {
  /** Something else is on the screen now. Null when it is only the contents. */
  onMove: (place: Place | null) => void;
  open(place: Place | null): void;
}

export function addressOf({ page, figure }: Place): string {
  return figure ? `${page}/${figure}` : String(page);
}

/** `hash` is that part of an address, with its #. */
export function placeAt(hash: string): Place | null {
  const found = /^#(\d+)(?:\/(.+))?$/.exec(decodeURIComponent(hash));
  return found && { page: Number(found[1]), figure: found[2] };
}
