# SUMMERIZER — AI Video & Audio Summarizer (SaaS)

**Production-grade, full-stack web application** for converting long videos/audio into structured, searchable knowledge.

## 🎯 Key Features

- **Multi-format upload**: MP4, MP3, WAV files up to 25GB
- **YouTube ingestion**: Direct URL import
- **Async processing**: No blocking; live WebSocket status updates
- **Multi-level summaries**: Short, medium, detailed
- **6 output formats**: Bullets, paragraphs, meeting minutes, study notes, blog drafts, social snippets
- **Action items extraction**: Automated task identification
- **Timestamp search**: Keyword + semantic (vector) search
- **RAG chat**: Ask questions grounded in transcript excerpts
- **Auto captions**: WebVTT export
- **Multi-language**: Whisper-powered transcription

## 🏗️ Architecture

**Frontend**: Next.js (App Router) + Tailwind CSS + dark mode  
**Backend**: FastAPI (Python) + async SQLAlchemy + JWT auth  
**Queue**: Celery + Redis  
**Database**: PostgreSQL + pgvector (embeddings)  
**Storage**: S3-compatible (MinIO locally)  
**AI**: OpenAI (Whisper for ASR, GPT for summaries, embeddings for RAG)

### Data Flow

1. **Upload** → Browser → presigned S3 URL (direct, secure)
2. **Job created** → Postgres metadata
3. **Worker picks up** → Downloads, transcribes (Whisper), summarizes (LLM), embeds (vector DB)
4. **Live updates** → Redis PubSub → WebSocket → UI
5. **Results** → Summaries, action items, chapters, search, chat

## 🚀 Quickstart (Docker)

### Prerequisites

- Docker + Docker Compose
- OpenAI API key (or swap to another LLM provider)

### Setup

1. **Clone/navigate to project root**

2. **Configure environment**

```bash
# Copy the example and edit
cp .env.example .env

# Set your OpenAI key
# OPENAI_API_KEY=sk-...
```

3. **Start the stack**

```bash
docker compose up --build
```

This starts:
- PostgreSQL (5432)
- Redis (6379)
- MinIO (9000 API, 9001 console)
- FastAPI backend (8000)
- Celery worker
- Next.js web (3000)

4. **Access**

- **Web UI**: http://localhost:3000
- **API docs**: http://localhost:8000/docs
- **MinIO console**: http://localhost:9001 (minioadmin / minioadmin)

5. **Create account** → Upload media → See results!

## 📁 Project Structure

```
SUMMERIZER/
├── apps/
│   └── web/                 # Next.js frontend
│       ├── src/
│       │   ├── app/         # Pages (landing, login, upload, dashboard, job detail)
│       │   ├── components/  # UI components + theme
│       │   └── lib/         # API client, auth, upload helpers
│       └── Dockerfile
├── backend/
│   ├── app/
│   │   ├── api/            # REST routes (auth, uploads, jobs, search, chat)
│   │   ├── ai/             # LLM, embeddings, RAG, summarization
│   │   ├── core/           # Config, security (JWT)
│   │   ├── db/             # SQLAlchemy models (User, Job, TranscriptSegment, etc.)
│   │   ├── media/          # S3, ffmpeg, YouTube download, captions
│   │   ├── search/         # Retrieval (keyword + semantic)
│   │   └── workers/        # Celery app + pipeline
│   ├── requirements.txt
│   └── Dockerfile
├── infra/
│   ├── postgres/init.sql   # pgvector extension
│   └── minio/init.sh       # Bucket creation
├── docker-compose.yml
├── .env.example
└── README.md
```

## 🧑‍💻 Local Dev (without Docker)

Requires: Python 3.12+, Node 20+, PostgreSQL, Redis, MinIO/S3

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Set env vars (see .env.example)
export DATABASE_URL="postgresql+asyncpg://summerizer:summerizer@localhost:5432/summerizer"
export REDIS_URL="redis://localhost:6379/0"
export CELERY_BROKER_URL="redis://localhost:6379/1"
export CELERY_RESULT_BACKEND="redis://localhost:6379/2"
export S3_ENDPOINT="http://localhost:9000"
export S3_ACCESS_KEY_ID="minioadmin"
export S3_SECRET_ACCESS_KEY="minioadmin"
export S3_BUCKET="summerizer"
export JWT_SECRET_KEY="dev-secret"
export OPENAI_API_KEY="sk-..."

python -m app.main  # API at :8000
```

**Worker** (separate terminal):

```bash
cd backend
source .venv/bin/activate
python -m app.workers.worker
```

### Frontend

```bash
cd apps/web
npm install
export NEXT_PUBLIC_API_BASE_URL="http://localhost:8000"
npm run dev  # Web at :3000
```

## 🔐 Security Notes

**Current setup** (development-friendly):
- JWT in localStorage
- CORS configured for localhost

**Production recommendations**:
- Move JWT to httpOnly cookies + CSRF tokens
- Enable S3 SSE-KMS encryption
- Use managed Postgres (AWS RDS, etc.) with SSL
- Add rate limiting (e.g., slowapi)
- Rotate secrets via secret manager
- Add RBAC beyond basic user/admin roles

## 🌍 Deployment

**Docker Compose** works for small-to-medium scale. For production:

1. **Managed services**: Replace Postgres, Redis, S3 with AWS RDS, ElastiCache, S3
2. **Container orchestration**: Kubernetes or ECS
3. **Autoscale workers**: Horizontal pod/task scaling based on queue depth
4. **CDN + edge caching**: CloudFront or similar for Next.js static assets
5. **Monitoring**: Add structured logging (JSON), Prometheus metrics, Sentry

## 🛠️ Swap LLM Provider

Currently uses OpenAI. To swap (e.g., to Anthropic, Azure OpenAI, local models):

1. Update `backend/app/ai/llm.py` and `embeddings.py`
2. Adjust `OPENAI_*` env vars or add new provider keys
3. For Whisper, you can self-host or use AssemblyAI/Deepgram

## 📄 License

MIT (or your choice)

---

**Built with**: FastAPI, Next.js, Celery, Postgres, Redis, MinIO, OpenAI  
**Designed for**: Scalability, async workflows, real-time updates, and beautiful UX
