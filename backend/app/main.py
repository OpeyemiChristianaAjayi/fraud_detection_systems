# backend/app/main.py
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import logging
import time

from .config import get_settings
from .schemas import TransactionIn, DecisionOut, HealthResponse
from .model_service import get_model_service
from .decision import DecisionEngine, DecisionEngineConfig

settings = get_settings()

# Configure logging to stdout, Cloud Run will ship it to Cloud Logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

logger = logging.getLogger("fraud-intel-backend")

app = FastAPI(title=settings.project_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = DecisionEngine(DecisionEngineConfig())

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    latency_ms = (time.time() - start_time) * 1000

    logger.info(
        "request",
        extra={
            "http_method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "latency_ms": round(latency_ms, 2),
        },
    )
    return response

@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", environment=settings.environment)

@app.post("/v1/transactions/score", response_model=DecisionOut)
def score_transaction(tx: TransactionIn) -> DecisionOut:
    svc = get_model_service()
    tx_dict = tx.dict()

    enriched = svc.enrich(tx_dict)
    feature_row = svc.build_feature_row(enriched)
    prob = svc.predict_proba(feature_row)
    decision, reasons = engine.decide(prob_fraud=prob, tx=enriched)

    logger.info(
        "decision",
        extra={
            "transaction_id": tx.transaction_id,
            "client_id": tx.client_id,
            "card_id": tx.card_id,
            "decision": decision.value,
            "probability_fraud": prob,
        },
    )

    return DecisionOut(
        decision=decision.value,
        probability_fraud=prob,
        reasons=reasons,
        raw_features=feature_row,
    )
