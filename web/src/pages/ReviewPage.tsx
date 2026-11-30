import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { errorText } from '../api/errors'
import type { Policy, Rule, RuleUpdate } from '../api/types'
import { RuleCard } from '../components/RuleCard'
import { RULE_TYPE_ORDER, RULE_TYPE_TITLE } from '../components/ruleText'

export function ReviewPage() {
  const { id } = useParams()
  const policyId = Number(id)
  const navigate = useNavigate()

  const [policy, setPolicy] = useState<Policy | null>(null)
  const [rules, setRules] = useState<Rule[]>([])
  const [loading, setLoading] = useState(Number.isInteger(policyId))
  const [loadError, setLoadError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [busyRuleId, setBusyRuleId] = useState<number | null>(null)

  const [startDate, setStartDate] = useState('')
  const [coverSince, setCoverSince] = useState('')
  const [sumInsured, setSumInsured] = useState('')
  const [confirming, setConfirming] = useState(false)
  const [confirmError, setConfirmError] = useState<string | null>(null)

  useEffect(() => {
    if (!Number.isInteger(policyId)) {
      return
    }
    let cancelled = false
    async function load() {
      try {
        const [loadedPolicy, loadedRules] = await Promise.all([
          api.get<Policy>(`/policies/${policyId}`),
          api.get<Rule[]>(`/policies/${policyId}/rules`),
        ])
        if (!cancelled) {
          setPolicy(loadedPolicy)
          setRules(loadedRules)
        }
      } catch (e) {
        if (!cancelled) {
          setLoadError(errorText(e))
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }
    void load()
    return () => {
      cancelled = true
    }
  }, [policyId])

  const handleUpdate = useCallback(
    async (ruleId: number, update: RuleUpdate): Promise<boolean> => {
      setBusyRuleId(ruleId)
      setActionError(null)
      try {
        const updated = await api.patch<Rule>(`/policies/${policyId}/rules/${ruleId}`, update)
        setRules((list) => list.map((r) => (r.id === ruleId ? updated : r)))
        return true
      } catch (e) {
        setActionError(errorText(e))
        return false
      } finally {
        setBusyRuleId(null)
      }
    },
    [policyId],
  )

  async function handleConfirm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setConfirmError(null)
    const sum = Number(sumInsured)
    if (!startDate) {
      setConfirmError('Enter the date your policy started')
      return
    }
    if (!Number.isFinite(sum) || sum <= 0) {
      setConfirmError('Enter your sum insured as a positive number')
      return
    }
    setConfirming(true)
    try {
      await api.post<Policy>(`/policies/${policyId}/confirm`, {
        startDate,
        continuousCoverSince: coverSince || undefined,
        sumInsured: sum,
      })
      navigate('/')
    } catch (e) {
      setConfirmError(errorText(e))
    } finally {
      setConfirming(false)
    }
  }

  if (!Number.isInteger(policyId)) {
    return (
      <p>
        That link is not valid. <Link to="/">Back to your policies</Link>
      </p>
    )
  }
  if (loading) {
    return <p className="muted">Loading…</p>
  }
  if (loadError || !policy) {
    return (
      <>
        <div className="error" role="alert">
          {loadError ?? 'Policy not found'}
        </div>
        <Link to="/">Back to your policies</Link>
      </>
    )
  }

  const readOnly = policy.status !== 'READY_FOR_REVIEW'
  const pending = rules.filter((r) => r.needsReview && !r.confirmed && !r.rejected)
  const decidedFlagged = rules.filter((r) => r.needsReview && (r.confirmed || r.rejected))
  const regular = rules.filter((r) => !r.needsReview)
  const rejectedCount = rules.filter((r) => r.rejected).length
  const groups = RULE_TYPE_ORDER.map((type) => ({ type, items: regular.filter((r) => r.ruleType === type) })).filter(
    (g) => g.items.length > 0,
  )

  const card = (rule: Rule) => (
    <RuleCard key={rule.id} rule={rule} readOnly={readOnly} busy={busyRuleId === rule.id} onUpdate={handleUpdate} />
  )

  return (
    <>
      <p>
        <Link to="/">← Back to your policies</Link>
      </p>
      <h1>{policy.productName ?? policy.originalFilename ?? `Policy ${policy.id}`}</h1>

      {policy.status === 'CONFIRMED' && (
        <div className="banner">
          Confirmed. Policy start {policy.startDate}, sum insured ₹{policy.sumInsured?.toLocaleString('en-IN')}. These
          rules are locked.
        </div>
      )}
      {policy.status !== 'CONFIRMED' && readOnly && (
        <div className="banner banner-warn">
          This policy is not ready for review yet (status: {policy.status}). Go back and press Analyze first.
        </div>
      )}

      {rules.length > 0 && (
        <section className="card">
          <h2>How this works</h2>
          <p className="muted">
            We read your policy and found {rules.length} rules. Rules we are less sure about are flagged: check each one
            against the quoted clause, then confirm, edit or reject it. The others are accepted automatically, and you can
            still change any of them.
          </p>
          <div className="counters">
            <span className="counter">Rules found: {rules.length}</span>
            <span className="counter">Flagged: {rules.filter((r) => r.needsReview).length}</span>
            <span className="counter">Still to review: {pending.length}</span>
            <span className="counter">Rejected: {rejectedCount}</span>
          </div>
        </section>
      )}

      {actionError && (
        <div className="error" role="alert">
          {actionError}
        </div>
      )}

      {rules.length > 0 && (
        <section>
          <h2>Needs your review ({pending.length})</h2>
          {pending.length === 0 ? (
            <div className="banner">All flagged rules have been reviewed.</div>
          ) : (
            pending.map(card)
          )}
        </section>
      )}

      {decidedFlagged.length > 0 && (
        <details className="group">
          <summary>Flagged rules you have already decided ({decidedFlagged.length})</summary>
          {decidedFlagged.map(card)}
        </details>
      )}

      {groups.length > 0 && (
        <section>
          <h2>Accepted automatically ({regular.length})</h2>
          {groups.map((g) => (
            <details className="group" key={g.type}>
              <summary>
                {RULE_TYPE_TITLE[g.type]} ({g.items.length})
              </summary>
              {g.items.map(card)}
            </details>
          ))}
        </section>
      )}

      {!readOnly && rules.length > 0 && (
        <form className="card confirm-panel" onSubmit={handleConfirm}>
          <h2>Confirm this policy</h2>
          <p className="muted">
            Waiting periods and limits depend on these details. You will find them on your policy schedule.
          </p>
          <div className="form-row">
            <label className="field">
              <span>Policy start date</span>
              <input type="date" required value={startDate} onChange={(e) => setStartDate(e.target.value)} />
            </label>
            <label className="field">
              <span>Sum insured (₹)</span>
              <input
                type="number"
                min="1"
                step="any"
                required
                placeholder="500000"
                value={sumInsured}
                onChange={(e) => setSumInsured(e.target.value)}
              />
            </label>
            <label className="field">
              <span>Continuous cover since (optional)</span>
              <input type="date" value={coverSince} onChange={(e) => setCoverSince(e.target.value)} />
            </label>
          </div>
          <p className="small muted">
            Fill in the last field only if you renewed without a break. Use the date your first policy with this insurer
            began, because waiting periods are counted from there.
          </p>
          {confirmError && (
            <div className="error" role="alert">
              {confirmError}
            </div>
          )}
          <button type="submit" className="btn btn-primary" disabled={confirming || pending.length > 0}>
            {confirming ? 'Confirming…' : 'Confirm policy'}
          </button>
          {pending.length > 0 && (
            <span className="small muted"> {pending.length} flagged rule(s) still need your review.</span>
          )}
        </form>
      )}
    </>
  )
}