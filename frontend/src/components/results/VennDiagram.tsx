import type { VennData } from '@/types/api';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

interface Props {
  vennData: VennData;
}

export function VennDiagram({ vennData }: Props) {
  const speciesCodes = Object.keys(vennData.species_labels).sort();
  const numSpecies = speciesCodes.length;

  // Sort intersections by count descending
  const sortedIntersections = Object.entries(vennData.intersections)
    .sort(([, a], [, b]) => b - a);

  // For 2-3 species we could render SVG circles, but a tabular view
  // is more informative and works for any number of species.
  // UpSet-style display for 4+ species.

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-base">Species Distribution</CardTitle>
          <span className="text-xs text-muted-foreground">
            {vennData.total_groups} total groups across {numSpecies} species
          </span>
        </div>
      </CardHeader>
      <CardContent>
        <div className="rounded-md border overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b bg-muted/50">
                <th className="px-3 py-2 text-left font-medium">Region</th>
                {speciesCodes.map((code) => (
                  <th key={code} className="px-2 py-2 text-center font-medium">
                    {code.toUpperCase()}
                  </th>
                ))}
                <th className="px-3 py-2 text-right font-medium">Groups</th>
                <th className="px-3 py-2 text-left font-medium w-32">Bar</th>
              </tr>
            </thead>
            <tbody>
              {sortedIntersections.map(([region, count]) => {
                const regionCodes = region.toLowerCase().split(',');
                const maxCount = sortedIntersections[0]?.[1] ?? 1;
                const barWidth = (count / maxCount) * 100;

                return (
                  <tr key={region} className="border-b hover:bg-muted/30">
                    <td className="px-3 py-1.5 font-mono text-xs">
                      {region}
                    </td>
                    {speciesCodes.map((code) => (
                      <td key={code} className="px-2 py-1.5 text-center">
                        {regionCodes.includes(code) ? (
                          <span className="inline-block h-3 w-3 rounded-full bg-primary" />
                        ) : (
                          <span className="inline-block h-3 w-3 rounded-full bg-muted" />
                        )}
                      </td>
                    ))}
                    <td className="px-3 py-1.5 text-right font-mono text-sm font-medium">
                      {count}
                    </td>
                    <td className="px-3 py-1.5">
                      <div className="h-4 w-full rounded bg-muted overflow-hidden">
                        <div
                          className="h-full rounded bg-primary/60"
                          style={{ width: `${barWidth}%` }}
                        />
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
}
