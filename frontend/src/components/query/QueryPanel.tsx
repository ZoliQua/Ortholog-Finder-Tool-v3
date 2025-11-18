import { useMutation } from '@tanstack/react-query';
import { runAnalysis } from '@/api/client';
import { useAnalysisStore } from '@/stores/analysis-store';
import { Button } from '@/components/ui/button';
import { SpeciesSelector } from './SpeciesSelector';
import { PresetSelector } from './PresetSelector';
import { GoTermSelector } from './GoTermSelector';
import { FilterControls } from './FilterControls';
import type { AnalysisRequest } from '@/types/api';

export function QueryPanel() {
  const {
    selectedOrganisms,
    selectedGoTerms,
    presetSlug,
    stringency,
    hitThreshold,
    setResult,
    setLoading,
    setError,
    isLoading,
  } = useAnalysisStore();

  const mutation = useMutation({
    mutationFn: runAnalysis,
    onMutate: () => {
      setLoading(true);
      setError(null);
    },
    onSuccess: (data) => {
      setResult(data);
      setLoading(false);
    },
    onError: (err: Error) => {
      setError(err.message);
      setLoading(false);
    },
  });

  const canSubmit =
    selectedOrganisms.length >= 2 &&
    (selectedGoTerms.length > 0 || presetSlug) &&
    !isLoading;

  function handleSubmit() {
    const request: AnalysisRequest = {
      organism_codes: selectedOrganisms,
      stringency,
      hit_threshold: hitThreshold,
    };

    if (presetSlug) {
      request.preset_slug = presetSlug;
    }
    if (selectedGoTerms.length > 0) {
      request.go_terms = selectedGoTerms;
    }

    mutation.mutate(request);
  }

  return (
    <div className="space-y-4">
      <PresetSelector />
      <GoTermSelector />
      <SpeciesSelector />
      <FilterControls />

      <Button
        size="lg"
        className="w-full"
        disabled={!canSubmit}
        onClick={handleSubmit}
      >
        {isLoading ? (
          <>
            <span className="mr-2 inline-block h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
            Analyzing...
          </>
        ) : (
          'Run Analysis'
        )}
      </Button>

      {!canSubmit && !isLoading && (
        <p className="text-center text-xs text-muted-foreground">
          {selectedOrganisms.length < 2
            ? 'Select at least 2 species'
            : 'Choose a preset or search for GO terms'}
        </p>
      )}
    </div>
  );
}
