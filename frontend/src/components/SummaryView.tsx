import type { HTMLAttributes } from "react"
import ReactMarkdown from "react-markdown"
import remarkGfm from "remark-gfm"

import type { SummaryPayload } from "../types"

interface SummaryViewProps {
  summary: SummaryPayload | null
  onRequestExport: () => void
}

export function SummaryView({ summary, onRequestExport }: SummaryViewProps) {
  const markdownComponents = {
    p: (props: HTMLAttributes<HTMLParagraphElement>) => (
      <p className="mb-2 text-sm leading-relaxed text-slate-700 last:mb-0" {...props} />
    ),
    strong: (props: HTMLAttributes<HTMLSpanElement>) => (
      <strong className="font-semibold text-slate-900" {...props} />
    ),
    ul: (props: HTMLAttributes<HTMLUListElement>) => (
      <ul className="list-disc pl-5 text-sm leading-relaxed text-slate-700" {...props} />
    ),
    ol: (props: HTMLAttributes<HTMLOListElement>) => (
      <ol className="list-decimal pl-5 text-sm leading-relaxed text-slate-700" {...props} />
    ),
    li: (props: HTMLAttributes<HTMLLIElement>) => (
      <li className="mb-1 text-sm leading-relaxed text-slate-700 last:mb-0" {...props} />
    ),
  }

  if (!summary) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 p-6 text-center text-slate-500">
        Upload a document to see the adaptive summary here.
      </div>
    )
  }

  return (
    <div className="rounded-2xl bg-white p-6 shadow-lg">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm uppercase tracking-wide text-slate-500">{summary.strategy}</p>
          <h2 className="text-2xl font-semibold text-slate-900">Adaptive Summary</h2>
          <p className="text-sm text-slate-500">
            Provider: {summary.provider} · {summary.word_count.toLocaleString()} words processed ·{" "}
            {summary.chunk_count} chunks
          </p>
        </div>
        <button
          className="rounded-full bg-primary px-4 py-2 text-sm font-semibold text-white shadow hover:bg-primary-dark"
          onClick={onRequestExport}
        >
          Export summary
        </button>
      </div>
      <div className="mt-6 space-y-6">
        {summary.sections.map((section) => (
          <section key={section.title} className="rounded-xl bg-slate-50 p-4">
            <h3 className="text-lg font-semibold text-slate-900">{section.title}</h3>
            <div className="markdown mt-2">
              <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
                {section.content}
              </ReactMarkdown>
            </div>
          </section>
        ))}
        <section className="rounded-xl bg-blue-50 p-4">
          <h3 className="text-lg font-semibold text-slate-900">Final Synthesis</h3>
          <div className="markdown mt-2">
            <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
              {summary.synthesized}
            </ReactMarkdown>
          </div>
        </section>
      </div>
    </div>
  )
}

