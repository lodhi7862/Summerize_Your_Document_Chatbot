import type { JobRecord } from "../types"

interface JobStatusProps {
  job: JobRecord | null
}

export function JobStatus({ job }: JobStatusProps) {
  if (!job) return null

  const metadata = job.metadata ?? {}
  const detailItems: Array<{ label: string; value: string }> = []
  if (metadata.content_type) detailItems.push({ label: "File type", value: metadata.content_type })
  if (metadata.size_mb !== undefined)
    detailItems.push({ label: "Size", value: `${metadata.size_mb?.toFixed(2)} MB` })
  if (metadata.page_count !== undefined)
    detailItems.push({ label: "Pages", value: metadata.page_count?.toString() ?? "" })
  if (metadata.word_count !== undefined)
    detailItems.push({ label: "Words", value: metadata.word_count?.toLocaleString() ?? "" })
  if (metadata.chunk_count || job.summary?.chunk_count)
    detailItems.push({
      label: "Chunks",
      value: (metadata.chunk_count ?? job.summary?.chunk_count ?? 0).toString(),
    })

  return (
    <div className="rounded-xl bg-white p-4 shadow-sm">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs uppercase tracking-wide text-slate-500">Job ID</p>
          <p className="text-sm font-medium text-slate-800">{job.job_id}</p>
        </div>
        <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold uppercase text-slate-600">
          {job.status}
        </span>
      </div>
      <div className="mt-4">
        <div className="flex items-center justify-between text-sm text-slate-600">
          <span>Progress</span>
          <span>{job.progress}%</span>
        </div>
        <div className="mt-2 h-2 rounded-full bg-slate-200">
          <div
            className="h-full rounded-full bg-gradient-to-r from-primary to-accent transition-all"
            style={{ width: `${job.progress}%` }}
          />
        </div>
        {detailItems.length > 0 && (
          <dl className="mt-4 grid grid-cols-2 gap-3 text-xs text-slate-500">
            {detailItems.map((item) => (
              <div key={item.label}>
                <dt className="uppercase tracking-wide">{item.label}</dt>
                <dd className="text-sm font-semibold text-slate-800">{item.value as string}</dd>
              </div>
            ))}
          </dl>
        )}
        {(metadata.summary_mode || metadata.model_provider || metadata.summary_provider || job.summary?.provider) && (
          <p className="mt-3 text-xs text-slate-500">
            {metadata.summary_mode && (
              <>
                Summary mode: <span className="font-semibold text-slate-800">{metadata.summary_mode}</span>
              </>
            )}
            {(metadata.summary_mode && (metadata.model_provider || metadata.summary_provider || job.summary?.provider)) && " · "}
            {metadata.model_provider && (
              <>
                Provider preference: {" "}
                <span className="font-semibold text-slate-800">{metadata.model_provider}</span>
              </>
            )}
            {metadata.model_provider && (metadata.summary_provider || job.summary?.provider) && " · "}
            {(metadata.summary_provider || job.summary?.provider) && (
              <>
                Provider used: {" "}
                <span className="font-semibold text-slate-800">{(metadata.summary_provider as string) || job.summary?.provider}</span>
              </>
            )}
          </p>
        )}
        {job.error && <p className="mt-4 text-sm text-red-600">{job.error}</p>}
      </div>
    </div>
  )
}

