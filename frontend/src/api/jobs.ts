import { apiClient } from "./client"
import type { JobRecord, ProviderOption, SummaryMode } from "../types"

interface UploadPreferences {
  summaryMode: SummaryMode
  provider: ProviderOption
}

export async function uploadDocument(file: File, preferences: UploadPreferences) {
  const formData = new FormData()
  formData.append("file", file)
  formData.append("summary_mode", preferences.summaryMode)
  formData.append("model_provider", preferences.provider)
  const response = await apiClient.post<{ job_id: string }>("/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  })
  return response.data
}

export async function fetchJob(jobId: string) {
  const response = await apiClient.get<JobRecord>(`/jobs/${jobId}`)
  return response.data
}

export async function exportSummary(jobId: string, format: "txt" | "pdf" | "docx") {
  const response = await apiClient.post(
    `/summaries/${jobId}/export`,
    {},
    { params: { format }, responseType: "blob" },
  )
  return response.data
}

