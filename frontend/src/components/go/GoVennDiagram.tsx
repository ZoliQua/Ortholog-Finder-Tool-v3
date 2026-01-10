import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { fetchVennData } from '@/api/client';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import type { VennOverlaps } from '@/types/go-analysis';
import vennPaths from './venn-paths.json';

// Extracted from ortholog_venn_7eb.svg — 127 count positions + 7 name positions
const VENN_COUNTS = [{"combo":"A","x":648.5,"y":112,"fontSize":36},{"combo":"B","x":347,"y":134.4,"fontSize":36},{"combo":"C","x":170.7,"y":359.1,"fontSize":36},{"combo":"D","x":268.5,"y":690.7,"fontSize":36},{"combo":"E","x":542.8,"y":795.8,"fontSize":36},{"combo":"F","x":812.3,"y":646.4,"fontSize":36},{"combo":"G","x":857.7,"y":343.7,"fontSize":36},{"combo":"AB","x":418.3,"y":125.6,"fontSize":12},{"combo":"AC","x":497.6,"y":164.7,"fontSize":12},{"combo":"AD","x":574.1,"y":127.6,"fontSize":12},{"combo":"AE","x":602,"y":727.5,"fontSize":12},{"combo":"AF","x":788.6,"y":477.6,"fontSize":12},{"combo":"AG","x":689.9,"y":169.7,"fontSize":12},{"combo":"BC","x":211.3,"y":310.1,"fontSize":12},{"combo":"BD","x":299,"y":270.1,"fontSize":10},{"combo":"BE","x":311.7,"y":191.7,"fontSize":12},{"combo":"BF","x":807,"y":556.2,"fontSize":12},{"combo":"BG","x":723.2,"y":254.2,"fontSize":10},{"combo":"CD","x":252.3,"y":594.4,"fontSize":12},{"combo":"CE","x":258.3,"y":505.3,"fontSize":10},{"combo":"CF","x":211.7,"y":433,"fontSize":12},{"combo":"CG","x":794.6,"y":295.7,"fontSize":12},{"combo":"DE","x":477.5,"y":741.8,"fontSize":12},{"combo":"DF","x":419.1,"y":671.6,"fontSize":10},{"combo":"DG","x":334.3,"y":661,"fontSize":10},{"combo":"EF","x":744.7,"y":660,"fontSize":12},{"combo":"EG","x":650.1,"y":663,"fontSize":10},{"combo":"FG","x":837.8,"y":402.2,"fontSize":12},{"combo":"ABC","x":453.2,"y":146.8,"fontSize":12},{"combo":"ABD","x":448.5,"y":99.1,"fontSize":10},{"combo":"ABE","x":390.8,"y":195,"fontSize":10},{"combo":"ABF","x":805.1,"y":503.2,"fontSize":10},{"combo":"ABG","x":705.7,"y":213.5,"fontSize":10},{"combo":"ACD","x":513,"y":139.8,"fontSize":12},{"combo":"ACE","x":503.7,"y":199.5,"fontSize":10},{"combo":"ACF","x":751.5,"y":472,"fontSize":10},{"combo":"ACG","x":737,"y":176.6,"fontSize":10},{"combo":"ADE","x":528.1,"y":694.2,"fontSize":10},{"combo":"ADF","x":425.8,"y":639,"fontSize":10},{"combo":"ADG","x":619.4,"y":186.5,"fontSize":12},{"combo":"AEF","x":727.4,"y":700.8,"fontSize":10},{"combo":"AEG","x":632.9,"y":685.6,"fontSize":10},{"combo":"AFG","x":808.1,"y":434,"fontSize":10},{"combo":"BCD","x":254.8,"y":291.9,"fontSize":10},{"combo":"BCE","x":209.7,"y":269.1,"fontSize":10},{"combo":"BCF","x":255.6,"y":376.3,"fontSize":10},{"combo":"BCG","x":731.7,"y":295.3,"fontSize":12},{"combo":"BDE","x":299.9,"y":242.5,"fontSize":10},{"combo":"BDF","x":321.7,"y":288.3,"fontSize":10},{"combo":"BDG","x":695.2,"y":279.3,"fontSize":10},{"combo":"BEF","x":736.9,"y":596.9,"fontSize":10},{"combo":"BEG","x":628.2,"y":638.4,"fontSize":10},{"combo":"BFG","x":861.8,"y":443.3,"fontSize":10},{"combo":"CDE","x":250.8,"y":549.2,"fontSize":10},{"combo":"CDF","x":211.9,"y":571.1,"fontSize":10},{"combo":"CDG","x":316.7,"y":602,"fontSize":10},{"combo":"CEF","x":245.7,"y":475.6,"fontSize":10},{"combo":"CEG","x":290.3,"y":489.9,"fontSize":10},{"combo":"CFG","x":771.8,"y":358.5,"fontSize":10},{"combo":"DEF","x":446,"y":707.9,"fontSize":10},{"combo":"DEG","x":435.7,"y":751.1,"fontSize":10},{"combo":"DFG","x":382,"y":632.3,"fontSize":10},{"combo":"EFG","x":695.2,"y":663,"fontSize":10},{"combo":"ABCD","x":456.6,"y":115.5,"fontSize":10},{"combo":"ABCE","x":443,"y":199.5,"fontSize":10},{"combo":"ABCF","x":733.7,"y":495,"fontSize":10},{"combo":"ABCG","x":730.6,"y":195,"fontSize":10},{"combo":"ABDE","x":385,"y":256.2,"fontSize":10},{"combo":"ABDF","x":349.8,"y":301.9,"fontSize":10},{"combo":"ABDG","x":649.8,"y":236.3,"fontSize":10},{"combo":"ABEF","x":711.7,"y":531.2,"fontSize":10},{"combo":"ABEG","x":595.9,"y":637.4,"fontSize":10},{"combo":"ABFG","x":836.9,"y":453.6,"fontSize":10},{"combo":"ACDE","x":532.3,"y":209.1,"fontSize":10},{"combo":"ACDF","x":431.6,"y":614,"fontSize":10},{"combo":"ACDG","x":568,"y":218.6,"fontSize":10},{"combo":"ACEF","x":719,"y":471,"fontSize":10},{"combo":"ACEG","x":507.3,"y":227,"fontSize":10},{"combo":"ACFG","x":752.1,"y":405.6,"fontSize":10},{"combo":"ADEF","x":481.9,"y":659.1,"fontSize":10},{"combo":"ADEG","x":552.8,"y":639.4,"fontSize":10},{"combo":"ADFG","x":403.5,"y":621,"fontSize":10},{"combo":"AEFG","x":702.8,"y":691.7,"fontSize":10},{"combo":"BCDE","x":233.9,"y":270.1,"fontSize":10},{"combo":"BCDF","x":293.4,"y":340.5,"fontSize":10},{"combo":"BCDG","x":700.9,"y":305.9,"fontSize":10},{"combo":"BCEF","x":299.7,"y":419,"fontSize":10},{"combo":"BCEG","x":314.3,"y":475.6,"fontSize":10},{"combo":"BCFG","x":717.6,"y":341.5,"fontSize":10},{"combo":"BDEF","x":346.9,"y":275.2,"fontSize":10},{"combo":"BDEG","x":607.9,"y":615,"fontSize":10},{"combo":"BDFG","x":674.8,"y":295.3,"fontSize":10},{"combo":"BEFG","x":677.4,"y":606,"fontSize":10},{"combo":"CDEF","x":216.5,"y":551.2,"fontSize":10},{"combo":"CDEG","x":306.1,"y":545.9,"fontSize":10},{"combo":"CDFG","x":372.4,"y":592.4,"fontSize":10},{"combo":"CEFG","x":290.6,"y":460.5,"fontSize":10},{"combo":"DEFG","x":426.4,"y":729.5,"fontSize":10},{"combo":"ABCDE","x":424.4,"y":264.2,"fontSize":10},{"combo":"ABCDF","x":338.4,"y":329.4,"fontSize":10},{"combo":"ABCDG","x":589.4,"y":260.5,"fontSize":10},{"combo":"ABCEF","x":702.2,"y":500.2,"fontSize":10},{"combo":"ABCEG","x":476.1,"y":240.5,"fontSize":10},{"combo":"ABCFG","x":693.9,"y":385.5,"fontSize":10},{"combo":"ABDEF","x":368,"y":284.4,"fontSize":10},{"combo":"ABDEG","x":572.1,"y":620,"fontSize":10},{"combo":"ABDFG","x":640,"y":279.3,"fontSize":10},{"combo":"ABEFG","x":664.9,"y":539.1,"fontSize":10},{"combo":"ACDEF","x":459.4,"y":617.6,"fontSize":10},{"combo":"ACDEG","x":537.3,"y":231,"fontSize":10},{"combo":"ACDFG","x":405.5,"y":597.9,"fontSize":10},{"combo":"ACEFG","x":715.7,"y":447.4,"fontSize":10},{"combo":"ADEFG","x":513.3,"y":611.7,"fontSize":10},{"combo":"BCDEF","x":342.3,"y":385.2,"fontSize":10},{"combo":"BCDEG","x":327.6,"y":498.6,"fontSize":10},{"combo":"BCDFG","x":684.5,"y":323.8,"fontSize":10},{"combo":"BCEFG","x":308.7,"y":444.4,"fontSize":10},{"combo":"BDEFG","x":623.2,"y":594.4,"fontSize":10},{"combo":"CDEFG","x":372.5,"y":533.3,"fontSize":10},{"combo":"ABCDEF","x":396.5,"y":323.8,"fontSize":12},{"combo":"ABCDEG","x":518.5,"y":284.4,"fontSize":12},{"combo":"ABCDFG","x":626.5,"y":340.5,"fontSize":12},{"combo":"ABCEFG","x":652.4,"y":467.2,"fontSize":12},{"combo":"ABDEFG","x":567.2,"y":565.4,"fontSize":12},{"combo":"ACDEFG","x":423.5,"y":559.2,"fontSize":12},{"combo":"BCDEFG","x":357,"y":453.6,"fontSize":12},{"combo":"ABCDEFG","x":454.9,"y":442.3,"fontSize":36}] as const;

const VENN_NAMES = [
  { letter: 'A', x: 682.1, y: 54.5, fontSize: 24, label: 'A. thaliana' },
  { letter: 'B', x: 216.3, y: 78.2, fontSize: 24, label: 'C. elegans' },
  { letter: 'C', x: 48.9, y: 266.1, fontSize: 21, label: 'D. melanogaster' },
  { letter: 'D', x: 114.7, y: 751.1, fontSize: 24, label: 'D. rerio' },
  { letter: 'E', x: 662.3, y: 829.1, fontSize: 24, label: 'H. sapiens' },
  { letter: 'F', x: 821.5, y: 716.4, fontSize: 24, label: 'S. cerevisiae' },
  { letter: 'G', x: 803.7, y: 154.7, fontSize: 24, label: 'S. pombe' },
] as const;

const VENN_SUM_POSITIONS = [
  { letter: 'A', x: 722.2, y: 78.2 },
  { letter: 'B', x: 240.1, y: 99.1 },
  { letter: 'C', x: 100.6, y: 293.3 },
  { letter: 'D', x: 140.5, y: 776.2 },
  { letter: 'E', x: 730.1, y: 795.8 },
  { letter: 'F', x: 860.5, y: 736.8 },
  { letter: 'G', x: 840.9, y: 176.6 },
] as const;

interface Props {
  goTermId: string;
  dataDate: string;
  mode?: 'hit' | 'total';
  onRegionClick?: (combo: string, kogGroups: string[]) => void;
}

export function GoVennDiagram({ goTermId, dataDate, mode = 'hit', onRegionClick }: Props) {
  const [hoveredCombo, setHoveredCombo] = useState<string | null>(null);

  const { data: vennData, isLoading } = useQuery<VennOverlaps>({
    queryKey: ['go-venn', goTermId, dataDate, mode],
    queryFn: () => fetchVennData(goTermId, dataDate, mode),
    enabled: !!goTermId && !!dataDate,
  });

  const overlaps = vennData?.overlaps ?? {};
  const kogMapping = vennData?.kog_mapping ?? {};
  const speciesSums = vennData?.species_sums ?? {};

  const handleCountClick = (combo: string) => {
    const kogs = kogMapping[combo] ?? [];
    onRegionClick?.(combo, kogs);
  };

  if (isLoading) {
    return (
      <Card>
        <CardContent className="py-8 text-center text-muted-foreground">Loading Venn diagram...</CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardTitle className="text-base">7-Species Venn Diagram</CardTitle>
          <span className="text-xs text-muted-foreground">
            {vennData?.total_groups ?? 0} groups — {mode === 'hit' ? 'Hit proteins' : 'Total proteins'}
          </span>
        </div>
      </CardHeader>
      <CardContent>
        <svg viewBox="40 0 930 850" className="w-full max-w-2xl mx-auto" style={{ maxHeight: '600px' }}>
          {/* Area shapes */}
          {Object.entries(vennPaths).map(([letter, data]) => (
            <g key={letter}>
              <path
                d={(data as { d: string }).d}
                fill={(data as { fill: string }).fill}
                opacity={0.2}
                stroke="#000"
                strokeWidth={3}
                strokeMiterlimit={10}
              />
            </g>
          ))}

          {/* Species name labels */}
          {VENN_NAMES.map((n) => (
            <text
              key={n.letter}
              x={n.x}
              y={n.y}
              fill="#262262"
              fontFamily="Tahoma, sans-serif"
              fontSize={`${n.fontSize}px`}
              fontStyle="italic"
            >
              {n.label}
            </text>
          ))}

          {/* Species sum counts */}
          {VENN_SUM_POSITIONS.map((s) => (
            <text
              key={s.letter}
              x={s.x}
              y={s.y}
              fill="#262262"
              fontFamily="Tahoma, sans-serif"
              fontSize="22px"
              fontWeight="bold"
              className="cursor-pointer"
              onClick={() => {
                // Collect all KOG groups for this species
                const kogs: string[] = [];
                Object.entries(kogMapping).forEach(([combo, groups]) => {
                  if (combo.includes(s.letter)) kogs.push(...groups);
                });
                onRegionClick?.(s.letter, kogs);
              }}
            >
              {speciesSums[s.letter] ?? 0}
            </text>
          ))}

          {/* Count elements (127 regions) */}
          {VENN_COUNTS.map((c) => {
            const count = overlaps[c.combo] ?? 0;
            if (count === 0 && c.combo.length > 1) return null; // Hide zero multi-species regions
            const isCenter = c.combo === 'ABCDEFG';
            const isHovered = hoveredCombo === c.combo;

            return (
              <text
                key={c.combo}
                x={c.x}
                y={c.y}
                fill={isCenter ? '#FFFFFF' : isHovered ? '#E53E3E' : '#262262'}
                fontFamily="Tahoma, sans-serif"
                fontSize={`${c.fontSize}px`}
                stroke={isHovered ? '#E53E3E' : '#000'}
                strokeWidth={isHovered ? 1 : 0.5}
                strokeMiterlimit={10}
                className="cursor-pointer select-none"
                onMouseEnter={() => setHoveredCombo(c.combo)}
                onMouseLeave={() => setHoveredCombo(null)}
                onClick={() => handleCountClick(c.combo)}
              >
                {count}
              </text>
            );
          })}
        </svg>

        {/* Hover tooltip */}
        {hoveredCombo && (
          <div className="mt-2 text-center text-sm">
            <span className="font-mono font-medium">{hoveredCombo}</span>
            {' — '}
            {hoveredCombo.split('').map((l) => {
              const name = VENN_NAMES.find((n) => n.letter === l);
              return name?.label ?? l;
            }).join(', ')}
            {' — '}
            <span className="font-medium">{overlaps[hoveredCombo] ?? 0} groups</span>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
