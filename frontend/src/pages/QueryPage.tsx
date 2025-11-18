import { QueryPanel } from '@/components/query/QueryPanel';
import { ResultsPanel } from '@/components/results/ResultsPanel';

export function QueryPage() {
  return (
    <div className="grid gap-6 lg:grid-cols-[380px_1fr]">
      <aside className="space-y-4">
        <QueryPanel />
      </aside>
      <section>
        <ResultsPanel />
      </section>
    </div>
  );
}
