<<<<<<< HEAD
<<<<<<< HEAD
# mednews-ai
Latest medical explorations
=======
=======
>>>>>>> 46e251a (adding graph rag based explorer)
# MedNews AI — Dockerized MVP

A modular medical research and news intelligence aggregator using:
- Official/public source APIs: PubMed (NCBI E-utilities), Europe PMC, openFDA, ClinicalTrials.gov
- FastMCP for source tools
- A provider-based AI layer: local Ollama by default, with Google Vertex AI available
- FastAPI for the public read-only feed
- Google Cloud Storage for persisted JSON
- Cloud Run Job for scheduled ingestion; Cloud Run Service for API

> This is a technical starter, not legal advice or a clinical decision-support product. Verify each source's terms, licence, attribution and reuse permissions before publishing. Store metadata and original links by default; do not republish full text unless the licence permits it. AI summaries can be wrong and must not be used as medical advice.

## Architecture

```text
Official APIs
  ├── PubMed / NCBI
  ├── Europe PMC
  ├── openFDA
  └── ClinicalTrials.gov
        |
        v
Source adapters -> normalize -> deduplicate -> AI summaries + graph entities/relationships
        |
        v
JSON feed storage (local file or Google Cloud Storage)
        |
        +--> FastAPI (/articles, /ask) --> Streamlit UI
        |         |
        |         +--> graph retrieval -> provider-based AI -> grounded answer
        |
        +--> Cloud Run Job (scheduled ingestion)
```

### Component architecture

```mermaid
flowchart LR
    subgraph Sources["Research and safety sources"]
        PubMed["PubMed / NCBI"]
        EuropePMC["Europe PMC"]
        OpenFDA["openFDA"]
        Trials["ClinicalTrials.gov"]
    end

    subgraph App["MedNews application"]
        Adapters["Source adapters"]
        Job["Ingestion pipeline<br/>normalize · deduplicate · merge"]
        Summarize["Summarization"]
        Store[("JSON feed<br/>local file or GCS")]
        API["FastAPI<br/>/articles · /ask"]
        Retrieve["GraphRAG retrieval<br/>entities · relationships · articles"]
        UI["Streamlit UI"]
        MCP["FastMCP source tools"]
        Provider["AI provider interface"]
    end

    Ollama["Ollama"]
    Vertex["Vertex AI"]

    PubMed --> Adapters
    EuropePMC --> Adapters
    OpenFDA --> Adapters
    Trials --> Adapters
    Adapters --> Job --> Summarize --> Store
    Summarize --> Provider
    Store --> API
    UI --> API
    API --> Retrieve --> Provider
    MCP --> Adapters
    Provider --> Ollama
    Provider --> Vertex
```

The ingestion pipeline fetches records through the source adapters, deduplicates and merges them with the existing feed, then asks the configured AI provider for summaries and graph metadata. The feed is stored as JSON locally or in Google Cloud Storage. FastAPI serves the feed and handles GraphRAG questions; retrieval uses keyword/entity matching over the stored graph metadata and supporting articles before asking the AI provider to formulate an answer. The Streamlit UI calls the API. FastMCP exposes the source adapters as tools for MCP clients. No separate graph database or vector store is required. Ollama is the default AI provider; Vertex AI is also supported. Answers are informational, sourced from the indexed feed, and are not medical advice.

## Project layout

```text
mednews-ai/
├── mednews/
│   ├── adapters/          # one adapter per source
│   ├── ai/                 # provider interface and local/cloud integrations
│   ├── api/                # public FastAPI service
│   ├── graphrag.py         # local entity graph retrieval and grounded Q&A
│   ├── pipeline/           # ingestion and orchestration
│   ├── schemas/            # normalized article schema
│   ├── mcp_server.py       # internal FastMCP tools
│   ├── settings.py
│   └── storage.py
├── tests/
├── Dockerfile.api
├── Dockerfile.job
├── Dockerfile.streamlit
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── .dockerignore
```

## 1. Prerequisites

- Python 3.11+
- Docker (for the included Ollama service)
- Google Cloud project and `gcloud` CLI only if using Vertex AI or Cloud Storage

## 2. Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Configure `.env`:
- `AI_PROVIDER=ollama` (default) and `OLLAMA_MODEL` (default: `qwen2.5:3b`)
- `GCS_BUCKET` (optional locally; local JSON storage is used if unset)
- `NCBI_EMAIL`
- `NCBI_API_KEY` (optional; increases NCBI request throughput)

On macOS, start Docker Desktop and wait for it to report that Docker is running. Verify the daemon is available:

```bash
docker info
```

Start the API, Streamlit, and Ollama services:

```bash
docker compose up --build -d
```

Download the local model into Ollama's persistent volume (needed once):

```bash
docker compose exec ollama ollama pull qwen2.5:3b
```

Run the first ingestion cycle to fetch and summarize articles:

```bash
docker compose --profile jobs run --rm ingest
```

Open the Streamlit UI at <http://localhost:8501>. It reads articles and GraphRAG answers from the FastAPI service at <http://localhost:8080>; the feed and graph are empty until ingestion completes. Use **Ask the research graph** to ask questions across the indexed articles. After later ingestion runs, click **Refresh feed** to see updated articles and graph data. Compose shares the local feed volume between the API and ingestion job.

Stop the services when finished:

```bash
docker compose down
```

Alternatively, run the API and ingestion process directly on your machine, with Ollama listening at the default `OLLAMA_BASE_URL=http://localhost:11434`:

```bash
uvicorn mednews.api.main:app --reload --host 0.0.0.0 --port 8080
```

In another terminal, run one ingestion cycle:

```bash
python -m mednews.pipeline.run
```

To run Streamlit outside Docker, install the dependencies above, start the API as shown, then open a separate terminal and run:

```bash
streamlit run streamlit_app.py
```

By default, the Streamlit app connects to `http://localhost:8080`. Set `MEDNEWS_API_URL` if the API is hosted elsewhere.

To use Vertex AI instead, set `AI_PROVIDER=vertex`, configure `GCP_PROJECT_ID`, `GCP_LOCATION`, and `GEMINI_MODEL`, then authenticate with Application Default Credentials:

```bash
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID
```

Run the internal MCP server:

```bash
python -m mednews.mcp_server
```

## 3. Docker

Build and run API:

```bash
docker build -f Dockerfile.api -t mednews-api .
docker run --rm -p 8080:8080 --env-file .env \
  -e OLLAMA_BASE_URL=http://host.docker.internal:11434 mednews-api
```

Build and run batch job:

```bash
docker build -f Dockerfile.job -t mednews-job .
docker run --rm --env-file .env \
  -e OLLAMA_BASE_URL=http://host.docker.internal:11434 mednews-job
```

The Compose file starts Ollama alongside the API. Pull the configured model once with `docker compose exec ollama ollama pull qwen2.5:3b`. For the standalone `docker run` commands, point `OLLAMA_BASE_URL` to the host's Ollama service (for example, `http://host.docker.internal:11434` on macOS). For local Docker access to Google Cloud, mount ADC credentials securely or use a local development identity. Never bake service-account JSON keys into an image.

## 4. Google Cloud deployment

Set variables:

```bash
export PROJECT_ID="YOUR_PROJECT_ID"
export REGION="europe-west9"
export REPO="mednews"
export BUCKET="YOUR_UNIQUE_BUCKET_NAME"
export SA="mednews-runtime"
```

Enable APIs:

```bash
gcloud config set project "$PROJECT_ID"
gcloud services enable \
  run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com \
  aiplatform.googleapis.com storage.googleapis.com cloudscheduler.googleapis.com
```

Create bucket and Artifact Registry repository:

```bash
gcloud storage buckets create "gs://$BUCKET" --location="$REGION" --uniform-bucket-level-access
gcloud artifacts repositories create "$REPO" --repository-format=docker --location="$REGION"
```

Create runtime service account and grant least-privilege access:

```bash
gcloud iam service-accounts create "$SA"
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$SA@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"
gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" \
  --member="serviceAccount:$SA@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/storage.objectAdmin"
```

Build both containers:

```bash
gcloud auth configure-docker "$REGION-docker.pkg.dev"
docker build -f Dockerfile.api -t "$REGION-docker.pkg.dev/$PROJECT_ID/$REPO/api:latest" .
docker build -f Dockerfile.job -t "$REGION-docker.pkg.dev/$PROJECT_ID/$REPO/job:latest" .
docker push "$REGION-docker.pkg.dev/$PROJECT_ID/$REPO/api:latest"
docker push "$REGION-docker.pkg.dev/$PROJECT_ID/$REPO/job:latest"
```

Deploy API (public only if you intend the feed to be public):

```bash
gcloud run deploy mednews-api \
  --image="$REGION-docker.pkg.dev/$PROJECT_ID/$REPO/api:latest" \
  --region="$REGION" --service-account="$SA@$PROJECT_ID.iam.gserviceaccount.com" \
  --set-env-vars="GCP_PROJECT_ID=$PROJECT_ID,GCP_LOCATION=$REGION,GCS_BUCKET=$BUCKET" \
  --min=0 --max=3 --memory=512Mi --cpu=1 \
  --allow-unauthenticated
```

For Vertex AI summarization on Cloud Run, also set `AI_PROVIDER=vertex` and grant the runtime service account Vertex AI access. The default `AI_PROVIDER=ollama` is intended for local development; a cloud-hosted local-model endpoint can be configured through `OLLAMA_BASE_URL`.

Deploy ingestion job:

```bash
gcloud run jobs deploy mednews-ingest \
  --image="$REGION-docker.pkg.dev/$PROJECT_ID/$REPO/job:latest" \
  --region="$REGION" --service-account="$SA@$PROJECT_ID.iam.gserviceaccount.com" \
  --set-env-vars="AI_PROVIDER=vertex,GCP_PROJECT_ID=$PROJECT_ID,GCP_LOCATION=$REGION,GCS_BUCKET=$BUCKET" \
  --tasks=1 --max-retries=1 --task-timeout=1800s --memory=1Gi --cpu=1
```

Execute once:

```bash
gcloud run jobs execute mednews-ingest --region="$REGION" --wait
```

For scheduling, create a **separate scheduler service account**, grant it permission to invoke the Cloud Run Job, then configure Cloud Scheduler with OAuth. Do not reuse the runtime service account as the scheduler identity. Verify the current Cloud Run Jobs invocation IAM instructions for your project/region before applying the binding.

## 5. Cost controls

- Do not call the LLM for every website visitor. Summarize once during ingestion.
- Begin with one model call per item; use deterministic Python for normalization, filtering and deduplication.
- Limit articles per source/run and set a maximum token budget.
- Set Cloud Run min instances to zero and cap max instances.
- Set job timeout and retries conservatively.
- Configure a Cloud Billing budget alert. A budget alert is not a hard spending cap.
- Benchmark current Vertex AI model pricing and regional availability before selecting the production model. Model names and prices change.
- Avoid storing or processing patient-level data.

## 6. Legal and editorial controls

For every source, maintain:
- source name and canonical URL
- source-specific terms/licence URL and review date
- allowed fields and allowed publication use
- attribution text
- retrieval timestamp
- original publication/update date
- whether full text is allowed to be retained or republished

Default policy: metadata + link + independently written short summary. Do not copy publisher images or full article text unless the applicable licence explicitly permits it. `robots.txt` is not a licence. Respect API rate limits, terms, takedown requests and corrections.

For preprints, label `peer_review_status` as `not_peer_reviewed`. Never present an AI-generated evidence label as a validated clinical grade. Keep the source study type and source-reported facts separate from model interpretation.

## 7. API endpoints

- `GET /health`
- `GET /articles`
- `GET /articles/{article_id}`

Example:
```bash
curl http://localhost:8080/articles
```

## 8. Production hardening checklist

- Add PostgreSQL for durable records, audit history and user preferences.
- Add Pub/Sub or Cloud Tasks if ingestion volume grows.
- Add per-source quotas, retry/backoff and circuit breakers.
- Add schema validation and a quarantine queue for malformed records.
- Add human review for high-impact safety/regulatory announcements.
- Add monitoring for source freshness, ingestion failures, token use and cost.
- Add authentication/admin controls for editorial actions.
- Add a correction/takedown workflow and privacy notice.
- Add integration tests and source-specific licence review before public launch.
<<<<<<< HEAD
>>>>>>> 46e251a (adding graph rag based explorer)
=======
>>>>>>> 46e251a (adding graph rag based explorer)
