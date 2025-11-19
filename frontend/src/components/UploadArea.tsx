import { useCallback, useRef, useState } from "react"

interface UploadAreaProps {
  onUpload: (file: File) => Promise<void> | void
  isUploading: boolean
}

const ACCEPTED_TYPES = ".pdf,.docx,.txt,.png,.jpg,.jpeg"

export function UploadArea({ onUpload, isUploading }: UploadAreaProps) {
  const [dragActive, setDragActive] = useState(false)
  const inputRef = useRef<HTMLInputElement | null>(null)

  const handleFiles = useCallback(
    async (files: FileList | null) => {
      if (!files || !files[0]) return
      await onUpload(files[0])
    },
    [onUpload],
  )

  const onDrag = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault()
    event.stopPropagation()
    if (event.type === "dragenter" || event.type === "dragover") {
      setDragActive(true)
    } else if (event.type === "dragleave") {
      setDragActive(false)
    }
  }

  const onDrop = async (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault()
    event.stopPropagation()
    setDragActive(false)
    await handleFiles(event.dataTransfer.files)
  }

  return (
    <div
      onDragEnter={onDrag}
      onDragLeave={onDrag}
      onDragOver={onDrag}
      onDrop={onDrop}
      className={`flex flex-col items-center justify-center rounded-2xl border-2 border-dashed p-8 text-center transition ${
        dragActive ? "border-primary bg-blue-50" : "border-slate-300 bg-white"
      }`}
    >
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED_TYPES}
        className="hidden"
        onChange={(event) => handleFiles(event.target.files)}
      />
      <p className="text-lg font-semibold text-slate-800">Drop your document here</p>
      <p className="text-sm text-slate-500 mt-2">PDF, DOCX, TXT, JPG, PNG supported</p>
      <button
        className="mt-4 rounded-full bg-primary px-6 py-2 text-white shadow hover:bg-primary-dark disabled:opacity-60"
        onClick={() => inputRef.current?.click()}
        disabled={isUploading}
      >
        {isUploading ? "Uploading..." : "Browse files"}
      </button>
    </div>
  )
}

