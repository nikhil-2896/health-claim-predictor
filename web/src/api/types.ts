export type PolicyStatus = 'UPLOADED' | 'PROCESSING' | 'READY_FOR_REVIEW' | 'CONFIRMED' | 'FAILED'

export type RuleType =
  | 'ROOM_RENT_CAP'
  | 'COPAY'
  | 'INITIAL_WAITING'
  | 'SPECIFIC_WAITING'
  | 'PRE_EXISTING_WAITING'
  | 'SUBLIMIT'
  | 'EXCLUSION'

export type RuleUnit =
  | 'INR'
  | 'INR_PER_DAY'
  | 'PERCENT'
  | 'PERCENT_OF_SUM_INSURED'
  | 'PERCENT_OF_SUM_INSURED_PER_DAY'
  | 'DAYS'
  | 'MONTHS'
  | 'NONE'

export type RuleCondition = 'ALWAYS' | 'NON_NETWORK_HOSPITAL' | 'NETWORK_HOSPITAL' | 'OTHER'

export interface AuthResponse {
  token: string
  email: string
}

export interface Policy {
  id: number
  insurer: string | null
  productName: string | null
  originalFilename: string | null
  startDate: string | null
  continuousCoverSince: string | null
  sumInsured: number | null
  status: PolicyStatus
  analysisError: string | null
  createdAt: string
}

export interface SourceClause {
  index: number
  label: string | null
  section: string | null
  page: number | null
  text: string
}

export interface Rule {
  id: number
  ruleType: RuleType
  key: string | null
  value: number | null
  unit: RuleUnit
  condition: RuleCondition
  conditionText: string | null
  evidence: string[]
  confidence: 'HIGH' | 'MEDIUM' | 'LOW'
  needsReview: boolean
  reviewReason: string | null
  confirmed: boolean
  edited: boolean
  rejected: boolean
  source: SourceClause | null
}

/** Partial update: only the fields that are present are applied by the server. */
export interface RuleUpdate {
  confirmed?: boolean
  rejected?: boolean
  value?: number
  unit?: RuleUnit
  condition?: RuleCondition
  key?: string
}

export interface ConfirmPolicyRequest {
  startDate: string
  continuousCoverSince?: string
  sumInsured: number
}

export interface TreatmentOption {
  name: string
  ruleTypes: RuleType[]
}

export interface EstimateRequest {
  treatment: string
  admissionDate: string
  daysInHospital: number
  networkHospital: boolean
  accident: boolean
  preExistingCondition: boolean
  roomRentPerDay: number
  proportionalExpenses: number
  otherExpenses: number
  nonPayableAmount: number
}

export interface BreakdownLine {
  step: string
  amountChange: number
  runningTotal: number
  reason: string
  sourceClauseId: number | null
}

export interface EstimateResponse {
  billedTotal: number
  insurerPays: number
  userPays: number
  rejected: boolean
  treatmentMatched: boolean
  breakdown: BreakdownLine[]
  sources: Record<string, SourceClause>
  notes: string[]
}