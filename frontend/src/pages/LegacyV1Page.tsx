import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';

export function LegacyV1Page() {
  return (
    <div className="container mx-auto max-w-3xl px-4 py-8">
      <div className="mb-6">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold">Ortholog Finder Tool v1</h1>
          <Badge variant="outline">Legacy</Badge>
        </div>
        <p className="mt-1 text-sm text-muted-foreground">
          Multi-database ortholog search tool (2015-2025)
        </p>
      </div>

      <div className="space-y-4">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">About this version</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <p>
              The original Ortholog Finder Tool, published as part of the PhD thesis
              "A system level approach to identify novel cell size regulators"
              (Zoltan Dul, King's College London, 2018).
            </p>
            <ul className="list-disc space-y-1 pl-5">
              <li><strong>5 species:</strong> A. thaliana, D. melanogaster, H. sapiens, S. cerevisiae, S. pombe</li>
              <li><strong>6 ortholog databases:</strong> HomoloGene, InParanoid v8, OrthoMCL v5, eggNOG v4.5, BioMart, BioGRID/IntAct/COG</li>
              <li><strong>Pathway enrichment:</strong> KEGG + Reactome (2014)</li>
              <li><strong>Screen hits:</strong> Jorgensen, Moretto, Hayles, Graml cell-size screens</li>
              <li><strong>Query levels:</strong> 5 stringency levels (ortholog → conserved pathways)</li>
            </ul>
            <p className="text-muted-foreground">
              Technology: PHP 5.x, MySQL, jQuery/DataTables. Data vintage: 2014-2015.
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
                <a href="http://www.orthologfindertool.com/" target="_blank" rel="noopener noreferrer" className="inline-flex h-9 items-center rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground hover:bg-primary/90">
                  Open orthologfindertool.com
                </a>
              </span>
              <span>
                <a href="https://github.com/ZoliQua/Ortholog-Finder" target="_blank" rel="noopener noreferrer" className="inline-flex h-9 items-center rounded-md border px-4 text-sm font-medium hover:bg-accent">
                  GitHub Repository
                </a>
              </span>
            </div>
            <p className="text-xs text-muted-foreground">
              The legacy tool is hosted separately and requires a PHP server.
              The modernized version (v3) is available at <a href="/orthologs" className="text-primary hover:underline">/orthologs</a>.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Data comparison: v1 vs v3</CardTitle>
          </CardHeader>
          <CardContent>
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left">
                  <th className="pb-2 font-medium">Metric</th>
                  <th className="pb-2 text-right font-medium">v1 (2015)</th>
                  <th className="pb-2 text-right font-medium">v3 (2026)</th>
                </tr>
              </thead>
              <tbody className="text-muted-foreground">
                <tr className="border-b"><td className="py-1.5">Species</td><td className="py-1.5 text-right">5</td><td className="py-1.5 text-right font-medium text-foreground">10</td></tr>
                <tr className="border-b"><td className="py-1.5">Ortholog databases</td><td className="py-1.5 text-right">6</td><td className="py-1.5 text-right font-medium text-foreground">5 (refreshed)</td></tr>
                <tr className="border-b"><td className="py-1.5">Ortholog pairs</td><td className="py-1.5 text-right">71K</td><td className="py-1.5 text-right font-medium text-foreground">974K</td></tr>
                <tr className="border-b"><td className="py-1.5">GO annotations</td><td className="py-1.5 text-right">N/A</td><td className="py-1.5 text-right font-medium text-foreground">1.5M</td></tr>
                <tr className="border-b"><td className="py-1.5">PPI interactions</td><td className="py-1.5 text-right">STRING v9.1</td><td className="py-1.5 text-right font-medium text-foreground">STRING v12</td></tr>
                <tr><td className="py-1.5">Legacy pair coverage</td><td className="py-1.5 text-right">baseline</td><td className="py-1.5 text-right font-medium text-foreground">100%</td></tr>
              </tbody>
            </table>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
