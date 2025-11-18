import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { fetchSnapshots, deleteSnapshot, fetchSnapshot } from '@/api/client';
import { useAnalysisStore } from '@/stores/analysis-store';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { useNavigate } from 'react-router-dom';
import type { SnapshotListItem } from '@/types/api';

export function SnapshotsPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { setResult } = useAnalysisStore();

  const { data: snapshots, isLoading } = useQuery({
    queryKey: ['snapshots'],
    queryFn: fetchSnapshots,
  });

  const deleteMutation = useMutation({
    mutationFn: deleteSnapshot,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['snapshots'] });
    },
  });

  async function handleLoad(snapshot: SnapshotListItem) {
    const detail = await fetchSnapshot(snapshot.id);
    // Reconstruct an AnalysisResponse from snapshot data
    setResult({
      query: detail.query_parameters,
      total_groups: detail.result_data.total_groups,
      conserved_core_count: detail.result_data.conserved_core_count,
      novel_prediction_count: detail.result_data.novel_prediction_count,
      ortholog_groups: detail.result_data.ortholog_groups,
      venn_data: detail.venn_data ?? {
        intersections: {},
        species_labels: {},
        total_groups: 0,
      },
      statistics: detail.result_data.statistics,
    });
    navigate('/');
  }

  if (isLoading) {
    return (
      <div className="mx-auto max-w-2xl py-8 text-center text-muted-foreground">
        Loading snapshots...
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">Saved Snapshots</h2>
        <Badge variant="secondary">{snapshots?.length ?? 0} snapshots</Badge>
      </div>

      {!snapshots?.length ? (
        <Card>
          <CardContent className="py-8 text-center">
            <p className="text-muted-foreground">
              No snapshots saved yet. Run an analysis and click "Save Snapshot" to
              preserve your results.
            </p>
          </CardContent>
        </Card>
      ) : (
        snapshots.map((snap) => (
          <Card key={snap.id}>
            <CardHeader className="pb-2">
              <div className="flex items-center justify-between">
                <CardTitle className="text-base">{snap.title}</CardTitle>
                <div className="flex items-center gap-2">
                  {snap.is_published && (
                    <Badge className="bg-green-100 text-green-800 text-[10px]">
                      Published
                    </Badge>
                  )}
                  {snap.export_hash && (
                    <Badge variant="outline" className="font-mono text-[10px]">
                      {snap.export_hash}
                    </Badge>
                  )}
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {snap.description && (
                <p className="text-sm text-muted-foreground mb-2">
                  {snap.description}
                </p>
              )}
              <div className="flex items-center gap-2 text-xs text-muted-foreground mb-3">
                <span>
                  {new Date(snap.created_at).toLocaleDateString('en-GB', {
                    year: 'numeric',
                    month: 'short',
                    day: 'numeric',
                  })}
                </span>
                {snap.organism_ids?.length > 0 && (
                  <>
                    <Separator orientation="vertical" className="h-3" />
                    <span>
                      {snap.organism_ids
                        .map((c: string) => c.toUpperCase())
                        .join(', ')}
                    </span>
                  </>
                )}
              </div>
              <div className="flex gap-2">
                <Button size="sm" onClick={() => handleLoad(snap)}>
                  Load Results
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  className="text-destructive hover:bg-destructive/10"
                  onClick={() => {
                    if (confirm('Delete this snapshot?')) {
                      deleteMutation.mutate(snap.id);
                    }
                  }}
                >
                  Delete
                </Button>
              </div>
            </CardContent>
          </Card>
        ))
      )}
    </div>
  );
}
