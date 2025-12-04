# backend/app/model_service.py
from __future__ import annotations

from typing import Dict, Any
from dataclasses import dataclass
import joblib
import pandas as pd
import json
from datetime import datetime

from .config import get_settings

@dataclass
class ReferenceData:
    users: pd.DataFrame
    cards: pd.DataFrame
    mcc_map: dict[str, str]

class ModelService:
    def __init__(self) -> None:
        settings = get_settings()
        self.model = joblib.load(settings.model_path)

        users_df = pd.read_csv(settings.users_path)
        cards_df = pd.read_csv(settings.cards_path)
        users_df.set_index("id", inplace=True)
        cards_df.set_index("id", inplace=True)
        self.ref = ReferenceData(
            users=users_df,
            cards=cards_df,
            mcc_map=self._load_mcc(settings.mcc_codes_path),
        )

        # The exact set and order of features must match training
        self.feature_cols = [
            "amount",
            "hour",
            "day_of_week",
            "mcc",
            "merchant_country",
            "entry_mode",
            "card_brand",
            "card_type",
            "has_chip",
            "card_on_dark_web",
            "credit_limit",
            "credit_score",
            "num_credit_cards",
        ]

    @staticmethod
    def _load_mcc(path: str) -> dict[str, str]:
        with open(path, "r") as f:
            return json.load(f)

    def enrich(self, tx: Dict[str, Any]) -> Dict[str, Any]:
        data = dict(tx)

        # Derived time features
        event_time = data.get("event_time")
        if isinstance(event_time, datetime):
            data["hour"] = event_time.hour
            data["day_of_week"] = event_time.weekday()

        client_id = data.get("client_id")
        card_id = data.get("card_id")

        # Card enrichment
        try:
            card_row = self.ref.cards.loc[card_id]
            if not data.get("card_brand"):
                data["card_brand"] = card_row.get("card_brand")
            if not data.get("card_type"):
                data["card_type"] = card_row.get("card_type")
            if data.get("has_chip") is None:
                has_chip_val = str(card_row.get("has_chip", "")).lower()
                data["has_chip"] = has_chip_val in {"yes", "y", "true", "1"}
            if data.get("card_on_dark_web") is None:
                codw_val = str(card_row.get("card_on_dark_web", "")).lower()
                data["card_on_dark_web"] = codw_val in {"yes", "y", "true", "1"}

            credit_limit_str = str(card_row.get("credit_limit", "0")).replace("$", "").replace(",", "")
            try:
                data["credit_limit"] = float(credit_limit_str)
            except ValueError:
                data["credit_limit"] = 0.0
        except KeyError:
            # Unknown card, leave defaults
            pass

        # User enrichment
        try:
            user_row = self.ref.users.loc[client_id]
            data["credit_score"] = float(user_row.get("credit_score", 0))
            data["num_credit_cards"] = int(user_row.get("num_credit_cards", 0))
        except KeyError:
            pass

        # MCC description can be useful in logs, not mandatory for model
        mcc_code = str(data.get("mcc") or "")
        if mcc_code in self.ref.mcc_map:
            data["mcc_description"] = self.ref.mcc_map[mcc_code]

        return data

    def build_feature_row(self, enriched: Dict[str, Any]) -> Dict[str, Any]:
        return {col: enriched.get(col) for col in self.feature_cols}

    def predict_proba(self, feature_row: Dict[str, Any]) -> float:
        X = pd.DataFrame([feature_row])
        prob = float(self.model.predict_proba(X)[0][1])
        return prob

# Singleton like usage
_model_service: ModelService | None = None

def get_model_service() -> ModelService:
    global _model_service
    if _model_service is None:
        _model_service = ModelService()
    return _model_service
