import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  flexRender,
  createColumnHelper,
  type SortingState,
} from '@tanstack/react-table'
import { useState, useMemo } from 'react'
import type { BacktestResponse } from '~/lib/types'
import { formatPct, formatNumber, pnlColor } from '~/lib/format'
import clsx from 'clsx'

interface CompareTableProps {
  results: BacktestResponse[]
}

interface CompareRow {
  strategy_name: string
  total_return_pct: number
  cagr_pct: number
  sharpe_ratio: number
  max_drawdown_pct: number
  profit_factor: number
  total_trades: number
  win_rate: number
}

const col = createColumnHelper<CompareRow>()

function bestInColumn(rows: CompareRow[], key: keyof CompareRow, mode: 'max' | 'min'): number {
  const values = rows.map((r) => r[key] as number)
  return mode === 'max' ? Math.max(...values) : Math.min(...values)
}

function worstInColumn(rows: CompareRow[], key: keyof CompareRow, mode: 'max' | 'min'): number {
  const values = rows.map((r) => r[key] as number)
  return mode === 'min' ? Math.max(...values) : Math.min(...values)
}

export function CompareTable({ results }: CompareTableProps) {
  const [sorting, setSorting] = useState<SortingState>([])

  const rows: CompareRow[] = useMemo(
    () =>
      results.map((r) => ({
        strategy_name: r.strategy_name,
        total_return_pct: r.total_return_pct,
        cagr_pct: r.cagr_pct,
        sharpe_ratio: r.sharpe_ratio,
        max_drawdown_pct: r.max_drawdown_pct,
        profit_factor: r.profit_factor,
        total_trades: r.total_trades,
        win_rate: r.win_rate,
      })),
    [results],
  )

  // Pre-compute best/worst values for highlighting
  const highlights = useMemo(() => {
    if (rows.length < 2) return null
    return {
      total_return_pct: { best: bestInColumn(rows, 'total_return_pct', 'max'), worst: worstInColumn(rows, 'total_return_pct', 'max') },
      cagr_pct: { best: bestInColumn(rows, 'cagr_pct', 'max'), worst: worstInColumn(rows, 'cagr_pct', 'max') },
      sharpe_ratio: { best: bestInColumn(rows, 'sharpe_ratio', 'max'), worst: worstInColumn(rows, 'sharpe_ratio', 'max') },
      max_drawdown_pct: { best: bestInColumn(rows, 'max_drawdown_pct', 'min'), worst: worstInColumn(rows, 'max_drawdown_pct', 'min') },
      profit_factor: { best: bestInColumn(rows, 'profit_factor', 'max'), worst: worstInColumn(rows, 'profit_factor', 'max') },
      win_rate: { best: bestInColumn(rows, 'win_rate', 'max'), worst: worstInColumn(rows, 'win_rate', 'max') },
    }
  }, [rows])

  type HighlightKey = 'total_return_pct' | 'cagr_pct' | 'sharpe_ratio' | 'max_drawdown_pct' | 'profit_factor' | 'win_rate'

  function cellClass(key: HighlightKey, value: number): string {
    if (!highlights) return ''
    const h = highlights[key]
    if (value === h.best) return 'text-profit'
    if (value === h.worst && rows.length > 2) return 'text-loss'
    return ''
  }

  const columns = useMemo(
    () => [
      col.accessor('strategy_name', {
        header: 'Strategy',
        cell: (info) => (
          <span className="text-text font-medium">
            {info.getValue().replace(/_/g, ' ')}
          </span>
        ),
      }),
      col.accessor('total_return_pct', {
        header: 'Return',
        cell: (info) => (
          <span className={clsx('font-mono tabular-nums', cellClass('total_return_pct', info.getValue()) || pnlColor(info.getValue()))}>
            {formatPct(info.getValue())}
          </span>
        ),
      }),
      col.accessor('cagr_pct', {
        header: 'CAGR',
        cell: (info) => (
          <span className={clsx('font-mono tabular-nums', cellClass('cagr_pct', info.getValue()) || pnlColor(info.getValue()))}>
            {formatPct(info.getValue())}
          </span>
        ),
      }),
      col.accessor('sharpe_ratio', {
        header: 'Sharpe',
        cell: (info) => (
          <span className={clsx('font-mono tabular-nums', cellClass('sharpe_ratio', info.getValue()))}>
            {formatNumber(info.getValue())}
          </span>
        ),
      }),
      col.accessor('max_drawdown_pct', {
        header: 'Max DD',
        cell: (info) => (
          <span className={clsx('font-mono tabular-nums', cellClass('max_drawdown_pct', info.getValue()) || 'text-loss')}>
            {formatPct(info.getValue())}
          </span>
        ),
      }),
      col.accessor('profit_factor', {
        header: 'Profit Factor',
        cell: (info) => (
          <span className={clsx('font-mono tabular-nums', cellClass('profit_factor', info.getValue()))}>
            {formatNumber(info.getValue())}
          </span>
        ),
      }),
      col.accessor('win_rate', {
        header: 'Win Rate',
        cell: (info) => (
          <span className={clsx('font-mono tabular-nums', cellClass('win_rate', info.getValue()))}>
            {formatPct(info.getValue())}
          </span>
        ),
      }),
      col.accessor('total_trades', {
        header: 'Trades',
        cell: (info) => (
          <span className="font-mono tabular-nums text-text">
            {info.getValue()}
          </span>
        ),
      }),
    ],
    [highlights],
  )

  const table = useReactTable({
    data: rows,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  })

  return (
    <div className="rounded-lg border border-border overflow-hidden">
      <div className="px-3 py-1.5 border-b border-border bg-surface/50">
        <span className="text-xs text-text-muted uppercase tracking-wider">
          Strategy Comparison
        </span>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            {table.getHeaderGroups().map((hg) => (
              <tr key={hg.id} className="border-b border-border bg-surface/30">
                {hg.headers.map((header) => (
                  <th
                    key={header.id}
                    onClick={header.column.getToggleSortingHandler()}
                    className={clsx(
                      'px-3 py-2 text-left text-[10px] uppercase tracking-wider text-text-muted font-medium',
                      header.column.getCanSort() && 'cursor-pointer select-none hover:text-text',
                    )}
                  >
                    <span className="flex items-center gap-1">
                      {flexRender(header.column.columnDef.header, header.getContext())}
                      {{
                        asc: ' ↑',
                        desc: ' ↓',
                      }[header.column.getIsSorted() as string] ?? ''}
                    </span>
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
                  <td key={cell.id} className="px-3 py-2">
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
