"""Data loading and deterministic analytics for the Streamlit demo.

The calculations in this module are intentionally plain Python/pandas. The LLM
can explain these results, but it is never the source of a numeric fact.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data-pack" / "data"
VOICE_NOTES_DIR = PROJECT_ROOT / "data-pack" / "voice-notes"


def _clean_number(value: Any) -> float:
    if pd.isna(value):
        return 0.0
    return float(str(value).replace(",", "").strip())


def _read_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / name)


def _read_voice_notes() -> pd.DataFrame:
    """Load original and English transcripts and link them to recordings."""
    with (DATA_DIR / "transcripts.json").open(encoding="utf-8") as transcript_file:
        transcripts = json.load(transcript_file)
    with (DATA_DIR / "transcripts_english.json").open(encoding="utf-8") as english_file:
        english_transcripts = json.load(english_file)
    return pd.DataFrame(
        [
            {
                "filename": filename,
                "transcript": english_transcripts.get(filename, {}).get("text", transcript),
                "original_transcript": transcript,
                "english_transcript": english_transcripts.get(filename, {}).get("text", transcript),
                "language": english_transcripts.get(filename, {}).get("language", "Unknown"),
                "translation_status": english_transcripts.get(filename, {}).get("translation_status", "Unreviewed"),
                "audio_path": str(VOICE_NOTES_DIR / filename),
                "available": (VOICE_NOTES_DIR / filename).exists(),
            }
            for filename, transcript in transcripts.items()
        ]
    )


def load_data() -> dict[str, Any]:
    """Load all structured client extracts and normalize their numeric fields."""
    data = {
        "claims": _read_csv("expiry_claims.csv"),
        "sales": _read_csv("primary_sales.csv"),
        "stock": _read_csv("cnf_stock_snapshot.csv"),
        "sku": _read_csv("sku_master.csv"),
        "batches": _read_csv("batch_master.csv"),
        "stockists": _read_csv("stockist_master.csv"),
        "emails": _read_csv("claim_emails.csv"),
        "voice_notes": _read_voice_notes(),
        "voice_notes_readme": (VOICE_NOTES_DIR / "README.md").read_text(encoding="utf-8"),
    }
    for column in ("claim_value_inr", "credit_value_inr", "qty_claimed"):
        if column in data["claims"]:
            data["claims"][column] = data["claims"][column].map(_clean_number)
    for column in ("ordered_qty", "invoiced_qty", "free_qty", "net_value_inr"):
        data["sales"][column] = data["sales"][column].map(_clean_number)
    for column in ("qty_on_hand_packs", "avg_monthly_outward_packs"):
        data["stock"][column] = data["stock"][column].map(_clean_number)
    return data


def enrich_claims(data: dict[str, Any]) -> pd.DataFrame:
    claims = data["claims"].copy()
    sku = data["sku"][["sku_code", "product_description", "therapy_area"]]
    return claims.merge(sku, on="sku_code", how="left")


def sku_summary(data: dict[str, Any]) -> pd.DataFrame:
    """Combine expiry loss, sales, and stock into one decision table."""
    claims = enrich_claims(data)
    expiry = claims[claims["claim_type"].isin(["Expired", "Near expiry"])]
    loss = expiry.groupby("sku_code", as_index=False)["claim_value_inr"].sum().rename(
        columns={"claim_value_inr": "expiry_loss_inr"}
    )
    sales = data["sales"].groupby("sku_code", as_index=False).agg(
        sales_packs=("invoiced_qty", "sum"), sales_value_inr=("net_value_inr", "sum")
    )
    stock = data["stock"].groupby("sku_code", as_index=False).agg(
        stock_packs=("qty_on_hand_packs", "sum"),
        avg_monthly_outward_packs=("avg_monthly_outward_packs", "sum"),
    )
    result = data["sku"].merge(loss, on="sku_code", how="left").merge(sales, on="sku_code", how="left").merge(stock, on="sku_code", how="left")
    numeric = ["expiry_loss_inr", "sales_packs", "sales_value_inr", "stock_packs", "avg_monthly_outward_packs"]
    result[numeric] = result[numeric].fillna(0)
    result["months_of_cover"] = result["stock_packs"].div(result["avg_monthly_outward_packs"].replace(0, pd.NA)).fillna(0)
    result["risk"] = result.apply(risk_label, axis=1)
    return result.sort_values("expiry_loss_inr", ascending=False)


def risk_label(row: pd.Series) -> str:
    if row["months_of_cover"] >= 3 or row["expiry_loss_inr"] > 5_000_000:
        return "High"
    if row["months_of_cover"] >= 1.5 or row["expiry_loss_inr"] > 1_000_000:
        return "Medium"
    return "Low"


def forecast_table(data: dict[str, Any], horizon: int = 3) -> pd.DataFrame:
    summary = sku_summary(data).copy()
    summary["forecast_demand_packs"] = (summary["avg_monthly_outward_packs"] * horizon).round(0)
    summary["recommended_reallocation_packs"] = (summary["stock_packs"] - summary["forecast_demand_packs"]).clip(lower=0).round(0)
    summary["post_plan_cover_months"] = summary["stock_packs"].sub(summary["recommended_reallocation_packs"]).div(summary["avg_monthly_outward_packs"].replace(0, pd.NA)).fillna(0)
    return summary


def query_voice_notes(data: dict[str, Any], query: str = "", limit: int = 3) -> pd.DataFrame:
    """Query the extracted transcripts and return the most relevant evidence."""
    notes = data["voice_notes"]
    terms = [term for term in re.findall(r"[a-z0-9]+", query.lower()) if len(term) > 2]
    if not terms:
        return notes.head(limit).copy()
    ranked = notes.copy()
    ranked["_score"] = ranked["english_transcript"].str.lower().map(
        lambda text: sum(term in text for term in terms)
    )
    return ranked[ranked["_score"] > 0].sort_values("_score", ascending=False).drop(columns="_score").head(limit)


def search_voice_notes(data: dict[str, Any], query: str = "") -> pd.DataFrame:
    """Backward-compatible alias for the voice-note query tool."""
    return query_voice_notes(data, query, limit=len(data["voice_notes"]))


def voice_note_evidence(data: dict[str, Any], query: str = "", limit: int = 3) -> str:
    """Format extracted transcript matches for an LLM or human reviewer."""
    matches = query_voice_notes(data, query, limit)
    if matches.empty:
        return "No matching voice-note transcription found."
    return "\n\n".join(
        f"[{row.filename}] {row.english_transcript}" for row in matches.itertuples()
    )


def query_data_evidence(data: dict[str, Any], question: str = "", limit: int = 12) -> str:
    """Return compact, question-aware evidence from every structured data source."""
    query = question.lower()
    sku_codes = set(re.findall(r"\bpfl\d+\b", query, flags=re.IGNORECASE))
    batch_numbers = {batch.upper() for batch in re.findall(r"\b[a-z]\d{7}\b", query, flags=re.IGNORECASE)}
    query_terms = [term for term in re.findall(r"[a-z0-9]+", query) if len(term) > 3]

    sku = data["sku"]
    sku_mask = sku["sku_code"].str.lower().isin({code.lower() for code in sku_codes})
    if not sku_codes and query_terms:
        sku_mask = sku["product_description"].str.lower().map(
            lambda text: any(term in text for term in query_terms)
        )
    matched_skus = set(sku.loc[sku_mask, "sku_code"])

    def rows(frame: pd.DataFrame, mask: pd.Series, columns: list[str]) -> str:
        selected = frame.loc[mask, columns].head(limit)
        return selected.to_string(index=False) if not selected.empty else "No matching records."

    summary = sku_summary(data)
    summary_mask = summary["sku_code"].isin(matched_skus)
    summary_text = rows(
        summary,
        summary_mask if summary_mask.any() else pd.Series(True, index=summary.index),
        ["sku_code", "product_description", "expiry_loss_inr", "stock_packs", "avg_monthly_outward_packs", "months_of_cover", "risk"],
    )
    claim_mask = data["claims"]["sku_code"].isin(matched_skus) | data["claims"]["batch_no"].isin(batch_numbers)
    if not claim_mask.any() and not matched_skus and not batch_numbers:
        claim_mask = data["claims"]["claim_type"].isin(["Expired", "Near expiry"])
    claims_text = rows(
        data["claims"],
        claim_mask,
        ["claim_no", "sku_code", "batch_no", "claim_type", "qty_claimed", "claim_value_inr", "status"],
    )
    stock_mask = data["stock"]["sku_code"].isin(matched_skus) | data["stock"]["batch_no"].isin(batch_numbers)
    stock_text = rows(
        data["stock"],
        stock_mask,
        ["cnf_code", "cnf_city", "sku_code", "batch_no", "qty_on_hand_packs", "avg_monthly_outward_packs"],
    )
    sales_mask = data["sales"]["sku_code"].isin(matched_skus) | data["sales"]["batch_no"].isin(batch_numbers)
    sales = data["sales"].loc[sales_mask].groupby("sku_code", as_index=False).agg(
        invoices=("invoice_no", "count"), invoiced_packs=("invoiced_qty", "sum"), sales_value_inr=("net_value_inr", "sum")
    )
    sales_text = sales.head(limit).to_string(index=False) if not sales.empty else "No matching records."
    email_text = data["emails"].loc[
        data["emails"].apply(lambda row: query in f"{row['subject']} {row['body']}".lower(), axis=1)
    ].head(limit)
    email_text = email_text[["email_id", "received_date", "subject", "body"]].to_string(index=False) if not email_text.empty and query else "No matching records."
    return (
        "STRUCTURED DATA EVIDENCE\n"
        f"SKU summary (source: sku_master.csv + calculated joins):\n{summary_text}\n\n"
        f"Claims (source: expiry_claims.csv):\n{claims_text}\n\n"
        f"Stock (source: cnf_stock_snapshot.csv):\n{stock_text}\n\n"
        f"Sales aggregate (source: primary_sales.csv):\n{sales_text}\n\n"
        f"Matching emails (source: claim_emails.csv):\n{email_text}"
    )


def executive_context(data: dict[str, Any], question: str = "") -> str:
    summary = sku_summary(data)
    expiry_claims = enrich_claims(data)
    expiry_claims = expiry_claims[expiry_claims["claim_type"].isin(["Expired", "Near expiry"])]
    top = summary.head(5)[["sku_code", "product_description", "expiry_loss_inr", "months_of_cover"]].to_dict("records")
    voice_context = voice_note_evidence(data, question)
    return (
        f"Dataset contains {len(data['claims']):,} claims, {len(data['sales']):,} sales invoices, "
        f"{len(data['stock']):,} stock snapshots and {len(data['sku']):,} SKUs. "
        f"Expiry/near-expiry loss is ₹{expiry_claims['claim_value_inr'].sum():,.0f}. "
        f"Top SKU risk records: {top}. "
        f"Relevant voice-note evidence: {voice_context or 'No matching voice-note transcription found.'}\n\n"
        f"{query_data_evidence(data, question)}"
    )


# Streamlit Cloud was initially configured with this module as its main file.
# Keep that deployment configuration compatible while the canonical entrypoint
# remains app.py.
if __name__ == "__main__":
    from app import main

    main()
