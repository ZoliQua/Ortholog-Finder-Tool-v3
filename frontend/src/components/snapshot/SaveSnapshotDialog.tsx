import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { createSnapshot } from '@/api/client';
import { useAnalysisStore } from '@/stores/analysis-store';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

export function SaveSnapshotDialog() {
  const [isOpen, setIsOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const queryClient = useQueryClient();

  const { result } = useAnalysisStore();

  const mutation = useMutation({
    mutationFn: createSnapshot,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['snapshots'] });
      setIsOpen(false);
      setTitle('');
      setDescription('');
    },
  });

  if (!result || result.total_groups === 0) return null;

  function handleSave() {
    if (!result || !title.trim()) return;
    mutation.mutate({
      title: title.trim(),
      description: description.trim() || undefined,
      query: result.query,
    });
  }

  if (!isOpen) {
    return (
      <Button variant="outline" size="sm" onClick={() => setIsOpen(true)}>
        Save Snapshot
      </Button>
    );
  }

  return (
    <Card className="border-primary/30">
      <CardHeader className="pb-3">
        <CardTitle className="text-sm">Save Analysis Snapshot</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <div>
          <Label htmlFor="snap-title" className="text-xs">
            Title
          </Label>
          <Input
            id="snap-title"
            placeholder="e.g. Cell size orthologs — 5 species, Level 2"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
        </div>
        <div>
          <Label htmlFor="snap-desc" className="text-xs">
            Description (optional)
          </Label>
          <Input
            id="snap-desc"
            placeholder="Notes about this analysis..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
        </div>
        <div className="flex gap-2">
          <Button
            size="sm"
            disabled={!title.trim() || mutation.isPending}
            onClick={handleSave}
          >
            {mutation.isPending ? 'Saving...' : 'Save'}
          </Button>
          <Button
            size="sm"
            variant="ghost"
            onClick={() => setIsOpen(false)}
          >
            Cancel
          </Button>
        </div>
        {mutation.isError && (
          <p className="text-xs text-destructive">
            Failed to save: {mutation.error.message}
          </p>
        )}
        {mutation.isSuccess && (
          <p className="text-xs text-green-600">Snapshot saved.</p>
        )}
      </CardContent>
    </Card>
  );
}
