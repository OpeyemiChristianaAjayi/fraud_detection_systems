# backend/app/schemas.py
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class TransactionIn(BaseModel):
    transaction_id: Optional[str] = None
    event_time: datetime = Field(
        description="Transaction timestamp in ISO 8601 format"
    )
    amount: float
    currency: str = "USD"

    client_id: int
    card_id: int

    merchant_country: Optional[str] = None
    mcc: Optional[str] = Field(default=None, description="Merchant Category Code")
    entry_mode: Optional[str] = None
    channel_type: Optional[str] = None

class DecisionOut(BaseModel):
    decision: str
    probability_fraud: float
    reasons: List[str]
    raw_features: dict

class HealthResponse(BaseModel):
    status: str
    environment: str
