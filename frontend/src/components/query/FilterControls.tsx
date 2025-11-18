import { useAnalysisStore } from '@/stores/analysis-store';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import { Badge } from '@/components/ui/badge';

const STRINGENCY_LABELS: Record<number, { label: string; description: string }> = {
  2: {
    label: 'Level 2 — All Species',
    description: 'Ortholog groups must contain proteins from ALL selected species',
  },
  3: {
    label: 'Level 3 — Pathway Annotated',
    description: 'Groups must also have known pathway annotations',
  },
  4: {
    label: 'Level 4 — Screen Validated',
    description: 'Groups must include proteins from published genetic screens',
  },
  5: {
    label: 'Level 5 — Conserved Pathways',
    description: 'Pathways must be conserved across ALL selected species',
  },
};

export function FilterControls() {
  const { stringency, setStringency, hitThreshold, setHitThreshold } =
    useAnalysisStore();

  const current = STRINGENCY_LABELS[stringency];

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-base">Analysis Parameters</CardTitle>
      </CardHeader>
      <CardContent className="space-y-5">
        {/* Stringency / Query Level */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <Label className="text-sm">Stringency Level</Label>
            <Badge variant="outline">{stringency}</Badge>
          </div>
          <Slider
            min={2}
            max={5}
            step={1}
            value={[stringency]}
            onValueChange={(val) => setStringency(Array.isArray(val) ? val[0] : val)}
          />
          <div>
            <p className="text-sm font-medium">{current.label}</p>
            <p className="text-xs text-muted-foreground">
              {current.description}
            </p>
          </div>
        </div>

        {/* Hit Threshold */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <Label className="text-sm">Hit Threshold</Label>
            <Badge variant="outline">{hitThreshold}</Badge>
          </div>
          <Slider
            min={1}
            max={10}
            step={1}
            value={[hitThreshold]}
            onValueChange={(val) => setHitThreshold(Array.isArray(val) ? val[0] : val)}
          />
          <p className="text-xs text-muted-foreground">
            Minimum number of species with GO-annotated proteins in each ortholog group
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
