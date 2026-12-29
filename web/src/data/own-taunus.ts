// The Taunus that a visitor has called their own: which version it is, and how it really looks. It greets them the next
// time. All of it is kept in this browser only.

import { create } from 'zustand';
import type { PhotoSkin } from '../viewer/look/skin';
import type { Colour, Family } from './family';
import { t } from '../lang';
import { readable } from './readable';

/** What is on the seats or the door panels: a square picture that repeats, in bytes of red, green, blue and one more. */
export interface CoverPicture {
  pixels: Uint8ClampedArray<ArrayBuffer>;
  /** How often it fits into a metre. */
  perMetre: number;
}

export interface OwnTaunus {
  /** The id of the car whose body it has, and of its version in family.json. */
  car: string;
  version: string;
  /** One of Ford's paints by its id, or a colour out of a photo. */
  paint: string | { hex: string; metallic: boolean };
  /** From 0 to 1: how much the sun has burnt the paint, and how much dust lies on it. */
  tired: number;
  dust: number;
  /** Rust, primer and so on that was painted on it, as viewer/look/skin.ts has it, and the colour of panels from another car. */
  marks?: Uint8Array;
  other: string;
  /** What photos have shown of the bodywork. */
  laid?: PhotoSkin;
  seats?: CoverPicture;
  doors?: CoverPicture;
}

/** In an address this stands for the paint of the visitor's own car. */
export const MINE = 'mine';

/** The visitor's own car. Null without one. */
export const useOwn = create<{ own: OwnTaunus | null }>(() => ({ own: null }));

export function newOwn(car: string, version: string, paint: string): OwnTaunus {
  return { car, version, paint, tired: 0, dust: 0, other: '#7d8288' };
}

/** The address of its car. */
export function addressOfOwn({ car, version }: OwnTaunus, page = ''): string {
  return `/${car}${page && `/${page}`}?as=${version}&colour=${MINE}`;
}

/** Changes something about it, and keeps that. */
export function changeOwn(change: Partial<OwnTaunus>) {
  const { own } = useOwn.getState();
  if (own) keep({ ...own, ...change });
}

export function keep(own: OwnTaunus | null) {
  useOwn.setState({ own });
  // At once, unless a slider or a brush is changing it all the time.
  clearTimeout(waiting);
  waiting = setTimeout(write, Date.now() - written < PAUSE ? PAUSE : 0);
}

let waiting: ReturnType<typeof setTimeout> | undefined;
let written = 0;
const PAUSE = 400; // ms from one time that it is written to the next

function write() {
  written = Date.now();
  store(useOwn.getState().own).catch(() => {}); // without storage it lasts as long as the page
}

/** Its paint as one of Ford's, or as one of its own. */
export function paintOf({ paint }: OwnTaunus, { colours }: Pick<Family, 'colours'>): Colour {
  if (typeof paint === 'string') return colours[paint];
  return { code: null, name: t('Colour from your photo'), en: '', hex: paint.hex, kind: paint.metallic ? 'metallic' : 'solid', from: 0, to: 0 };
}

// Where it is kept: the pictures are too large for anything but a small database.

const [DATABASE, TABLE] = ['taunus', 'own'];

function open(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE, 1);
    request.onupgradeneeded = () => request.result.createObjectStore(TABLE);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

async function ask<T>(mode: IDBTransactionMode, what: (table: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const database = await open();
  try {
    return await new Promise((resolve, reject) => {
      const request = what(database.transaction(TABLE, mode).objectStore(TABLE));
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  } finally {
    database.close();
  }
}

function store(own: OwnTaunus | null): Promise<unknown> {
  return own ? ask('readwrite', (table) => table.put(own, MINE)) : ask('readwrite', (table) => table.delete(MINE));
}

let loading: Promise<OwnTaunus | null> | undefined;

/** What was kept the last time, once. */
export function loadOwn(): Promise<OwnTaunus | null> {
  loading ??= readable(ask<OwnTaunus | undefined>('readonly', (table) => table.get(MINE)).then(
    (own = undefined) => {
      if (own) useOwn.setState({ own });
      return own ?? null;
    },
    () => null, // without storage nobody has one
  ));
  return loading;
}
