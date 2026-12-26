// What this copy of the website has. The one on GitHub Pages is built from the public repository, which
// lacks the owner's photos, the scanned books and a few parts of the car.

declare const __HERE__: { books: boolean; photos: boolean; own: boolean }; // set in vite.config.ts

export const here = __HERE__;

/** Where the list of the car's parts is, within the website's files. */
export const PARTS = here.own ? 'own/models.json' : 'models/models.json';
