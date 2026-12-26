import type { ReactNode } from 'react';

/** A link to another website. It opens beside this page, so that the place here is kept. */
export function OutLink({ to, className, children }: { to: string; className?: string; children: ReactNode }) {
  return (
    <a href={to} target="_blank" rel="noreferrer" className={className}>
      {children}
    </a>
  );
}
