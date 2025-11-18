import { useAnalysisStore } from '@/stores/analysis-store';
import { exportAnalysis } from '@/api/client';
import { ResultsSummary } from './ResultsSummary';
import { ResultsTable } from './ResultsTable';
import { VennDiagram } from './VennDiagram';
import { SaveSnapshotDialog } from '@/components/snapshot/SaveSnapshotDialog';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';

export function ResultsPanel() {
  const { result, isLoading, error } = useAnalysisStore();

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-12 gap-3">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
        <p className="text-sm text-muted-foreground">
          Running analysis pipeline...
        </p>
        <p className="text-xs text-muted-foreground">
          Querying GO annotations, building ortholog groups, computing conservation...
        </p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-md border border-destructive/50 bg-destructive/5 p-4">
        <p className="text-sm font-medium text-destructive">Analysis failed</p>
        <p className="mt-1 text-sm text-muted-foreground">{error}</p>
      </div>
    );
  }

  if (!result) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-center">
        <h3 className="text-lg font-medium">Ortholog Finder Tool</h3>
        <p className="mt-2 max-w-md text-sm text-muted-foreground">
          Select species and GO terms (or a research preset) to find
          evolutionarily conserved functional orthologs across model organisms.
        </p>
      </div>
    );
  }

  if (result.total_groups === 0) {
    const message = (result.statistics as Record<string, unknown>).message;
    return (
      <div className="rounded-md border bg-muted/30 p-6 text-center">
        <p className="font-medium">No results found</p>
        {typeof message === 'string' && (
          <p className="mt-1 text-sm text-muted-foreground">
            {message}
          </p>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <ResultsSummary result={result} />
      </div>

      <div className="flex items-center gap-2">
        <SaveSnapshotDialog />
        <Button
          variant="outline"
          size="sm"
          onClick={() => exportAnalysis(result.query, 'csv')}
        >
          Export CSV
        </Button>
        <Button
          variant="outline"
          size="sm"
          onClick={() => exportAnalysis(result.query, 'tsv')}
        >
          Export TSV
        </Button>
      </div>

      <Tabs defaultValue="table">
        <TabsList>
          <TabsTrigger value="table">
            Ortholog Groups ({result.total_groups})
          </TabsTrigger>
          <TabsTrigger value="venn">Species Distribution</TabsTrigger>
        </TabsList>

        <TabsContent value="table" className="mt-4">
          <ResultsTable
            groups={result.ortholog_groups}
            speciesLabels={result.venn_data.species_labels}
          />
        </TabsContent>

        <TabsContent value="venn" className="mt-4">
          <VennDiagram vennData={result.venn_data} />
        </TabsContent>
      </Tabs>
    </div>
  );
}
