import type { ReactNode } from 'react';

type PlaceholderPageProps = {
  title: string;
  owner: string;
  children: ReactNode;
};

export function PlaceholderPage({ title, owner, children }: PlaceholderPageProps) {
  return (
    <section aria-labelledby="page-title">
      <h1 id="page-title">{title}</h1>
      <p className="muted">Placeholder · {owner}</p>
      {children}
    </section>
  );
}
