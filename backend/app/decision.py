# backend/app/decision.py
from enum import Enum
from typing import List, Dict, Any

class Decision(str, Enum):
    ALLOW = "ALLOW"
    PEND = "PEND"
    REJECT = "REJECT"

class DecisionEngineConfig:
    def __init__(
        self,
        reject_threshold: float = 0.9,
        pend_threshold: float = 0.6,
        high_amount_threshold: float = 5000.0,
        high_risk_mcc: list[str] | None = None,
    ):
        self.reject_threshold = reject_threshold
        self.pend_threshold = pend_threshold
        self.high_amount_threshold = high_amount_threshold
        self.high_risk_mcc = set(
            high_risk_mcc
            or ["7995", "4829", "5921", "5813", "5816"]
        )

class DecisionEngine:
    def __init__(self, config: DecisionEngineConfig | None = None):
        self.config = config or DecisionEngineConfig()

    def decide(
        self,
        prob_fraud: float,
        tx: Dict[str, Any],
    ) -> tuple[Decision, List[str]]:
        reasons: List[str] = []

        amount = float(tx.get("amount", 0) or 0)
        mcc = str(tx.get("mcc") or "")
        card_on_dark_web = bool(tx.get("card_on_dark_web", False))

        # Hard rules
        if card_on_dark_web and amount >= 1:
            reasons.append("Card appears on dark web list.")
            reasons.append("Automatic rejection due to compromised card.")
            return Decision.REJECT, reasons

        if amount > self.config.high_amount_threshold and prob_fraud >= self.config.pend_threshold:
            reasons.append(
                f"High value transaction above {self.config.high_amount_threshold} with elevated fraud risk."
            )
            return Decision.PEND, reasons

        if mcc in self.config.high_risk_mcc and prob_fraud >= self.config.pend_threshold:
            reasons.append(f"High risk merchant category code: {mcc}.")
            return Decision.PEND, reasons

        # Score based thresholds
        if prob_fraud >= self.config.reject_threshold:
            reasons.append(
                f"Model fraud probability {prob_fraud:.2f} above reject threshold "
                f"{self.config.reject_threshold:.2f}."
            )
            return Decision.REJECT, reasons

        if prob_fraud >= self.config.pend_threshold:
            reasons.append(
                f"Model fraud probability {prob_fraud:.2f} between pend and reject thresholds."
            )
            return Decision.PEND, reasons

        reasons.append(
            f"Model fraud probability {prob_fraud:.2f} below pend threshold "
            f"{self.config.pend_threshold:.2f}."
        )
        return Decision.ALLOW, reasons
