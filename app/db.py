"""Database tables that follow the entity relationship diagram (Figure 4)."""
import os
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./bantaymensahe.db")
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


def now():
    return datetime.now(timezone.utc)


class Submission(Base):
    __tablename__ = "submission"
    submission_id = Column(Integer, primary_key=True)
    masked_text = Column(Text, nullable=False)  # only the masked text is ever stored
    language = Column(String(20))
    created_at = Column(DateTime(timezone=True), default=now)


class ModelVersion(Base):
    __tablename__ = "model_version"
    model_version_id = Column(Integer, primary_key=True)
    version_name = Column(String(50), unique=True)
    f1_score = Column(Float)
    trained_at = Column(DateTime(timezone=True), default=now)


class Result(Base):
    __tablename__ = "result"
    result_id = Column(Integer, primary_key=True)
    submission_id = Column(Integer, ForeignKey("submission.submission_id"), unique=True)
    model_version_id = Column(Integer, ForeignKey("model_version.model_version_id"))
    label = Column(String(20))
    confidence = Column(Float)


class Indicator(Base):
    __tablename__ = "indicator"
    indicator_id = Column(Integer, primary_key=True)
    indicator_name = Column(String(80), unique=True)
    advice_text = Column(Text)


class ResultIndicator(Base):
    __tablename__ = "result_indicator"
    result_id = Column(Integer, ForeignKey("result.result_id"), primary_key=True)
    indicator_id = Column(Integer, ForeignKey("indicator.indicator_id"), primary_key=True)


class Feedback(Base):
    __tablename__ = "feedback"
    feedback_id = Column(Integer, primary_key=True)
    result_id = Column(Integer, ForeignKey("result.result_id"))
    is_correct = Column(Boolean)
    created_at = Column(DateTime(timezone=True), default=now)


class DatasetSample(Base):
    __tablename__ = "dataset_sample"
    sample_id = Column(Integer, primary_key=True)
    submission_id = Column(Integer, ForeignKey("submission.submission_id"), unique=True)
    verified_label = Column(String(20))
    verified_at = Column(DateTime(timezone=True), default=now)


def init_db():
    Base.metadata.create_all(engine)
