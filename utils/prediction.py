"""Machine learning training, evaluation, and real-time prediction utilities."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from nltk.sentiment import SentimentIntensityAnalyzer
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB

from utils.dataset_generator import INCIDENT_CATALOG
from utils.preprocessing import combine_title_description, ensure_nltk_resources, preprocess_text


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = PROJECT_ROOT / "models"
VECTOR_PATH = MODEL_DIR / "vectorizer.pkl"
MODEL_PATHS = {
    "incident_type": MODEL_DIR / "incident_model.pkl",
    "priority": MODEL_DIR / "priority_model.pkl",
    "department": MODEL_DIR / "department_model.pkl",
}
METRICS_PATH = MODEL_DIR / "model_metrics.json"

SLA_HOURS = {"High": 4, "Medium": 24, "Low": 72}

POSITIVE_WORDS = {"thanks", "thank", "appreciate", "helpful", "great", "good", "resolved", "excellent"}
NEGATIVE_WORDS = {"angry", "frustrated", "urgent", "blocked", "down", "outage", "failed", "failure", "critical"}


def _utcnow() -> datetime:
    """Return a UTC timestamp without deprecated datetime.utcnow usage."""

    return datetime.now(timezone.utc).replace(tzinfo=None)


@dataclass
class PredictionResult:
    """A structured response returned by the real-time classifier."""

    incident_type: str
    priority: str
    department: str
    sentiment: str
    recommended_action: str
    summary: str
    sla_due_at: str
    confidence_incident: float
    confidence_priority: float
    confidence_department: float


def _candidate_models() -> dict[str, Any]:
    return {
        "Logistic Regression": LogisticRegression(max_iter=1200, class_weight="balanced"),
        "Random Forest": RandomForestClassifier(
            n_estimators=220,
            random_state=42,
            class_weight="balanced",
            min_samples_leaf=1,
            n_jobs=-1,
        ),
        "Naive Bayes": MultinomialNB(),
    }


def _prepare_training_text(dataframe: pd.DataFrame) -> pd.Series:
    text = dataframe.apply(
        lambda row: combine_title_description(row.get("ticket_title", ""), row.get("ticket_text", "")),
        axis=1,
    )
    return text.fillna("").map(preprocess_text)


def _confidence(model: Any, vectorized_text) -> float:
    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba(vectorized_text)
        return float(np.max(probabilities))
    if hasattr(model, "decision_function"):
        scores = np.asarray(model.decision_function(vectorized_text))
        exp_scores = np.exp(scores - np.max(scores))
        return float(np.max(exp_scores / exp_scores.sum()))
    return 0.0


def train_models(dataframe: pd.DataFrame, model_dir: str | Path = MODEL_DIR) -> dict[str, Any]:
    """Train TF-IDF models and persist the best estimator for each target."""

    ensure_nltk_resources(download=True)
    output_dir = Path(model_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    working = dataframe.dropna(subset=["ticket_title", "ticket_text", "incident_type", "priority", "department"]).copy()
    working["processed_text"] = _prepare_training_text(working)

    vectorizer = TfidfVectorizer(max_features=9000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    features = vectorizer.fit_transform(working["processed_text"])
    joblib.dump(vectorizer, VECTOR_PATH)

    metrics: dict[str, Any] = {
        "trained_at": _utcnow().isoformat(timespec="seconds"),
        "records": int(len(working)),
        "targets": {},
    }

    target_to_path = {
        "incident_type": MODEL_PATHS["incident_type"],
        "priority": MODEL_PATHS["priority"],
        "department": MODEL_PATHS["department"],
    }

    for target, model_path in target_to_path.items():
        labels = working[target].astype(str)
        stratify = labels if labels.value_counts().min() >= 2 else None
        X_train, X_test, y_train, y_test = train_test_split(
            features,
            labels,
            test_size=0.2,
            random_state=42,
            stratify=stratify,
        )

        best_name = ""
        best_model = None
        best_accuracy = -1.0
        model_scores: dict[str, float] = {}

        for model_name, estimator in _candidate_models().items():
            estimator.fit(X_train, y_train)
            predictions = estimator.predict(X_test)
            accuracy = accuracy_score(y_test, predictions)
            model_scores[model_name] = float(accuracy)
            if accuracy > best_accuracy:
                best_accuracy = float(accuracy)
                best_name = model_name
                best_model = estimator

        if best_model is None:
            raise RuntimeError(f"No model could be trained for target {target}.")

        final_predictions = best_model.predict(X_test)
        labels_sorted = sorted(labels.unique().tolist())
        metrics["targets"][target] = {
            "best_model": best_name,
            "accuracy": best_accuracy,
            "candidate_scores": model_scores,
            "labels": labels_sorted,
            "confusion_matrix": confusion_matrix(y_test, final_predictions, labels=labels_sorted).tolist(),
            "classification_report": classification_report(
                y_test,
                final_predictions,
                labels=labels_sorted,
                output_dict=True,
                zero_division=0,
            ),
        }
        joblib.dump(best_model, model_path)

    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def models_are_available() -> bool:
    """Return True when the vectorizer and all model files exist."""

    return VECTOR_PATH.exists() and all(path.exists() for path in MODEL_PATHS.values())


def load_models() -> tuple[TfidfVectorizer, dict[str, Any]]:
    """Load the persisted vectorizer and classification models."""

    if not models_are_available():
        raise FileNotFoundError("Trained models are missing. Use the Model Training page to retrain them.")
    vectorizer = joblib.load(VECTOR_PATH)
    models = {target: joblib.load(path) for target, path in MODEL_PATHS.items()}
    return vectorizer, models


def ensure_models(dataframe: pd.DataFrame) -> dict[str, Any] | None:
    """Train models when artifacts are missing."""

    if models_are_available():
        return load_metrics()
    return train_models(dataframe)


def load_metrics() -> dict[str, Any] | None:
    """Load model metrics from disk."""

    if not METRICS_PATH.exists():
        return None
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))


def analyze_sentiment(text: str) -> str:
    """Analyze sentiment using NLTK VADER with a deterministic fallback."""

    ensure_nltk_resources(download=True)
    words = set(re.findall(r"[a-z]+", (text or "").lower()))
    try:
        analyzer = SentimentIntensityAnalyzer()
        compound = analyzer.polarity_scores(text or "")["compound"]
        if words & NEGATIVE_WORDS and compound < 0.35:
            return "Negative"
        if words & POSITIVE_WORDS and compound > -0.35:
            return "Positive"
        if compound >= 0.05:
            return "Positive"
        if compound <= -0.05:
            return "Negative"
        return "Neutral"
    except Exception:
        if words & NEGATIVE_WORDS:
            return "Negative"
        if words & POSITIVE_WORDS:
            return "Positive"
        return "Neutral"


def summarize_ticket(title: str, description: str) -> str:
    """Create a compact extractive ticket summary."""

    cleaned = re.sub(r"\s+", " ", f"{title}. {description}".strip())
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    summary = " ".join(sentence.strip() for sentence in sentences[:2] if sentence.strip())
    if len(summary) > 260:
        summary = summary[:257].rstrip() + "..."
    return summary or "No summary available."


def recommend_next_action(incident_type: str, priority: str, sentiment: str) -> str:
    """Recommend a practical next action from predicted category and impact."""

    incident_meta = INCIDENT_CATALOG.get(incident_type, {})
    base_actions = incident_meta.get(
        "actions",
        ["Review ticket details, validate business impact, and assign to the responsible support team."],
    )
    action = base_actions[0]
    if priority == "High":
        action = f"{action} Start incident response, assign an owner, and send stakeholder updates every hour."
    elif priority == "Medium":
        action = f"{action} Confirm workaround, set owner, and update requester before end of business day."
    else:
        action = f"{action} Schedule in the next support window and document closure evidence."

    if sentiment == "Negative":
        action = f"{action} Acknowledge requester frustration and provide a clear ETA."
    return action


def calculate_sla_due(priority: str) -> str:
    """Return SLA due timestamp from now for a priority."""

    return (_utcnow() + timedelta(hours=SLA_HOURS.get(priority, 24))).isoformat(timespec="seconds")


def predict_ticket(title: str, description: str) -> PredictionResult:
    """Predict incident type, priority, department, sentiment, and actions."""

    vectorizer, models = load_models()
    combined_text = combine_title_description(title, description)
    processed = preprocess_text(combined_text)
    vectorized = vectorizer.transform([processed])

    incident_model = models["incident_type"]
    priority_model = models["priority"]
    department_model = models["department"]

    incident_type = str(incident_model.predict(vectorized)[0])
    priority = str(priority_model.predict(vectorized)[0])
    department = str(department_model.predict(vectorized)[0])
    sentiment = analyze_sentiment(combined_text)

    return PredictionResult(
        incident_type=incident_type,
        priority=priority,
        department=department,
        sentiment=sentiment,
        recommended_action=recommend_next_action(incident_type, priority, sentiment),
        summary=summarize_ticket(title, description),
        sla_due_at=calculate_sla_due(priority),
        confidence_incident=_confidence(incident_model, vectorized),
        confidence_priority=_confidence(priority_model, vectorized),
        confidence_department=_confidence(department_model, vectorized),
    )
