import { useState, useRef, useEffect } from 'react'

interface SymbolSearchProps {
  value: string
  symbols: Record<string, string[]>
  onChange: (symbol: string) => void
}

export function SymbolSearch({ value, symbols, onChange }: SymbolSearchProps) {
  const [query, setQuery] = useState(value)
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    setQuery(value)
  }, [value])

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const allSymbols = Object.entries(symbols).flatMap(([group, syms]) =>
    syms.map((s) => ({ symbol: s, group })),
  )

  const filtered = query
    ? allSymbols.filter((s) =>
        s.symbol.toLowerCase().includes(query.toLowerCase()),
      )
    : allSymbols

  return (
    <div ref={ref} className="relative">
      <input
        type="text"
        value={query}
        onChange={(e) => {
          setQuery(e.target.value)
          setOpen(true)
        }}
        onFocus={() => setOpen(true)}
        placeholder="Search symbol..."
        className="w-full h-9 rounded-md border border-border bg-surface px-3 text-sm text-text placeholder:text-text-muted/50 focus:outline-none focus:border-accent"
      />
      {open && filtered.length > 0 && (
        <div className="absolute z-50 mt-1 w-full max-h-64 overflow-y-auto rounded-md border border-border bg-surface shadow-lg">
          {filtered.slice(0, 50).map((item) => (
            <button
              key={item.symbol}
              onClick={() => {
                onChange(item.symbol)
                setQuery(item.symbol)
                setOpen(false)
              }}
              className="w-full px-3 py-1.5 text-left text-sm hover:bg-border/50 flex justify-between"
            >
              <span className="text-text">{item.symbol}</span>
              <span className="text-text-muted text-xs">{item.group}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
