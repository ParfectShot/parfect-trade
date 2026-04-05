import type { ParamInfo } from '~/lib/types'

interface ParamSliderProps {
  param: ParamInfo
  value: number
  onChange: (value: number) => void
}

export function ParamSlider({ param, value, onChange }: ParamSliderProps) {
  return (
    <div className="flex items-center gap-3 min-w-[200px]">
      <label className="text-xs text-text-muted whitespace-nowrap w-20">
        {param.name}
      </label>
      <input
        type="range"
        min={param.min}
        max={param.max}
        step={param.step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="flex-1 h-1 accent-accent bg-border rounded-full appearance-none cursor-pointer"
      />
      <span className="font-mono text-sm text-text w-10 text-right tabular-nums">
        {param.type === 'int' ? Math.round(value) : value.toFixed(1)}
      </span>
    </div>
  )
}
