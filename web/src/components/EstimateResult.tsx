import type { EstimateResponse } from '../api/types'
import { formatMoney } from './format'

const STEP_LABEL: Record<string, string> = {
  BILLED: 'Hospital bill',
  NON_PAYABLE: 'Non-payable items',
  ROOM_RENT_CAP: 'Room rent cap',
  PROPORTIONAL_DEDUCTION: 'Proportional cut',
  SUBLIMIT: 'Treatment sub-limit',
  COPAY: 'Co-pay',
  SUM_INSURED_CAP: 'Sum insured cap',
  REJECTED: 'Claim rejected',
}

interface Props {
  result: EstimateResponse
  treatment: string
}

export function EstimateResult({ result, treatment }: Props) {
  const rejection = result.rejected ? result.breakdown.find((line) => line.step === 'REJECTED') : undefined
  // When no rule matches the treatment, the server puts that explanation first; it is shown as a banner instead.
  const notes = result.treatmentMatched ? result.notes : result.notes.slice(1)
  const insurerPct =
    result.billedTotal > 0 && !result.rejected
      ? Math.min(100, Math.max(0, Math.round((result.insurerPays / result.billedTotal) * 100)))
      : 0

  return (
    <section className="card result" aria-live="polite">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', gap: '0.75rem' }}>
        <h2>Estimate for {treatment}</h2>
        {!result.rejected && result.billedTotal > 0 && (
          <span className="small muted tabular">{insurerPct}% covered</span>
        )}
      </div>

      {rejection && (
        <div className="error" role="alert" style={{ marginTop: '0.75rem' }}>
          <strong>Likely rejected:</strong> {rejection.reason}.
        </div>
      )}

      {!result.treatmentMatched && !rejection && (
        <div className="banner banner-warn" style={{ marginTop: '0.75rem' }}>
          No policy rule is specific to “{treatment}”, so only general rules were applied.
        </div>
      )}

      <div className="amounts">
        <div className="tile">
          <div className="label">Hospital bill</div>
          <div className="amount tabular">{formatMoney(result.billedTotal)}</div>
        </div>
        <div className="tile tile-ok">
          <div className="label">Insurer pays</div>
          <div className="amount tabular">{formatMoney(result.insurerPays)}</div>
        </div>
        <div className="tile">
          <div className="label">You pay</div>
          <div className="amount tabular">{formatMoney(result.userPays)}</div>
        </div>
      </div>

      {!result.rejected && result.billedTotal > 0 && (
        <div className="split-bar" title={`Insurer ${insurerPct}% · You ${100 - insurerPct}%`}>
          <div className="split-insurer" style={{ width: `${insurerPct}%` }} />
          <div className="split-user" style={{ width: `${100 - insurerPct}%` }} />
        </div>
      )}

      <h3>Breakdown</h3>
      <table>
        <thead>
          <tr>
            <th>Step</th>
            <th className="num">Change</th>
            <th className="num">Covered</th>
          </tr>
        </thead>
        <tbody>
          {result.breakdown.map((line, i) => {
            const source = line.sourceClauseId === null ? undefined : result.sources[String(line.sourceClauseId)]
            return (
              <tr key={i}>
                <td>
                  <div style={{ fontWeight: 500 }}>{STEP_LABEL[line.step] ?? line.step}</div>
                  <div className="small muted">{line.reason}</div>
                  {source && (
                    <details className="source">
                      <summary>
                        Clause {source.label ?? source.index}
                        {source.page ? ` · p. ${source.page}` : ''}
                      </summary>
                      <p className="clause-text">{source.text}</p>
                    </details>
                  )}
                </td>
                <td className={`num tabular ${line.amountChange < 0 ? 'neg' : ''}`}>
                  {formatMoney(line.amountChange)}
                </td>
                <td className="num tabular">{formatMoney(line.runningTotal)}</td>
              </tr>
            )
          })}
        </tbody>
      </table>

      {notes.length > 0 && (
        <details className="notes-box">
          <summary>Rules not applied automatically ({notes.length})</summary>
          <ul>
            {notes.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
        </details>
      )}

      <p className="small muted" style={{ marginTop: '0.9rem' }}>
        Estimate based on your confirmed rules. Final insurer assessment and pre-authorisation can differ.
      </p>
    </section>
  )
}
