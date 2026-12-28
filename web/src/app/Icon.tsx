import type { ReactNode } from 'react';

/** Signs for the pages, in lines on a field of 24 by 24. */
const LINES: Record<string, ReactNode> = {
  car: (
    <>
      <path d="M2.5 15.5v-3l3-1L9 7.5h6.5l4 4.5 2 .8v2.7" />
      <path d="M9.6 15.5h4.8M2.5 15.5h1.7M19.8 15.5h1.7" />
      <circle cx="6.9" cy="16" r="2.4" />
      <circle cx="17.1" cy="16" r="2.4" />
    </>
  ),
  run: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <circle cx="12" cy="12.6" r="2.2" />
      <path d="M3.8 10.4c2.6.4 4.5.9 6.2 1.4M20.2 10.4c-2.6.4-4.5.9-6.2 1.4M12 14.8v5.6" />
    </>
  ),
  plans: (
    <>
      <path d="M12 9.2l2.6 1.5v3L12 15.2l-2.6-1.5v-3z" />
      <circle cx="12" cy="4" r="1.7" />
      <circle cx="12" cy="20" r="1.7" />
      <circle cx="4.6" cy="8" r="1.7" />
      <circle cx="19.4" cy="8" r="1.7" />
      <circle cx="4.6" cy="16" r="1.7" />
      <circle cx="19.4" cy="16" r="1.7" />
    </>
  ),
  diagnose: <path d="M2.5 12.5h4.2l2.4-6.5 4.6 12.5 2.6-6h5.2" />,
  data: (
    <>
      <path d="M4 5.5h16M4 12h16M4 18.5h16" />
      <path d="M8 3.5v4M15.5 10v4M10.5 16.5v4" />
    </>
  ),
  tune: (
    <>
      <path d="M4.2 16.5a8.6 8.6 0 1 1 15.6 0" />
      <path d="M12 13.5l3.6-5.2" />
      <circle cx="12" cy="13.5" r="1.3" />
    </>
  ),
  models: (
    <>
      <rect x="3.5" y="4.5" width="7" height="6" rx="1.2" />
      <rect x="13.5" y="4.5" width="7" height="6" rx="1.2" />
      <rect x="3.5" y="13.5" width="7" height="6" rx="1.2" />
      <rect x="13.5" y="13.5" width="7" height="6" rx="1.2" />
    </>
  ),
  mine: (
    <>
      <circle cx="8" cy="8.5" r="4" />
      <path d="M11 11.3l8.5 8.5M16.5 17l2-2" />
    </>
  ),
  language: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M3.5 12h17M12 3.5c2.6 2.4 3.8 5.2 3.8 8.5s-1.2 6.1-3.8 8.5c-2.6-2.4-3.8-5.2-3.8-8.5s1.2-6.1 3.8-8.5z" />
    </>
  ),
  more: <path d="M5 12h.01M12 12h.01M19 12h.01" strokeWidth="3" />,
};

export function Icon({ name }: { name: string }) {
  return (
    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {LINES[name]}
    </svg>
  );
}
