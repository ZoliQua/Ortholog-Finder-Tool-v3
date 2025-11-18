import { useState, useEffect, useRef } from 'react';
import { useQuery } from '@tanstack/react-query';
import { searchGoTerms } from '@/api/client';
import { useAnalysisStore } from '@/stores/analysis-store';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';

export function GoTermSelector() {
  const [searchQuery, setSearchQuery] = useState('');
  const [showDropdown, setShowDropdown] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  const { selectedGoTerms, addGoTerm, removeGoTerm } = useAnalysisStore();

  const { data: searchResults, isFetching } = useQuery({
    queryKey: ['go-search', searchQuery],
    queryFn: () => searchGoTerms(searchQuery),
    enabled: searchQuery.length >= 2,
    placeholderData: (prev) => prev,
  });

  // Close dropdown on outside click
  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setShowDropdown(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  function handleSelect(goId: string) {
    addGoTerm(goId);
    setSearchQuery('');
    setShowDropdown(false);
  }

  return (
    <Card className="overflow-visible">
      <CardHeader className="pb-3">
        <CardTitle className="text-base">GO Terms</CardTitle>
        <p className="text-xs text-muted-foreground">
          Search Gene Ontology terms by name or ID, or use a preset above
        </p>
      </CardHeader>
      <CardContent>
        {/* Selected terms */}
        {selectedGoTerms.length > 0 && (
          <div className="mb-3 flex flex-wrap gap-1.5">
            {selectedGoTerms.map((term) => (
              <Badge
                key={term}
                variant="secondary"
                className="cursor-pointer hover:bg-destructive/20"
                onClick={() => removeGoTerm(term)}
              >
                {term}
                <span className="ml-1 text-muted-foreground">&times;</span>
              </Badge>
            ))}
          </div>
        )}

        {/* Search input */}
        <div className="relative" ref={dropdownRef}>
          <Input
            placeholder="Search GO terms (e.g. 'autophagy' or 'GO:0006914')..."
            value={searchQuery}
            onChange={(e) => {
              setSearchQuery(e.target.value);
              setShowDropdown(true);
            }}
            onFocus={() => {
              if (searchQuery.length >= 2) setShowDropdown(true);
            }}
          />

          {/* Dropdown results */}
          {showDropdown && searchQuery.length >= 2 && (
            <div className="absolute z-50 mt-1 w-full rounded-md border bg-popover shadow-lg max-h-60 overflow-y-auto">
              {isFetching && !searchResults?.length ? (
                <div className="p-3 text-sm text-muted-foreground">
                  Searching...
                </div>
              ) : searchResults?.length ? (
                searchResults.map((term) => {
                  const isSelected = selectedGoTerms.includes(term.go_id);
                  return (
                    <button
                      key={term.go_id}
                      className="flex w-full items-center gap-2 px-3 py-2 text-left text-sm hover:bg-muted/50 disabled:opacity-50"
                      onClick={() => handleSelect(term.go_id)}
                      disabled={isSelected}
                    >
                      <span className="shrink-0 font-mono text-xs text-muted-foreground">
                        {term.go_id}
                      </span>
                      <span className="truncate">{term.name}</span>
                      <span className="ml-auto shrink-0 text-[10px] text-muted-foreground">
                        {term.aspect}
                      </span>
                    </button>
                  );
                })
              ) : (
                <div className="p-3 text-sm text-muted-foreground">
                  No results found
                </div>
              )}
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
