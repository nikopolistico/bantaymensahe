"""BantayMensahe web application and REST API."""
import os
import secrets
import time

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import func

from . import db
from .indicators import INDICATORS, LINK_INDICATOR
from .model import analyze, load_model, reload_model

app = FastAPI(title="BantayMensahe", version="1.0")
app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")
security = HTTPBasic()
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")


@app.on_event("startup")
def startup():
    db.init_db()
    with db.SessionLocal() as s:
        for ind in [LINK_INDICATOR, *INDICATORS]:
            if not s.query(db.Indicator).filter_by(indicator_name=ind.code).first():
                s.add(db.Indicator(indicator_name=ind.code, advice_text=ind.advice["en"]))
        s.commit()
    load_model()


def require_admin(cred: HTTPBasicCredentials = Depends(security)):
    ok = ADMIN_PASSWORD and secrets.compare_digest(cred.username, ADMIN_USER) and secrets.compare_digest(cred.password, ADMIN_PASSWORD)
    if not ok:
        raise HTTPException(status_code=401, headers={"WWW-Authenticate": "Basic"})


class CheckIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    lang: str | None = None


class FeedbackIn(BaseModel):
    result_id: int
    is_correct: bool


class VerifyIn(BaseModel):
    submission_id: int
    verified_label: str = Field(pattern="^(scam|legit)$")


def _model_version_id(s, version_name: str) -> int:
    mv = s.query(db.ModelVersion).filter_by(version_name=version_name).first()
    if not mv:
        bundle = load_model()
        mv = db.ModelVersion(version_name=version_name, f1_score=(bundle or {}).get("f1"))
        s.add(mv)
        s.flush()
    return mv.model_version_id


@app.post("/api/check")
def check(body: CheckIn):
    t0 = time.perf_counter()
    out = analyze(body.text, body.lang)
    with db.SessionLocal() as s:
        sub = db.Submission(masked_text=out["masked_text"], language=out["language"])
        s.add(sub)
        s.flush()
        res = db.Result(submission_id=sub.submission_id, model_version_id=_model_version_id(s, out["model_version"]),
                        label=out["label"], confidence=out["confidence"])
        s.add(res)
        s.flush()
        for ind in out["indicators"]:
            row = s.query(db.Indicator).filter_by(indicator_name=ind["code"]).first()
            if row:
                s.add(db.ResultIndicator(result_id=res.result_id, indicator_id=row.indicator_id))
        s.commit()
        out["result_id"] = res.result_id
    out["elapsed_ms"] = round((time.perf_counter() - t0) * 1000, 2)
    return out


@app.post("/api/feedback")
def feedback(body: FeedbackIn):
    with db.SessionLocal() as s:
        if not s.get(db.Result, body.result_id):
            raise HTTPException(404, "result not found")
        s.add(db.Feedback(result_id=body.result_id, is_correct=body.is_correct))
        s.commit()
    return {"ok": True}


@app.get("/api/health")
def health():
    bundle = load_model()
    return {"status": "ok", "model_version": bundle["version"] if bundle else "rules-only"}


@app.get("/api/admin/stats", dependencies=[Depends(require_admin)])
def stats():
    with db.SessionLocal() as s:
        total = s.query(func.count(db.Submission.submission_id)).scalar()
        by_label = dict(s.query(db.Result.label, func.count()).group_by(db.Result.label).all())
        fb = dict(s.query(db.Feedback.is_correct, func.count()).group_by(db.Feedback.is_correct).all())
        reported = (s.query(db.Submission.submission_id, db.Submission.masked_text, db.Result.label)
                    .join(db.Result, db.Result.submission_id == db.Submission.submission_id)
                    .join(db.Feedback, db.Feedback.result_id == db.Result.result_id)
                    .filter(db.Feedback.is_correct.is_(False)).limit(100).all())
    return {"submissions": total, "by_label": by_label,
            "feedback": {"correct": fb.get(True, 0), "wrong": fb.get(False, 0)},
            "reported": [{"submission_id": r[0], "masked_text": r[1], "predicted": r[2]} for r in reported]}


@app.post("/api/admin/verify", dependencies=[Depends(require_admin)])
def verify(body: VerifyIn):
    with db.SessionLocal() as s:
        if not s.get(db.Submission, body.submission_id):
            raise HTTPException(404, "submission not found")
        row = s.query(db.DatasetSample).filter_by(submission_id=body.submission_id).first()
        if row:
            row.verified_label = body.verified_label
        else:
            s.add(db.DatasetSample(submission_id=body.submission_id, verified_label=body.verified_label))
        s.commit()
    return {"ok": True}


@app.post("/api/admin/reload-model", dependencies=[Depends(require_admin)])
def reload():
    bundle = reload_model()
    return {"model_version": bundle["version"] if bundle else "rules-only"}


from . import ui  # noqa: E402  (last: the page calls the API functions above)

ui.attach(app)
