import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { errorText } from '../api/errors'
import type { EstimateRequest, EstimateResponse, Policy, TreatmentOption } from '../api/types'
import { EstimateResult } from '../components/EstimateResult'
import { formatMoney } from '../components/format'
import { ChevronLeftIcon } from '../components/Icons'
import { TreatmentPicker } from '../components/TreatmentPicker'

type Network = 'yes' | 'no' | ''

/** Empty means 0; anything that is not a number of 0 or more is invalid (null). */
function parseMoney(text: string): number | null {
  if (text.trim() === '') {
    return 0
  }
  const n = Number(text)
  return Number.isFinite(n) && n >= 0 ? n : null
}

export function EstimatePage() {
  const { id } = useParams()
  const policyId = Number(id)

  const [policy, setPolicy] = useState<Policy | null>(null)
  const [treatments, setTreatments] = useState<TreatmentOption[]>([])
  const [loading, setLoading] = useState(Number.isInteger(policyId))
  const [loadError, setLoadError] = useState<string | null>(null)

  const [treatment, setTreatment] = useState('')
  const [admissionDate, setAdmissionDate] = useState('')
  const [daysText, setDaysText] = useState('1')
  const [network, setNetwork] = useState<Network>('')
  const [accident, setAccident] = useState(false)
  const [preExisting, setPreExisting] = useState(false)
  const [roomRent, setRoomRent] = useState('')
  const [proportional, setProportional] = useState('')
  const [otherCharges, setOtherCharges] = useState('')
  const [nonPayable, setNonPayable] = useState('')

  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<EstimateResponse | null>(null)
  const [submittedTreatment, setSubmittedTreatment] = useState('')
  const resultRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!Number.isInteger(policyId)) {
      return
    }
    let cancelled = false
    async function load() {
      try {
        const loaded = await api.get<Policy>(`/policies/${policyId}`)
        if (cancelled) {
          return
        }
        setPolicy(loaded)
        if (loaded.status === 'CONFIRMED') {
          const options = await api.get<TreatmentOption[]>(`/policies/${policyId}/treatments`)
          if (!cancelled) {
            setTreatments(options)
          }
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

  useEffect(() => {
    if (result && window.innerWidth <= 900) {
      resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }, [result])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)

    const days = Number(daysText)
    const room = parseMoney(roomRent)
    const doctor = parseMoney(proportional)
    const other = parseMoney(otherCharges)
    const notPayable = parseMoney(nonPayable)

    if (treatment.trim() === '') {
      setError('Choose or type the treatment')
      return
    }
    if (!admissionDate) {
      setError('Enter the admission date')
      return
    }
    if (!Number.isInteger(days) || days < 0) {
      setError('Days in hospital must be a whole number, 0 or more')
      return
    }
    if (network === '') {
      setError("Select whether the hospital is in your insurer's network")
      return
    }
    if (room === null || doctor === null || other === null || notPayable === null) {
      setError('Amounts must be numbers, 0 or more')
      return
    }
    if (room * days + doctor + other === 0) {
      setError("Enter at least one charge from the hospital's estimate")
      return
    }

    const request: EstimateRequest = {
      treatment: treatment.trim(),
      admissionDate,
      daysInHospital: days,
      networkHospital: network === 'yes',
      accident,
      preExistingCondition: preExisting,
      roomRentPerDay: room,
      proportionalExpenses: doctor,
      otherExpenses: other,
      nonPayableAmount: notPayable,
    }

    setSubmitting(true)
    try {
      const response = await api.post<EstimateResponse>(`/policies/${policyId}/estimate`, request)
      setSubmittedTreatment(request.treatment)
      setResult(response)
    } catch (e) {
      setError(errorText(e))
    } finally {
      setSubmitting(false)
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
    return (
      <div className="card">
        <p className="muted">Loading claim estimator…</p>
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
  if (policy.status !== 'CONFIRMED') {
    return (
      <>
        <Link to="/" className="back-link">
          <ChevronLeftIcon size={15} />
          <span>All policies</span>
        </Link>
        <div className="banner banner-warn">
          <span>Review and confirm this policy&apos;s rules before estimating a claim.</span>
          <Link to={`/policies/${policy.id}/review`} className="btn btn-sm">
            Go to review
          </Link>
        </div>
      </>
    )
  }

  const daysPreview = Number(daysText)
  const roomPreview = parseMoney(roomRent) ?? 0
  const docPreview = parseMoney(proportional) ?? 0
  const otherPreview = parseMoney(otherCharges) ?? 0
  const totalPreview =
    Number.isInteger(daysPreview) && daysPreview >= 0 ? roomPreview * daysPreview + docPreview + otherPreview : 0

  return (
    <>
      <Link to="/" className="back-link">
        <ChevronLeftIcon size={15} />
        <span>All policies</span>
      </Link>

      <div className="page-head">
        <div>
          <h1>Estimate a claim</h1>
          <p className="page-sub">
            {policy.productName ?? policy.originalFilename ?? `Policy ${policy.id}`}
            {policy.insurer ? ` · ${policy.insurer}` : ''}
          </p>
        </div>
        <Link to={`/policies/${policy.id}/review`} className="btn btn-sm">
          View confirmed rules
        </Link>
      </div>

      <div className="estimate-grid">
        <form className="card" onSubmit={handleSubmit}>
          <div className="form-section">
            <div className="section-title-row">
              <h2>Treatment</h2>
              <span className="section-step">Step 1 of 3</span>
            </div>
            <div className="field" style={{ marginBottom: 0 }}>
              <span>What is the treatment or condition?</span>
              <TreatmentPicker treatments={treatments} value={treatment} onChange={setTreatment} />
            </div>
          </div>

          <div className="form-section">
            <div className="section-title-row">
              <h2>Admission</h2>
              <span className="section-step">Step 2 of 3</span>
            </div>
            <div className="form-row">
              <label className="field">
                <span>Admission date</span>
                <input type="date" required value={admissionDate} onChange={(e) => setAdmissionDate(e.target.value)} />
              </label>
              <label className="field">
                <span>Days in hospital</span>
                <input
                  type="number"
                  min="0"
                  step="1"
                  required
                  value={daysText}
                  onChange={(e) => setDaysText(e.target.value)}
                />
              </label>
            </div>

            <div className="field" style={{ marginBottom: '0.2rem' }}>
              <span>Is the hospital in your insurer&apos;s network?</span>
              <div className="segmented" role="group" aria-label="Network hospital">
                <button
                  type="button"
                  className={`seg-btn ${network === 'yes' ? 'is-active' : ''}`}
                  onClick={() => setNetwork('yes')}
                >
                  Yes, network (cashless)
                </button>
                <button
                  type="button"
                  className={`seg-btn ${network === 'no' ? 'is-active' : ''}`}
                  onClick={() => setNetwork('no')}
                >
                  No, non-network
                </button>
              </div>
            </div>

            <div className="toggle-stack">
              <label className="check">
                <input type="checkbox" checked={accident} onChange={(e) => setAccident(e.target.checked)} />
                Admission is due to an accident
              </label>
              <label className="check">
                <input type="checkbox" checked={preExisting} onChange={(e) => setPreExisting(e.target.checked)} />
                Condition existed before buying the policy (pre-existing)
              </label>
            </div>
          </div>

          <div className="form-section">
            <div className="section-title-row">
              <h2>Hospital bill estimate</h2>
              <span className="section-step">Step 3 of 3</span>
            </div>
            <div className="form-row">
              <label className="field">
                <span>Room rent per day</span>
                <div className="input-prefix-wrap">
                  <span className="input-prefix">₹</span>
                  <input
                    type="number"
                    min="0"
                    step="any"
                    placeholder="0"
                    value={roomRent}
                    onChange={(e) => setRoomRent(e.target.value)}
                  />
                </div>
              </label>
              <label className="field">
                <span>Doctor, surgeon, OT &amp; nursing</span>
                <div className="input-prefix-wrap">
                  <span className="input-prefix">₹</span>
                  <input
                    type="number"
                    min="0"
                    step="any"
                    placeholder="0"
                    value={proportional}
                    onChange={(e) => setProportional(e.target.value)}
                  />
                </div>
              </label>
            </div>
            <div className="form-row">
              <label className="field">
                <span>Medicines, tests &amp; other charges</span>
                <div className="input-prefix-wrap">
                  <span className="input-prefix">₹</span>
                  <input
                    type="number"
                    min="0"
                    step="any"
                    placeholder="0"
                    value={otherCharges}
                    onChange={(e) => setOtherCharges(e.target.value)}
                  />
                </div>
              </label>
              <label className="field">
                <span>Non-payable consumables (optional)</span>
                <div className="input-prefix-wrap">
                  <span className="input-prefix">₹</span>
                  <input
                    type="number"
                    min="0"
                    step="any"
                    placeholder="0"
                    value={nonPayable}
                    onChange={(e) => setNonPayable(e.target.value)}
                  />
                </div>
              </label>
            </div>
            <p className="small muted">
              Total entered bill: <strong className="tabular">{formatMoney(totalPreview)}</strong>
            </p>
          </div>

          {error && (
            <div className="error" role="alert">
              {error}
            </div>
          )}

          <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={submitting}>
            {submitting ? 'Calculating…' : 'Calculate payout estimate'}
          </button>
        </form>

        <div ref={resultRef} className="estimate-sticky">
          {result ? (
            <EstimateResult result={result} treatment={submittedTreatment} />
          ) : (
            <section className="card placeholder-card">
              <div>
                <h2>Policy snapshot</h2>
                <p className="small muted">
                  Fill in the treatment, admission, and estimated charges on the left to see a line-by-line payout
                  breakdown.
                </p>
              </div>
              <div className="kv-list">
                <div>
                  <div className="kv-label">Sum insured</div>
                  <div className="kv-value tabular">{formatMoney(policy.sumInsured ?? 0)}</div>
                </div>
                <div>
                  <div className="kv-label">Cover counted from</div>
                  <div className="kv-value tabular">{policy.continuousCoverSince ?? policy.startDate}</div>
                </div>
              </div>
              <p className="small muted">
                {treatments.length} policy-specific treatment rule{treatments.length === 1 ? '' : 's'} loaded for
                matching.
              </p>
            </section>
          )}
        </div>
      </div>
    </>
  )
}
