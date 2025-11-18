import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Separator } from '@/components/ui/separator';

export function AboutPage() {
  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>About the Ortholog Finder Tool</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4 text-sm">
          <p>
            The Ortholog Finder Tool identifies evolutionarily conserved
            functional orthologs across model organisms. Originally developed as
            part of a PhD thesis at King's College London (2018), this tool helps
            researchers discover conserved biological mechanisms.
          </p>

          <Separator />

          <div>
            <h3 className="font-medium mb-2">How it works</h3>
            <ol className="list-decimal list-inside space-y-1 text-muted-foreground">
              <li>Select model organisms for comparison (2-10 species)</li>
              <li>Choose a biological function via GO terms or research presets</li>
              <li>Set stringency level to control filter strictness</li>
              <li>The pipeline resolves GO annotations, builds ortholog groups, and applies conservation filters</li>
              <li>Results show conserved core groups and novel predictions</li>
            </ol>
          </div>

          <Separator />

          <div>
            <h3 className="font-medium mb-2">Query Levels</h3>
            <ul className="space-y-1 text-muted-foreground">
              <li><strong>Level 2:</strong> Orthologs must exist in ALL selected species</li>
              <li><strong>Level 3:</strong> Must have pathway annotations</li>
              <li><strong>Level 4:</strong> Must appear in published genetic screens</li>
              <li><strong>Level 5:</strong> Pathways must be conserved across ALL species</li>
            </ul>
          </div>

          <Separator />

          <div className="text-muted-foreground">
            <p>
              <strong>Reference:</strong> Dul, Z. (2018).{' '}
              <em>A system level approach to identify novel cell size regulators.</em>{' '}
              PhD thesis, King's College London.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
