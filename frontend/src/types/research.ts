export type ResearchDepth = 'quick' | 'standard' | 'deep'

export type ResearchStatus = 
  | 'queued' 
  | 'planning' 
  | 'researching' 
  | 'critiquing' 
  | 'reflecting' 
  | 'writing' 
  | 'completed' 
  | 'failed' 
  | 'cancelled' 
  | 'paused'

export type SourceType = 'web' | 'arxiv' | 'document' | 'internal'

export type VerificationStatus = 
  | 'verified' 
  | 'partially_supported' 
  | 'unsupported' 
  | 'conflicting' 
  | 'verification_unavailable'

export type AgentType = 
  | 'planner' 
  | 'web_researcher' 
  | 'document_researcher' 
  | 'technical_specialist' 
  | 'academic_specialist' 
  | 'critic' 
  | 'reflector' 
  | 'fact_checker' 
  | 'writer'

export interface SubQuestion {
  id: string
  question: string
  priority: number
  expected_sources: number
  agent_type: AgentType
}

export interface ResearchPlan {
  sub_questions: SubQuestion[]
  estimated_sources: number
  estimated_duration_seconds: number
  max_revisions: number
  max_steps: number
}

export interface SourceInfo {
  source_id: string
  ref_num: number
  url: string
  title: string
  source_type: SourceType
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
  verification_status: VerificationStatus
  supporting_sources: string[]
  contradicting_sources: string[]
}

export interface Finding {
  claim: string
  evidence_ids: string[]
  confidence: number
  supporting_sources: string[]
}

export interface ConflictingFinding {
  claim: string
  evidence_ids: string[]
  conflicting_evidence_ids: string[]
  description: string
}

export interface ResearchReport {
  research_id: string
  executive_summary: string
  methodology: string
  findings: Finding[]
  conflicting_findings: ConflictingFinding[]
  limitations: string[]
  conclusions: string[]
  recommendations: string[]
  sources: SourceInfo[]
  generated_at: string
}

export interface ResearchEvent {
  event_id: string
  event_type: string
  agent_name: string | null
  message: string
  timestamp: string
  metadata: Record<string, any>
}