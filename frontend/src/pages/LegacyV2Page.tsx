import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';

export function LegacyV2Page() {
  return (
    <div className="container mx-auto max-w-3xl px-4 py-8">
      <div className="mb-6">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold">Conserved Core GO Tool v2</h1>
          <Badge variant="outline">Legacy</Badge>
        </div>
        <p className="mt-1 text-sm text-muted-foreground">
          Client-side GO Slim viewer with pre-computed data (2016-2024)
        </p>
      </div>

      <div className="space-y-4">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">About this version</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <p>
              A lightweight, client-side tool that visualizes pre-computed GO Slim analysis
              results. No server-side processing needed — all data is loaded from TSV files
              directly in the browser.
            </p>
            <ul className="list-disc space-y-1 pl-5">
              <li><strong>7 species:</strong> same as v1-go</li>
              <li><strong>85 GO Slim terms</strong> with autocomplete search</li>
              <li><strong>2 data snapshots:</strong> January 2022 and February 2024</li>
              <li><strong>KOG group details</strong> with UniProt links</li>
              <li><strong>7-species Venn diagram</strong> (SVG, interactive regions)</li>
              <li><strong>DataTable</strong> with CSV/Excel export</li>
            </ul>
            <p className="text-muted-foreground">
              Technology: JavaScript (jQuery, DataTables, Bootstrap 5). No backend required.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Embedded Tool</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="mb-3 text-sm text-muted-foreground">
              The v2 tool runs entirely in the browser. Click below to open it in a new tab.
              The modernized version with time series comparison is at <a href="/go" className="text-primary hover:underline">/go</a>.
            </p>
            <span>
              <a href="/v2-static/index.php" target="_blank" rel="noopener noreferrer" className="inline-flex h-9 items-center rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground hover:bg-primary/90">
                Open v2 Tool
              </a>
            </span>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Data comparison: v2 vs v3</CardTitle>
          </CardHeader>
          <CardContent>
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left">
                  <th className="pb-2 font-medium">Feature</th>
                  <th className="pb-2 text-right font-medium">v2</th>
                  <th className="pb-2 text-right font-medium">v3</th>
                </tr>
              </thead>
              <tbody className="text-muted-foreground">
                <tr className="border-b"><td className="py-1.5">Data dates</td><td className="py-1.5 text-right">2022, 2024</td><td className="py-1.5 text-right font-medium text-foreground">2022, 2024, 2026*</td></tr>
                <tr className="border-b"><td className="py-1.5">GO terms</td><td className="py-1.5 text-right">85</td><td className="py-1.5 text-right font-medium text-foreground">85 (69 with data)</td></tr>
                <tr className="border-b"><td className="py-1.5">Time series</td><td className="py-1.5 text-right">Manual toggle</td><td className="py-1.5 text-right font-medium text-foreground">Side-by-side comparison</td></tr>
                <tr className="border-b"><td className="py-1.5">Export</td><td className="py-1.5 text-right">CSV/Excel</td><td className="py-1.5 text-right font-medium text-foreground">TSV</td></tr>
                <tr><td className="py-1.5">Data validation</td><td className="py-1.5 text-right">baseline</td><td className="py-1.5 text-right font-medium text-foreground">138/138 files 100%</td></tr>
              </tbody>
            </table>
            <p className="mt-2 text-xs text-muted-foreground">* 2026 data pending QuickGO export</p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
