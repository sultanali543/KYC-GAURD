# KYC-GAURD — Multimodal AI Security for Remote Video-KYC

**DevOps Project Phase-2 MVP Implementation & Automated CI/CD Pipeline**

KYC-GAURD protects remote video-KYC onboarding from deepfake face-swaps, cloned voices, and lip-sync spoofing using a 3-branch multimodal forensics pipeline (Visual, Acoustic, Lip-Sync) exposed via FastAPI, monitored with Prometheus + Grafana + Loki, containerized with Docker, orchestrated on Kubernetes, and delivered automatically through GitHub Actions.

---

## Architecture Overview

```mermaid
flowchart LR
  Dev["Developer (Feature Branch / PR)"] --> GH["GitHub Repository (main)"]
  GH --> CI["GitHub Actions CI/CD\n(Lint → Test → Build → Trivy Scan → Push)"]
  CI --> GHCR["GHCR (ghcr.io)\nlatest + short SHA"]
  CI --> K8S["Kubernetes Cluster\n(Frontend + Backend + PostgreSQL)"]
  K8S --> PROM["Prometheus\n(/metrics scrape + alert rule)"]
  K8S --> LOKI["Promtail → Loki\n(Centralized JSON Logs)"]
  PROM --> GRAF["Grafana Dashboard\n(Latency, 5xx, CPU/Mem, Logs)"]
  LOKI --> GRAF
```

---

## Repository Structure

- `src/backend/` — FastAPI REST API, Prometheus instrumentation (`/metrics`), structured JSON logging, SQLAlchemy DB layer (PostgreSQL / SQLite fallback), 3-branch forensics engine, and `pytest` unit tests
- `src/frontend/` — Compliance Officer dashboard (6-step flow, risk fusion panel, explainable audit table, dynamic `App Version` footer)
- `docker/` — Multi-stage, non-root Dockerfiles (`Dockerfile.backend`, `Dockerfile.frontend`) and `nginx.conf`
- `k8s/` — Kubernetes manifests (Namespace, ConfigMap, Secret template, PostgreSQL PVC/Deploy/Service, Backend & Frontend Deployments with probes, Ingress)
- `.github/workflows/cicd.yml` — Automated lint, test, Docker build, Trivy scan, GHCR push, and rolling K8s deploy
- `monitoring/` — Prometheus config + 5xx alert rule, Loki + Promtail configs, Grafana datasource provisioning & dashboard JSON
- `docker-compose.yml` — One-command local full stack including observability

---

## Quick Start (Local Full Stack)

```bash
cp .env.example .env
docker compose up --build
```

| Service | URL |
| :--- | :--- |
| KYC-GAURD Compliance Portal | `http://localhost:8080` |
| FastAPI Docs (Swagger UI) | `http://localhost:8000/docs` |
| Health & Version Check | `http://localhost:8000/health` |
| Prometheus Metrics | `http://localhost:8000/metrics` |
| Prometheus UI | `http://localhost:9090` |
| Grafana Dashboards | `http://localhost:3000` (`admin` / `admin`) |
| Loki API | `http://localhost:3100/ready` |

---

## API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health` | Service health & live `App Version` string |
| `GET` | `/metrics` | Prometheus-formatted metrics (`kyc_gaurd_*`) |
| `POST` | `/api/v1/challenges` | Issue random spoken phrase challenge |
| `POST` | `/api/v1/verify` | Run 3-branch multimodal verification & store audit log |
| `GET` | `/api/v1/audits` | List recent explainable compliance audit records |
| `GET` | `/api/v1/stats` | Aggregated KYC KPIs (`total`, `passed`, `flagged`, `rejected`, avg latency) |

---

## Live CI/CD Verification Protocol (Task 2.5)

1. Current live version renders on the UI footer and `GET /health`:
   `App Version: v1.0.0`
2. Edit `APP_VERSION` in `src/backend/app/config.py` (or `k8s/configmap.yaml`) to:
   `v1.0.1 - Live Change Verified`
3. Commit and merge via PR to `main`.
4. GitHub Actions automatically runs: `lint -> test -> build -> Trivy scan -> push GHCR -> kubectl rollout`.
5. Refresh the live application URL — the new version string appears immediately without manual restarts.

---

## Free-Tier Deployment Options (100% Free)

- **Local K8s:** Minikube / Kind / K3s (`kubectl apply -f k8s/`)
- **Cloud Hosting:** Oracle Cloud Free Tier K3s, Civo Student Cloud, Render, or Koyeb (512MB RAM free tier)
- **GitHub Secret Required for Auto-CD:** `KUBE_CONFIG_DATA` (base64-encoded `~/.kube/config`)
- **Observability:** Self-hosted via `docker-compose.yml` or Grafana Cloud Free Forever (10k series, 50GB logs, 14-day retention)

---

## Note on MVP Inference Runtime

To keep free-tier containers fast and within 512MB RAM, `src/backend/app/forensics.py` provides a lightweight deterministic scoring adapter matching the exact ONNX production API contract (`EfficientNet-B4 + TCN`, `LFCC + Wav2Vec 2.0`, `SyncNet + LightGBM Meta-Fusion`). Replace the scorer body with ONNX Runtime sessions once trained model weights are exported.

---

## Team Contributions

| Member Name | SAP ID | Role & Contribution |
| :--- | :--- | :--- |
| Member 1 | `[SAP-ID]` | Backend API, Forensics Engine & Unit Tests |
| Member 2 | `[SAP-ID]` | Docker, Kubernetes & GitHub Actions CI/CD |
| Member 3 | `[SAP-ID]` | Observability (Prometheus, Grafana, Loki) & Frontend |
