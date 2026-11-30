import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { errorText } from '../api/errors'
import type { Policy, PolicyStatus } from '../api/types'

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

  return (
    <>
      <h1>Your policies</h1>

      <form key={formKey} className="card" onSubmit={handleUpload}>
        <h2>Add a policy</h2>
        <p className="muted">Upload the policy wording PDF (the terms and conditions document), up to 10 MB.</p>
        <div className="form-row">
          <label className="field">
            <span>Policy PDF</span>
            <input type="file" accept="application/pdf,.pdf" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          </label>
          <label className="field">
            <span>Insurer (optional)</span>
            <input value={insurer} maxLength={255} onChange={(e) => setInsurer(e.target.value)} />
          </label>
          <label className="field">
            <span>Product name (optional)</span>
            <input value={productName} maxLength={255} onChange={(e) => setProductName(e.target.value)} />
          </label>
        </div>
        {formError && (
          <div className="error" role="alert">
            {formError}
          </div>
        )}
        <button type="submit" className="btn btn-primary" disabled={uploading}>
          {uploading ? 'Uploading…' : 'Upload'}
        </button>
      </form>

      {listError && (
        <div className="error" role="alert">
          {listError}
        </div>
      )}

      <section className="card">
        <h2>Uploaded policies</h2>
        {loading ? (
          <p className="muted">Loading…</p>
        ) : policies.length === 0 ? (
          <p className="muted">No policies yet. Upload one above.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Policy</th>
                <th>Insurer</th>
                <th>Uploaded</th>
                <th>Status</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {policies.map((p) => (
                <tr key={p.id}>
                  <td>{p.productName ?? p.originalFilename ?? `Policy ${p.id}`}</td>
                  <td>{p.insurer ?? '—'}</td>
                  <td>{new Date(p.createdAt).toLocaleDateString()}</td>
                  <td>
                    <span className={`badge badge-${p.status.toLowerCase()}`}>{STATUS_LABEL[p.status]}</span>
                    {p.analysisError && <div className="small muted">{p.analysisError}</div>}
                  </td>
                  <td className="actions">
                    {(p.status === 'UPLOADED' || p.status === 'FAILED') && (
                      <button
                        type="button"
                        className="btn btn-primary"
                        disabled={busyId === p.id}
                        onClick={() => void handleAnalyze(p.id)}
                      >
                        {p.status === 'FAILED' ? 'Try again' : 'Analyze'}
                      </button>
                    )}
                    {p.status === 'READY_FOR_REVIEW' && (
                      <Link className="btn btn-primary" to={`/policies/${p.id}/review`}>
                        Review rules
                      </Link>
                    )}
                    {p.status === 'CONFIRMED' && (
                      <>
                        <Link className="btn btn-primary" to={`/policies/${p.id}/estimate`}>
                          Estimate a claim
                        </Link>
                        <Link className="btn" to={`/policies/${p.id}/review`}>
                          View rules
                        </Link>
                      </>
                    )}
                    <button
                      type="button"
                      className="btn btn-danger"
                      disabled={busyId === p.id || p.status === 'PROCESSING'}
                      onClick={() => void handleDelete(p)}
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </>
  )
}