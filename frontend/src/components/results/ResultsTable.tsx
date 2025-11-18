import { useState } from 'react';
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  flexRender,
  type ColumnDef,
  type SortingState,
} from '@tanstack/react-table';
import type { OrthologGroupResult } from '@/types/api';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

interface Props {
  groups: OrthologGroupResult[];
  speciesLabels: Record<string, string>;
}

export function ResultsTable({ groups, speciesLabels }: Props) {
  const [sorting, setSorting] = useState<SortingState>([
    { id: 'conservation_score', desc: true },
  ]);
  const [globalFilter, setGlobalFilter] = useState('');

  const speciesCodes = Object.keys(speciesLabels).sort();

  const columns: ColumnDef<OrthologGroupResult>[] = [
    {
      accessorKey: 'group_id',
      header: 'Group',
      cell: ({ row }) => (
        <span className="font-mono text-xs">{row.original.group_id}</span>
      ),
    },
    {
      accessorKey: 'conservation_score',
      header: 'Score',
      cell: ({ row }) => (
        <span className="font-mono text-sm">
          {row.original.conservation_score.toFixed(2)}
        </span>
      ),
    },
    {
      id: 'status',
      header: 'Status',
      cell: ({ row }) => (
        <div className="flex gap-1">
          {row.original.is_conserved_core && (
            <Badge className="bg-green-100 text-green-800 text-[10px]">
              Core
            </Badge>
          )}
          {row.original.is_novel_prediction && (
            <Badge className="bg-blue-100 text-blue-800 text-[10px]">
              Novel
            </Badge>
          )}
        </div>
      ),
    },
    {
      accessorKey: 'source',
      header: 'Source',
      cell: ({ row }) => (
        <span className="text-[10px] text-muted-foreground">{row.original.source}</span>
      ),
    },
    // Species columns
    ...speciesCodes.map(
      (code): ColumnDef<OrthologGroupResult> => ({
        id: `sp_${code}`,
        header: code.toUpperCase(),
        cell: ({ row }) => {
          const proteins = row.original.proteins[code];
          if (!proteins?.length) {
            return <span className="text-muted-foreground">&mdash;</span>;
          }
          return (
            <div className="space-y-0.5">
              {proteins.slice(0, 3).map((acc) => (
                <a
                  key={acc}
                  href={`https://www.uniprot.org/uniprotkb/${acc}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="block text-xs font-mono text-blue-600 hover:underline"
                >
                  {acc}
                </a>
              ))}
              {proteins.length > 3 && (
                <span className="text-[10px] text-muted-foreground">
                  +{proteins.length - 3} more
                </span>
              )}
            </div>
          );
        },
      })
    ),
    {
      id: 'pathways',
      header: 'Pathways',
      cell: ({ row }) => {
        const pw = row.original.pathway_annotations;
        if (!pw) return <span className="text-muted-foreground">&mdash;</span>;
        const total = Object.values(pw).reduce((sum, v) => sum + v.length, 0);
        return <span className="text-xs">{total}</span>;
      },
    },
  ];

  const table = useReactTable({
    data: groups,
    columns,
    state: { sorting, globalFilter },
    onSortingChange: setSorting,
    onGlobalFilterChange: setGlobalFilter,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    initialState: { pagination: { pageSize: 25 } },
  });

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <Input
          placeholder="Filter groups..."
          value={globalFilter}
          onChange={(e) => setGlobalFilter(e.target.value)}
          className="max-w-xs"
        />
        <p className="text-sm text-muted-foreground">
          {table.getFilteredRowModel().rows.length} groups
        </p>
      </div>

      <div className="rounded-md border overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            {table.getHeaderGroups().map((headerGroup) => (
              <tr key={headerGroup.id} className="border-b bg-muted/50">
                {headerGroup.headers.map((header) => (
                  <th
                    key={header.id}
                    className="px-3 py-2 text-left font-medium cursor-pointer select-none hover:bg-muted"
                    onClick={header.column.getToggleSortingHandler()}
                  >
                    {flexRender(
                      header.column.columnDef.header,
                      header.getContext()
                    )}
                    {header.column.getIsSorted() === 'asc'
                      ? ' \u2191'
                      : header.column.getIsSorted() === 'desc'
                        ? ' \u2193'
                        : ''}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr key={row.id} className="border-b hover:bg-muted/30">
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id} className="px-3 py-2">
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between">
        <p className="text-xs text-muted-foreground">
          Page {table.getState().pagination.pageIndex + 1} of{' '}
          {table.getPageCount()}
        </p>
        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => table.previousPage()}
            disabled={!table.getCanPreviousPage()}
          >
            Previous
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => table.nextPage()}
            disabled={!table.getCanNextPage()}
          >
            Next
          </Button>
        </div>
      </div>
    </div>
  );
}
