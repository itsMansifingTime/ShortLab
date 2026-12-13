export type ValueType =
  | 'number'
  | 'percent'
  | 'currency'
  | 'date'
  | 'duration'
  | 'boolean'
  | 'text'
  | 'select'
  | 'multi_select'
  | 'calculated'

export type VerificationStatus = 'confirmed' | 'estimate' | 'hypothesis' | 'missing'
export type Confidence = 'high' | 'medium' | 'low' | 'unknown'

export interface MetricDefinition {
  id: number
  key: string
  name: string
  description: string
  value_type: ValueType
  unit: string
  category: string
  formula: string
  source: string
  options: string[]
  sort_order: number
  archived: boolean
}

export interface MetricValue {
  metric_id: number
  key: string
  name: string
  value_type: ValueType
  unit: string
  category: string
  value: unknown
  verification_status: VerificationStatus
  confidence: Confidence
  source_url: string
  observed_at: string | null
  available_at: string | null
  notes: string
  calculated?: boolean
  formula?: string
}

export interface Incident {
  id: number
  ticker: string
  company_name: string
  title: string
  spike_start: string | null
  spike_end: string | null
  status: string
  notes: string
  tags: string[]
  metrics?: Record<string, MetricValue>
}

export interface ComparisonView {
  id: number
  name: string
  metric_keys: string[]
  incident_ids: number[]
  sort: { key?: string; dir?: string }
  filters: Record<string, unknown>
  group_by: string
}

export interface Hypothesis {
  id: number
  title: string
  body: string
  metric_keys: string[]
  conditions: { metric_key: string; op: string; value: unknown }[]
  analysis_mode: 'retrospective' | 'out_of_sample'
  evaluation: Record<string, unknown>
}
