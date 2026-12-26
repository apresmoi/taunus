/** Whether the window is a phone's, or as narrow. The same width is in the styles. */
export function isNarrow(): boolean {
  return matchMedia('(max-width: 700px)').matches;
}
