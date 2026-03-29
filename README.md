# PicSort

PicSort is a local-first app that lets you sign in with Google, scan a Drive folder of images, and find photos that match a reference person image.

## Stack

- Frontend: Next.js 14 + Tailwind + Framer Motion
- API: FastAPI (Google OAuth + cookie sessions)
- Worker: Python RQ workers for parallel file processing
- Face engine: InsightFace + OpenCV
- Infra: Docker Compose (Postgres + Redis + API + Web + Worker)

## Project Structure

- `web/` - Next.js app
- `api/` - FastAPI service
- `worker/` - RQ worker tasks
- `infra/docker-compose.yml` - local orchestration
- `.env.example` - required environment keys

## Step-by-Step Setup (Study Along)

### 1) Google Cloud (your side)

1. Create a Google Cloud project.
2. Enable **Google Drive API**.
3. Create **OAuth 2.0 Client ID** (Web Application).
4. Add redirect URI: `http://localhost:8000/auth/google/callback`.
5. Copy client ID and client secret.

### 2) Prepare environment

1. Copy `.env.example` to `.env`.
2. Fill:
   - `GOOGLE_CLIENT_ID`
   - `GOOGLE_CLIENT_SECRET`
   - `SESSION_SECRET_KEY` (long random string)
   - `TOKEN_ENCRYPTION_KEY` (Fernet key)

Generate Fernet key quickly:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 3) Start everything

From `PicSort/infra`:

```bash
docker compose --env-file ../.env up --build
```

Open:

- Web: `http://localhost:3000`
- API docs: `http://localhost:8000/docs`

### 4) Enable parallel processing

Run with multiple workers (recommended 3):

```bash
docker compose --env-file ../.env up --build --scale worker=3
```

Each worker picks image tasks from Redis queue, so files process in parallel.

### 5) Use the app

1. Open web app and click **Continue with Google**.
2. Paste Drive folder link or ID.
3. Upload reference image of the person.
4. Click **Start Sorting**.
5. Watch live progress and review scores.
6. Optional: click **Create Matched Folder** to copy matches into a new Drive folder.

## API Flow

- Auth:
  - `GET /auth/google/start`
  - `GET /auth/google/callback`
  - `GET /auth/me`
  - `POST /auth/logout`
- Jobs:
  - `POST /jobs`
  - `GET /jobs/{job_id}`
  - `GET /jobs/{job_id}/results`
  - `POST /jobs/{job_id}/create-matched-folder`

## Notes

- Session cookie is `HttpOnly` and server-managed.
- For local HTTP, `SESSION_COOKIE_SECURE=false`.
- Current DB setup uses `create_all` on startup (good for MVP learning phase).
- Keep the reference image clean (single clear face) for best matching.

## Recommended next learning upgrades

1. Add Alembic migrations.
2. Add CSRF token checks for POST endpoints.
3. Add image format conversion fallback for HEIC.
4. Add result export as CSV.
5. Add logs dashboard for failed files.
