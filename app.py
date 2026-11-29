"""Streamlit demo for pharmaceutical demand and expiry-risk decisions."""

from __future__ import annotations

import os
from pathlib import Path

import altair as alt
import streamlit as st
from dotenv import load_dotenv

from demand_forecasting import enrich_claims, executive_context, forecast_table, load_data, query_data_evidence, query_voice_notes, voice_note_evidence, sku_summary


load_dotenv(override=False)
st.set_page_config(page_title="Supply Chain Command Center", page_icon="📦", layout="wide")


@st.cache_data
def get_data():
    return load_data()


def inr(value: float) -> str:
    return f"₹{value:,.0f}"


def business_callout(outcome: str, impact: str) -> None:
    """Give each visual a plain-language business interpretation."""
    st.markdown(
        f'<div class="business-callout"><div class="business-callout-label">Business outcome</div><strong>{outcome}</strong><span>Impact: {impact}</span></div>',
        unsafe_allow_html=True,
    )


def inject_executive_theme() -> None:
    st.markdown(
        """
        <style>
        :root { --navy: #0b1f33; --blue: #1769aa; --teal: #00a6a6; --ink: #182433; --muted: #64748b; }
        .stApp { background: linear-gradient(180deg, #f5f8fb 0%, #ffffff 58%); color: var(--ink); }
        [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stMainBlockContainer"] { background: #f5f8fb !important; color: var(--ink) !important; }
        [data-testid="stMainBlockContainer"] { padding-top: 2rem; }
        [data-testid="stSidebar"] { background: var(--navy); }
        [data-testid="stSidebar"] * { color: #e7f0f8 !important; }
        [data-testid="stSidebar"] img { width: 148px; max-height: 112px; object-fit: contain; object-position: center; background: #ffffff; border-radius: 12px; padding: 8px 12px; margin: 0 0 18px; box-shadow: 0 10px 24px rgba(0,0,0,.18); }
        .brand-lockup { padding: 6px 0 20px; }
        .brand-mark { display: inline-flex; align-items: center; justify-content: center; width: 48px; height: 48px; border-radius: 14px; background: linear-gradient(135deg, #32d0c3, #1769aa); color: white; font-weight: 800; letter-spacing: -.08em; font-size: 1.1rem; box-shadow: 0 8px 18px rgba(0,166,166,.28); }
        .brand-kicker { color: #7fded8 !important; font-size: .66rem; letter-spacing: .16em; font-weight: 700; margin-top: 18px; text-transform: uppercase; }
        .brand-title { color: white !important; font-size: 1.45rem; line-height: 1.05; font-weight: 750; letter-spacing: -.035em; margin-top: 6px; }
        .brand-copy { color: #a9c1d3 !important; font-size: .84rem; line-height: 1.45; margin-top: 12px; }
        .side-label { color: #7fded8 !important; font-size: .68rem; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; margin: 20px 0 10px; }
        .side-nav { border-left: 2px solid #2b5874; padding-left: 13px; color: #dcecf8 !important; font-size: .88rem; line-height: 1.9; }
        .side-nav span { color: #7fded8 !important; margin-right: 8px; }
        .side-nav-item { color: #b9cede !important; font-size: .8rem; font-weight: 600; letter-spacing: .01em; padding: 7px 10px; margin: 3px 0; border-radius: 7px; }
        .side-nav-item.active { color: #ffffff !important; background: linear-gradient(90deg, rgba(0,166,166,.28), rgba(23,105,170,.16)); border-left: 3px solid #7fded8; padding-left: 7px; }
        .side-footer { border-top: 1px solid #29445b; margin-top: 28px; padding-top: 16px; color: #7f9bb0 !important; font-size: .72rem; line-height: 1.45; }
        .hero { background: linear-gradient(115deg, #0b1f33 0%, #164d73 62%, #00a6a6 100%); color: white; padding: 28px 34px; border-radius: 18px; margin: 8px 0 24px; box-shadow: 0 12px 30px rgba(11,31,51,.18); }
        .hero h1 { color: #ffffff !important; -webkit-text-fill-color: #ffffff !important; font-size: 2.1rem; margin: 0 0 8px; letter-spacing: -.03em; }
        .hero p { color: #dcecf8 !important; -webkit-text-fill-color: #dcecf8 !important; margin: 0; font-size: 1.05rem; }
        .insight { border-left: 4px solid var(--teal); background: white; padding: 14px 16px; border-radius: 10px; min-height: 92px; box-shadow: 0 4px 16px rgba(11,31,51,.06); }
        .insight strong { color: var(--navy); display: block; margin-bottom: 6px; }
        .insight span { color: var(--muted); font-size: .92rem; line-height: 1.35; }
        .business-callout { background: linear-gradient(110deg, #eef8f7, #f5f9fc); border: 1px solid #cfe5e6; border-left: 4px solid var(--teal); border-radius: 10px; padding: 12px 15px; margin: 10px 0 18px; }
        .business-callout-label { color: #008e82; font-size: .66rem; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; margin-bottom: 3px; }
        .business-callout strong { display: block; color: #182433; font-size: .9rem; line-height: 1.35; }
        .business-callout span { display: block; color: #536779; font-size: .78rem; line-height: 1.35; margin-top: 3px; }
        [data-testid="stMain"] div[data-testid="stMetric"] { background: #ffffff !important; color: var(--ink) !important; border: 1px solid #dbe6ef !important; border-radius: 12px; padding: 12px 14px; box-shadow: 0 4px 16px rgba(11,31,51,.08); }
        [data-testid="stMain"] div[data-testid="stMetricLabel"], [data-testid="stMain"] div[data-testid="stMetricLabel"] *, [data-testid="stMain"] div[data-testid="stMetricValue"], [data-testid="stMain"] div[data-testid="stMetricValue"] *, [data-testid="stMain"] div[data-testid="stMetricDelta"], [data-testid="stMain"] div[data-testid="stMetricDelta"] * { color: #182433 !important; -webkit-text-fill-color: #182433 !important; }
        [data-testid="stMain"] div[data-testid="stMetricLabel"] { color: #64748b !important; font-weight: 700; }
        [data-testid="stMain"] div[data-testid="stMetricValue"] { color: #182433 !important; font-weight: 800; }
        [data-testid="stMain"] .stMarkdown, [data-testid="stMain"] .stCaption, [data-testid="stMain"] label, [data-testid="stMain"] p, [data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3 { color: #182433; }
        .section-kicker { color: var(--blue); font-size: .76rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; margin: 10px 0 4px; }
        div[data-testid="stTabs"] { margin-top: 4px; }
        div[data-testid="stTabs"] [data-baseweb="tab-list"] { gap: 8px; padding: 7px; background: #eaf1f7; border: 1px solid #d7e3ed; border-radius: 14px; box-shadow: 0 7px 20px rgba(11,31,51,.08); overflow-x: auto; }
        div[data-testid="stTabs"] [data-baseweb="tab"] { min-height: 48px; flex: 1 0 auto; justify-content: center; padding: 0 18px; border-radius: 10px; color: #456176; font-size: .86rem; font-weight: 750; letter-spacing: -.01em; white-space: nowrap; transition: background .2s ease, color .2s ease, box-shadow .2s ease; }
        div[data-testid="stTabs"] [data-baseweb="tab"]:hover { color: #0b1f33; background: #ffffff; }
        div[data-testid="stTabs"] [aria-selected="true"] { color: #ffffff !important; background: linear-gradient(135deg, #1769aa, #00a6a6) !important; box-shadow: 0 6px 14px rgba(23,105,170,.24); }
        div[data-testid="stTabs"] [data-baseweb="tab-highlight"] { display: none; }
        div[data-testid="stChatInput"] { background: #ffffff !important; border: 1px solid #b9ccdc !important; border-radius: 14px !important; box-shadow: 0 8px 24px rgba(11,31,51,.12) !important; }
        div[data-testid="stChatInput"] textarea, div[data-testid="stChatInput"] input { background: #ffffff !important; color: #182433 !important; -webkit-text-fill-color: #182433 !important; caret-color: #1769aa !important; font-size: .98rem !important; }
        div[data-testid="stChatInput"] textarea::placeholder, div[data-testid="stChatInput"] input::placeholder { color: #6b7f91 !important; opacity: 1 !important; }
        div[data-testid="stChatInput"] button { color: #1769aa !important; }
        .st-key-copilot_openai_api_key input { background: #ffffff !important; color: #182433 !important; -webkit-text-fill-color: #182433 !important; border-color: #b9ccdc !important; }
        .st-key-copilot_openai_api_key input::placeholder { color: #6b7f91 !important; opacity: 1 !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_leadership_overview(summary, expiry_claims) -> None:
    total_loss = summary["expiry_loss_inr"].sum()
    top = summary.head(5)
    top_share = top["expiry_loss_inr"].sum() / total_loss if total_loss else 0
    weighted_cover = summary["stock_packs"].sum() / summary["avg_monthly_outward_packs"].sum()
    top_product = top.iloc[0]["product_description"]
    st.markdown('<div class="section-kicker">Leadership readout</div>', unsafe_allow_html=True)
    st.subheader("The decision in one minute")
    i1, i2, i3 = st.columns(3)
    with i1:
        st.markdown(f'<div class="insight"><strong>Concentrated value at risk</strong><span>Top five SKUs represent {top_share:.0%} of expiry and near-expiry loss. Start with {top_product}.</span></div>', unsafe_allow_html=True)
    with i2:
        st.markdown(f'<div class="insight"><strong>Inventory signal</strong><span>Portfolio-weighted stock cover is {weighted_cover:.1f} months. Validate redistribution before placing fresh supply.</span></div>', unsafe_allow_html=True)
    with i3:
        st.markdown(f'<div class="insight"><strong>Voice-note corroboration</strong><span>Whisper transcripts surface stock-outs, allocation friction, claim delays, and warehouse ageing as operational context.</span></div>', unsafe_allow_html=True)

    chart_col, queue_col = st.columns([1.65, 1], gap="large")
    with chart_col:
        st.markdown('<div class="section-kicker">Risk concentration</div>', unsafe_allow_html=True)
        st.caption("High loss with high stock cover is the clearest leadership intervention zone.")
        risk_plot = summary.copy()
        risk_plot["loss_label"] = risk_plot["expiry_loss_inr"].map(inr)
        risk_chart = alt.Chart(risk_plot).mark_circle(opacity=0.88, stroke="#ffffff", strokeWidth=1.5).encode(
            x=alt.X("months_of_cover:Q", title="Months of stock cover", scale=alt.Scale(zero=False)),
            y=alt.Y("expiry_loss_inr:Q", title="Expiry loss (INR)", axis=alt.Axis(format="~s")),
            size=alt.Size("sales_value_inr:Q", title="Sales value", scale=alt.Scale(range=[80, 900])),
            color=alt.Color("risk:N", title="Risk", scale=alt.Scale(domain=["High", "Medium", "Low"], range=["#d64545", "#e6a700", "#00a6a6"])),
            tooltip=["sku_code", "product_description", "risk", alt.Tooltip("expiry_loss_inr:Q", title="Expiry loss", format=",.0f"), alt.Tooltip("months_of_cover:Q", title="Cover (months)", format=".1f")],
        ).properties(height=360)
        st.altair_chart(risk_chart, width="stretch")
        business_callout(
            "Prioritize the red, high-loss bubbles first.",
            f"A focused review of the highest-risk SKUs can address {inr(top['expiry_loss_inr'].sum())} of concentrated exposure before new supply is added.",
        )
    with queue_col:
        st.markdown('<div class="section-kicker">Action queue</div>', unsafe_allow_html=True)
        queue = summary.head(6)[["sku_code", "product_description", "expiry_loss_inr", "months_of_cover", "risk"]].copy()
        queue["Leadership action"] = queue.apply(lambda row: "Immediate cross-CNF review" if row["risk"] == "High" else "Monitor and rebalance", axis=1)
        queue["SKU / product"] = queue["sku_code"] + " · " + queue["product_description"].str.slice(0, 27) + "…"
        queue = queue[["SKU / product", "expiry_loss_inr", "months_of_cover", "risk", "Leadership action"]].rename(columns={"expiry_loss_inr": "Loss (INR)", "months_of_cover": "Cover (m)", "risk": "Risk"})
        st.dataframe(queue.style.format({"Loss (INR)": "₹{:,.0f}", "Cover (m)": "{:.1f}"}), hide_index=True, width="stretch")
        st.caption("Action queue is a decision-support signal; final allocation requires business-owner approval.")
        business_callout(
            "Move from insight to owner-led action.",
            "The queue converts risk into a practical review order for supply-chain and commercial owners.",
        )

    st.markdown('<div class="section-kicker">Loss profile</div>', unsafe_allow_html=True)
    loss_plot = summary.head(8).copy()
    loss_plot["label"] = loss_plot["sku_code"] + " · " + loss_plot["product_description"].str.slice(0, 22)
    loss_chart = alt.Chart(loss_plot).mark_bar(cornerRadiusEnd=5, color="#1769aa").encode(
        x=alt.X("expiry_loss_inr:Q", title="Expiry loss (INR)", axis=alt.Axis(format="~s")),
        y=alt.Y("label:N", sort="-x", title=None),
        tooltip=["sku_code", "product_description", alt.Tooltip("expiry_loss_inr:Q", title="Loss", format=",.0f")],
    ).properties(height=300)
    st.altair_chart(loss_chart, width="stretch")
    business_callout(
        "Protect working capital by attacking the biggest loss bars.",
        f"The top eight products make the value concentration visible and help leaders focus recovery effort where it can matter most.",
    )


def render_ai_copilot(data: dict):
    st.subheader("AI decision copilot")
    st.caption("The model explains the verified data context below; it does not invent operational facts.")
    business_callout(
        "Ask a plain-language question and get an evidence-led answer.",
        "The copilot combines structured records with translated field notes so leaders can move from signal to decision faster.",
    )
    api_key = st.text_input(
        "OpenAI API key",
        type="password",
        placeholder="Enter your personal key to enable AI answers",
        help="Your key is used only for this Streamlit session and is not written to the project files.",
        key="copilot_openai_api_key",
    ).strip()
    if not api_key:
        try:
            api_key = str(st.secrets.get("OPENAI_API_KEY", "")).strip()
        except st.errors.StreamlitSecretNotFoundError:
            api_key = os.getenv("OPENAI_API_KEY", "").strip()
    question = st.chat_input("Ask about expiry loss, stock cover, or a SKU…")
    if question:
        st.chat_message("user").write(question)
        if not api_key:
            st.chat_message("assistant").warning("Add an OpenAI API key above to enable AI answers. The evidence dashboard remains usable without it.")
            return
        with st.chat_message("assistant"):
            with st.spinner("Analysing verified supply-chain data…"):
                try:
                    from langchain_openai import ChatOpenAI
                    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, max_retries=2, api_key=api_key)
                    transcript_evidence = voice_note_evidence(data, question)
                    structured_evidence = query_data_evidence(data, question)
                    with st.expander("Structured data evidence used by this answer"):
                        st.code(structured_evidence)
                    with st.expander("Voice-note evidence used by this answer"):
                        st.write(transcript_evidence)
                    prompt = (
                        "You are a pharmaceutical supply-chain analyst answering from two evidence sources. "
                        "Use only the evidence supplied below. Never invent quantities, dates, batches, costs, "
                        "or business facts. If evidence is missing or conflicting, say that explicitly. "
                        "Separate verified facts from recommendations. Cite sources inline using [CSV: filename] "
                        "or [Voice: filename]. Treat voice notes as qualitative context, not as a replacement for "
                        "structured numeric records.\n\nEXECUTIVE CONTEXT:\n"
                        + executive_context(data, question)
                        + "\n\nQUESTION-AWARE STRUCTURED EVIDENCE:\n"
                        + structured_evidence
                        + "\n\nEXTRACTED VOICE-NOTE EVIDENCE:\n"
                        + transcript_evidence
                        + "\n\nQUESTION:\n"
                        + question
                    )
                    st.write(llm.invoke(prompt).content)
                except Exception as exc:
                    st.error(f"OpenAI request failed: {exc}")


def main():
    data = get_data()
    inject_executive_theme()
    summary = sku_summary(data)
    claims = data["claims"]
    expiry_claims = claims[claims["claim_type"].isin(["Expired", "Near expiry"])]
    total_loss = expiry_claims["claim_value_inr"].sum()
    high_risk = int((summary["risk"] == "High").sum())

    with st.sidebar:
        logo_path = Path(__file__).resolve().parent / "frontend" / "pfizer-logo.png"
        if logo_path.exists():
            st.image(str(logo_path), width=148)
        st.markdown(
            """
            <div class="brand-lockup">
                <div class="brand-mark">SC</div>
                <div class="brand-kicker">Executive intelligence</div>
                <div class="brand-title">Supply Chain<br>Command Center</div>
                <div class="brand-copy">A decision cockpit for reducing expiry waste, protecting availability, and aligning field signals with inventory action.</div>
            </div>
            <div class="side-label">Leadership lens</div>
            <div class="side-nav-item">01 · Executive summary</div>
            <div class="side-nav-item">02 · Demand &amp; allocation</div>
            <div class="side-nav-item">03 · Claims intelligence</div>
            <div class="side-nav-item">04 · Field signals</div>
            <div class="side-nav-item">05 · AI decision brief</div>
            <div class="side-footer">Evidence-led analytics · Private leadership demo<br>Every recommendation is designed for review, not blind automation.</div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('<div class="hero"><h1>Supply Chain Command Center</h1><p>Leadership cockpit for expiry-risk reduction, inventory allocation, and field-signal intelligence.</p></div>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Expiry + near-expiry loss", inr(total_loss))
    c2.metric("SKUs monitored", f"{len(summary):,}")
    c3.metric("High-risk SKUs", f"{high_risk}")
    c4.metric("Claims reviewed", f"{len(claims):,}")
    executive_summary, demand_allocation, claims_intelligence, field_signals, ai_decision_brief = st.tabs(
        [
            "Executive summary",
            "Demand & allocation",
            "Claims intelligence",
            "Field signals",
            "AI decision brief",
        ]
    )

    with executive_summary:
        render_leadership_overview(summary, expiry_claims)

    with demand_allocation:
        horizon = st.slider(
            "Decision horizon (months)",
            min_value=1,
            max_value=6,
            value=3,
            key="decision_horizon",
            help="Change the planning window to update the forecast chart, allocation table, and planning insight in this tab.",
        )
        horizon_plan = forecast_table(data, horizon)
        horizon_demand = int(horizon_plan["forecast_demand_packs"].sum())
        horizon_stock = int(horizon_plan["stock_packs"].sum())
        horizon_surplus = int(horizon_plan["recommended_reallocation_packs"].sum())
        horizon_cover = horizon_stock / (horizon_demand / horizon) if horizon_demand else 0
        business_callout(
            f"{horizon}-month decision lens: {horizon_demand:,} packs of modeled demand.",
            f"The current stock position is {horizon_stock:,} packs with {horizon_surplus:,} packs potentially available for review; modeled cover is {horizon_cover:.1f} months.",
        )
        st.subheader(f"{horizon}-month demand signal")
        plan = horizon_plan
        chart_view = plan.head(12)[["sku_code", "forecast_demand_packs", "stock_packs"]].set_index("sku_code")
        chart_view = chart_view.rename(columns={"forecast_demand_packs": "Forecast demand", "stock_packs": "Stock on hand"})
        st.bar_chart(
            chart_view,
            height=340,
            y_label="Packs",
            x_label="Priority SKU",
            color=["#1769aa", "#00a6a6"],
        )
        st.caption(f"Visualization updates with the selected {horizon}-month horizon; priority SKUs are ranked by expiry exposure.")
        display = plan[["sku_code", "product_description", "forecast_demand_packs", "stock_packs", "recommended_reallocation_packs", "post_plan_cover_months", "risk"]].rename(columns={"sku_code": "SKU", "product_description": "Product", "forecast_demand_packs": "Forecast demand (packs)", "stock_packs": "Stock (packs)", "recommended_reallocation_packs": "Reallocation signal (packs)", "post_plan_cover_months": "Post-plan cover (months)", "risk": "Risk"})
        st.dataframe(display.style.format({"Forecast demand (packs)": "{:,.0f}", "Stock (packs)": "{:,.0f}", "Reallocation signal (packs)": "{:,.0f}", "Post-plan cover (months)": "{:.1f}"}), width="stretch")
        st.caption("Forecast is a transparent baseline using the supplied average monthly outward movement. Replace with a validated forecasting model when time-series history is available.")
        reallocation_skus = int((plan["recommended_reallocation_packs"].abs() > 0).sum())
        allocation_impact = (
            f"The current plan highlights {reallocation_skus:,} SKU-level allocation signals for review, helping balance overstock and availability."
            if reallocation_skus
            else "At this horizon, no SKU is flagged for surplus redistribution; protect availability and validate replenishment decisions."
        )
        business_callout(
            "Use the forecast as a safe starting point for redistribution.",
            allocation_impact,
        )

    with claims_intelligence:
        st.subheader("Expiry claims by product")
        claims_base = enrich_claims(data)
        claims_base = claims_base[claims_base["claim_type"].isin(["Expired", "Near expiry"])].copy()
        filter_a, filter_b, filter_c, filter_d = st.columns(4)
        available_claim_types = sorted(claims_base["claim_type"].dropna().unique().tolist())
        available_statuses = sorted(claims_base["status"].dropna().unique().tolist())
        available_cnfs = sorted(claims_base["cnf_code"].dropna().unique().tolist())
        available_therapies = sorted(claims_base["therapy_area"].dropna().unique().tolist())
        with filter_a:
            selected_claim_types = st.multiselect("Claim type", available_claim_types, default=available_claim_types, key="claims_type_filter")
        with filter_b:
            selected_statuses = st.multiselect("Status", available_statuses, default=available_statuses, key="claims_status_filter")
        with filter_c:
            selected_cnfs = st.multiselect("CNF", available_cnfs, default=available_cnfs, key="claims_cnf_filter")
        with filter_d:
            selected_therapies = st.multiselect("Therapy area", available_therapies, default=available_therapies, key="claims_therapy_filter")
        product_query = st.text_input(
            "Search product or SKU",
            placeholder="Try: PFL1002, Amoxicillin, respiratory…",
            key="claims_product_filter",
        ).strip()
        claims_view = claims_base[
            claims_base["claim_type"].isin(selected_claim_types)
            & claims_base["status"].isin(selected_statuses)
            & claims_base["cnf_code"].isin(selected_cnfs)
            & claims_base["therapy_area"].isin(selected_therapies)
        ]
        if product_query:
            claims_view = claims_view[
                claims_view["sku_code"].str.contains(product_query, case=False, na=False)
                | claims_view["product_description"].str.contains(product_query, case=False, na=False)
            ]
        total_filtered_loss = claims_view["claim_value_inr"].sum()
        filtered_claim_count = len(claims_view)
        filtered_packs = claims_view["qty_claimed"].sum()
        m1, m2, m3 = st.columns(3)
        m1.metric("Filtered claims", f"{filtered_claim_count:,}")
        m2.metric("Filtered loss", inr(total_filtered_loss))
        m3.metric("Packs claimed", f"{filtered_packs:,.0f}")
        claim_view = claims_view.groupby("sku_code", as_index=False).agg(
            claims=("claim_no", "count"),
            loss_inr=("claim_value_inr", "sum"),
            packs=("qty_claimed", "sum"),
        ).sort_values("loss_inr", ascending=False)
        if claim_view.empty:
            st.info("No claims match the selected filters. Broaden the filters to restore the analysis.")
        else:
            st.bar_chart(
                claim_view.head(12).set_index("sku_code")["loss_inr"],
                height=340,
                y_label="Loss (INR)",
                x_label="SKU",
                color="#d64545",
            )
            st.dataframe(
                claim_view.rename(columns={"sku_code": "SKU", "claims": "Claim count", "loss_inr": "Loss (INR)", "packs": "Packs claimed"}).style.format({"Loss (INR)": "₹{:,.0f}", "Packs claimed": "{:,.0f}"}),
                width="stretch",
            )
        top_claim_loss = claim_view.iloc[0]["loss_inr"] if not claim_view.empty else 0
        selected_label = ", ".join(selected_claim_types).lower() if selected_claim_types else "no claim types"
        business_callout(
            "Focus claims recovery on the largest product-level loss.",
            f"For {selected_label}, the filtered view contains {filtered_claim_count:,} claims and {inr(total_filtered_loss)} of exposure; the leading product contributes {inr(top_claim_loss)}.",
        )

    with field_signals:
        st.subheader("Field and stakeholder voice notes")
        st.caption("Searches the supplied transcriptions and links each result to its original recording.")
        with st.expander("About this voice-note collection"):
            st.markdown(data["voice_notes_readme"])
        voice_query = st.text_input("Search transcriptions", placeholder="Try: forecast, Amoxclave, stock, expiry, allocation")
        matching_notes = query_voice_notes(data, voice_query, limit=len(data["voice_notes"]))
        st.write(f"Showing {len(matching_notes):,} of {len(data['voice_notes']):,} indexed transcriptions.")
        business_callout(
            "Turn field language into an operational follow-up.",
            "Searchable English transcripts make stock-outs, allocation friction, claim delays, and ageing signals easier to validate and assign.",
        )
        for note in matching_notes.itertuples():
            with st.expander(note.filename):
                st.caption(f"Language: {note.language} · Translation: {note.translation_status}")
                st.write(note.english_transcript)
                if note.available:
                    audio_path = Path(note.audio_path)
                    st.download_button(
                        "Download original recording",
                        data=audio_path.read_bytes(),
                        file_name=audio_path.name,
                        mime="audio/mp4" if audio_path.suffix.lower() == ".m4a" else "audio/ogg",
                        key=f"download-{audio_path.name}",
                    )
                else:
                    st.warning("The transcription is available, but the matching audio file is missing.")

    with ai_decision_brief:
        render_ai_copilot(data)


if __name__ == "__main__":
    main()
