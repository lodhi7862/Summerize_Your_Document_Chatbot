import { useCallback, useEffect, useState } from "react"

import "./App.css"
import { exportSummary, uploadDocument } from "./api/jobs"
import { ExportModal } from "./components/ExportModal"
import { JobStatus } from "./components/JobStatus"
import { SummaryView } from "./components/SummaryView"
import { UploadArea } from "./components/UploadArea"
import { useJobPolling } from "./hooks/useJobPolling"
import { SettingsPage } from "./pages/SettingsPage"
import type { SettingsState } from "./types"

const LOCAL_STORAGE_KEY = "docsummarize-settings"
const defaultSettings: SettingsState = { provider: "auto", summaryMode: "adaptive" }

function App() {
  const [jobId, setJobId] = useState<string | null>(null)
  const [isUploading, setIsUploading] = useState(false)
  const [isExportModalOpen, setExportModalOpen] = useState(false)
  const [settings, setSettings] = useState<SettingsState>(defaultSettings)
  const { job, isLoading } = useJobPolling(jobId)

  useEffect(() => {
    const raw = localStorage.getItem(LOCAL_STORAGE_KEY)
    if (raw) {
      try {
        setSettings(JSON.parse(raw))
      } catch {
        setSettings(defaultSettings)
      }
    }
  }, [])

  const persistSettings = useCallback((next: SettingsState) => {
    setSettings(next)
    localStorage.setItem(LOCAL_STORAGE_KEY, JSON.stringify(next))
  }, [])

  const handleUpload = useCallback(
    async (file: File) => {
      setIsUploading(true)
      try {
        const { job_id } = await uploadDocument(file, {
          summaryMode: settings.summaryMode,
          provider: settings.provider,
        })
        setJobId(job_id)
      } finally {
        setIsUploading(false)
      }
    },
    [settings],
  )

  const handleExport = useCallback(
    async (format: "txt" | "pdf" | "docx") => {
      if (!jobId) return
      const blob = await exportSummary(jobId, format)
      const url = URL.createObjectURL(blob)
      const link = document.createElement("a")
      link.href = url
      link.download = `docsummarize-summary.${format}`
      link.click()
      URL.revokeObjectURL(url)
      setExportModalOpen(false)
    },
    [jobId],
  )

  const handleCopy = useCallback(async () => {
    if (!job?.summary) return
    const text = [job.summary.sections.map((s) => `${s.title}\n${s.content}`).join("\n\n"), job.summary.synthesized]
      .filter(Boolean)
      .join("\n\n")
    await navigator.clipboard.writeText(text)
  }, [job])

  return (
    <div className="min-h-screen bg-slate-100 py-10">
      <main className="mx-auto flex max-w-6xl flex-col gap-6 px-4">
        <header className="flex flex-col gap-4 rounded-3xl bg-gradient-to-r from-slate-900 to-blue-700 p-8 text-white">
          <div>
            <p className="text-sm uppercase tracking-[0.3em] text-white/60">DocSummarize</p>
            <h1 className="text-3xl font-semibold leading-tight">AI-powered large-document summarizer</h1>
          </div>
          <p className="max-w-3xl text-sm text-white/80">
            Upload research papers, scanned PDFs, DOCX files, or raw images. The backend automatically performs OCR,
            chunking, and adaptive summarization so you get concise executive briefs or deep structured summaries.
          </p>
        </header>

        <UploadArea onUpload={handleUpload} isUploading={isUploading} />
        <JobStatus job={job} />

        <div className="flex flex-col gap-4 lg:flex-row">
          <div className="flex-1 space-y-4">
            <SummaryView summary={job?.summary ?? null} onRequestExport={() => setExportModalOpen(true)} />
            <button
              className="w-full rounded-full border border-slate-300 bg-white py-3 text-sm font-medium text-slate-700 hover:border-primary hover:text-primary disabled:opacity-40"
              disabled={!job?.summary}
              onClick={handleCopy}
            >
              Copy summary to clipboard
            </button>
            {job && (
              <p className="text-xs text-slate-500">
                Last updated: {new Date().toLocaleTimeString()} {isLoading && "(refreshing...)"}
              </p>
            )}
          </div>
          <div className="lg:w-80">
            <SettingsPage settings={settings} onChange={persistSettings} />
          </div>
        </div>
      </main>
      <ExportModal
        isOpen={isExportModalOpen}
        onClose={() => setExportModalOpen(false)}
        onExport={handleExport}
      />
    </div>
  )
}

export default App
