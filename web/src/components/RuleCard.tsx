import { useState } from 'react'
import type { Rule, RuleCondition, RuleUnit, RuleUpdate } from '../api/types'
import { CONDITION_LABEL, UNIT_LABEL, describeRule } from './ruleText'

type CardState = 'pending' | 'confirmed' | 'edited' | 'rejected' | 'accepted'

const STATE_LABEL: Record<CardState, string> = {
  pending: 'Needs your review',
  confirmed: 'Confirmed by you',
  edited: 'Edited by you',
  rejected: 'Rejected',
  accepted: 'Accepted',
}

const UNITS = Object.keys(UNIT_LABEL) as RuleUnit[]
const CONDITIONS = Object.keys(CONDITION_LABEL) as RuleCondition[]

function cardState(rule: Rule): CardState {
  if (rule.rejected) {
    return 'rejected'
  }
  if (rule.needsReview && !rule.confirmed) {
    return 'pending'
  }
  if (rule.edited) {
    return 'edited'
  }
  return rule.needsReview ? 'confirmed' : 'accepted'
}

interface Props {
  rule: Rule
  readOnly: boolean
  busy: boolean
  /** Resolves to true when the server accepted the change. */
  onUpdate: (ruleId: number, update: RuleUpdate) => Promise<boolean>
}

export function RuleCard({ rule, readOnly, busy, onUpdate }: Props) {
  const [editing, setEditing] = useState(false)
  const [key, setKey] = useState('')
  const [valueText, setValueText] = useState('')
  const [unit, setUnit] = useState<RuleUnit>(rule.unit)
  const [condition, setCondition] = useState<RuleCondition>(rule.condition)
  const [editError, setEditError] = useState<string | null>(null)

  const state = cardState(rule)

  function startEdit() {
    setKey(rule.key ?? '')
    setValueText(rule.value === null ? '' : String(rule.value))
    setUnit(rule.unit)
    setCondition(rule.condition)
    setEditError(null)
    setEditing(true)
  }

  async function saveEdit() {
    const update: RuleUpdate = {}
    const newKey = key.trim().toLowerCase()
    if (newKey !== '' && newKey !== (rule.key ?? '')) {
      update.key = newKey
    }
    if (valueText.trim() !== '') {
      const parsed = Number(valueText)
      if (!Number.isFinite(parsed) || parsed < 0) {
        setEditError('The value must be a number, 0 or more')
        return
      }
      if (parsed !== rule.value) {
        update.value = parsed
      }
    }
    if (unit !== rule.unit) {
      update.unit = unit
    }
    if (condition !== rule.condition) {
      update.condition = condition
    }
    if (Object.keys(update).length === 0) {
      setEditing(false)
      return
    }
    if (await onUpdate(rule.id, update)) {
      setEditing(false)
    }
  }

  const source = rule.source
  const where = source
    ? [source.label ? `clause ${source.label}` : null, source.page ? `page ${source.page}` : null, source.section]
        .filter(Boolean)
        .join(' · ')
    : ''

  return (
    <article className={`rule-card state-${state}`}>
      <div className="rule-head">
        <p className="rule-text">{describeRule(rule)}</p>
        <span className={`tag tag-${state}`}>{STATE_LABEL[state]}</span>
      </div>

      {rule.needsReview && rule.reviewReason && <p className="review-reason">⚠ {rule.reviewReason}</p>}

      {rule.evidence.length > 0 && <blockquote className="evidence">{rule.evidence.join(' … ')}</blockquote>}

      {source && (
        <details className="source">
          <summary>Source: {where || 'policy clause'}</summary>
          <p className="clause-text">{source.text}</p>
        </details>
      )}

      {editing && (
        <div className="edit-form">
          <label className="field">
            <span>What it applies to</span>
            <input value={key} placeholder="whole policy" onChange={(e) => setKey(e.target.value)} />
          </label>
          <label className="field">
            <span>Value</span>
            <input type="number" min="0" step="any" value={valueText} onChange={(e) => setValueText(e.target.value)} />
          </label>
          <label className="field">
            <span>Unit</span>
            <select value={unit} onChange={(e) => setUnit(e.target.value as RuleUnit)}>
              {UNITS.map((u) => (
                <option key={u} value={u}>
                  {UNIT_LABEL[u]}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>When it applies</span>
            <select value={condition} onChange={(e) => setCondition(e.target.value as RuleCondition)}>
              {CONDITIONS.map((c) => (
                <option key={c} value={c}>
                  {CONDITION_LABEL[c]}
                </option>
              ))}
            </select>
          </label>
          {editError && (
            <div className="error" role="alert">
              {editError}
            </div>
          )}
          <div className="rule-actions">
            <button type="button" className="btn btn-primary" disabled={busy} onClick={() => void saveEdit()}>
              Save (also confirms)
            </button>
            <button type="button" className="btn" onClick={() => setEditing(false)}>
              Cancel
            </button>
          </div>
        </div>
      )}

      {!readOnly && !editing && (
        <div className="rule-actions">
          {state === 'pending' && (
            <button
              type="button"
              className="btn btn-primary"
              disabled={busy}
              onClick={() => void onUpdate(rule.id, { confirmed: true })}
            >
              Confirm
            </button>
          )}
          {state !== 'rejected' && (
            <button type="button" className="btn" disabled={busy} onClick={startEdit}>
              Edit
            </button>
          )}
          {state !== 'rejected' && (
            <button
              type="button"
              className="btn btn-danger"
              disabled={busy}
              onClick={() => void onUpdate(rule.id, { rejected: true })}
            >
              Reject
            </button>
          )}
          {state === 'rejected' && (
            <button
              type="button"
              className="btn"
              disabled={busy}
              onClick={() => void onUpdate(rule.id, { rejected: false })}
            >
              Undo reject
            </button>
          )}
          {rule.needsReview && (state === 'confirmed' || state === 'edited') && (
            <button
              type="button"
              className="btn"
              disabled={busy}
              onClick={() => void onUpdate(rule.id, { confirmed: false })}
            >
              Review again
            </button>
          )}
        </div>
      )}
    </article>
  )
}