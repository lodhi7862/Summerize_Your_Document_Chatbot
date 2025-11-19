import type { SettingsState, SummaryMode } from "../types"

interface SettingsPageProps {
  settings: SettingsState
  onChange: (next: SettingsState) => void
}

const summaryOptions: Array<{ label: string; value: SummaryMode; description: string }> = [
  { label: "Adaptive", value: "adaptive", description: "Let backend auto-pick strategy" },
  { label: "Short", value: "short", description: "3–6 sentences" },
  { label: "Structured", value: "structured", description: "100–300 word brief" },
  { label: "Extended", value: "extended", description: "Section-by-section + synthesis" },
]

const providerOptions = [
  { label: "Auto (prefer OpenRouter)", value: "auto" },
  { label: "OpenRouter (DeepSeek)", value: "openrouter" },
  { label: "Gemini", value: "gemini" },
]

export function SettingsPage({ settings, onChange }: SettingsPageProps) {
  return (
    <div className="rounded-2xl bg-white p-6 shadow">
      <h2 className="text-xl font-semibold text-slate-900">Settings</h2>
      <p className="text-sm text-slate-500">Fine-tune how DocSummarize behaves on this device.</p>
      <div className="mt-4 space-y-5">
        <div>
          <p className="text-sm font-semibold text-slate-700">Model provider</p>
          <select
            className="mt-2 w-full rounded-lg border border-slate-200 px-3 py-2"
            value={settings.provider}
            onChange={(event) => onChange({ ...settings, provider: event.target.value as SettingsState["provider"] })}
          >
            {providerOptions.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>
        <div>
          <p className="text-sm font-semibold text-slate-700">Summary length</p>
          <div className="mt-3 space-y-2">
            {summaryOptions.map((option) => (
              <button
                key={option.value}
                onClick={() => onChange({ ...settings, summaryMode: option.value })}
                className={`w-full rounded-2xl border px-4 py-3 text-left transition ${
                  settings.summaryMode === option.value
                    ? "border-primary bg-primary/10 text-primary"
                    : "border-slate-200 text-slate-700 hover:border-primary"
                }`}
              >
                <p className="text-sm font-semibold">{option.label}</p>
                <p className="text-xs text-slate-500">{option.description}</p>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

