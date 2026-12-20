KYC-GAURD — Multimodal AI Security for Remote Video-KYC

CI/CD Pipeline

DevOps Course — Project Phase-2: MVP Implementation, Automated CI/CD Pipeline & Full-Stack Observability

KYC-GAURD protects banks, digital wallets, and Electronic Money Institutions (EMIs) from remote video-KYC spoofing (face-swaps, cloned voices, and replay attacks). It evaluates live selfie challenges across three parallel forensics branches—Visual, Acoustic, and Lip-Sync—returning a calibrated 0–100 risk score (PASS / FLAG / REJECT) with explainable artifact proof tags.

Table of Contents

Problem & Solution Overview

End-to-End DevOps Architecture

Repository Structure

Setup & Quick Start Instructions

API Documentation

Kubernetes & Container Security

Automated CI/CD Pipeline & Live Verification Protocol

Full-Stack Observability (Prometheus, Grafana, Loki)

100% Free-Tier Resource Stack

MVP Inference Runtime Note

Team Member Contributions

1. Problem & Solution Overview

Legacy single-frame liveness checks miss 15–20% of modern synthetic spoofing attempts and rely on 12–24 hour manual compliance queues. KYC-GAURD replaces manual bottlenecks with an automated 6-step pipeline:

Dynamic Challenge: Issues a randomized spoken phrase to defeat replay attacks.

Encrypted Capture: Accepts short selfie verification sessions over TLS.

Stream Splitting: Separates visual frames and audio tracks by timestamp.

Parallel 3-Branch Forensics:

Visual Forensics (EfficientNet-B4 + TCN) — face-swap blending & micro-expression jitter.

Acoustic Forensics (LFCC Spectrogram + Wav2Vec 2.0) — TTS phase artifacts & cloned voices.

Lip-Sync & Fusion (SyncNet + LightGBM Meta-Fusion) — phoneme-to-lip timing offset.

Risk Score Fusion: Produces a calibrated 0–100 risk score (<= 30 PASS, 31–65 FLAG, > 65 REJECT).

Explainable Audit Log: Stores decisions, latencies, and artifact proof tags in PostgreSQL/SQLite for compliance officers.

2. End-to-End DevOps Architecture

```mermaid
flowchart LR
  Dev["Developer\n(Feature Branch → PR)"] --> GH["GitHub Repository\n(main branch)"]
  GH --> CI["GitHub Actions CI/CD\n1. ruff + pytest\n2. Multi-Stage Docker Build\n3. Trivy Scan (v0.36.0)"]
  CI --> GHCR["GHCR (ghcr.io)\nkyc-gaurd-backend\nkyc-gaurd-frontend\n(latest + short SHA)"]
  CI --> K8S["Kubernetes Cluster (kyc-gaurd)\nIngress → Frontend (:8080)\n→ Backend (:8000) → PostgreSQL"]
  K8S --> PROM["Prometheus (:9090)\n/metrics scrape + 5xx Alert"]
  K8S --> LOKI["Promtail → Loki (:3100)\nCentralized JSON Logs"]
  PROM --> GRAF["Grafana (:3000)\nLatency, 5xx, CPU/RAM & Logs"]
  LOKI --> GRAF
```


Layer Breakdown

Source Control: Protected main branch with clean separation across /src, /docker, /k8s, /.github/workflows, and /monitoring.

Containerization: Multi-stage, lightweight, non-root Docker images (appuser for Python backend, nginxinc/nginx-unprivileged UID 101 for frontend).

CI/CD Automation: Triggers automatically on push or PR to main; runs linting, unit tests, container builds, Trivy vulnerability scanning, GHCR publishing, and rolling Kubernetes rollout when KUBE_CONFIG_DATA is configured.

Orchestration: Kubernetes manifests defining ClusterIP internal services, NodePort/Ingress public exposure, ConfigMap/Secret externalization, resource limits, and liveness/readiness probes.

Observability: Continuous Prometheus metric scraping, automated HighHTTP5xxErrorRate alerting, structured JSON stdout log aggregation via Promtail + Loki, and an auto-provisioned Grafana dashboard.

3. Repository Structure

```text
KYC-GAURD/
├── .github/workflows/
│   └── cicd.yml                       # Lint, pytest, Docker build, Trivy scan, GHCR push, K8s deploy
├── docker/
│   ├── Dockerfile.backend             # Multi-stage non-root Python 3.12-slim image
│   ├── Dockerfile.frontend            # Multi-stage non-root nginx-unprivileged image
│   └── nginx.conf                     # Reverse proxy (/api, /health, /metrics → backend:8000)
├── k8s/
│   ├── namespace.yaml                 # Dedicated kyc-gaurd namespace
│   ├── configmap.yaml                 # Non-secret config (APP_VERSION, thresholds)
│   ├── secret.yaml.example            # Secret template (never commit real secrets)
│   ├── postgres.yaml                  # PostgreSQL PVC + Deployment + ClusterIP Service
│   ├── backend.yaml                   # 2-replica Deployment + probes + Prometheus annotations
│   ├── frontend.yaml                  # 2-replica Deployment + NodePort Service (30080)
│   └── ingress.yaml                   # Nginx Ingress routing rules
├── monitoring/
│   ├── prometheus/
│   │   ├── prometheus.yml             # 15s scrape target for kyc-gaurd-backend:8000
│   │   └── alert_rules.yml            # Alert when HTTP 5xx > 5% for 2m
│   ├── loki/
│   │   ├── loki-config.yaml           # TSDB filesystem Loki config
│   │   └── promtail-config.yaml       # Docker container stdout/stderr log scraper
│   └── grafana/
│       ├── provisioning/
│       │   ├── datasources/datasources.yml
│       │   └── dashboards/dashboards.yml
│       └── dashboards/kyc-gaurd-dashboard.json
├── src/
│   ├── backend/
│   │   ├── app/
│   │   │   ├── config.py              # Environment config & dynamic APP_VERSION
│   │   │   ├── db.py                  # SQLAlchemy AuditLog model (PostgreSQL / SQLite)
│   │   │   ├── forensics.py           # 3-branch multimodal scoring engine (ONNX-ready)
│   │   │   └── main.py                # FastAPI routes, Prometheus metrics, JSON logs
│   │   ├── tests/test_api.py          # Pytest suite (5 unit tests)
│   │   └── requirements.txt
│   └── frontend/
│       ├── index.html                 # Compliance Officer Portal UI
│       ├── styles.css                 # Dark-mode minimalist stylesheet
│       └── app.js                     # Interactive 6-step flow & dynamic version footer
├── docker-compose.yml                 # Single-command 7-container local/Codespaces stack
├── .env.example                       # Environment variable template
├── .gitignore
└── README.md
```


4. Setup & Quick Start Instructions

Option A — GitHub Codespaces (Zero Local Docker Required)

Open github.com/sultanali543/KYC-GAURD.

Click <> Code → Codespaces → Create codespace on main.

Run the full 7-container stack in detached mode:

docker compose up -d --build

Open the Ports tab and forward/set visibility to Public for evaluation links (8080 Portal, 3000 Grafana).

Option B — Local Machine (Docker Desktop)

git clone https://github.com/sultanali543/KYC-GAURD.git
cd KYC-GAURD
cp .env.example .env
docker compose up -d --build

Service URLs

Service

Local URL

Credentials / Notes

KYC-GAURD Compliance Portal

http://localhost:8080

Public UI + dynamic App Version footer

Swagger API Documentation

http://localhost:8000/docs

Interactive OpenAPI testing

Health & Live Version Check

http://localhost:8000/health

JSON status + App Version

Prometheus Metrics Endpoint

http://localhost:8000/metrics

Raw Prometheus exposition format

Prometheus UI

http://localhost:9090

Targets (UP) & Alerts

Grafana Dashboard

http://localhost:3000

Default: admin / admin

Loki Readiness

http://localhost:3100/ready

Centralized log backend

Running Backend Unit Tests Without Docker

cd src/backend
pip install -r requirements.txt
ruff check app tests
pytest -v

Deploying to Kubernetes (Minikube / Kind / K3s)

cp k8s/secret.yaml.example k8s/secret.yaml
# Edit k8s/secret.yaml with strong credentials (do NOT commit it)
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml
kubectl apply -f k8s/postgres.yaml
kubectl apply -f k8s/backend.yaml
kubectl apply -f k8s/frontend.yaml
kubectl apply -f k8s/ingress.yaml
kubectl get pods,svc -n kyc-gaurd

5. API Documentation

Method

Endpoint

Description

GET

/health

Returns service health, environment, timestamp, and live App Version string.

GET

/metrics

Exposes Prometheus metrics (kyc_gaurd_http_requests_total, kyc_gaurd_http_request_duration_seconds, kyc_gaurd_verifications_total).

POST

/api/v1/challenges

Issues a random spoken challenge phrase (challenge_id, phrase, expires_in_seconds).

POST

/api/v1/verify

Runs 3-branch multimodal forensics and persists the audit record.

GET

/api/v1/audits?limit=20

Lists recent explainable compliance audit records (limit 1–100).

GET

/api/v1/stats

Returns aggregate KPIs (total_checks, passed, flagged, rejected, avg_latency_ms).

Example: POST /api/v1/verify

Request:

{
  "challenge_id": "chl_cba8c0bfd074",
  "applicant_name": "Ayesha Khan",
  "scenario": "genuine"
}

(Supported test scenarios: genuine, face_swap, voice_clone, lipsync_mismatch, borderline.)

Response (200 OK):

{
  "session_id": "kyc_780fe7cd973e",
  "challenge_id": "chl_cba8c0bfd074",
  "applicant_name": "Ayesha Khan",
  "scenario": "genuine",
  "branches": {
    "visual": { "model": "EfficientNet-B4 + TCN (ONNX)", "risk_score": 16.4 },
    "acoustic": { "model": "LFCC + Wav2Vec 2.0 (ONNX)", "risk_score": 7.3 },
    "lipsync": { "model": "SyncNet + LightGBM Meta-Fusion", "risk_score": 13.0 }
  },
  "risk_score": 12.7,
  "decision": "PASS",
  "artifact_tags": [
    "VISUAL: natural_skin_texture_verified",
    "ACOUSTIC: organic_vocal_harmonics",
    "SYNC: phoneme_lip_alignment_ok"
  ],
  "latency_ms": 248.2,
  "app_version": "App Version: v1.0.0"
}

6. Kubernetes & Container Security

Multi-Stage Builds: Separates wheel compilation from the slim production runtime image.

Non-Root Execution: Backend runs as appuser; frontend runs as nginxinc/nginx-unprivileged (UID 101).

Vulnerability Scanning: Every CI build scans both images for CRITICAL and HIGH CVEs using Trivy (aquasecurity/trivy-action@v0.36.0).

Secret Hygiene: No hardcoded credentials; sensitive values live in GitHub Repository Secrets (KUBE_CONFIG_DATA) and Kubernetes Secrets (k8s/secret.yaml is git-ignored).

Resilience: Deployments define livenessProbe, readinessProbe, CPU/memory requests & limits, and 2 replicas per app tier.

7. Automated CI/CD Pipeline & Live Verification Protocol

Workflow file: .github/workflows/cicd.yml

Stage

Job Name

Actions Executed

1

1. Lint & Unit Tests

Python 3.12 setup → ruff check → pytest -v (5/5 tests)

2

2. Build, Trivy Scan & Push Images

Multi-stage Docker builds → Trivy CVE scans → push to ghcr.io/sultanali543/kyc-gaurd-{backend,frontend} (latest + short commit SHA)

3

3. Deploy to Live Kubernetes

Applies K8s manifests & triggers zero-downtime rolling update (kubectl set image + rollout status) when KUBE_CONFIG_DATA is configured

Live Verification Steps (Task 2.5)

Confirm the running app footer and GET /health display App Version: v1.0.0.

Update APP_VERSION in src/backend/app/config.py (or k8s/configmap.yaml) to:

APP_VERSION: str = os.getenv("APP_VERSION", "v1.0.1 - Live Change Verified")

Commit and push / merge PR to main.

Watch GitHub Actions complete all 3 jobs automatically (green).

Refresh the live application URL (/health and portal footer) to confirm App Version: v1.0.1 - Live Change Verified renders live.

8. Full-Stack Observability (Prometheus, Grafana, Loki)

Prometheus (:9090): Scrapes kyc-gaurd-backend:8000/metrics every 15s and evaluates HighHTTP5xxErrorRate (HTTP 5xx > 5% over 2m).

Loki & Promtail (:3100): Promtail tails container stdout/stderr JSON logs and ships them centrally to Loki.

Grafana (:3000): Auto-provisions Prometheus + Loki datasources and loads KYC-GAURD Observability Dashboard with 4 panels:

HTTP Request Rate & Latency (P95 / P99)

HTTP 5xx Error Rate (%)

System CPU & Memory Consumption

Live Loki Log Stream ({container=~"kyc-gaurd-.*"})

9. 100% Free-Tier Resource Stack

Layer

Tool Used

Free-Tier Usage

Source Control & CI/CD

GitHub & GitHub Actions

Free public repo; 2,000 runner mins/month

Container Registry

GitHub Container Registry (ghcr.io)

Free public container packages

Full-Stack Runtime / Cloud

GitHub Codespaces / Local Docker Desktop / Minikube / Kind / K3s

Free student/personal quotas; zero credit card

Metrics

Prometheus (self-hosted container)

Open-source

Centralized Logging

Grafana Loki & Promtail

Open-source

Dashboards & Alerts

Grafana (auto-provisioned container)

Open-source

10. MVP Inference Runtime Note

To ensure fast startup and stay comfortably within 512 MB free-tier container limits, src/backend/app/forensics.py ships with a deterministic, ONNX-ready scoring adapter exposing the exact production API contract for all three modality branches (EfficientNet-B4 + TCN, LFCC + Wav2Vec 2.0, SyncNet + LightGBM Meta-Fusion). Trained ONNX model weights can be plugged directly into this module without changing any frontend, API, Docker, or Kubernetes interface.

11. Team Member Contributions

Team Member

SAP ID

Primary Responsibilities

Sultan Ali

56189

Project architecture, FastAPI backend, Docker/K8s manifests, GitHub Actions CI/CD & GHCR setup

Built for the DevOps Course — Project Phase-2 (MVP Implementation & CI/CD Pipeline).

Ch Mubshir

56892

Observability verification (Prometheus/Grafana/Loki), Codespaces live deployment, README & demo recording


Built for the DevOps Course — Project Phase-2 (MVP Implementation & CI/CD Pipeline).
