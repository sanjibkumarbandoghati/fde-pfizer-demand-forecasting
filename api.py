"""Deterministic FastAPI validation surface for the leadership demo.

All numeric responses are calculated from the supplied CSV data. Voice-note
responses use the English Whisper transcript layer and include source names.
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from demand_forecasting import (
    forecast_table,
    enrich_claims,
    load_data,
    query_data_evidence,
    query_voice_notes,
    sku_summary,
    voice_note_evidence,
)

load_dotenv(override=False)


app = FastAPI(
    title="Supply Chain Command Center API",
    description="Evidence-backed demand, expiry-risk, claims, and voice-note intelligence.",
    version="1.0.0",
)
# The frontend is served by this API, so cross-origin access is not needed by
# default.  Deployments that genuinely need a separate frontend can opt in
# with a comma-separated ALLOWED_ORIGINS setting.
allowed_origins = [origin.strip() for origin in os.getenv("ALLOWED_ORIGINS", "").split(",") if origin.strip()]
if allowed_origins:
    from fastapi.middleware.cors import CORSMiddleware

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"
app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")


@app.get("/", include_in_schema=False)
def leadership_dashboard():
    return FileResponse(FRONTEND_DIR / "index.html")


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    # A public deployment must not spend server-side API credits by default.
    use_model: bool = False


@lru_cache(maxsize=1)
def get_api_data():
    return load_data()


def records(frame, limit: int = 100):
    """Serialize pandas records without leaking NaN values into JSON."""
    return json.loads(frame.head(limit).to_json(orient="records"))


@app.get("/api/health")
def health():
    data = get_api_data()
    return {"ok": True, "service": "fastapi", "skus": len(data["sku"]), "voice_notes": len(data["voice_notes"])}


@app.get("/api/summary")
def summary():
    data = get_api_data()
    sku = sku_summary(data)
    expiry_loss = float(sku["expiry_loss_inr"].sum())
    total_stock = float(sku["stock_packs"].sum())
    total_outward = float(sku["avg_monthly_outward_packs"].sum())
    return {
        "verified": True,
        "source_files": ["expiry_claims.csv", "primary_sales.csv", "cnf_stock_snapshot.csv", "sku_master.csv"],
        "expiry_and_near_expiry_loss_inr": round(expiry_loss, 2),
        "sku_count": len(sku),
        "claims_count": len(data["claims"]),
        "sales_invoice_count": len(data["sales"]),
        "voice_note_count": len(data["voice_notes"]),
        "high_risk_sku_count": int((sku["risk"] == "High").sum()),
        "weighted_stock_cover_months": round(total_stock / total_outward, 2) if total_outward else 0,
        "top_risk_skus": records(sku[["sku_code", "product_description", "expiry_loss_inr", "months_of_cover", "risk", "sales_value_inr", "stock_packs", "avg_monthly_outward_packs"]], 10),
    }


@app.get("/api/sku/{sku_code}")
def sku_detail(sku_code: str):
    data = get_api_data()
    sku = sku_summary(data)
    match = sku[sku["sku_code"].str.upper() == sku_code.strip().upper()]
    if match.empty:
        raise HTTPException(status_code=404, detail=f"SKU {sku_code} was not found in the supplied data.")
    claims = data["claims"][data["claims"]["sku_code"].str.upper() == sku_code.strip().upper()]
    stock = data["stock"][data["stock"]["sku_code"].str.upper() == sku_code.strip().upper()]
    return {"verified": True, "sku": records(match, 1)[0], "claims": records(claims), "stock": records(stock)}


@app.get("/api/forecast")
def forecast(horizon: int = Query(default=3, ge=1, le=6)):
    data = get_api_data()
    plan = forecast_table(data, horizon)
    columns = ["sku_code", "product_description", "forecast_demand_packs", "stock_packs", "recommended_reallocation_packs", "post_plan_cover_months", "risk"]
    return {"verified": True, "horizon_months": horizon, "method": "average monthly outward baseline", "records": records(plan[columns])}


@app.get("/api/claims")
def claims_summary():
    """Expose the same claims intelligence used by the Streamlit claims tab."""
    data = get_api_data()
    claims = enrich_claims(data)
    expiry = claims[claims["claim_type"].isin(["Expired", "Near expiry"])]
    by_sku = expiry.groupby(["sku_code", "product_description"], as_index=False).agg(
        claims=("claim_no", "count"),
        loss_inr=("claim_value_inr", "sum"),
        packs=("qty_claimed", "sum"),
    ).sort_values("loss_inr", ascending=False)
    by_type = claims.groupby("claim_type", as_index=False).agg(
        claims=("claim_no", "count"), loss_inr=("claim_value_inr", "sum")
    ).sort_values("loss_inr", ascending=False)
    return {
        "verified": True,
        "total_claims": len(claims),
        "expiry_claims": len(expiry),
        "total_loss_inr": round(float(expiry["claim_value_inr"].sum()), 2),
        "by_sku": records(by_sku, 12),
        "by_type": records(by_type, 20),
    }


@app.get("/api/voice-notes/search")
def voice_notes_search(q: str = Query(default="", max_length=200)):
    data = get_api_data()
    matches = query_voice_notes(data, q, limit=len(data["voice_notes"]))
    return {"verified": True, "query": q, "count": len(matches), "records": records(matches[["filename", "english_transcript", "translation_status", "available"]])}


def _fallback_answer(data: dict, question: str, structured_evidence: str, voice_evidence: str) -> str:
    return (
        "This evidence brief is grounded in the supplied records. Numeric facts come from the structured data; "
        "voice notes are qualitative operating context. Review the cited evidence before acting.\n\n"
        f"Question: {question}\n\n{structured_evidence}\n\nVOICE-NOTE EVIDENCE\n{voice_evidence}"
    )


def _leadership_brief(data: dict, question: str) -> dict:
    """Create the visual decision layer from deterministic records."""
    summary = sku_summary(data)
    total_loss = float(summary["expiry_loss_inr"].sum())
    top_five = summary.head(5)
    top_share = float(top_five["expiry_loss_inr"].sum() / total_loss) if total_loss else 0.0
    voice = query_voice_notes(data, question, limit=4)
    if voice.empty:
        voice = query_voice_notes(data, "stock", limit=4)
    priority = summary[summary["risk"] == "High"].head(4)
    return {
        "headline": "Protect availability while reducing expiry exposure.",
        "decision": f"Start with {summary.iloc[0]['sku_code']} and the other high-risk SKUs in the review queue.",
        "exposure_inr": round(total_loss, 2),
        "top_five_share": round(top_share * 100, 1),
        "weighted_cover_months": round(float(summary["stock_packs"].sum() / summary["avg_monthly_outward_packs"].sum()), 2),
        "priority_skus": records(priority[["sku_code", "product_description", "expiry_loss_inr", "months_of_cover", "risk"]], 4),
        "voice_signals": records(voice[["filename", "english_transcript", "translation_status"]], 4),
        "actions": [
            "Validate cross-CNF allocation for the highest-loss high-risk SKUs.",
            "Reconcile voice-reported stock-outs against current stock snapshots before replenishment.",
            "Review near-expiry inventory and claim workflows with the business owner.",
        ],
        "evidence_status": "Verified CSV calculations plus English Whisper transcript context",
    }


def _model_answer(question: str, context: str) -> tuple[str, bool]:
    if os.getenv("ENABLE_REMOTE_MODEL", "false").lower() != "true":
        return "", False
    api_key = os.getenv("OPENAI_API_KEY", "")
    if not api_key:
        return "", False
    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a pharmaceutical supply-chain executive analyst. Use only the supplied evidence. "
                        "Never invent quantities, dates, batches, costs, or business facts. Separate verified facts "
                        "from recommendations. Cite structured sources as [CSV: filename] and voice sources as "
                        "[Voice: filename]. Treat voice notes as qualitative context, not numeric truth."
                    ),
                },
                {"role": "user", "content": f"QUESTION:\n{question}\n\nEVIDENCE:\n{context}"},
            ],
        )
        return response.choices[0].message.content or "No model response was returned.", True
    except Exception:
        return "", False


@app.post("/api/ask")
def ask(request: AskRequest):
    """Return a grounded copilot answer with deterministic evidence fallback."""
    data = get_api_data()
    structured_evidence = query_data_evidence(data, request.question)
    voice_evidence = voice_note_evidence(data, request.question)
    context = f"STRUCTURED DATA EVIDENCE\n{structured_evidence}\n\nVOICE-NOTE EVIDENCE\n{voice_evidence}"
    answer, model_used = _model_answer(request.question, context) if request.use_model else ("", False)
    if not answer:
        answer = _fallback_answer(data, request.question, structured_evidence, voice_evidence)
    return {
        "verified": True,
        "question": request.question,
        "answer": answer,
        "model_used": model_used,
        "brief": _leadership_brief(data, request.question),
        "structured_evidence": structured_evidence,
        "voice_note_evidence": voice_evidence,
        "sources": ["data-pack/data/*.csv", "data-pack/data/transcripts_english.json"],
    }
