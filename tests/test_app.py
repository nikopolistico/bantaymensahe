"""Unit and integration tests. Run with: pytest -q"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_bantaymensahe.db")
os.environ.setdefault("ADMIN_PASSWORD", "test-only-password")

from fastapi.testclient import TestClient  # noqa: E402

from app.indicators import find_indicators, guess_language  # noqa: E402
from app.main import app  # noqa: E402
from app.masking import mask  # noqa: E402


# ---------- PII masking ----------
def test_mask_phone_numbers():
    assert "<PHONE>" in mask("Text me at 09171234567")
    assert "<PHONE>" in mask("Call +63 917 123 4567 now")
    assert "0917" not in mask("Number: 0917-123-4567")


def test_mask_email_and_url_keeps_domain_only():
    m = mask("Email juan@gmail.com or visit https://gcash-verify.xyz/login?id=123")
    assert "<EMAIL>" in m and "juan" not in m
    assert "<URL:gcash-verify.xyz>" in m and "id=123" not in m


def test_mask_account_numbers_and_codes():
    m = mask("Account 1234567890123, your code is 48213")
    assert "<NUMBER>" in m and "<CODE>" in m
    assert "1234567890123" not in m and "48213" not in m


def test_mask_names_after_greeting():
    assert "Maria" not in mask("Hi Maria, your parcel is here")


# ---------- warning signs ----------
def codes(text):
    return {i.code for i in find_indicators(mask(text))}


def test_indicators_fire_on_scam_patterns():
    assert "SUSPICIOUS_LINK" in codes("Claim here bit.ly/abc")
    assert "SUSPICIOUS_LINK" in codes("Login at gcash-promo.xyz")
    assert "OTP_REQUEST" in codes("Please send the OTP you received")
    assert "PRIZE" in codes("Nakadaog ka og premyo")
    assert "MONEY_REQUEST" in codes("Padalhi ko og load please")
    assert "ACCOUNT_THREAT" in codes("Your account will be blocked")
    assert "JOB_EASY_MONEY" in codes("Part time job, P2000 per day")


def test_official_domain_is_not_flagged():
    assert "SUSPICIOUS_LINK" not in codes("Open https://www.gcash.com/help")


def test_no_indicators_on_ordinary_message():
    assert codes("Asa ta magkita ugma?") == set()


def test_language_guess():
    assert guess_language("Asa ka karon? Naa ko sa balay") == "ceb"
    assert guess_language("Nasaan ka ngayon? Nandito ako sa bahay po") == "tl"
    assert guess_language("Where are you now? I will be there") == "en"


# ---------- API ----------
def test_check_feedback_and_admin_flow():
    with TestClient(app) as c:
        r = c.post("/api/check", json={"text": "Congrats! Nakadaog ka. Ipadala ang OTP sa 09171234567", "lang": "ceb"})
        assert r.status_code == 200
        d = r.json()
        assert d["verdict"] in {"scam", "suspicious"}
        assert "09171234567" not in d["masked_text"]
        assert d["indicators"] and all("advice" in i for i in d["indicators"])
        assert c.post("/api/feedback", json={"result_id": d["result_id"], "is_correct": False}).json()["ok"]
        assert c.get("/api/admin/stats").status_code == 401
        s = c.get("/api/admin/stats", auth=("admin", "test-only-password"))
        assert s.status_code == 200 and s.json()["feedback"]["wrong"] >= 1
        sid = s.json()["reported"][0]["submission_id"]
        v = c.post("/api/admin/verify", json={"submission_id": sid, "verified_label": "scam"}, auth=("admin", "test-only-password"))
        assert v.json()["ok"]


def test_input_validation():
    with TestClient(app) as c:
        assert c.post("/api/check", json={"text": ""}).status_code == 422
        assert c.post("/api/check", json={"text": "x" * 2001}).status_code == 422


def test_page_and_offline_assets_are_served():
    with TestClient(app) as c:
        assert "BantayMensahe" in c.get("/").text
        assert c.get("/static/atkinson.woff2").status_code == 200
