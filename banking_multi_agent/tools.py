"""Domain-isolated, session-authorized banking tools for Agents 1-5.

Each specialist agent receives ONLY the tools for its own domain.
No write/payment/trade execution is permitted without explicit authentication
and confirmation, and credit card sensitive credentials are never returned.
"""

import json
from datetime import date
from langchain_core.tools import tool

from banking_multi_agent.data import get_authorized_customer_data


def _require_section(customer_id: str, section: str) -> tuple[dict | None, dict | None]:
    """Fetch profile and one authorized domain section for customer_id."""
    record = get_authorized_customer_data(customer_id)
    if record is None:
        return None, None
    return record["profile"], record.get(section)


def _unauthorized_json(customer_id: str) -> str:
    return json.dumps({"error": f"Unauthorized or unknown customer session: {customer_id}"})


# ---------------------------------------------------------------------------
# Agent 1: Savings Account Manager Tools
# ---------------------------------------------------------------------------
@tool
def get_savings_account_summary(customer_id: str) -> str:
    """Retrieve authorized savings account details, balances, monthly cashflow, and alerts."""
    profile, savings = _require_section(customer_id, "savings")
    if savings is None:
        return _unauthorized_json(customer_id)
    net_monthly_surplus = savings["monthly_income_credits"] - savings["monthly_expenditure_debits"]
    payload = {
        "customer_id": profile["customer_id"],
        "currency": profile["currency"],
        "data_as_of": profile["data_as_of"],
        "account_number_masked": savings["account_number_masked"],
        "account_type": savings["account_type"],
        "status": savings["status"],
        "current_balance": savings["current_balance"],
        "available_balance": savings["available_balance"],
        "hold_amount": savings["hold_amount"],
        "hold_reason": savings["hold_reason"],
        "monthly_income_credits": savings["monthly_income_credits"],
        "monthly_expenditure_debits": savings["monthly_expenditure_debits"],
        "monthly_net_surplus": net_monthly_surplus,
        "alerts": savings["alerts"],
    }
    return json.dumps(payload, indent=2)


@tool
def get_savings_transactions(customer_id: str) -> str:
    """Retrieve recent authorized credit and debit transactions for the savings account."""
    profile, savings = _require_section(customer_id, "savings")
    if savings is None:
        return _unauthorized_json(customer_id)
    return json.dumps({
        "customer_id": profile["customer_id"],
        "currency": profile["currency"],
        "data_as_of": profile["data_as_of"],
        "account_number_masked": savings["account_number_masked"],
        "recent_transactions": savings["recent_transactions"],
    }, indent=2)


# ---------------------------------------------------------------------------
# Agent 2: Investment Account Manager Tools
# ---------------------------------------------------------------------------
@tool
def get_investment_portfolio_summary(customer_id: str) -> str:
    """Retrieve authorized investment holdings, actual vs estimated valuations, and allocation."""
    profile, inv = _require_section(customer_id, "investments")
    if inv is None:
        return _unauthorized_json(customer_id)

    total_invested = sum(h["invested_value"] for h in inv["holdings"])
    total_current = sum(h["current_value"] for h in inv["holdings"])
    actual_total = sum(h["current_value"] for h in inv["holdings"] if h["valuation_type"] == "Actual")
    estimated_total = sum(h["current_value"] for h in inv["holdings"] if h["valuation_type"] == "Estimated")

    allocation = []
    for h in inv["holdings"]:
        pct = round((h["current_value"] / total_current) * 100, 2) if total_current else 0.0
        allocation.append({
            "name": h["name"],
            "asset_class": h["asset_class"],
            "current_value": h["current_value"],
            "invested_value": h["invested_value"],
            "allocation_pct": pct,
            "valuation_type": h["valuation_type"],
            "annual_yield_pct": h["annual_yield_pct"],
        })

    return json.dumps({
        "customer_id": profile["customer_id"],
        "currency": profile["currency"],
        "data_as_of": profile["data_as_of"],
        "account_id_masked": inv["account_id_masked"],
        "scope_note": inv["note"],
        "total_invested_value": total_invested,
        "total_current_value": total_current,
        "actual_valued_amount": actual_total,
        "estimated_valued_amount": estimated_total,
        "overall_gain": total_current - total_invested,
        "existing_loans": inv.get("existing_loans", 0.0),
        "holdings": allocation,
        "recent_transactions": inv["recent_transactions"],
    }, indent=2)


# ---------------------------------------------------------------------------
# Agent 3: Financial Goal Manager Tools
# ---------------------------------------------------------------------------
@tool
def get_financial_goals_progress(customer_id: str) -> str:
    """Retrieve customer financial goals, target dates, completion %, gaps, and required monthly savings."""
    profile, goals = _require_section(customer_id, "goals")
    if goals is None:
        return _unauthorized_json(customer_id)

    today = date(2026, 12, 12)
    enriched = []
    for g in goals:
        target_dt = date.fromisoformat(g["target_date"])
        months_left = max(1, (target_dt.year - today.year) * 12 + (target_dt.month - today.month))
        gap = max(0.0, g["target_amount"] - g["current_allocated_amount"])
        pct = round((g["current_allocated_amount"] / g["target_amount"]) * 100, 2) if g["target_amount"] else 0.0
        # Simple linear monthly estimate (no guaranteed return assumption)
        simple_monthly_needed = round(gap / months_left, 2)
        enriched.append({
            "goal_id": g["goal_id"],
            "name": g["name"],
            "category": g["category"],
            "target_amount": g["target_amount"],
            "current_allocated_amount": g["current_allocated_amount"],
            "completion_pct": pct,
            "funding_gap": gap,
            "target_date": g["target_date"],
            "months_remaining": months_left,
            "estimated_monthly_savings_linear": simple_monthly_needed,
            "assumed_annual_return_pct_reference": g["assumed_annual_return_pct"],
            "linked_source": g["linked_source"],
            "assumption_note": "Linear estimate assumes 0% future growth for conservative baseline; actual outcome depends on market returns and contributions.",
        })

    return json.dumps({
        "customer_id": profile["customer_id"],
        "currency": profile["currency"],
        "data_as_of": profile["data_as_of"],
        "goals": enriched,
    }, indent=2)


# ---------------------------------------------------------------------------
# Agent 4: Mutual Fund Specialist Tools
# ---------------------------------------------------------------------------
@tool
def get_mutual_fund_portfolio(customer_id: str) -> str:
    """Retrieve mutual fund holdings, valuations, SIP commitments, asset-class, cap, and sector exposure."""
    profile, mf = _require_section(customer_id, "mutual_funds")
    if mf is None:
        return _unauthorized_json(customer_id)

    holdings = mf["holdings"]
    total_invested = sum(h["invested_value"] for h in holdings)
    total_current = sum(h["current_value"] for h in holdings)
    total_sip = mf.get("total_monthly_sip_override", sum(h["sip_monthly"] for h in holdings))

    equity_val = sum(h["current_value"] for h in holdings if h["category"].startswith("Equity"))
    debt_val = sum(h["current_value"] for h in holdings if h["category"].startswith("Debt"))
    hybrid_val = sum(h["current_value"] for h in holdings if h["category"].startswith("Hybrid"))

    # Weighted market-cap across equity funds
    cap_totals = {"Large": 0.0, "Mid": 0.0, "Small": 0.0}
    for h in holdings:
        if h["category"].startswith("Equity"):
            for cap_name in cap_totals:
                cap_totals[cap_name] += h["current_value"] * (h["market_cap_split"].get(cap_name, 0) / 100.0)

    cap_pct = {
        k: round((v / equity_val) * 100, 1) if equity_val else 0.0
        for k, v in cap_totals.items()
    }

    fund_rows = []
    for h in holdings:
        weight = round((h["current_value"] / total_current) * 100, 2) if total_current else 0.0
        fund_rows.append({
            "fund_name": h["fund_name"],
            "category": h["category"],
            "invested_value": h["invested_value"],
            "current_value": h["current_value"],
            "portfolio_weight_pct": weight,
            "sip_monthly": h["sip_monthly"],
            "historical_1y_return_pct": h["historical_1y_return_pct"],
            "historical_3y_cagr_pct": h["historical_3y_cagr_pct"],
            "top_sectors": h["top_sectors"],
        })

    return json.dumps({
        "customer_id": profile["customer_id"],
        "currency": profile["currency"],
        "data_as_of": profile["data_as_of"],
        "folio_group_id": mf["folio_group_id"],
        "total_invested_value": total_invested,
        "total_current_value": total_current,
        "unrealized_gain": total_current - total_invested,
        "total_monthly_sip": total_sip,
        "asset_class_exposure": {
            "equity_value": equity_val,
            "equity_pct": round((equity_val / total_current) * 100, 1) if total_current else 0.0,
            "debt_value": debt_val,
            "debt_pct": round((debt_val / total_current) * 100, 1) if total_current else 0.0,
            "hybrid_value": hybrid_val,
            "hybrid_pct": round((hybrid_val / total_current) * 100, 1) if total_current else 0.0,
        },
        "equity_market_cap_exposure_pct": cap_pct,
        "funds": fund_rows,
        "overlap_and_concentration_notes": mf["overlap_analysis"],
        "disclaimer": "Historical returns are past performance only and do not guarantee future returns.",
    }, indent=2)


# ---------------------------------------------------------------------------
# Agent 5: Credit Card Manager Tools
# ---------------------------------------------------------------------------
@tool
def get_credit_card_summary(customer_id: str) -> str:
    """Retrieve masked credit card details, limits, outstanding balance, utilization, billing dates, spending, and rewards."""
    profile, cc = _require_section(customer_id, "credit_cards")
    if cc is None:
        return _unauthorized_json(customer_id)

    cards_out = []
    for c in cc["cards"]:
        util_pct = round((c["outstanding_balance"] / c["credit_limit"]) * 100, 1) if c["credit_limit"] else 0.0
        cards_out.append({
            "card_label": c["card_label"],
            "card_number_masked": c["card_number_masked"],
            "credit_limit": c["credit_limit"],
            "available_credit": c["available_credit"],
            "outstanding_balance": c["outstanding_balance"],
            "credit_utilization_pct": util_pct,
            "minimum_due": c["minimum_due"],
            "statement_date": c["statement_date"],
            "payment_due_date": c["payment_due_date"],
            "rewards_points": c["rewards_points"],
            "rewards_value_inr": c["rewards_value_inr"],
            "monthly_spending_by_category": c["monthly_spending_by_category"],
            "payment_history": c["payment_history"],
            "alerts": c["alerts"],
        })

    return json.dumps({
        "customer_id": profile["customer_id"],
        "currency": profile["currency"],
        "data_as_of": profile["data_as_of"],
        "cards": cards_out,
    }, indent=2)


AGENT_TOOLS = {
    "savings": [get_savings_account_summary, get_savings_transactions],
    "investment": [get_investment_portfolio_summary],
    "goal": [get_financial_goals_progress],
    "mutual_fund": [get_mutual_fund_portfolio],
    "credit_card": [get_credit_card_summary],
}
