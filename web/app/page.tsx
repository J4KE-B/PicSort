"use client"

import { motion } from "framer-motion"
import { useRouter } from "next/navigation"
import { FormEvent, useEffect, useState } from "react"

import { createJob, loginUrl, logout, me } from "../lib/api"

type User = {
  id: string
  email: string
  name: string | null
}

export default function HomePage() {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const router = useRouter()

  useEffect(() => {
    me()
      .then((value) => setUser(value))
      .finally(() => setLoading(false))
  }, [])

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const form = event.currentTarget
      const formData = new FormData(form)
      const job = await createJob(formData)
      router.push(`/jobs/${job.id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create job")
    } finally {
      setSubmitting(false)
    }
  }

  async function onLogout() {
    await logout()
    setUser(null)
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-4xl flex-col px-6 py-10">
      <motion.header
        initial={{ opacity: 0, y: -18 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45 }}
        className="mb-8 flex items-center justify-between"
      >
        <div>
          <h1 className="text-4xl font-black tracking-tight text-ink">PicSort</h1>
          <p className="mt-2 text-sm text-slate-600">Sort Google Drive images by person match.</p>
        </div>
        {user ? (
          <button onClick={onLogout} className="rounded-xl bg-ink px-4 py-2 text-sm font-semibold text-white">
            Logout
          </button>
        ) : null}
      </motion.header>

      {loading ? <p>Checking session...</p> : null}

      {!loading && !user ? (
        <section className="rounded-2xl bg-white p-8 shadow-lg">
          <p className="mb-5 text-slate-700">Login with Google to access your Drive folders.</p>
          <a href={loginUrl()} className="inline-flex rounded-xl bg-flare px-5 py-3 font-semibold text-white">
            Continue with Google
          </a>
        </section>
      ) : null}

      {!loading && user ? (
        <motion.section
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="rounded-2xl bg-white p-8 shadow-lg"
        >
          <p className="mb-6 text-sm text-slate-600">
            Signed in as <strong>{user.email}</strong>
          </p>

          <form onSubmit={onSubmit} className="space-y-4">
            <div>
              <label className="mb-1 block text-sm font-medium">Google Drive folder link or ID</label>
              <input
                type="text"
                name="folder_link"
                required
                className="w-full rounded-xl border border-slate-300 px-3 py-2 outline-none focus:border-ink"
                placeholder="https://drive.google.com/drive/folders/..."
              />
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium">Reference image</label>
              <input
                type="file"
                name="reference_image"
                accept="image/*"
                required
                className="w-full rounded-xl border border-slate-300 px-3 py-2"
              />
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium">Threshold (0 to 1)</label>
              <input
                type="number"
                name="threshold"
                defaultValue={0.58}
                min={0}
                max={1}
                step={0.01}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 outline-none focus:border-ink"
              />
            </div>

            {error ? <p className="text-sm text-red-600">{error}</p> : null}

            <button
              type="submit"
              disabled={submitting}
              className="rounded-xl bg-pine px-5 py-3 font-semibold text-white disabled:opacity-70"
            >
              {submitting ? "Creating job..." : "Start Sorting"}
            </button>
          </form>
        </motion.section>
      ) : null}
    </main>
  )
}
