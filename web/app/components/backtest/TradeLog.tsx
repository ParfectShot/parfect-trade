import { useMemo, useState } from 'react'
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  getPaginationRowModel,
  flexRender,
  createColumnHelper,
  type SortingState,
} from '@tanstack/react-table'
import type { TradeResponse } from '~/lib/types'
import { formatINRPrecise, formatPct, pnlColor } from '~/lib/format'
import clsx from 'clsx'

const columnHelper = createColumnHelper<TradeResponse>()

const columns = [
  columnHelper.accessor('entry_date', {
    header: 'Entry',
    cell: (info) => info.getValue(),
  }),
  columnHelper.accessor('exit_date', {
    header: 'Exit',
    cell: (info) => info.getValue() ?? '—',
  }),
  columnHelper.accessor('entry_price', {
    header: 'Buy @',
    cell: (info) => (
      <span className="font-mono">{formatINRPrecise(info.getValue())}</span>
    ),
  }),
  columnHelper.accessor('exit_price', {
    header: 'Sell @',
    cell: (info) => {
      const val = info.getValue()
      return val ? (
        <span className="font-mono">{formatINRPrecise(val)}</span>
      ) : (
        '—'
      )
    },
  }),
  columnHelper.accessor('pnl_pct', {
    header: 'P&L%',
    cell: (info) => {
      const val = info.getValue()
      return (
        <span className={clsx('font-mono font-medium', pnlColor(val))}>
          {formatPct(val)}
        </span>
      )
    },
  }),
  columnHelper.accessor('holding_days', {
    header: 'Days',
    cell: (info) => (
      <span className="font-mono">{info.getValue()}d</span>
    ),
  }),
]

interface TradeLogProps {
  trades: TradeResponse[]
}

export function TradeLog({ trades }: TradeLogProps) {
  const [sorting, setSorting] = useState<SortingState>([])

  const table = useReactTable({
    data: trades,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    initialState: { pagination: { pageSize: 20 } },
  })

  return (
    <div className="rounded-lg border border-border overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-surface sticky top-0">
            {table.getHeaderGroups().map((headerGroup) => (
              <tr key={headerGroup.id}>
                {headerGroup.headers.map((header) => (
                  <th
                    key={header.id}
                    onClick={header.column.getToggleSortingHandler()}
                    className={clsx(
                      'px-4 py-2.5 text-left text-xs font-medium uppercase tracking-wider text-text-muted border-b border-border',
                      header.column.getCanSort() && 'cursor-pointer select-none hover:text-text',
                    )}
                  >
                    <div className="flex items-center gap-1">
                      {flexRender(header.column.columnDef.header, header.getContext())}
                      {{ asc: ' ↑', desc: ' ↓' }[
                        header.column.getIsSorted() as string
                      ] ?? ''}
                    </div>
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr
                key={row.id}
                className="border-b border-border/50 hover:bg-surface/50 transition-colors"
              >
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id} className="px-4 py-2">
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {table.getPageCount() > 1 && (
        <div className="flex items-center justify-between px-4 py-2 border-t border-border bg-surface/50">
          <span className="text-xs text-text-muted">
            Page {table.getState().pagination.pageIndex + 1} of{' '}
            {table.getPageCount()} ({trades.length} trades)
          </span>
          <div className="flex gap-1">
            <button
              onClick={() => table.previousPage()}
              disabled={!table.getCanPreviousPage()}
              className="px-2.5 py-1 text-xs rounded border border-border hover:bg-surface disabled:opacity-30 disabled:cursor-not-allowed"
            >
              Prev
            </button>
            <button
              onClick={() => table.nextPage()}
              disabled={!table.getCanNextPage()}
              className="px-2.5 py-1 text-xs rounded border border-border hover:bg-surface disabled:opacity-30 disabled:cursor-not-allowed"
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
