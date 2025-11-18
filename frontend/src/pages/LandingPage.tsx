import { Link } from 'react-router-dom';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

export function LandingPage() {
  return (
    <div className="container mx-auto max-w-4xl px-4 py-12">
      <div className="mb-12 text-center">
        <h1 className="text-4xl font-bold tracking-tight">Ortholog Finder Tool</h1>
        <p className="mt-3 text-lg text-muted-foreground">
          A bioinformatics tool for finding evolutionarily conserved functional orthologs
          across model organisms.
        </p>
        <p className="mt-1 text-sm text-muted-foreground">
          Based on PhD research by Zoltan Dul (King's College London, 2018)
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Link to="/orthologs" className="group">
          <Card className="h-full transition-shadow hover:shadow-lg">
            <CardHeader>
              <CardTitle className="text-xl group-hover:text-primary">
                Multi-Database Ortholog Search
              </CardTitle>
              <CardDescription>MODE A</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <p className="text-sm text-muted-foreground">
                Find orthologs across species using multiple orthology databases
                with pathway enrichment and conservation filtering.
              </p>
              <ul className="space-y-1 text-sm">
                <li>5 ortholog databases (OrthoMCL, OrthoDB, OMA, InParanoid, legacy)</li>
                <li>KEGG + Reactome pathway enrichment</li>
                <li>STRING v12 PPI networks</li>
                <li>Stringency levels 2-5</li>
                <li>Screen hit filtering (cell-size screens)</li>
              </ul>
              <div className="flex flex-wrap gap-1 pt-2">
                {['10 species', '974K ortholog pairs', '270K pathways'].map((tag) => (
                  <span key={tag} className="rounded bg-secondary px-2 py-0.5 text-xs">
                    {tag}
                  </span>
                ))}
              </div>
            </CardContent>
          </Card>
        </Link>

        <Link to="/go" className="group">
          <Card className="h-full transition-shadow hover:shadow-lg">
            <CardHeader>
              <CardTitle className="text-xl group-hover:text-primary">
                GO Extension Tool
              </CardTitle>
              <CardDescription>MODE B</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <p className="text-sm text-muted-foreground">
                Explore conserved GO annotations across species using eggNOG
                ortholog groups with time series comparison.
              </p>
              <ul className="space-y-1 text-sm">
                <li>85 GO Slim terms</li>
                <li>eggNOG KOG ortholog groups</li>
                <li>H/M ratio + Novel Predictions</li>
                <li>Time series: 2022, 2024, 2026</li>
                <li>7-species Venn diagrams</li>
              </ul>
              <div className="flex flex-wrap gap-1 pt-2">
                {['7 species', '14K KOG results', '2-year intervals'].map((tag) => (
                  <span key={tag} className="rounded bg-secondary px-2 py-0.5 text-xs">
                    {tag}
                  </span>
                ))}
              </div>
            </CardContent>
          </Card>
        </Link>
      </div>
      <div className="mt-8 text-center">
        <p className="text-sm text-muted-foreground">Legacy versions:</p>
        <div className="mt-2 flex justify-center gap-4">
          <Link to="/v1-tool" className="text-sm text-muted-foreground hover:text-primary">
            v1 Ortholog Tool (2015)
          </Link>
          <Link to="/v1-go" className="text-sm text-muted-foreground hover:text-primary">
            v1 GO Tool (2015)
          </Link>
          <Link to="/v2" className="text-sm text-muted-foreground hover:text-primary">
            v2 GO Viewer (2016-2024)
          </Link>
        </div>
      </div>
    </div>
  );
}
