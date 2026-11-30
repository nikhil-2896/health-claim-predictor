import type { EstimateResponse } from '../api/types'
import { formatMoney } from './format'

const STEP_LABEL: Record<string, string> = {
  BILLED: 'Hospital bill',
  NON_PAYABLE: 'Items insurers never pay',
  ROOM_RENT_CAP: 'Room rent above the limit',
  PROPORTIONAL_DEDUCTION: 'Proportional reduction',
  SUBLIMIT: 'Limit for this treatment',
  COPAY: 'Your co-pay',
  SUM_INSURED_CAP: 'Sum insured limit',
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

  return (
    <section className="card result">
      <h2>Estimate for {treatment}</h2>

      {rejection && (
        <div className="error" role="alert">
          <strong>This claim would probably be rejected.</strong> {rejection.reason}.
        </div>
      )}

      {!result.treatmentMatched && (
        <div className="banner banner-warn">
          This policy has no rule specific to “{treatment}”, so only the general rules were applied.
        </div>
      )}

      <div className="amounts">
        <div className="tile">
          <div className="label">Hospital bill</div>
          <div className="amount">{formatMoney(result.billedTotal)}</div>
        </div>
        <div className="tile tile-ok">
          <div className="label">Insurer pays (estimate)</div>
          <div className="amount">{formatMoney(result.insurerPays)}</div>
        </div>
        <div className="tile">
          <div className="label">You pay (estimate)</div>
          <div className="amount">{formatMoney(result.userPays)}</div>
        </div>
      </div>

      <h3>How we got there</h3>
      <table>
        <thead>
          <tr>
            <th>Step</th>
            <th className="num">Change</th>
            <th className="num">Covered so far</th>
            <th>Why</th>
          </tr>
        </thead>
        <tbody>
          {result.breakdown.map((line, i) => {
            const source = line.sourceClauseId === null ? undefined : result.sources[String(line.sourceClauseId)]
            return (
              <tr key={i}>
                <td>{STEP_LABEL[line.step] ?? line.step}</td>
                <td className={`num ${line.amountChange < 0 ? 'neg' : ''}`}>{formatMoney(line.amountChange)}</td>
                <td className="num">{formatMoney(line.runningTotal)}</td>
                <td>
                  {line.reason}
                  {source && (
                    <details className="source">
                      <summary>
                        Policy clause {source.label ?? source.index}
                        {source.page ? `, page ${source.page}` : ''}
                      </summary>
                      <p className="clause-text">{source.text}</p>
                    </details>
                  )}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>

      {notes.length > 0 && (
        <details className="group">
          <summary>Rules we could not apply automatically ({notes.length})</summary>
          <ul>
            {notes.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
        </details>
      )}

      <p className="small muted">
        This is an estimate based on the rules you confirmed, not a promise from your insurer. The hospital&apos;s final
        bill, the insurer&apos;s pre-authorisation and their final assessment can differ.
      </p>
    </section>
  )
}