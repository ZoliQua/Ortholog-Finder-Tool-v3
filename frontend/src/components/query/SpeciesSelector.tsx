import { useQuery } from '@tanstack/react-query';
import { fetchOrganisms } from '@/api/client';
import { useAnalysisStore } from '@/stores/analysis-store';
import { Checkbox } from '@/components/ui/checkbox';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { cn } from '@/lib/utils';

export function SpeciesSelector() {
  const { data: organisms, isLoading, error } = useQuery({
    queryKey: ['organisms'],
    queryFn: fetchOrganisms,
  });

  const { selectedOrganisms, toggleOrganism } = useAnalysisStore();

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Select Species</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">Loading organisms...</p>
        </CardContent>
      </Card>
    );
  }

  if (error) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Select Species</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-destructive">Failed to load organisms: {String(error)}</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="overflow-visible">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-base">Select Species</CardTitle>
          <Badge variant="secondary">
            {selectedOrganisms.length} selected
          </Badge>
        </div>
        <p className="text-xs text-muted-foreground">
          Select 2-10 model organisms for ortholog comparison
        </p>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-2 gap-3">
          {organisms?.map((org) => {
            const isSelected = selectedOrganisms.includes(org.code);
            return (
              <div
                key={org.code}
                className={cn(
                  'flex items-center gap-3 rounded-md border p-3 cursor-pointer transition-colors',
                  isSelected
                    ? 'border-primary bg-primary/5'
                    : 'border-border hover:bg-muted/50'
                )}
                onClick={() => toggleOrganism(org.code)}
              >
                <Checkbox
                  id={`org-${org.code}`}
                  checked={isSelected}
                  onCheckedChange={() => toggleOrganism(org.code)}
                />
                <div className="flex-1 min-w-0">
                  <Label
                    htmlFor={`org-${org.code}`}
                    className="cursor-pointer text-sm font-medium leading-none"
                  >
                    <span className="italic">{org.name_short}</span>
                  </Label>
                  <p className="mt-0.5 text-xs text-muted-foreground truncate">
                    {org.code_upper} &middot; {org.name_full}
                  </p>
                </div>
                {org.is_original ? (
                  <Badge variant="outline" className="text-[10px] shrink-0">
                    Original
                  </Badge>
                ) : (
                  <Badge variant="secondary" className="text-[10px] shrink-0">
                    New
                  </Badge>
                )}
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}
