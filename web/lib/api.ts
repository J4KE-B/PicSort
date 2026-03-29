const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

export type Job = {
  id: string
  status: "queued" | "running" | "completed" | "failed"
  drive_folder_id: string
  threshold: number
  total_count: number
  processed_count: number
  error_message: string | null
  created_at: string
}

export type JobFile = {
  id: string
  filename: string
  score: number | null
  matched: boolean
  error: string | null
}

export async function me() {
  const resp = await fetch(`${API_URL}/auth/me`, { credentials: "include", cache: "no-store" })
  if (!resp.ok) {
    return null
  }
  return resp.json()
}

export function loginUrl() {
  return `${API_URL}/auth/google/start`
}

export async function logout() {
  const resp = await fetch(`${API_URL}/auth/logout`, {
    method: "POST",
    credentials: "include"
  })
  if (!resp.ok) {
    throw new Error("Logout failed")
  }
}

export async function createJob(formData: FormData): Promise<Job> {
  const resp = await fetch(`${API_URL}/jobs`, {
    method: "POST",
    credentials: "include",
    body: formData
  })
  if (!resp.ok) {
    const body = await resp.json().catch(() => ({ detail: "Create job failed" }))
    throw new Error(body.detail || "Create job failed")
  }
  return resp.json()
}

export async function getJob(jobId: string): Promise<Job> {
  const resp = await fetch(`${API_URL}/jobs/${jobId}`, {
    credentials: "include",
    cache: "no-store"
  })
  if (!resp.ok) {
    throw new Error("Failed to load job")
  }
  return resp.json()
}

export async function getResults(jobId: string): Promise<JobFile[]> {
  const resp = await fetch(`${API_URL}/jobs/${jobId}/results`, {
    credentials: "include",
    cache: "no-store"
  })
  if (!resp.ok) {
    throw new Error("Failed to load results")
  }
  return resp.json()
}

export async function createMatchedFolder(jobId: string) {
  const resp = await fetch(`${API_URL}/jobs/${jobId}/create-matched-folder`, {
    method: "POST",
    credentials: "include"
  })
  if (!resp.ok) {
    const body = await resp.json().catch(() => ({ detail: "Folder creation failed" }))
    throw new Error(body.detail || "Folder creation failed")
  }
  return resp.json()
}
