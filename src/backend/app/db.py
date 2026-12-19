from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings

connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(settings.DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(64), unique=True, index=True, nullable=False)
    challenge_id = Column(String(64), index=True, nullable=False)
    applicant_name = Column(String(120), nullable=False)
    scenario = Column(String(32), default="genuine", nullable=False)
    visual_risk = Column(Float, nullable=False)
    acoustic_risk = Column(Float, nullable=False)
    lipsync_risk = Column(Float, nullable=False)
    risk_score = Column(Float, nullable=False)
    decision = Column(String(16), index=True, nullable=False)
    artifact_tags = Column(Text, nullable=False)  # JSON list
    latency_ms = Column(Float, nullable=False)
    app_version = Column(String(64), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
