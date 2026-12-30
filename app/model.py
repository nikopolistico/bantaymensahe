"""Loads the trained classifier and combines it with the warning-sign rules."""
import os
from pathlib import Path

import joblib

from .indicators import find_indicators, guess_language
from .masking import mask

MODEL_PATH = Path(os.environ.get("MODEL_PATH", Path(__file__).resolve().parent.parent / "models" / "model.joblib"))
THRESHOLD = float(os.environ.get("SCAM_THRESHOLD", "0.5"))

_bundle = None


def load_model():
    """Return {"pipeline", "version"} or None when no model has been trained yet."""
    global _bundle
    if _bundle is None and MODEL_PATH.exists():
        _bundle = joblib.load(MODEL_PATH)
    return _bundle


def reload_model():
    global _bundle
    _bundle = None
    return load_model()


VERDICT_TEXT = {
    "scam": {"ceb": "Posibleng SCAM ni nga mensahe.", "tl": "Posibleng SCAM ang mensaheng ito.", "en": "This message is likely a SCAM."},
    "suspicious": {"ceb": "Kadudahan ni nga mensahe. Pag-amping.", "tl": "Kahina-hinala ang mensaheng ito. Mag-ingat.", "en": "This message looks suspicious. Be careful."},
    "safe": {"ceb": "Walay nakit-an nga timailhan sa scam.", "tl": "Walang nakitang palatandaan ng scam.", "en": "No scam warning signs were found."},
}
DISCLAIMER = {
    "ceb": "Giya ra ni. Kung nagduha-duha ka, ayaw tubaga ug pangutana sa opisyal nga hotline.",
    "tl": "Gabay lamang ito. Kung may duda, huwag sumagot at magtanong sa opisyal na hotline.",
    "en": "This is guidance only. If in doubt, do not reply and ask the official hotline.",
}


def analyze(text: str, lang: str | None = None) -> dict:
    masked = mask(text)
    lang = lang if lang in ("ceb", "tl", "en") else guess_language(text)
    indicators = find_indicators(masked)
    bundle = load_model()
    if bundle is not None:
        prob = float(bundle["pipeline"].predict_proba([masked])[0][1])
        version = bundle["version"]
    else:
        # No model yet: fall back to the rules alone.
        prob = min(1.0, 0.3 * len(indicators))
        version = "rules-only"
    if prob >= THRESHOLD:
        verdict = "scam"
    elif indicators:
        verdict = "suspicious"
    else:
        verdict = "safe"
    return {
        "verdict": verdict,
        "label": "scam" if prob >= THRESHOLD else "legit",
        "confidence": round(prob, 4),
        "language": lang,
        "message": VERDICT_TEXT[verdict][lang],
        "indicators": [{"code": i.code, "name": i.name[lang], "advice": i.advice[lang]} for i in indicators],
        "disclaimer": DISCLAIMER[lang],
        "masked_text": masked,
        "model_version": version,
    }
