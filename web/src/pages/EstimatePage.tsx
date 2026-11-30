import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { errorText } from '../api/errors'
import type { EstimateRequest, EstimateResponse, Policy, TreatmentOption } from '../api/types'
import { EstimateResult } from '../components/EstimateResult'
import { formatMoney } from '../components/format'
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
    if (result) {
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
      setError("Say whether the hospital is in your insurer's network")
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
  if (policy.status !== 'CONFIRMED') {
    return (
      <>
        <p>
          <Link to="/">← Back to your policies</Link>
        </p>
        <div className="banner banner-warn">
          Review and confirm this policy&apos;s rules before estimating a claim.{' '}
          <Link to={`/policies/${policy.id}/review`}>Go to the review screen</Link>
        </div>
      </>
    )
  }

  return (
    <>
      <p>
        <Link to="/">← Back to your policies</Link>
      </p>
      <h1>Estimate a claim</h1>
      <p className="muted">
        {policy.productName ?? policy.originalFilename ?? `Policy ${policy.id}`}
        {policy.insurer ? ` · ${policy.insurer}` : ''} · cover counted from{' '}
        {policy.continuousCoverSince ?? policy.startDate} · sum insured {formatMoney(policy.sumInsured ?? 0)}
      </p>

      <form className="card" onSubmit={handleSubmit}>
        <h2>1. The treatment</h2>
        <div className="field">
          <span>What is the treatment or condition?</span>
          <TreatmentPicker treatments={treatments} value={treatment} onChange={setTreatment} />
        </div>

        <h2>2. The admission</h2>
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

        <fieldset>
          <legend>Is the hospital in your insurer&apos;s network?</legend>
          <label className="check">
            <input type="radio" name="network" checked={network === 'yes'} onChange={() => setNetwork('yes')} />
            Yes, a network hospital (cashless)
          </label>
          <label className="check">
            <input type="radio" name="network" checked={network === 'no'} onChange={() => setNetwork('no')} />
            No, a non-network hospital
          </label>
          <p className="small muted">If you are not sure, the hospital&apos;s insurance desk can tell you.</p>
        </fieldset>

        <label className="check">
          <input type="checkbox" checked={accident} onChange={(e) => setAccident(e.target.checked)} />
          The admission is because of an accident
        </label>
        <label className="check">
          <input type="checkbox" checked={preExisting} onChange={(e) => setPreExisting(e.target.checked)} />
          The condition existed before I bought the policy (pre-existing)
        </label>

        <h2>3. The bill (from the hospital&apos;s estimate)</h2>
        <div className="form-row">
          <label className="field">
            <span>Room rent per day (₹)</span>
            <input type="number" min="0" step="any" value={roomRent} onChange={(e) => setRoomRent(e.target.value)} />
          </label>
          <label className="field">
            <span>Doctor, surgeon, OT and nursing charges (₹)</span>
            <input
              type="number"
              min="0"
              step="any"
              value={proportional}
              onChange={(e) => setProportional(e.target.value)}
            />
          </label>
        </div>
        <div className="form-row">
          <label className="field">
            <span>Medicines, tests and all other charges (₹)</span>
            <input
              type="number"
              min="0"
              step="any"
              value={otherCharges}
              onChange={(e) => setOtherCharges(e.target.value)}
            />
          </label>
          <label className="field">
            <span>Of those, items insurers never pay (₹)</span>
            <input type="number" min="0" step="any" value={nonPayable} onChange={(e) => setNonPayable(e.target.value)} />
          </label>
        </div>
        <p className="small muted">
          Items insurers never pay are things like consumables and registration fees. Leave this empty if you do not
          know.
        </p>

        {error && (
          <div className="error" role="alert">
            {error}
          </div>
        )}
        <button type="submit" className="btn btn-primary" disabled={submitting}>
          {submitting ? 'Calculating…' : 'Estimate my claim'}
        </button>
      </form>

      <div ref={resultRef}>{result && <EstimateResult result={result} treatment={submittedTreatment} />}</div>
    </>
  )
}