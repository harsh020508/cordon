"""Loads Logistic Regression & Random Forest pipelines and serves transparent readouts."""

from __future__ import annotations

import json
from pathlib import Path

import joblib

from app.config import settings
from app.heuristics import collect_highlights, collect_indicators, group_counts, recommended_actions
from app.schemas import AnalysisResponse, ModelCatalogResponse, ModelComparisonItem, ModelMetricsSummary

DISCLAIMER = (
    "Educational estimate only. The models compare submitted text with historical email examples "
    "and do not inspect live links, verify sender identity or prove a message is safe. Verify through "
    "an independent official channel before acting. Do not paste real passwords, one-time codes or "
    "private information."
)
SCORE_NOTE = (
    "Uncalibrated logistic regression score for the phishing class (0 to 1). It is not a "
    "calibrated probability and not a security verdict."
)


class MLService:
    def __init__(self, artifact_path: Path | None = None, rf_artifact_path: Path | None = None) -> None:
        self.artifact_path = artifact_path or settings.model_artifact
        self.rf_artifact_path = rf_artifact_path or settings.rf_model_artifact
        self.payload: dict | None = None
        self.rf_payload: dict | None = None
        self.error: str | None = None

    def load(self) -> None:
        if not self.artifact_path.exists():
            self.error = f"Model artifact missing at {self.artifact_path}. Run python ml/scripts/train.py."
            self.payload = None
            self.rf_payload = None
            return
        try:
            payload = joblib.load(self.artifact_path)
            if "pipeline" not in payload:
                raise ValueError("Artifact does not contain a fitted pipeline")
            self.payload = payload
            self.error = None
        except Exception as exc:  # noqa: BLE001 - surfaced as safe service error
            self.payload = None
            self.error = f"Model artifact could not be loaded: {type(exc).__name__}"
            return

        # Random Forest artifact is optional companion model until train_v2.py has run.
        if self.rf_artifact_path.exists():
            try:
                rf = joblib.load(self.rf_artifact_path)
                if "pipeline" in rf:
                    self.rf_payload = rf
                else:
                    self.rf_payload = None
            except Exception:  # noqa: BLE001
                self.rf_payload = None
        else:
            self.rf_payload = None

    @property
    def available(self) -> bool:
        return self.payload is not None

    def model_catalog(self) -> ModelCatalogResponse:
        report_path = settings.metrics_report if settings.metrics_report.exists() else settings.legacy_metrics_report
        if not report_path.exists():
            return ModelCatalogResponse(dataset_name="Phishing_Email.csv", clean_rows=0, train_rows=0, test_rows=0, models=[])
        data = json.loads(report_path.read_text(encoding="utf-8"))
        models: list[ModelMetricsSummary] = []

        lr = data.get("logistic_regression")
        if lr:
            models.append(ModelMetricsSummary(
                model_name="logistic_regression",
                display_name="TF-IDF + Logistic Regression",
                accuracy=lr["accuracy"],
                precision_phishing=lr["precision_phishing"],
                recall_phishing=lr["recall_phishing"],
                f1_phishing=lr["f1_phishing"],
                confusion_matrix=lr["confusion_matrix"],
            ))
        rf = data.get("random_forest")
        if rf:
            models.append(ModelMetricsSummary(
                model_name="random_forest",
                display_name="TF-IDF + Random Forest",
                accuracy=rf["accuracy"],
                precision_phishing=rf["precision_phishing"],
                recall_phishing=rf["recall_phishing"],
                f1_phishing=rf["f1_phishing"],
                confusion_matrix=rf["confusion_matrix"],
            ))
        dataset = data.get("dataset", {})
        split = data.get("split", {})
        return ModelCatalogResponse(
            dataset_name=str(dataset.get("source_file", "Phishing_Email.csv")),
            clean_rows=int(dataset.get("clean_rows", 0)),
            train_rows=int(split.get("train_rows", 0)),
            test_rows=int(split.get("test_rows", 0)),
            models=models,
        )

    def analyse(
        self,
        message_body: str,
        sender_display: str | None,
        subject: str | None,
        model_choice: str = "logistic_regression",
    ) -> AnalysisResponse:
        if not self.available or self.payload is None:
            raise RuntimeError(self.error or "Model is not loaded")

        parts = [p for p in (subject, sender_display, message_body) if p]
        text = "\n".join(parts)

        lr_proba = float(self.payload["pipeline"].predict_proba([text])[0][1])
        comparison: list[ModelComparisonItem] = [
            ModelComparisonItem(
                model_name="logistic_regression",
                label="Logistic Regression",
                phishing_score=round(lr_proba, 4),
                model_label="phishing" if lr_proba >= 0.5 else "legitimate",
            )
        ]

        rf_proba: float | None = None
        if self.rf_payload is not None:
            rf_proba = float(self.rf_payload["pipeline"].predict_proba([text])[0][1])
            comparison.append(
                ModelComparisonItem(
                    model_name="random_forest",
                    label="Random Forest",
                    phishing_score=round(rf_proba, 4),
                    model_label="phishing" if rf_proba >= 0.5 else "legitimate",
                )
            )

        selected_model = model_choice
        if selected_model == "random_forest" and rf_proba is not None:
            proba = rf_proba
            score_note = (
                "Uncalibrated random forest score for the phishing class (0 to 1). "
                "It is not a calibrated probability and not a security verdict."
            )
        elif selected_model == "ensemble" and rf_proba is not None:
            proba = (lr_proba + rf_proba) / 2.0
            score_note = (
                "Average of uncalibrated logistic regression and random forest scores (0 to 1). "
                "It is not a calibrated probability and not a security verdict."
            )
        else:
            selected_model = "logistic_regression"
            proba = lr_proba
            score_note = SCORE_NOTE

        model_label = "phishing" if proba >= 0.5 else "legitimate"
        indicators = collect_indicators(message_body, sender_display, subject)
        highlights = collect_highlights(message_body)
        groups = group_counts(indicators)

        # Combine ML score with deterministic warning-sign count strictly transparently:
        # base risk_score comes directly from the ML model score (0-100); heuristics escalate
        # borderline results to "suspicious" for educational caution without claiming a 3rd ML class.
        risk_score = int(round(max(0.0, min(1.0, proba)) * 100))
        if model_label == "phishing" or risk_score >= 65:
            classification = "likely_phishing"
            risk_level = "high" if risk_score >= 65 else "medium"
        elif len(indicators) >= 2 or risk_score >= 35:
            classification = "suspicious"
            risk_level = "medium"
        else:
            classification = "likely_legitimate"
            risk_level = "low"

        if model_label == "phishing":
            explanation = (
                "The selected classifier leans toward the phishing examples in the training dataset. "
                "Supplementary rule-based checks are listed separately below."
            )
        elif classification == "suspicious":
            explanation = (
                "The model score alone leans toward legitimate examples, or sits in a borderline band, "
                "but rule-based warning indicators raised caution. Verify the request independently."
            )
        else:
            explanation = (
                "The model's score leans toward the legitimate examples in the training data. "
                "That is not proof of safety, and separate heuristic checks are shown below."
            )

        return AnalysisResponse(
            classification=classification,
            risk_level=risk_level,
            risk_score=risk_score,
            model_name=selected_model,
            model_label=model_label,
            model_score=round(proba, 4),
            model_comparison=comparison,
            score_note=score_note,
            indicators=indicators,
            indicator_groups=groups,
            highlights=highlights,
            explanation=explanation,
            recommended_actions=recommended_actions(indicators, classification),
            disclaimer=DISCLAIMER,
        )


ml_service = MLService()
