export type Measure = 'objects' | 'overlap' | 'edit'
export type Status = 'exact' | 'near' | 'unverified'

export interface Endpoint {
  /** Unique id inside one query, e.g. "car A". Sent to the API as the variable name. */
  var: string
  label: string
}

/** One relationship row as the person builds it. Either end may still be empty. */
export interface Row {
  id: number
  src: Endpoint | null
  predicate: string
  dst: Endpoint | null
}

export interface QueryPayload {
  vertices: { var: string; label: string }[]
  edges: { src: string; predicate: string; dst: string }[]
}

export interface Match {
  var: string
  label: string
  box: [number, number, number, number]
}

export interface ResultRow {
  image_id: number
  url: string | null
  width: number | null
  height: number | null
  available: number
  status: Status
  score: number
  bound: boolean
  matches: Match[]
  satisfied: number[]
}

export interface Metrics {
  candidates: number
  exact_count: number
  near_count: number
  retrieval_ms: number
  verification_ms: number
  scoring_ms: number
  total_ms: number
}

export type IncompleteReason = 'time_budget' | 'step_budget' | 'candidate_cap'

export interface SearchResponse {
  results: ResultRow[]
  metrics: Metrics | null
  incomplete: IncompleteReason[]
  unexamined: number
  warnings: string[]
}

export type CompareResponse = Record<Measure, SearchResponse>
