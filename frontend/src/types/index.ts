export * from './auth'
export * from './research'

export interface ResearchRequest {
  question: string
  depth: 'quick' | 'standard' | 'deep'
  preferred_domains?: string[]
  document_ids?: string[]
  model_provider?: string
  model_name?: string
}

export interface ResearchResponse {
  research_id: string
  status: string
  message: string
}

export interface ResearchStatus {
  research_id: string
  question: string
  depth: string
  status: string
  progress: number
  current_step: string | null
  created_at: string
  updated_at: string
  completed_at: string | null
  error: string | null
}

export interface SourceInfo {
  source_id: string
  ref_num: number
  url: string
  title: string
  source_type: string
  credibility_score: number
  authority_score: number
  relevance_score: number
  recency_score: number
  publication_date: string | null
  domain: string | null
  is_off_topic: boolean
}

export interface EvidenceInfo {
  evidence_id: string
  source_id: string
  claim: string
  excerpt: string
  offset_start: number
  offset_end: number
  content_hash: string
  verification_status: string
  supporting_sources: string[]
  contradicting_sources: string[]
}

export interface ResearchReport {
  research_id: string
  executive_summary: string
  methodology: string
  findings: Array<{ claim: string; evidence_ids: string[] }>
  conflicting_findings: Array<{ claim: string; description: string }>
  limitations: string[]
  conclusions: string[]
  recommendations: string[]
  sources: Array<{ ref_num: number; title: string; url: string; source_type: string; credibility_score: number }>
  generated_at: string
}

export interface DocumentInfo {
  document_id: string
  filename: string
  file_type: string
  size_bytes: number
  status: string
  chunks_count: number
  created_at: string
}

export interface HealthResponse {
  status: string
  version: string
}