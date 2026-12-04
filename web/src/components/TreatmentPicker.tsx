import { useState } from 'react'
import type { RuleType, TreatmentOption } from '../api/types'

const HINT: Partial<Record<RuleType, string>> = {
  SUBLIMIT: 'Sub-limit',
  SPECIFIC_WAITING: 'Waiting period',
  EXCLUSION: 'Exclusion',
}

function hintFor(option: TreatmentOption): string {
  return option.ruleTypes
    .map((type) => HINT[type])
    .filter(Boolean)
    .join(' · ')
}

interface Props {
  treatments: TreatmentOption[]
  value: string
  onChange: (value: string) => void
}

/** Type-ahead over the treatments this policy has rules for. Free text is still allowed. */
export function TreatmentPicker({ treatments, value, onChange }: Props) {
  const [open, setOpen] = useState(false)

  const query = value.trim().toLowerCase()
  const known = treatments.find((t) => t.name === query)
  const starts = treatments.filter((t) => t.name.startsWith(query))
  const contains = treatments.filter((t) => !t.name.startsWith(query) && t.name.includes(query))
  const matches = query === '' ? treatments.slice(0, 6) : [...starts, ...contains].slice(0, 8)

  return (
    <div
      className="picker"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) {
          setOpen(false)
        }
      }}
    >
      <input
        aria-label="Treatment or condition"
        placeholder="Search or type e.g. cataract, diabetes, knee replacement"
        value={value}
        onFocus={() => setOpen(true)}
        onChange={(e) => {
          onChange(e.target.value)
          setOpen(true)
        }}
      />
      {open && !known && matches.length > 0 && (
        <ul className="suggestions">
          {matches.map((option) => (
            <li key={option.name}>
              <button
                type="button"
                // keep focus in the input so click registers before blur closes the list
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => {
                  onChange(option.name)
                  setOpen(false)
                }}
              >
                <span>{option.name}</span>
                <span className="hint">{hintFor(option)}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {known && (
        <p className="picker-status is-known" role="status">
          Policy rule found for “{known.name}”: {hintFor(known)}.
        </p>
      )}
      {query !== '' && !known && (
        <p className="picker-status" role="status">
          No treatment-specific rule found—general rules (co-pay, waiting periods, room cap) will apply.
        </p>
      )}
    </div>
  )
}
