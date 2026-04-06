import type { StrategyDoc } from '~/lib/types'

interface StrategyDocsProps {
  doc: StrategyDoc
  onApplyCombination: (params: Record<string, number>) => void
}

export function StrategyDocs({ doc, onApplyCombination }: StrategyDocsProps) {
  return (
    <div className="space-y-6 text-sm">
      {/* Overview */}
      <section>
        <h3 className="text-xs font-semibold uppercase tracking-wider text-text-muted mb-2">
          Overview
        </h3>
        <p className="text-text/80 leading-relaxed">{doc.long_description}</p>
      </section>

      {/* Parameters */}
      {doc.params.length > 0 && (
        <section>
          <h3 className="text-xs font-semibold uppercase tracking-wider text-text-muted mb-3">
            Parameters
          </h3>
          <div className="space-y-3">
            {doc.params.map((p) => (
              <div
                key={p.name}
                className="rounded-lg border border-border bg-bg/50 px-4 py-3 space-y-1.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium text-text">{p.label}</span>
                  <span className="font-mono text-xs text-text-muted px-1.5 py-0.5 rounded bg-border/50">
                    {p.min}&ndash;{p.max}
                  </span>
                </div>
                <p className="text-text-muted text-xs leading-relaxed">
                  {p.description}
                </p>
                <div className="flex items-center gap-3 text-xs">
                  <span className="text-text-muted">
                    Default:{' '}
                    <span className="font-mono text-text">{p.default}</span>
                  </span>
                  <span className="text-text-muted">
                    Step:{' '}
                    <span className="font-mono text-text">{p.step}</span>
                  </span>
                </div>
                <p className="text-xs text-accent/80 leading-relaxed">
                  {p.impact}
                </p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Suggested Combinations */}
      {doc.combinations.length > 0 && (
        <section>
          <h3 className="text-xs font-semibold uppercase tracking-wider text-text-muted mb-3">
            Suggested Combinations
          </h3>
          <div className="space-y-3">
            {doc.combinations.map((combo) => (
              <div
                key={combo.name}
                className="rounded-lg border border-border bg-bg/50 px-4 py-3 space-y-2"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium text-text">{combo.name}</span>
                  <button
                    onClick={() => onApplyCombination(combo.params)}
                    className="text-xs font-medium text-accent hover:text-accent/80 transition-colors px-2 py-0.5 rounded border border-accent/30 hover:border-accent/60"
                  >
                    Apply
                  </button>
                </div>
                <p className="text-text-muted text-xs leading-relaxed">
                  {combo.description}
                </p>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(combo.params).map(([key, val]) => (
                    <span
                      key={key}
                      className="font-mono text-xs text-text-muted bg-border/40 px-1.5 py-0.5 rounded"
                    >
                      {key}={val}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
