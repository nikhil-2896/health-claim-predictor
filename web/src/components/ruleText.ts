import type { Rule, RuleCondition, RuleType, RuleUnit } from '../api/types'

export const RULE_TYPE_TITLE: Record<RuleType, string> = {
  ROOM_RENT_CAP: 'Room rent limits',
  COPAY: 'Co-pay',
  INITIAL_WAITING: 'Initial waiting period',
  PRE_EXISTING_WAITING: 'Pre-existing conditions waiting period',
  SPECIFIC_WAITING: 'Waiting periods for specific treatments',
  SUBLIMIT: 'Limits on specific treatments',
  EXCLUSION: 'Exclusions (not covered)',
}

export const RULE_TYPE_ORDER: RuleType[] = [
  'ROOM_RENT_CAP',
  'COPAY',
  'INITIAL_WAITING',
  'PRE_EXISTING_WAITING',
  'SPECIFIC_WAITING',
  'SUBLIMIT',
  'EXCLUSION',
]

export const UNIT_LABEL: Record<RuleUnit, string> = {
  INR: '₹ amount',
  INR_PER_DAY: '₹ per day',
  PERCENT: '% of the claim',
  PERCENT_OF_SUM_INSURED: '% of sum insured',
  PERCENT_OF_SUM_INSURED_PER_DAY: '% of sum insured per day',
  DAYS: 'days',
  MONTHS: 'months',
  NONE: 'no value',
}

export const CONDITION_LABEL: Record<RuleCondition, string> = {
  ALWAYS: 'Always',
  NON_NETWORK_HOSPITAL: 'Non-network hospitals only',
  NETWORK_HOSPITAL: 'Network hospitals only',
  OTHER: 'Depends on a condition',
}

export function formatValue(value: number | null, unit: RuleUnit): string {
  if (value === null) {
    return 'an amount that is not stated'
  }
  const n = value.toLocaleString('en-IN', { maximumFractionDigits: 2 })
  switch (unit) {
    case 'INR':
      return `₹${n}`
    case 'INR_PER_DAY':
      return `₹${n} per day`
    case 'PERCENT':
      return `${n}%`
    case 'PERCENT_OF_SUM_INSURED':
      return `${n}% of the sum insured`
    case 'PERCENT_OF_SUM_INSURED_PER_DAY':
      return `${n}% of the sum insured per day`
    case 'DAYS':
      return `${n} days`
    case 'MONTHS':
      return `${n} months`
    default:
      return n
  }
}

function conditionSuffix(rule: Rule): string {
  switch (rule.condition) {
    case 'NON_NETWORK_HOSPITAL':
      return ' (non-network hospitals only)'
    case 'NETWORK_HOSPITAL':
      return ' (network hospitals only)'
    case 'OTHER':
      return rule.conditionText ? ` (${rule.conditionText})` : ' (depends on a condition in the policy)'
    default:
      return ''
  }
}

function baseText(rule: Rule): string {
  const subject = rule.key ?? 'the whole policy'
  const value = formatValue(rule.value, rule.unit)
  switch (rule.ruleType) {
    case 'ROOM_RENT_CAP':
      return `Room rent limit${rule.key ? ` (${rule.key})` : ''}: ${value}`
    case 'COPAY':
      return `You pay ${value} of the claim yourself (co-pay)`
    case 'INITIAL_WAITING':
      return `Nothing is covered during the first ${value}`
    case 'PRE_EXISTING_WAITING':
      return `Pre-existing conditions are not covered for the first ${value}`
    case 'SPECIFIC_WAITING':
      return `${subject}: not covered for the first ${value}`
    case 'SUBLIMIT':
      return `${subject}: payout limited to ${value}`
    case 'EXCLUSION':
      return `${subject}: not covered`
  }
}

/** One plain-language sentence for a rule. */
export function describeRule(rule: Rule): string {
  return baseText(rule) + conditionSuffix(rule)
}