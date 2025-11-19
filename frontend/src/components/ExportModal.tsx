interface ExportModalProps {
  isOpen: boolean
  onClose: () => void
  onExport: (format: "txt" | "pdf" | "docx") => Promise<void>
}

const options: Array<{ label: string; value: "txt" | "pdf" | "docx"; description: string }> = [
  { label: "Text (.txt)", value: "txt", description: "Simple plaintext summary" },
  { label: "PDF (.pdf)", value: "pdf", description: "Ready-to-share PDF report" },
  { label: "Word (.docx)", value: "docx", description: "Editable Word document" },
]

export function ExportModal({ isOpen, onClose, onExport }: ExportModalProps) {
  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 px-4">
      <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl">
        <div className="flex items-center justify-between">
          <h3 className="text-xl font-semibold text-slate-900">Export Summary</h3>
          <button onClick={onClose} className="text-slate-500 hover:text-slate-800">
            ✕
          </button>
        </div>
        <p className="mt-2 text-sm text-slate-500">
          Choose how you want to download the adaptive summary.
        </p>
        <div className="mt-4 space-y-3">
          {options.map((option) => (
            <button
              key={option.value}
              onClick={() => onExport(option.value)}
              className="w-full rounded-xl border border-slate-200 px-4 py-3 text-left hover:border-primary"
            >
              <p className="font-semibold text-slate-800">{option.label}</p>
              <p className="text-sm text-slate-500">{option.description}</p>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}

