export type SummaryMode = "adaptive" | "short" | "structured" | "extended"
export type ProviderOption = "auto" | "openrouter" | "gemini"

export interface SummarySection {
  title: string
  content: string
}

export interface SummaryPayload {
  strategy: string
  sections: SummarySection[]
  synthesized: string
  word_count: number
  provider: string
  chunk_count: number
  section_count: number
}

export interface JobMetadata {
  file_path?: string
  stored_filename?: string
  content_type?: string
  size_mb?: number
  word_count?: number
  page_count?: number
  chunk_count?: number
  summary_mode?: SummaryMode
  model_provider?: ProviderOption
  summary_provider?: string
  [key: string]: unknown
}

export interface JobRecord {
  job_id: string
  filename: string
  status: "pending" | "processing" | "summarizing" | "completed" | "error"
  progress: number
  summary: SummaryPayload | null
  metadata: JobMetadata
  error?: string | null
}

export interface SettingsState {
  provider: ProviderOption
  summaryMode: SummaryMode
}

