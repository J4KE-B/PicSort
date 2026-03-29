"use client"

import { motion } from "framer-motion"
import Link from "next/link"
import { useParams } from "next/navigation"
import { useEffect, useMemo, useState } from "react"

import { createMatchedFolder, getJob, getResults, Job, JobFile } from "../../../lib/api"

export default function JobDetailPage() {
  const params = useParams<{ id: string }>()
  const jobId = params.id
  const [job, setJob] = useState<Job | null>(null)
  const [results, setResults] = useState<JobFile[]>([])
  const [error, setError] = useState<string | null>(null)
  const [creatingFolder, setCreatingFolder] = useState(false)
  const [folderResult, setFolderResult] = useState<string | null>(null)

  useEffect(() => {
    let timer: NodeJS.Timeout | null = null
    let alive = true

    async function load() {
      try {
        const current = await getJob(jobId)
        if (!alive) {
          return
        }
        setJob(current)

        if (current.status === "completed" || current.status === "failed") {
          const files = await getResults(jobId)
          if (alive) {
            setResults(files)
          }
          return
        }

        timer = setTimeout(load, 2500)
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load job")
      }
    }

    load()
    return () => {
      alive = false
      if (timer) {
        clearTimeout(timer)
      }
    }
  }, [jobId])

  const progress = useMemo(() => {
    if (!job || job.total_count === 0) {
      return 0
    }
    return Math.round((job.processed_count / job.total_count) * 100)
  }, [job])

  async function onCreateMatchedFolder() {
    setCreatingFolder(true)
    setError(null)
    try {
      const payload = await createMatchedFolder(jobId)
      setFolderResult(`Folder created: ${payload.folder_id} (${payload.copied} files copied)`)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create folder")
    } finally {
      setCreatingFolder(false)
    }
  }

  return (
    <main className="mx-auto min-h-screen max-w-5xl px-6 py-10">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-3xl font-black text-ink">Job {jobId}</h1>
        <Link href="/" className="rounded-xl bg-ink px-4 py-2 text-sm font-semibold text-white">
          New Job
        </Link>
      </div>

      {error ? <p className="mb-4 text-red-600">{error}</p> : null}

      {!job ? <p>Loading...</p> : null}

      {job ? (
        <section className="mb-8 rounded-2xl bg-white p-6 shadow-lg">
          <p className="mb-2 text-sm text-slate-700">Status: {job.status}</p>
          <p className="mb-2 text-sm text-slate-700">
            Processed: {job.processed_count} / {job.total_count}
          </p>
          <div className="h-3 w-full rounded-full bg-slate-200">
            <motion.div
              className="h-3 rounded-full bg-pine"
              animate={{ width: `${progress}%` }}
              transition={{ type: "spring", damping: 20, stiffness: 120 }}
            />
          </div>
          {job.error_message ? <p className="mt-3 text-sm text-red-600">{job.error_message}</p> : null}
        </section>
      ) : null}

      {job?.status === "completed" ? (
        <section className="rounded-2xl bg-white p-6 shadow-lg">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-xl font-bold">Results</h2>
            <button
              onClick={onCreateMatchedFolder}
              disabled={creatingFolder}
              className="rounded-xl bg-flare px-4 py-2 text-sm font-semibold text-white disabled:opacity-70"
            >
              {creatingFolder ? "Creating folder..." : "Create Matched Folder"}
            </button>
          </div>
          {folderResult ? <p className="mb-4 text-sm text-pine">{folderResult}</p> : null}

          <div className="grid gap-3">
            {results.map((file) => (
              <motion.div
                key={file.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="flex items-center justify-between rounded-xl border border-slate-200 px-4 py-3"
              >
                <div>
                  <p className="font-medium text-slate-900">{file.filename}</p>
                  <p className="text-sm text-slate-500">Score: {file.score?.toFixed(3) ?? "n/a"}</p>
                </div>
                <span
                  className={`rounded-full px-3 py-1 text-xs font-semibold ${
                    file.matched ? "bg-green-100 text-green-800" : "bg-slate-100 text-slate-700"
                  }`}
                >
                  {file.matched ? "MATCH" : "NO MATCH"}
                </span>
              </motion.div>
            ))}
            {results.length === 0 ? <p className="text-sm text-slate-600">No files found in folder.</p> : null}
          </div>
        </section>
      ) : null}
    </main>
  )
}
