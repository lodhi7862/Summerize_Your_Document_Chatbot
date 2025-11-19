import { useCallback, useEffect, useRef, useState } from "react"

import { fetchJob } from "../api/jobs"
import type { JobRecord } from "../types"

export function useJobPolling(jobId: string | null, intervalMs = 4000) {
  const [job, setJob] = useState<JobRecord | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const timerRef = useRef<number>()

  const poll = useCallback(async () => {
    if (!jobId) return
    setIsLoading(true)
    try {
      const data = await fetchJob(jobId)
      setJob(data)
    } finally {
      setIsLoading(false)
    }
  }, [jobId])

  useEffect(() => {
    if (!jobId) {
      setJob(null)
      return
    }
    void poll()
    timerRef.current = window.setInterval(() => {
      void poll()
    }, intervalMs)
    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current)
      }
    }
  }, [jobId, intervalMs, poll])

  return { job, isLoading, refresh: poll }
}

