import { useQuery } from '@tanstack/react-query';
import { fetchPresets } from '@/api/client';
import { useAnalysisStore } from '@/stores/analysis-store';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { cn } from '@/lib/utils';

export function PresetSelector() {
  const { data: presets, isLoading } = useQuery({
    queryKey: ['presets'],
    queryFn: fetchPresets,
  });

  const {
    presetSlug,
    setPresetSlug,
    setSelectedGoTerms,
    setSelectedOrganisms,
  } = useAnalysisStore();

  function handleSelect(slug: string) {
    if (presetSlug === slug) {
      // Deselect
      setPresetSlug(null);
      setSelectedGoTerms([]);
      return;
    }

    const preset = presets?.find((p) => p.slug === slug);
    if (!preset) return;

    setPresetSlug(slug);
    setSelectedGoTerms(preset.go_terms);
    if (preset.default_organisms?.length) {
      setSelectedOrganisms(preset.default_organisms);
    }
  }

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Research Presets</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">Loading presets...</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-base">Research Presets</CardTitle>
        <p className="text-xs text-muted-foreground">
          Quick-start with curated GO terms for common research areas
        </p>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-2 gap-2">
          {presets?.map((preset) => (
            <button
              key={preset.slug}
              onClick={() => handleSelect(preset.slug)}
              className={cn(
                'rounded-md border p-3 text-left transition-colors',
                presetSlug === preset.slug
                  ? 'border-primary bg-primary/5 ring-1 ring-primary'
                  : 'border-border hover:bg-muted/50'
              )}
            >
              <div className="text-sm font-medium">{preset.name}</div>
              <div className="mt-1 text-xs text-muted-foreground line-clamp-2">
                {preset.description}
              </div>
              <div className="mt-1.5 text-[10px] text-muted-foreground">
                {preset.go_terms.length} GO term{preset.go_terms.length !== 1 ? 's' : ''}
              </div>
            </button>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
