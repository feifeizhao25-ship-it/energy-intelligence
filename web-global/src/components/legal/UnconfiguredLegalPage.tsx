import { LEGAL_PAGES } from '@/lib/legal/unconfigured';

type PageId = keyof typeof LEGAL_PAGES;

export default function UnconfiguredLegalPage({ id }: { id: PageId }) {
  const page = LEGAL_PAGES[id];
  return (
    <main className="mx-auto max-w-2xl px-6 py-16">
      <h1 className="text-2xl font-semibold">{page.title}</h1>
      <p className="mt-4 text-sm leading-6" data-testid="legal-unconfigured">{page.body}</p>
    </main>
  );
}
