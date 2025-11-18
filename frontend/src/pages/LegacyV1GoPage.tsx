import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';

export function LegacyV1GoPage() {
  return (
    <div className="container mx-auto max-w-3xl px-4 py-8">
      <div className="mb-6">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold">GO Extension Tool v1</h1>
          <Badge variant="outline">Legacy</Badge>
        </div>
        <p className="mt-1 text-sm text-muted-foreground">
          Gene Ontology annotation extension via ortholog groups (2015-2025)
        </p>
      </div>

      <div className="space-y-4">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">About this version</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <p>
              The GO Extension Tool extends Gene Ontology annotations with novel functional
              predictions by leveraging orthological relationships between proteins across
              7 model organisms.
            </p>
            <ul className="list-disc space-y-1 pl-5">
              <li><strong>7 species:</strong> A. thaliana, C. elegans, D. melanogaster, D. rerio, H. sapiens, S. cerevisiae, S. pombe</li>
              <li><strong>85 GO Slim terms</strong> covering major biological processes</li>
              <li><strong>eggNOG KOG groups</strong> as ortholog clustering basis</li>
              <li><strong>H/M ratio:</strong> Hit/Member ratio for conservation scoring</li>
              <li><strong>Novel predictions:</strong> avg H/M &gt; 0.79 and total H/M &gt; 0.49</li>
              <li><strong>7-species Venn diagrams</strong> (SVG)</li>
            </ul>
            <p className="text-muted-foreground">
              Technology: PHP 5.x, MySQL, jQuery/DataTables. Data: eggNOG + QuickGO annotations.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Access</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex gap-3">
              <span>
                <a href="http://go.orthologfindertool.com/" target="_blank" rel="noopener noreferrer" className="inline-flex h-9 items-center rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground hover:bg-primary/90">
                  Open go.orthologfindertool.com
                </a>
              </span>
              <span>
                <a href="https://github.com/ZoliQua/GO-Extension-Tool" target="_blank" rel="noopener noreferrer" className="inline-flex h-9 items-center rounded-md border px-4 text-sm font-medium hover:bg-accent">
                  GitHub Repository
                </a>
              </span>
            </div>
            <p className="text-xs text-muted-foreground">
              The modernized GO tool (v3) is available at <a href="/go" className="text-primary hover:underline">/go</a> with
              time series comparison (2022, 2024, 2026).
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
