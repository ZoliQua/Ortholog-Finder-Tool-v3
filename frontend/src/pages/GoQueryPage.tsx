import { useState, useCallback } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { fetchGoSlimTerms, fetchGoSlimDates, queryGoSlim, compareGoSlimDates } from '@/api/client';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import type { GoSlimQueryResult, GoSlimComparison, GoSlimGroup } from '@/types/go-analysis';
import { GoTermInfoPanel } from '@/components/go/GoTermInfoPanel';
import { GoVennDiagram } from '@/components/go/GoVennDiagram';

function UniProtLink({ accession }: { accession: string }) {
  return (
    <a
      href={`https://www.uniprot.org/uniprotkb/${accession}`}
      target="_blank"
      rel="noopener noreferrer"
      className="text-blue-600 hover:underline"
    >
      {accession}
    </a>
  );
}

function ProteinCell({ proteins }: { proteins: string }) {
  if (!proteins) return <span className="text-muted-foreground">-</span>;
  const ids = proteins.split(',').filter(Boolean);
  return (
    <div className="space-y-0.5">
      {ids.slice(0, 2).map((id) => (
        <UniProtLink key={id} accession={id.trim()} />
      ))}
      {ids.length > 2 && (
        <span className="text-muted-foreground">+{ids.length - 2}</span>
      )}
    </div>
  );
}

export function GoQueryPage() {
  const [selectedTerm, setSelectedTerm] = useState<string>('');
  const [selectedDate, setSelectedDate] = useState<string>('2024-02');
  const [minHitSpecies, setMinHitSpecies] = useState(1);
  const [searchFilter, setSearchFilter] = useState('');
  const [result, setResult] = useState<GoSlimQueryResult | null>(null);
  const [comparison, setComparison] = useState<GoSlimComparison | null>(null);
  const [expandedRows, setExpandedRows] = useState<Set<string>>(new Set());
  const [vennFilter, setVennFilter] = useState<string[] | null>(null);
  const [vennFilterLabel, setVennFilterLabel] = useState<string>('');

  const toggleRow = useCallback((kogId: string) => {
    setExpandedRows((prev) => {
      const next = new Set(prev);
      if (next.has(kogId)) next.delete(kogId);
      else next.add(kogId);
      return next;
    });
  }, []);

  const exportTsv = useCallback(() => {
    if (!result) return;
    const species = ['at', 'ce', 'dm', 'dr', 'hs', 'sc', 'sp'];
    const header = ['KOG', 'Avg_HM', 'Total_HM', 'Hit', 'Total', 'HitSp', 'TotalSp', 'Status',
      ...species.map((s) => `${s.toUpperCase()}_Hit`),
      ...species.map((s) => `${s.toUpperCase()}_Total`)].join('\t');
    const rows = result.groups.map((g) => [
      g.kog_group_id, g.avg_hm.toFixed(3), g.total_hm.toFixed(3),
      g.hit_proteins, g.total_proteins, g.hit_species, g.total_species,
      g.is_conserved_core ? 'Core' : g.is_novel_prediction ? 'Novel' : '',
      ...species.map((s) => g.per_species_hit[s] || ''),
      ...species.map((s) => g.per_species_total[s] || ''),
    ].join('\t'));
    const blob = new Blob([header + '\n' + rows.join('\n')], { type: 'text/tab-separated-values' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `go-${result.go_term_id.replace(':', '')}-${result.data_date}.tsv`;
    a.click();
    URL.revokeObjectURL(a.href);
  }, [result]);

  const { data: termsData } = useQuery({
    queryKey: ['go-slim-terms'],
    queryFn: fetchGoSlimTerms,
  });

  const { data: datesData } = useQuery({
    queryKey: ['go-slim-dates'],
    queryFn: fetchGoSlimDates,
  });

  const queryMutation = useMutation({
    mutationFn: () => queryGoSlim(selectedTerm, selectedDate, minHitSpecies),
    onSuccess: (data) => setResult(data),
  });

  const compareMutation = useMutation({
    mutationFn: () => compareGoSlimDates(selectedTerm),
    onSuccess: (data) => setComparison(data),
  });

  const terms = termsData?.terms ?? [];
  const dates = datesData?.dates ?? [];

  const filteredTerms = searchFilter
    ? terms.filter(
        (t) =>
          t.go_term_id.toLowerCase().includes(searchFilter.toLowerCase()) ||
          t.go_term_name.toLowerCase().includes(searchFilter.toLowerCase())
      )
    : terms;

  const handleQuery = () => {
    if (selectedTerm && selectedDate) {
      queryMutation.mutate();
      compareMutation.mutate();
    }
  };

  return (
    <div className="container mx-auto px-4 py-6">
      <h1 className="mb-6 text-2xl font-bold">GO Extension Tool</h1>

      <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
        {/* Query Panel */}
        <aside className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">GO Slim Term</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <Input
                placeholder="Search GO terms..."
                value={searchFilter}
                onChange={(e) => setSearchFilter(e.target.value)}
              />
              <div className="max-h-64 space-y-1 overflow-y-auto">
                {filteredTerms.map((t) => (
                  <button
                    key={t.go_term_id}
                    onClick={() => setSelectedTerm(t.go_term_id)}
                    className={`w-full rounded px-2 py-1 text-left text-sm transition-colors ${
                      selectedTerm === t.go_term_id
                        ? 'bg-primary text-primary-foreground'
                        : 'hover:bg-muted'
                    }`}
                  >
                    <span className="font-mono text-xs">{t.go_term_id}</span>
                    <br />
                    <span className="text-xs">{t.go_term_name}</span>
                  </button>
                ))}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Data Date</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex gap-2">
                {dates.map((d) => (
                  <button
                    key={d}
                    onClick={() => setSelectedDate(d)}
                    className={`flex-1 rounded-md border px-3 py-2 text-sm font-medium transition-colors ${
                      selectedDate === d
                        ? 'border-primary bg-primary text-primary-foreground'
                        : 'border-border hover:bg-muted'
                    }`}
                  >
                    {d}
                  </button>
                ))}
              </div>

              <div className="flex items-center gap-2">
                <label className="text-sm">Min hit species:</label>
                <Input
                  type="number"
                  min={1}
                  max={7}
                  value={minHitSpecies}
                  onChange={(e) => setMinHitSpecies(Number(e.target.value))}
                  className="w-16"
                />
              </div>

              <Button
                onClick={handleQuery}
                disabled={!selectedTerm || !selectedDate || queryMutation.isPending}
                className="w-full"
              >
                {queryMutation.isPending ? 'Querying...' : 'Run Query'}
              </Button>
            </CardContent>
          </Card>

          {/* GO Term Info */}
          {selectedTerm && (
            <GoTermInfoPanel goTermId={selectedTerm} />
          )}
        </aside>

        {/* Results */}
        <section className="space-y-4">
          {queryMutation.isError && (
            <Card className="border-destructive">
              <CardContent className="pt-6 text-destructive">
                {queryMutation.error instanceof Error
                  ? queryMutation.error.message
                  : 'No results found for this GO term and date.'}
              </CardContent>
            </Card>
          )}

          {/* Summary + Time Series */}
          {result && (
            <>
              <div className="grid gap-4 sm:grid-cols-4">
                <Card>
                  <CardContent className="pt-6 text-center">
                    <div className="text-3xl font-bold">{result.total_groups}</div>
                    <div className="text-sm text-muted-foreground">KOG Groups</div>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="pt-6 text-center">
                    <div className="text-3xl font-bold text-green-600">{result.conserved_core_count}</div>
                    <div className="text-sm text-muted-foreground">Conserved Core</div>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="pt-6 text-center">
                    <div className="text-3xl font-bold text-amber-600">{result.novel_prediction_count}</div>
                    <div className="text-sm text-muted-foreground">Novel Predictions</div>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="pt-6 text-center">
                    <div className="text-3xl font-bold">{result.data_date}</div>
                    <div className="text-sm text-muted-foreground">Data Date</div>
                  </CardContent>
                </Card>
              </div>

              {/* Export button */}
              <div className="flex gap-2">
                <Button variant="outline" size="sm" onClick={exportTsv}>
                  Export TSV
                </Button>
              </div>

              {/* Time Series Comparison */}
              {comparison && (
                <Card>
                  <CardHeader>
                    <CardTitle className="text-base">Time Series: {result.go_term_name}</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b text-left">
                          <th className="pb-2 font-medium">Date</th>
                          <th className="pb-2 text-right font-medium">Groups</th>
                          <th className="pb-2 text-right font-medium">Conserved Core</th>
                          <th className="pb-2 text-right font-medium">Novel Pred.</th>
                        </tr>
                      </thead>
                      <tbody>
                        {comparison.dates.map((d) => {
                          const c = comparison.comparisons[d];
                          return (
                            <tr key={d} className={`border-b ${d === selectedDate ? 'bg-muted/50 font-medium' : ''}`}>
                              <td className="py-2">{d}</td>
                              <td className="py-2 text-right">{c.total_groups}</td>
                              <td className="py-2 text-right">{c.conserved_core_count}</td>
                              <td className="py-2 text-right">{c.novel_prediction_count}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </CardContent>
                </Card>
              )}

              {/* Venn Diagram */}
              <GoVennDiagram
                goTermId={result.go_term_id}
                dataDate={result.data_date}
                onRegionClick={(combo, kogGroups) => {
                  if (vennFilter && vennFilterLabel === combo) {
                    // Toggle off
                    setVennFilter(null);
                    setVennFilterLabel('');
                  } else {
                    setVennFilter(kogGroups);
                    setVennFilterLabel(combo);
                  }
                }}
              />

              {/* Venn filter indicator */}
              {vennFilter && (
                <div className="flex items-center gap-2 rounded bg-blue-50 px-3 py-2 text-sm">
                  <span>Filtered by Venn region: <strong>{vennFilterLabel}</strong> ({vennFilter.length} groups)</span>
                  <Button variant="outline" size="sm" onClick={() => { setVennFilter(null); setVennFilterLabel(''); }}>
                    Clear filter
                  </Button>
                </div>
              )}

              {/* Results Table */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">
                    KOG Groups — {result.go_term_id}: {result.go_term_name}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b text-left">
                          <th className="pb-2 font-medium">KOG</th>
                          <th className="pb-2 text-right font-medium">Avg H/M</th>
                          <th className="pb-2 text-right font-medium">Total H/M</th>
                          <th className="pb-2 text-right font-medium">Hit/Total</th>
                          <th className="pb-2 text-right font-medium">Species</th>
                          <th className="pb-2 font-medium">Status</th>
                          <th className="pb-2 font-medium">AT</th>
                          <th className="pb-2 font-medium">CE</th>
                          <th className="pb-2 font-medium">DM</th>
                          <th className="pb-2 font-medium">DR</th>
                          <th className="pb-2 font-medium">HS</th>
                          <th className="pb-2 font-medium">SC</th>
                          <th className="pb-2 font-medium">SP</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(vennFilter
                        ? result.groups.filter((g) => vennFilter.includes(g.kog_group_id))
                        : result.groups
                      ).map((g: GoSlimGroup) => (
                          <tr key={g.kog_group_id} className="border-b hover:bg-muted/30">
                            <td className="py-1.5 font-mono text-xs">{g.kog_group_id}</td>
                            <td className="py-1.5 text-right">{g.avg_hm.toFixed(3)}</td>
                            <td className="py-1.5 text-right">{g.total_hm.toFixed(3)}</td>
                            <td className="py-1.5 text-right">{g.hit_proteins}/{g.total_proteins}</td>
                            <td className="py-1.5 text-right">{g.hit_species}/{g.total_species}</td>
                            <td className="py-1.5">
                              {g.is_conserved_core && <Badge variant="default" className="bg-green-600 text-xs">Core</Badge>}
                              {g.is_novel_prediction && (
                                <Badge variant="default" className="bg-amber-600 text-xs">
                                  Novel{g.predicted_species ? ` (${g.predicted_species.toUpperCase()})` : ''}
                                </Badge>
                              )}
                            </td>
                            {['at', 'ce', 'dm', 'dr', 'hs', 'sc', 'sp'].map((sp) => {
                              const hit = g.per_species_hit[sp] || '';
                              const total = g.per_species_total[sp] || '';
                              const hasHit = hit.length > 0;
                              const hasTotal = total.length > 0;
                              const isExpanded = expandedRows.has(g.kog_group_id);
                              return (
                                <td
                                  key={sp}
                                  className={`py-1.5 text-xs cursor-pointer ${
                                    hasHit ? 'bg-green-50 text-green-800' :
                                    hasTotal ? 'bg-red-50 text-red-600' : 'text-muted-foreground'
                                  }`}
                                  onClick={() => toggleRow(g.kog_group_id)}
                                  title={hasHit ? `Hit: ${hit}` : hasTotal ? `Total only: ${total}` : 'No data'}
                                >
                                  {isExpanded && hasHit ? (
                                    <ProteinCell proteins={hit} />
                                  ) : isExpanded && hasTotal ? (
                                    <span className="italic"><ProteinCell proteins={total} /></span>
                                  ) : (
                                    hasHit ? hit.split(',').length : hasTotal ? `(${total.split(',').length})` : '-'
                                  )}
                                </td>
                              );
                            })}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </CardContent>
              </Card>
            </>
          )}

          {!result && !queryMutation.isPending && (
            <Card>
              <CardContent className="py-12 text-center text-muted-foreground">
                Select a GO Slim term and date, then click "Run Query" to see results.
              </CardContent>
            </Card>
          )}
        </section>
      </div>
    </div>
  );
}
