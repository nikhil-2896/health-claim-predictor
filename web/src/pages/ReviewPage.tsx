import { useCallback, useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { errorText } from '../api/errors'
import type { Policy, Rule, RuleType, RuleUpdate } from '../api/types'
import { formatMoney } from '../components/format'
import { ArrowRightIcon, CheckIcon, ChevronLeftIcon, SearchIcon } from '../components/Icons'
import { RuleCard } from '../components/RuleCard'
import { RULE_TYPE_ORDER, RULE_TYPE_TITLE, describeRule } from '../components/ruleText'

type ReviewTab = 'pending' | 'accepted' | 'decided' | 'confirm'

const TYPE_CHIP_LABEL: Record<RuleType, string> = {
  ROOM_RENT_CAP: 'Room rent',
  COPAY: 'Co-pay',
  INITIAL_WAITING: 'Initial wait',
  PRE_EXISTING_WAITING: 'Pre-existing',
  SPECIFIC_WAITING: 'Specific wait',
  SUBLIMIT: 'Sub-limits',
  EXCLUSION: 'Exclusions',
}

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

  const [tab, setTab] = useState<ReviewTab>('pending')
  const [tabInitialized, setTabInitialized] = useState(false)
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState<RuleType | 'ALL'>('ALL')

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

  const pending = useMemo(
    () => rules.filter((r) => r.needsReview && !r.confirmed && !r.rejected),
    [rules],
  )
  const accepted = useMemo(
    () => rules.filter((r) => !r.rejected && (!r.needsReview || r.confirmed)),
    [rules],
  )
  const decidedOrRejected = useMemo(
    () => rules.filter((r) => r.rejected || (r.needsReview && r.confirmed)),
    [rules],
  )

  useEffect(() => {
    if (loading || tabInitialized || !policy) {
      return
    }
    if (policy.status === 'CONFIRMED') {
      setTab('accepted')
    } else if (pending.length === 0 && rules.length > 0) {
      setTab('confirm')
    } else {
      setTab('pending')
    }
    setTabInitialized(true)
  }, [loading, tabInitialized, policy, pending.length, rules.length])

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

  const filteredAccepted = useMemo(() => {
    const q = search.trim().toLowerCase()
    return accepted.filter((r) => {
      if (typeFilter !== 'ALL' && r.ruleType !== typeFilter) {
        return false
      }
      if (!q) {
        return true
      }
      const haystack = [
        describeRule(r),
        r.key ?? '',
        RULE_TYPE_TITLE[r.ruleType],
        r.source?.section ?? '',
        r.source?.label ?? '',
      ]
        .join(' ')
        .toLowerCase()
      return haystack.includes(q)
    })
  }, [accepted, search, typeFilter])

  const availableTypes = useMemo(() => {
    const present = new Set(accepted.map((r) => r.ruleType))
    return RULE_TYPE_ORDER.filter((t) => present.has(t))
  }, [accepted])

  if (!Number.isInteger(policyId)) {
    return (
      <p>
        That link is not valid. <Link to="/">Back to your policies</Link>
      </p>
    )
  }
  if (loading) {
    return (
      <div className="card">
        <p className="muted">Loading policy rules…</p>
      </div>
    )
  }
  if (loadError || !policy) {
    return (
      <>
        <div className="error" role="alert">
          {loadError ?? 'Policy not found'}
        </div>
        <Link to="/" className="back-link">
          <ChevronLeftIcon size={15} />
          <span>Back to policies</span>
        </Link>
      </>
    )
  }

  const readOnly = policy.status !== 'READY_FOR_REVIEW'
  const totalFlagged = rules.filter((r) => r.needsReview).length
  const reviewedFlagged = totalFlagged - pending.length
  const progressPct = totalFlagged === 0 ? 100 : Math.round((reviewedFlagged / totalFlagged) * 100)
  const rejectedCount = rules.filter((r) => r.rejected).length

  const card = (rule: Rule) => (
    <RuleCard key={rule.id} rule={rule} readOnly={readOnly} busy={busyRuleId === rule.id} onUpdate={handleUpdate} />
  )

  return (
    <>
      <Link to="/" className="back-link">
        <ChevronLeftIcon size={15} />
        <span>All policies</span>
      </Link>

      <div className="page-head">
        <div>
          <h1>{policy.productName ?? policy.originalFilename ?? `Policy ${policy.id}`}</h1>
          <p className="page-sub">
            {policy.insurer ? `${policy.insurer} · ` : ''}
            {policy.status === 'CONFIRMED'
              ? `Confirmed · Cover since ${policy.continuousCoverSince ?? policy.startDate} · Sum insured ${formatMoney(policy.sumInsured ?? 0)}`
              : 'Verify flagged rules against the quoted policy clause, then confirm your policy details.'}
          </p>
        </div>

        {policy.status === 'CONFIRMED' && (
          <Link to={`/policies/${policy.id}/estimate`} className="btn btn-primary">
            <span>Estimate a claim</span>
            <ArrowRightIcon size={15} />
          </Link>
        )}
      </div>

      {policy.status !== 'CONFIRMED' && readOnly && (
        <div className="banner banner-warn">
          <span>This policy is not ready for review yet (status: {policy.status}).</span>
          <Link to="/" className="btn btn-sm">
            Go back
          </Link>
        </div>
      )}

      {rules.length > 0 && !readOnly && (
        <section className="card review-progress-card">
          <div className="progress-head">
            <span className="progress-title">
              {pending.length === 0
                ? 'All flagged rules reviewed — ready to confirm policy'
                : `${reviewedFlagged} of ${totalFlagged} flagged rules reviewed`}
            </span>
            <div className="progress-stats tabular">
              <span>{rules.length} extracted</span>
              <span>{accepted.length} active</span>
              {rejectedCount > 0 && <span>{rejectedCount} rejected</span>}
            </div>
          </div>
          <div className="progress-track" aria-hidden="true">
            <div className="progress-fill" style={{ width: `${progressPct}%` }} />
          </div>
        </section>
      )}

      {actionError && (
        <div className="error" role="alert">
          {actionError}
        </div>
      )}

      {rules.length > 0 && (
        <>
          <div className="tabs" role="tablist" aria-label="Rule views">
            {!readOnly && (
              <button
                type="button"
                role="tab"
                aria-selected={tab === 'pending'}
                className={`tab-btn ${tab === 'pending' ? 'is-active' : ''}`}
                onClick={() => setTab('pending')}
              >
                <span>Needs review</span>
                <span className="tab-count tabular">{pending.length}</span>
              </button>
            )}
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'accepted'}
              className={`tab-btn ${tab === 'accepted' ? 'is-active' : ''}`}
              onClick={() => setTab('accepted')}
            >
              <span>Active rules</span>
              <span className="tab-count tabular">{accepted.length}</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'decided'}
              className={`tab-btn ${tab === 'decided' ? 'is-active' : ''}`}
              onClick={() => setTab('decided')}
            >
              <span>Reviewed &amp; rejected</span>
              <span className="tab-count tabular">{decidedOrRejected.length}</span>
            </button>
            {!readOnly && (
              <button
                type="button"
                role="tab"
                aria-selected={tab === 'confirm'}
                className={`tab-btn ${tab === 'confirm' ? 'is-active' : ''}`}
                onClick={() => setTab('confirm')}
              >
                <span>Confirm policy</span>
                {pending.length === 0 && <CheckIcon size={14} />}
              </button>
            )}
          </div>

          {tab === 'pending' && !readOnly && (
            <section aria-label="Flagged rules needing review">
              {pending.length === 0 ? (
                <div className="banner">
                  <span>All flagged rules have been reviewed.</span>
                  <button type="button" className="btn btn-primary btn-sm" onClick={() => setTab('confirm')}>
                    <span>Continue to confirm</span>
                    <ArrowRightIcon size={14} />
                  </button>
                </div>
              ) : (
                <div className="rule-list">{pending.map(card)}</div>
              )}
            </section>
          )}

          {tab === 'accepted' && (
            <section aria-label="Active policy rules">
              <div className="filter-bar">
                <div className="search-box">
                  <SearchIcon size={15} />
                  <input
                    type="search"
                    aria-label="Filter rules"
                    placeholder="Search treatment, rule, or section…"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                  />
                </div>
                <div className="chip-row" role="group" aria-label="Filter by rule type">
                  <button
                    type="button"
                    className={`chip ${typeFilter === 'ALL' ? 'is-active' : ''}`}
                    onClick={() => setTypeFilter('ALL')}
                  >
                    All
                  </button>
                  {availableTypes.map((type) => (
                    <button
                      key={type}
                      type="button"
                      className={`chip ${typeFilter === type ? 'is-active' : ''}`}
                      onClick={() => setTypeFilter(type)}
                    >
                      {TYPE_CHIP_LABEL[type]}
                    </button>
                  ))}
                </div>
              </div>

              {filteredAccepted.length === 0 ? (
                <div className="card empty-state">
                  <p className="muted">No rules match your current filter.</p>
                </div>
              ) : (
                <div className="rule-list">{filteredAccepted.map(card)}</div>
              )}
            </section>
          )}

          {tab === 'decided' && (
            <section aria-label="Reviewed and rejected rules">
              {decidedOrRejected.length === 0 ? (
                <div className="card empty-state">
                  <p className="muted">No flagged or rejected rules here yet.</p>
                </div>
              ) : (
                <div className="rule-list">{decidedOrRejected.map(card)}</div>
              )}
            </section>
          )}

          {tab === 'confirm' && !readOnly && (
            <form className="card confirm-panel" onSubmit={handleConfirm}>
              <h2>Confirm policy schedule</h2>
              <p className="small muted" style={{ marginBottom: '1.1rem' }}>
                Enter these dates and your sum insured from your policy schedule so waiting periods and sub-limits
                calculate accurately.
              </p>

              {pending.length > 0 && (
                <div className="banner banner-warn">
                  <span>{pending.length} flagged rule(s) still need review before you can confirm.</span>
                  <button type="button" className="btn btn-sm" onClick={() => setTab('pending')}>
                    Review now
                  </button>
                </div>
              )}

              <div className="form-row">
                <label className="field">
                  <span>Policy start date</span>
                  <input type="date" required value={startDate} onChange={(e) => setStartDate(e.target.value)} />
                </label>
                <label className="field">
                  <span>Sum insured (₹)</span>
                  <div className="input-prefix-wrap">
                    <span className="input-prefix">₹</span>
                    <input
                      type="number"
                      min="1"
                      step="any"
                      required
                      placeholder="500000"
                      value={sumInsured}
                      onChange={(e) => setSumInsured(e.target.value)}
                    />
                  </div>
                </label>
                <label className="field">
                  <span>Continuous cover since (optional)</span>
                  <input type="date" value={coverSince} onChange={(e) => setCoverSince(e.target.value)} />
                </label>
              </div>

              <p className="small muted" style={{ marginBottom: '1rem' }}>
                Only fill “Continuous cover since” if you renewed without a break—waiting periods count from your first
                policy with this insurer.
              </p>

              {confirmError && (
                <div className="error" role="alert">
                  {confirmError}
                </div>
              )}

              <button type="submit" className="btn btn-primary" disabled={confirming || pending.length > 0}>
                {confirming ? 'Confirming…' : 'Confirm & lock policy'}
              </button>
            </form>
          )}
        </>
      )}
    </>
  )
}
