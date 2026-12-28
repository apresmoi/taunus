// The version that a visitor has called their own. It greets them the next time. Kept in this browser only.

const KEY = 'taunus-own';

/** Its address, or null. */
export function ownTaunus(): string | null {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null; // Without storage the black coupé greets everybody.
  }
}

export function setOwnTaunus(address: string | null) {
  try {
    if (address) localStorage.setItem(KEY, address);
    else localStorage.removeItem(KEY);
  } catch {
    // See above.
  }
}
