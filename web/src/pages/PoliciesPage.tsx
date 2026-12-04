import { useCallback, useEffect, useState } from 'react'
import type { DragEvent, FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { errorText } from '../api/errors'
import type { Policy, PolicyStatus } from '../api/types'
import { formatMoney } from '../components/format'
import { ArrowRightIcon, FileTextIcon, TrashIcon, UploadIcon } from '../components/Icons'

const MAX_BYTES = 10 * 1024 * 1024

const STATUS_LABEL: Record<PolicyStatus, string> = {
  UPLOADED: 'Uploaded',
  PROCESSING: 'Analyzing…',
  READY_FOR_REVIEW: 'Ready for review',
  CONFIRMED: 'Confirmed',
  FAILED: 'Failed',
}

export function PoliciesPage() {
  const [policies, setPolicies] = useState<Policy[]>([])
  const [loading, setLoading] = useState(true)
  const [listError, setListError] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<number | null>(null)

  const [showUpload, setShowUpload] = useState(false)
  const [dragging, setDragging] = useState(false)
  const [file, setFile] = useState<File | null>(null)
  const [insurer, setInsurer] = useState('')
  const [productName, setProductName] = useState('')
  const [formKey, setFormKey] = useState(0)
  const [uploading, setUploading] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      setPolicies(await api.get<Policy[]>('/policies'))
      setListError(null)
    } catch (e) {
      setListError(errorText(e))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  const hasProcessing = policies.some((p) => p.status === 'PROCESSING')
  useEffect(() => {
    if (!hasProcessing) {
      return
    }
    const timer = setInterval(() => void load(), 3000)
    return () => clearInterval(timer)
  }, [hasProcessing, load])

  function handleDrop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault()
    setDragging(false)
    const dropped = event.dataTransfer.files?.[0]
    if (dropped) {
      setFile(dropped)
      setFormError(null)
    }
  }

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError(null)
    if (!file) {
      setFormError('Choose a PDF file first')
      return
    }
    if (file.size > MAX_BYTES) {
      setFormError('The file is larger than 10 MB')
      return
    }
    const form = new FormData()
    form.append('file', file)
    if (insurer.trim()) {
      form.append('insurer', insurer.trim())
    }
    if (productName.trim()) {
      form.append('productName', productName.trim())
    }

    setUploading(true)
    try {
      const created = await api.upload<Policy>('/policies', form)
      setPolicies((list) => [created, ...list])
      setFile(null)
      setInsurer('')
      setProductName('')
      setFormKey((k) => k + 1)
      setShowUpload(false)
    } catch (e) {
      setFormError(errorText(e))
    } finally {
      setUploading(false)
    }
  }

  async function handleAnalyze(id: number) {
    setBusyId(id)
    setListError(null)
    try {
      const updated = await api.post<Policy>(`/policies/${id}/analyze`)
      setPolicies((list) => list.map((p) => (p.id === id ? updated : p)))
    } catch (e) {
      setListError(errorText(e))
    } finally {
      setBusyId(null)
    }
  }

  async function handleDelete(policy: Policy) {
    if (!window.confirm(`Delete "${policy.productName ?? policy.originalFilename ?? 'this policy'}"?`)) {
      return
    }
    setBusyId(policy.id)
    setListError(null)
    try {
      await api.delete<void>(`/policies/${policy.id}`)
      setPolicies((list) => list.filter((p) => p.id !== policy.id))
    } catch (e) {
      setListError(errorText(e))
    } finally {
      setBusyId(null)
    }
  }

  const uploadOpen = showUpload || (!loading && policies.length === 0)

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Your policies</h1>
          <p className="page-sub">Upload a policy wording PDF, verify extracted rules, then estimate a claim.</p>
        </div>
        {policies.length > 0 && (
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => {
              setFormError(null)
              setShowUpload((open) => !open)
            }}
          >
            <UploadIcon size={15} />
            <span>{uploadOpen ? 'Close upload' : 'Add policy'}</span>
          </button>
        )}
      </div>

      {uploadOpen && (
        <form key={formKey} className="card upload-panel" onSubmit={handleUpload}>
          <h2>Upload policy wording</h2>
          <p className="small muted" style={{ marginBottom: '0.9rem' }}>
            Upload the terms &amp; conditions PDF (up to 10 MB).
          </p>

          <label
            className={`dropzone ${dragging ? 'is-drag' : ''}`}
            onDragOver={(e) => {
              e.preventDefault()
              setDragging(true)
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
          >
            <input
              type="file"
              accept="application/pdf,.pdf"
              onChange={(e) => {
                setFile(e.target.files?.[0] ?? null)
                setFormError(null)
              }}
            />
            <span className="dropzone-icon">
              <UploadIcon size={18} />
            </span>
            {file ? (
              <>
                <strong>{file.name}</strong>
                <span className="small muted">{(file.size / (1024 * 1024)).toFixed(2)} MB · Click to change</span>
              </>
            ) : (
              <>
                <strong>Choose a PDF or drag it here</strong>
                <span className="small muted">Policy wording document, max 10 MB</span>
              </>
            )}
          </label>

          <div className="form-row">
            <label className="field">
              <span>Insurer (optional)</span>
              <input
                value={insurer}
                maxLength={255}
                placeholder="e.g. HDFC ERGO"
                onChange={(e) => setInsurer(e.target.value)}
              />
            </label>
            <label className="field">
              <span>Product name (optional)</span>
              <input
                value={productName}
                maxLength={255}
                placeholder="e.g. Optima Secure"
                onChange={(e) => setProductName(e.target.value)}
              />
            </label>
          </div>

          {formError && (
            <div className="error" role="alert">
              {formError}
            </div>
          )}

          <div style={{ display: 'flex', gap: '0.6rem' }}>
            <button type="submit" className="btn btn-primary" disabled={uploading}>
              {uploading ? 'Uploading…' : 'Upload policy'}
            </button>
            {policies.length > 0 && (
              <button type="button" className="btn btn-ghost" onClick={() => setShowUpload(false)}>
                Cancel
              </button>
            )}
          </div>
        </form>
      )}

      {listError && (
        <div className="error" role="alert">
          {listError}
        </div>
      )}

      {loading ? (
        <div className="card">
          <p className="muted">Loading your policies…</p>
        </div>
      ) : policies.length === 0 ? (
        <div className="card empty-state">
          <FileTextIcon size={28} className="muted" />
          <h2>No policies uploaded yet</h2>
          <p>Add your health insurance policy PDF above to extract waiting periods, co-pays, room limits, and exclusions.</p>
        </div>
      ) : (
        <section className="policy-list" aria-label="Uploaded policies">
          {policies.map((p) => {
            const title = p.productName ?? p.originalFilename ?? `Policy ${p.id}`
            return (
              <article key={p.id} className="policy-item">
                <div className="policy-main">
                  <div className="policy-icon">
                    <FileTextIcon size={18} />
                  </div>
                  <div className="policy-info">
                    <div className="policy-title-row">
                      <span className="policy-title">{title}</span>
                      <span className={`badge badge-${p.status.toLowerCase()}`}>
                        {p.status === 'PROCESSING' && <span className="pulse-dot" aria-hidden="true" />}
                        {STATUS_LABEL[p.status]}
                      </span>
                    </div>
                    <div className="policy-meta">
                      {p.insurer && <span>{p.insurer}</span>}
                      <span>Added {new Date(p.createdAt).toLocaleDateString()}</span>
                      {p.status === 'CONFIRMED' && p.sumInsured !== null && (
                        <span className="tabular">Sum insured {formatMoney(p.sumInsured)}</span>
                      )}
                      {p.status === 'CONFIRMED' && (p.continuousCoverSince ?? p.startDate) && (
                        <span>Cover since {p.continuousCoverSince ?? p.startDate}</span>
                      )}
                    </div>
                    {p.analysisError && <div className="policy-error">{p.analysisError}</div>}
                  </div>
                </div>

                <div className="policy-actions">
                  {(p.status === 'UPLOADED' || p.status === 'FAILED') && (
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      disabled={busyId === p.id}
                      onClick={() => void handleAnalyze(p.id)}
                    >
                      {p.status === 'FAILED' ? 'Try again' : 'Analyze policy'}
                    </button>
                  )}
                  {p.status === 'READY_FOR_REVIEW' && (
                    <Link className="btn btn-primary btn-sm" to={`/policies/${p.id}/review`}>
                      <span>Review rules</span>
                      <ArrowRightIcon size={14} />
                    </Link>
                  )}
                  {p.status === 'CONFIRMED' && (
                    <>
                      <Link className="btn btn-primary btn-sm" to={`/policies/${p.id}/estimate`}>
                        <span>Estimate claim</span>
                        <ArrowRightIcon size={14} />
                      </Link>
                      <Link className="btn btn-sm" to={`/policies/${p.id}/review`}>
                        View rules
                      </Link>
                    </>
                  )}
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    aria-label={`Delete ${title}`}
                    title="Delete policy"
                    disabled={busyId === p.id || p.status === 'PROCESSING'}
                    onClick={() => void handleDelete(p)}
                  >
                    <TrashIcon size={15} />
                  </button>
                </div>
              </article>
            )
          })}
        </section>
      )}
    </>
  )
}
