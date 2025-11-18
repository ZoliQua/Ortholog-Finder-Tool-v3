import type { AnalysisResponse } from '@/types/api';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';


interface Props {
  result: AnalysisResponse;
}

export function ResultsSummary({ result }: Props) {
  const stats = result.statistics as Record<string, unknown>;

  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-xs font-medium text-muted-foreground">
            Ortholog Groups
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{result.total_groups}</div>
          <p className="text-xs text-muted-foreground">
            from {String(stats.initial_group_count ?? '?')} initial
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-xs font-medium text-muted-foreground">
            Conserved Core
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold text-green-600">
            {result.conserved_core_count}
          </div>
          <p className="text-xs text-muted-foreground">
            GO hits in all species
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-xs font-medium text-muted-foreground">
            Novel Predictions
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold text-blue-600">
            {result.novel_prediction_count}
          </div>
          <p className="text-xs text-muted-foreground">
            predicted functional orthologs
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-xs font-medium text-muted-foreground">
            Conserved Pathways
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold text-purple-600">
            {String(stats.conserved_pathways ?? 0)}
          </div>
          <div className="flex items-center gap-1">
            <p className="text-xs text-muted-foreground">
              {String(stats.fully_conserved_pathways ?? 0)} fully conserved
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
