import { useQuery } from '@tanstack/react-query';
import { fetchGoTermInfo } from '@/api/client';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import type { GoTermInfo } from '@/types/go-analysis';

interface Props {
  goTermId: string;
}

export function GoTermInfoPanel({ goTermId }: Props) {
  const { data, isLoading, error } = useQuery<GoTermInfo>({
    queryKey: ['go-term-info', goTermId],
    queryFn: () => fetchGoTermInfo(goTermId),
    enabled: !!goTermId,
    staleTime: 24 * 60 * 60 * 1000, // 24h — GO terms rarely change
  });

  if (!goTermId) return null;
  if (isLoading) return <Card><CardContent className="py-4 text-sm text-muted-foreground">Loading GO term info...</CardContent></Card>;
  if (error || !data) return null;

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm">
          <a
            href={`https://amigo.geneontology.org/amigo/term/${data.go_id}`}
            target="_blank"
            rel="noopener noreferrer"
            className="text-blue-600 hover:underline"
          >
            {data.go_id}
          </a>
          {' — '}
          {data.name}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3 text-xs">
        {/* Definition */}
        {data.definition && (
          <p className="text-muted-foreground">{data.definition}</p>
        )}

        {/* Aspect */}
        <div>
          <Badge variant="outline" className="text-[10px]">
            {data.aspect?.replace(/_/g, ' ')}
          </Badge>
        </div>

        {/* Synonyms */}
        {data.synonyms && data.synonyms.length > 0 && (
          <details className="group">
            <summary className="cursor-pointer font-medium text-muted-foreground hover:text-foreground">
              Synonyms ({data.synonyms.length})
            </summary>
            <ul className="mt-1 space-y-0.5 pl-3">
              {data.synonyms.map((s, i) => (
                <li key={i} className="text-muted-foreground">
                  {s.name}
                  {s.type && (
                    <span className="ml-1 text-[9px] opacity-60">({s.type.replace(/_/g, ' ')})</span>
                  )}
                </li>
              ))}
            </ul>
          </details>
        )}

        {/* Children */}
        {data.children && data.children.length > 0 && (
          <details className="group">
            <summary className="cursor-pointer font-medium text-muted-foreground hover:text-foreground">
              Child terms ({data.children.length})
            </summary>
            <ul className="mt-1 space-y-0.5 pl-3">
              {data.children.map((c) => (
                <li key={c.id}>
                  <a
                    href={`https://amigo.geneontology.org/amigo/term/${c.id}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue-600 hover:underline"
                  >
                    {c.id}
                  </a>
                  {c.name && (
                    <span className="text-muted-foreground">{' — '}{c.name}</span>
                  )}
                  <span className="text-muted-foreground/60">
                    {' — '}{c.relation.replace(/_/g, ' ')}
                  </span>
                </li>
              ))}
            </ul>
          </details>
        )}
      </CardContent>
    </Card>
  );
}
