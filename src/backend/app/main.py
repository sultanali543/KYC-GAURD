import json
import logging
import sys
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.config import settings
from app.db import AuditLog, get_db, init_db
from app.forensics import run_multimodal_forensics


# ---------------------------------------------------------------------------
# Structured JSON logging (collected centrally by Promtail -> Loki)
# ---------------------------------------------------------------------------
class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "service": "kyc-gaurd-backend",
            "version": settings.APP_VERSION,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "extra_fields"):
            payload.update(record.extra_fields)
        return json.dumps(payload)


handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
logging.basicConfig(level=settings.LOG_LEVEL, handlers=[handler], force=True)
logger = logging.getLogger("kyc_gaurd")

# ---------------------------------------------------------------------------
# Prometheus Metrics
# ---------------------------------------------------------------------------
HTTP_REQUESTS_TOTAL = Counter(
    "kyc_gaurd_http_requests_total",
    "Total HTTP requests served by KYC-GAURD backend",
    ["method", "endpoint", "status"],
)
HTTP_REQUEST_DURATION = Histogram(
    "kyc_gaurd_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)
VERIFICATIONS_TOTAL = Counter(
    "kyc_gaurd_verifications_total",
    "Total video-KYC verification decisions",
    ["decision", "scenario"],
)

CHALLENGE_PHRASES = [
    "Seven four two nine",
    "Green river morning",
    "Blue sky Islamabad",
    "Nine zero five three",
    "Clear voice verify",
    "Safe bank check one",
]
ACTIVE_CHALLENGES: Dict[str, dict] = {}


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------
class ChallengeResponse(BaseModel):
    challenge_id: str
    phrase: str
    expires_in_seconds: int
    app_version: str


class VerifyRequest(BaseModel):
    challenge_id: Optional[str] = None
    applicant_name: str = Field(..., min_length=2, max_length=120)
    scenario: str = Field(
        default="genuine",
        description="genuine | face_swap | voice_clone | lipsync_mismatch | borderline",
    )
    video_filename: Optional[str] = None


class VerifyResponse(BaseModel):
    session_id: str
    challenge_id: str
    applicant_name: str
    scenario: str
    branches: dict
    risk_score: float
    decision: str
    artifact_tags: List[str]
    latency_ms: float
    app_version: str
    timestamp: str


# ---------------------------------------------------------------------------
# App Lifecycle
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info(
        "KYC-GAURD backend started",
        extra={"extra_fields": {"event": "startup", "env": settings.APP_ENV}},
    )
    yield
    logger.info("KYC-GAURD backend shutting down")


app = FastAPI(
    title="KYC-GAURD API",
    description="Multimodal AI Security for Remote Video-KYC (Phase-2 DevOps MVP)",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def metrics_and_logging_middleware(request: Request, call_next):
    start = time.perf_counter()
    path = request.url.path
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        duration = time.perf_counter() - start
        if path != "/metrics":
            HTTP_REQUESTS_TOTAL.labels(
                method=request.method, endpoint=path, status=str(status_code)
            ).inc()
            HTTP_REQUEST_DURATION.labels(method=request.method, endpoint=path).observe(
                duration
            )
            logger.info(
                f"{request.method} {path} -> {status_code}",
                extra={
                    "extra_fields": {
                        "method": request.method,
                        "path": path,
                        "status": status_code,
                        "duration_ms": round(duration * 1000, 2),
                    }
                },
            )


# ---------------------------------------------------------------------------
# Core Endpoints
# ---------------------------------------------------------------------------
@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "service": "KYC-GAURD API",
        "version": f"App Version: {settings.APP_VERSION}",
        "environment": settings.APP_ENV,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/metrics", tags=["Observability"])
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/api/v1/challenges", response_model=ChallengeResponse, tags=["KYC"])
def create_challenge():
    challenge_id = f"chl_{uuid.uuid4().hex[:12]}"
    phrase = CHALLENGE_PHRASES[hash(challenge_id) % len(CHALLENGE_PHRASES)]
    ACTIVE_CHALLENGES[challenge_id] = {
        "phrase": phrase,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    return ChallengeResponse(
        challenge_id=challenge_id,
        phrase=phrase,
        expires_in_seconds=120,
        app_version=f"App Version: {settings.APP_VERSION}",
    )


@app.post("/api/v1/verify", response_model=VerifyResponse, tags=["KYC"])
def verify_kyc(payload: VerifyRequest, db: Session = Depends(get_db)):
    session_id = f"kyc_{uuid.uuid4().hex[:12]}"
    challenge_id = payload.challenge_id or f"chl_{uuid.uuid4().hex[:12]}"

    result = run_multimodal_forensics(
        session_id=session_id,
        applicant_name=payload.applicant_name,
        scenario=payload.scenario,
        filename=payload.video_filename,
    )

    record = AuditLog(
        session_id=session_id,
        challenge_id=challenge_id,
        applicant_name=payload.applicant_name,
        scenario=payload.scenario,
        visual_risk=result["branches"]["visual"]["risk_score"],
        acoustic_risk=result["branches"]["acoustic"]["risk_score"],
        lipsync_risk=result["branches"]["lipsync"]["risk_score"],
        risk_score=result["risk_score"],
        decision=result["decision"],
        artifact_tags=json.dumps(result["artifact_tags"]),
        latency_ms=result["latency_ms"],
        app_version=settings.APP_VERSION,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    VERIFICATIONS_TOTAL.labels(
        decision=result["decision"], scenario=payload.scenario
    ).inc()

    logger.info(
        f"KYC session verified: {session_id} -> {result['decision']}",
        extra={
            "extra_fields": {
                "session_id": session_id,
                "decision": result["decision"],
                "risk_score": result["risk_score"],
                "scenario": payload.scenario,
            }
        },
    )

    return VerifyResponse(
        session_id=session_id,
        challenge_id=challenge_id,
        applicant_name=payload.applicant_name,
        scenario=payload.scenario,
        branches=result["branches"],
        risk_score=result["risk_score"],
        decision=result["decision"],
        artifact_tags=result["artifact_tags"],
        latency_ms=result["latency_ms"],
        app_version=f"App Version: {settings.APP_VERSION}",
        timestamp=record.created_at.isoformat(),
    )


@app.get("/api/v1/audits", tags=["Compliance"])
def list_audits(limit: int = 20, db: Session = Depends(get_db)):
    if limit < 1 or limit > 100:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 100")
    rows = db.query(AuditLog).order_by(desc(AuditLog.id)).limit(limit).all()
    return [
        {
            "session_id": r.session_id,
            "challenge_id": r.challenge_id,
            "applicant_name": r.applicant_name,
            "scenario": r.scenario,
            "visual_risk": r.visual_risk,
            "acoustic_risk": r.acoustic_risk,
            "lipsync_risk": r.lipsync_risk,
            "risk_score": r.risk_score,
            "decision": r.decision,
            "artifact_tags": json.loads(r.artifact_tags),
            "latency_ms": r.latency_ms,
            "app_version": r.app_version,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@app.get("/api/v1/stats", tags=["Compliance"])
def get_stats(db: Session = Depends(get_db)):
    rows = db.query(AuditLog).all()
    total = len(rows)
    if total == 0:
        return {
            "total_checks": 0,
            "passed": 0,
            "flagged": 0,
            "rejected": 0,
            "avg_latency_ms": 0.0,
            "app_version": f"App Version: {settings.APP_VERSION}",
        }
    return {
        "total_checks": total,
        "passed": sum(1 for r in rows if r.decision == "PASS"),
        "flagged": sum(1 for r in rows if r.decision == "FLAG"),
        "rejected": sum(1 for r in rows if r.decision == "REJECT"),
        "avg_latency_ms": round(sum(r.latency_ms for r in rows) / total, 1),
        "app_version": f"App Version: {settings.APP_VERSION}",
    }
