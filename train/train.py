"""Train and evaluate the BantayMensahe classifiers.

Usage: python train/train.py data/messages.csv --out results/

The CSV needs the columns text, label (scam or legit) and language (ceb, tl, en or mixed).
Every message is masked first, exactly as the web app does, so training and use match.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.indicators import find_indicators  # noqa: E402
from app.masking import mask  # noqa: E402

SEED = 42


def features():
    return FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True, lowercase=True)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=1, sublinear_tf=True, lowercase=True)),
    ])


def candidates():
    return {
        "Naive Bayes": Pipeline([("tfidf", features()), ("clf", MultinomialNB(alpha=0.1))]),
        "Logistic Regression": Pipeline([("tfidf", features()), ("clf", LogisticRegression(max_iter=2000, C=10, class_weight="balanced"))]),
        "Linear SVM": Pipeline([("tfidf", features()), ("clf", CalibratedClassifierCV(LinearSVC(C=1, class_weight="balanced"), cv=3))]),
    }


def metrics(y, p):
    return {
        "accuracy": round(accuracy_score(y, p), 4),
        "precision": round(precision_score(y, p, zero_division=0), 4),
        "recall": round(recall_score(y, p, zero_division=0), 4),
        "f1": round(f1_score(y, p, zero_division=0), 4),
        "macro_f1": round(f1_score(y, p, average="macro", zero_division=0), 4),
        "confusion_matrix": confusion_matrix(y, p, labels=[0, 1]).tolist(),  # [[TN, FP], [FN, TP]]
        "n": int(len(y)),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--out", default=str(ROOT / "results"))
    ap.add_argument("--model-out", default=str(ROOT / "models" / "model.joblib"))
    ap.add_argument("--test-size", type=float, default=0.2)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(args.csv)
    df["text"] = df["text"].astype(str).str.strip()
    df["label"] = df["label"].astype(str).str.strip().str.lower()
    df["language"] = df.get("language", "unknown").astype(str).str.strip().str.lower()
    before = len(df)
    df = df[df["label"].isin(["scam", "legit"]) & (df["text"].str.len() > 0)]
    df = df.drop_duplicates(subset="text")
    dropped = before - len(df)
    df["masked"] = df["text"].map(mask)
    df["y"] = (df["label"] == "scam").astype(int)

    summary = {
        "total": int(len(df)), "dropped_invalid_or_duplicate": int(dropped),
        "by_label": df["label"].value_counts().to_dict(),
        "by_language": df.groupby(["language", "label"]).size().unstack(fill_value=0).to_dict(orient="index"),
    }

    strat = df["language"] + "_" + df["label"]
    if strat.value_counts().min() < 2:
        strat = df["label"]
    train, test = train_test_split(df, test_size=args.test_size, random_state=SEED, stratify=strat)
    summary["split"] = {"train": int(len(train)), "test": int(len(test))}
    # Save the exact split (masked text only) so the transformer notebook uses the same test set.
    train[["masked", "label", "language"]].to_csv(out / "train_split.csv", index=False)
    test[["masked", "label", "language"]].to_csv(out / "test_split.csv", index=False)

    folds = min(5, int(train["y"].value_counts().min()))
    cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=SEED)
    report = {"dataset": summary, "cv_folds": folds, "models": {}}

    # Rules-only baseline: label as scam when at least one warning sign fires.
    rule_pred = test["masked"].map(lambda t: int(len(find_indicators(t)) > 0))
    report["models"]["Rules only (baseline)"] = {"cv": None, "test": metrics(test["y"], rule_pred)}

    best_name, best_cv = None, -1
    for name, pipe in candidates().items():
        cv_pred = cross_val_predict(pipe, train["masked"], train["y"], cv=cv)
        cv_m = metrics(train["y"], cv_pred)
        pipe.fit(train["masked"], train["y"])
        test_pred = pipe.predict(test["masked"])
        report["models"][name] = {"cv": cv_m, "test": metrics(test["y"], test_pred)}
        if cv_m["macro_f1"] > best_cv:
            best_name, best_cv, best_pipe = name, cv_m["macro_f1"], pipe

    # Per-language results and explanation coverage for the selected model.
    test = test.copy()
    test["pred"] = best_pipe.predict(test["masked"])
    report["selected_model"] = best_name
    report["selected_by_language"] = {lang: metrics(g["y"], g["pred"]) for lang, g in test.groupby("language")}
    scam_test = test[test["y"] == 1]
    report["explanation_coverage"] = {
        "scam_messages_in_test": int(len(scam_test)),
        "with_at_least_one_warning_sign": int(scam_test["masked"].map(lambda t: len(find_indicators(t)) > 0).sum()),
    }
    counts = {}
    for t in df.loc[df["y"] == 1, "masked"]:
        for ind in find_indicators(t):
            counts[ind.code] = counts.get(ind.code, 0) + 1
    report["warning_sign_frequency_in_scam_messages"] = dict(sorted(counts.items(), key=lambda kv: -kv[1]))
    errors = test[test["y"] != test["pred"]][["masked", "label", "language"]]
    errors.to_csv(out / "misclassified.csv", index=False)

    version = "tfidf-" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M")
    Path(args.model_out).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": best_pipe, "version": version, "f1": report["models"][best_name]["test"]["f1"], "name": best_name}, args.model_out)
    report["model_version"] = version
    (out / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps({k: v for k, v in report.items() if k != "dataset"}, indent=2, ensure_ascii=False)[:4000])


if __name__ == "__main__":
    main()
