"""Authorized mock banking data for the Personal Financial Management System.

All figures are in INR and separated cleanly by domain so each specialist
agent sees only its own authorized records. Mutual funds are held in separate
demat/folio records (Agent 4) and are NOT duplicated inside Agent 2's direct
investment holdings, while Agent 2 notes this separation explicitly so the
Master Agent avoids double-counting when computing net worth.
"""

from copy import deepcopy
from datetime import date
import re
import threading

AUTHORIZED_CUSTOMERS = {
    "CUST-1001": {
        "profile": {
            "customer_id": "CUST-1001",
            "name": "Aarav Sharma",
            "tier": "Premier Banking",
            "city": "Bengaluru",
            "currency": "INR",
            "kyc_verified": True,
            "data_as_of": "2026-12-12 16:00 IST",
        },
        "savings": {
            "account_number_masked": "XXXX-XXXX-4821",
            "account_type": "Premier Savings Account",
            "status": "Active",
            "current_balance": 485000.0,
            "available_balance": 470000.0,
            "hold_amount": 15000.0,
            "hold_reason": "Pending merchant pre-authorization",
            "monthly_income_credits": 215000.0,
            "monthly_expenditure_debits": 118500.0,
            "recent_transactions": [
                {"date": "2026-12-01", "type": "CREDIT", "amount": 215000.0, "description": "Salary Credit - TechCorp India"},
                {"date": "2026-12-03", "type": "DEBIT", "amount": 42000.0, "description": "Home Rent Transfer - UPI"},
                {"date": "2026-12-05", "type": "DEBIT", "amount": 35000.0, "description": "Mutual Fund SIP Auto-Debit"},
                {"date": "2026-12-08", "type": "DEBIT", "amount": 18500.0, "description": "Credit Card Auto-Pay"},
                {"date": "2026-12-10", "type": "DEBIT", "amount": 23000.0, "description": "Unusual International POS - Electronics"},
            ],
            "alerts": [
                "Flagged transaction: INR 23,000 international POS debit on 2026-12-10 differs from usual domestic spending pattern.",
                "INR 15,000 temporary hold reduces available balance from INR 4,85,000 to INR 4,70,000.",
            ],
        },
        "investments": {
            "account_id_masked": "INV-XXXX-7710",
            "note": "Direct investments only (excludes Mutual Fund folios managed separately under Mutual Fund Portfolio).",
            "holdings": [
                {
                    "name": "HDFC Bank Fixed Deposit (5-Yr Tax Saver)",
                    "asset_class": "Fixed Income",
                    "invested_value": 500000.0,
                    "current_value": 542000.0,
                    "valuation_type": "Actual",
                    "annual_yield_pct": 7.1,
                },
                {
                    "name": "Sovereign Gold Bond (2024 Series)",
                    "asset_class": "Gold",
                    "invested_value": 200000.0,
                    "current_value": 248000.0,
                    "valuation_type": "Actual",
                    "annual_yield_pct": 11.4,
                },
                {
                    "name": "Direct Indian Equities Basket (8 Large-Cap Stocks)",
                    "asset_class": "Direct Equity",
                    "invested_value": 450000.0,
                    "current_value": 525000.0,
                    "valuation_type": "Actual",
                    "annual_yield_pct": 14.2,
                },
                {
                    "name": "Employee Provident Fund (EPF - Self Reported Sync)",
                    "asset_class": "Retirement Debt",
                    "invested_value": 610000.0,
                    "current_value": 645000.0,
                    "valuation_type": "Estimated",
                    "annual_yield_pct": 8.25,
                },
            ],
            "recent_transactions": [
                {"date": "2026-11-20", "action": "BUY", "instrument": "Direct Indian Equities Basket", "amount": 50000.0},
                {"date": "2026-10-15", "action": "INTEREST_CREDIT", "instrument": "HDFC Bank Fixed Deposit", "amount": 9500.0},
            ],
        },
        "goals": [
            {
                "goal_id": "G-01",
                "name": "Emergency Fund (6 Months Expenses)",
                "category": "Emergency Fund",
                "target_amount": 600000.0,
                "target_date": "2027-06-30",
                "current_allocated_amount": 470000.0,
                "linked_source": "Savings Available Balance",
                "assumed_annual_return_pct": 4.0,
            },
            {
                "goal_id": "G-02",
                "name": "Home Down Payment",
                "category": "Home Purchase",
                "target_amount": 3500000.0,
                "target_date": "2029-12-31",
                "current_allocated_amount": 1650000.0,
                "linked_source": "Direct Investments + Hybrid/Flexi-Cap MFs",
                "assumed_annual_return_pct": 10.0,
            },
            {
                "goal_id": "G-03",
                "name": "Retirement Corpus",
                "category": "Retirement",
                "target_amount": 25000000.0,
                "target_date": "2046-12-31",
                "current_allocated_amount": 1825000.0,
                "linked_source": "EPF + Equity Mutual Funds",
                "assumed_annual_return_pct": 11.5,
            },
        ],
        "mutual_funds": {
            "folio_group_id": "MF-FOLIO-9034",
            "holdings": [
                {
                    "fund_name": "Nifty 50 Index Direct Growth",
                    "category": "Equity - Large Cap",
                    "invested_value": 420000.0,
                    "current_value": 518000.0,
                    "sip_monthly": 12000.0,
                    "market_cap_split": {"Large": 100, "Mid": 0, "Small": 0},
                    "top_sectors": {"Financial Services": 34, "IT": 14, "Oil & Gas": 11},
                    "historical_1y_return_pct": 14.8,
                    "historical_3y_cagr_pct": 15.2,
                },
                {
                    "fund_name": "Parag Parikh Flexi Cap Direct Growth",
                    "category": "Equity - Flexi Cap",
                    "invested_value": 360000.0,
                    "current_value": 445000.0,
                    "sip_monthly": 10000.0,
                    "market_cap_split": {"Large": 72, "Mid": 18, "Small": 10},
                    "top_sectors": {"Financial Services": 28, "Technology": 22, "Consumer": 15},
                    "historical_1y_return_pct": 16.4,
                    "historical_3y_cagr_pct": 17.9,
                },
                {
                    "fund_name": "HDFC Mid-Cap Opportunities Direct Growth",
                    "category": "Equity - Mid Cap",
                    "invested_value": 240000.0,
                    "current_value": 302000.0,
                    "sip_monthly": 8000.0,
                    "market_cap_split": {"Large": 12, "Mid": 70, "Small": 18},
                    "top_sectors": {"Financial Services": 21, "Healthcare": 16, "Capital Goods": 18},
                    "historical_1y_return_pct": 19.1,
                    "historical_3y_cagr_pct": 21.3,
                },
                {
                    "fund_name": "ICICI Prudential Corporate Bond Direct Growth",
                    "category": "Debt - Corporate Bond",
                    "invested_value": 210000.0,
                    "current_value": 235000.0,
                    "sip_monthly": 5000.0,
                    "market_cap_split": {"Large": 0, "Mid": 0, "Small": 0},
                    "top_sectors": {"AAA PSU & Corporate Bonds": 100},
                    "historical_1y_return_pct": 7.4,
                    "historical_3y_cagr_pct": 7.1,
                },
            ],
            "overlap_analysis": [
                "Nifty 50 Index and Parag Parikh Flexi Cap share ~38% portfolio overlap in large-cap Financial Services and IT stocks.",
                "Financial Services accounts for ~26% of overall mutual fund portfolio exposure (moderate sector concentration).",
            ],
        },
        "credit_cards": {
            "cards": [
                {
                    "card_label": "Apex Rewards Platinum",
                    "card_number_masked": "XXXX-XXXX-XXXX-8834",
                    "credit_limit": 300000.0,
                    "available_credit": 192000.0,
                    "outstanding_balance": 108000.0,
                    "minimum_due": 5400.0,
                    "statement_date": "2026-12-05",
                    "payment_due_date": "2026-12-22",
                    "rewards_points": 18450,
                    "rewards_value_inr": 4612.5,
                    "monthly_spending_by_category": {
                        "Travel & Flights": 46000.0,
                        "Dining & Groceries": 24500.0,
                        "Utilities & Bills": 14500.0,
                        "Online Shopping": 23000.0,
                    },
                    "payment_history": [
                        {"month": "2026-11", "billed": 62000.0, "paid": 62000.0, "status": "Paid in Full on Time"},
                        {"month": "2026-10", "billed": 54500.0, "paid": 54500.0, "status": "Paid in Full on Time"},
                    ],
                    "alerts": [
                        "Credit utilization is 36.0% (above the recommended 30% threshold).",
                        "Payment due on 2026-12-22: INR 1,08,000 total due (INR 5,400 minimum due).",
                    ],
                }
            ]
        },
    }
}


_SESSION_LOCK = threading.Lock()
SESSION_CUSTOMERS: dict[str, dict] = {}


def parse_inr_amount(raw: str | float | int | None, default: float = 0.0) -> float:
    """Parse INR inputs like '500000', '₹2,00,000', '2 Crore', or '15 Lakh'."""
    if raw is None:
        return default
    if isinstance(raw, (int, float)):
        return float(raw)
    text = str(raw).strip().lower()
    if not text:
        return default
    cleaned = text.replace("₹", "").replace("inr", "").replace("rs.", "").replace("rs", "").replace(",", "").strip()
    multiplier = 1.0
    if "crore" in cleaned or "cr" in cleaned:
        multiplier = 10_000_000.0
        cleaned = re.sub(r"\b(crores?|cr)\b", "", cleaned).strip()
    elif "lakh" in cleaned or "lac" in cleaned:
        multiplier = 100_000.0
        cleaned = re.sub(r"\b(lakhs?|lacs?)\b", "", cleaned).strip()
    match = re.search(r"[-+]?\d*\.?\d+", cleaned)
    if not match:
        return default
    return max(0.0, float(match.group()) * multiplier)


def parse_target_date(raw: str | None, horizon: str = "Long term (7+ years)") -> str:
    """Normalize target date from ISO string, year, or relative years (e.g., '10 years')."""
    base = date(2026, 12, 12)
    text = (raw or "").strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    if re.fullmatch(r"\d{4}", text):
        return f"{text}-12-31"
    years_match = re.search(r"(\d+)\s*(?:yr|yrs|year|years)", text.lower())
    if years_match:
        years = max(1, int(years_match.group(1)))
        return f"{base.year + years}-12-31"
    if "Short" in horizon:
        return f"{base.year + 2}-12-31"
    if "Medium" in horizon:
        return f"{base.year + 5}-12-31"
    return f"{base.year + 10}-12-31"


def parse_mutual_fund_lines(raw_text: str | None, fallback_sip: float) -> list[dict]:
    """Parse 'Fund Name | Monthly SIP | Current Value' lines into structured MF holdings."""
    lines = [ln.strip() for ln in (raw_text or "").splitlines() if ln.strip()]
    holdings = []
    for idx, line in enumerate(lines, start=1):
        parts = [p.strip() for p in line.split("|")]
        fund_name = parts[0] if parts and parts[0] else f"Mutual Fund Holding {idx}"
        sip_val = parse_inr_amount(parts[1], 0.0) if len(parts) > 1 else 0.0
        curr_val = parse_inr_amount(parts[2], 0.0) if len(parts) > 2 else (
            parse_inr_amount(parts[1], 0.0) if len(parts) == 2 else 0.0
        )
        lower_name = fund_name.lower()
        if any(k in lower_name for k in ("debt", "bond", "liquid", "gilt")):
            category = "Debt - Fund"
            cap_split = {"Large": 0, "Mid": 0, "Small": 0}
        elif "hybrid" in lower_name or "balanced" in lower_name:
            category = "Hybrid - Balanced"
            cap_split = {"Large": 65, "Mid": 25, "Small": 10}
        elif "mid" in lower_name:
            category = "Equity - Mid Cap"
            cap_split = {"Large": 15, "Mid": 70, "Small": 15}
        elif "small" in lower_name:
            category = "Equity - Small Cap"
            cap_split = {"Large": 5, "Mid": 25, "Small": 70}
        else:
            category = "Equity - Diversified / Flexi Cap"
            cap_split = {"Large": 70, "Mid": 20, "Small": 10}
        holdings.append({
            "fund_name": fund_name,
            "category": category,
            "invested_value": curr_val,
            "current_value": curr_val,
            "sip_monthly": sip_val,
            "market_cap_split": cap_split,
            "top_sectors": {"Customer Reported Allocation": 100},
            "historical_1y_return_pct": 0.0,
            "historical_3y_cagr_pct": 0.0,
        })
    if not holdings and fallback_sip > 0:
        holdings.append({
            "fund_name": "Customer Active SIP Portfolio (Fund names not itemized)",
            "category": "Equity - Diversified / Flexi Cap",
            "invested_value": 0.0,
            "current_value": 0.0,
            "sip_monthly": fallback_sip,
            "market_cap_split": {"Large": 70, "Mid": 20, "Small": 10},
            "top_sectors": {"Customer Reported SIP": 100},
            "historical_1y_return_pct": 0.0,
            "historical_3y_cagr_pct": 0.0,
        })
    return holdings


def register_custom_profile(form_data: dict, session_id: str = "CUSTOM-PROFILE") -> str:
    """Build and store an authorized customer record from the Customer Financial Profile form."""
    savings_bal = parse_inr_amount(form_data.get("savings_balance"))
    monthly_income = parse_inr_amount(form_data.get("monthly_income"))
    other_assets = parse_inr_amount(form_data.get("other_assets"))
    existing_loans = parse_inr_amount(form_data.get("existing_loans"))

    goal_category = form_data.get("goal_category") or "Retirement planning"
    target_amount = parse_inr_amount(form_data.get("target_amount"))
    horizon = form_data.get("investment_horizon") or "Long term (7+ years)"
    risk_appetite = form_data.get("risk_appetite") or "Moderate"
    target_date_str = parse_target_date(form_data.get("target_date"), horizon=horizon)

    total_sip_input = parse_inr_amount(form_data.get("total_monthly_sip"))
    mf_holdings = parse_mutual_fund_lines(form_data.get("mutual_fund_details"), total_sip_input)
    mf_current_total = sum(h["current_value"] for h in mf_holdings)
    parsed_sip_total = sum(h["sip_monthly"] for h in mf_holdings)
    effective_sip = total_sip_input if total_sip_input > 0 else parsed_sip_total

    num_cards = int(parse_inr_amount(form_data.get("num_credit_cards"), 0))
    credit_limit = parse_inr_amount(form_data.get("credit_limit"))
    card_outstanding = parse_inr_amount(form_data.get("card_outstanding"))
    available_credit = max(0.0, credit_limit - card_outstanding)

    exp_household = parse_inr_amount(form_data.get("exp_household"))
    exp_emi = parse_inr_amount(form_data.get("exp_emi"))
    exp_education = parse_inr_amount(form_data.get("exp_education"))
    exp_other = parse_inr_amount(form_data.get("exp_other"))
    itemized_sum = exp_household + exp_emi + exp_education + exp_other
    exp_total_override = parse_inr_amount(form_data.get("exp_total"))
    monthly_expenses = exp_total_override if exp_total_override > 0 else itemized_sum

    monthly_surplus = monthly_income - monthly_expenses
    total_allocated_towards_goal = savings_bal + other_assets + mf_current_total

    util_pct = round((card_outstanding / credit_limit) * 100, 1) if credit_limit > 0 else 0.0
    cc_alerts = []
    if credit_limit > 0 and util_pct > 30.0:
        cc_alerts.append(f"Credit utilization is {util_pct}% (above recommended 30% threshold).")
    if existing_loans > 0:
        cc_alerts.append(f"Existing non-card loans reported: INR {existing_loans:,.0f}.")

    sav_alerts = []
    if monthly_income > 0 and monthly_expenses > monthly_income:
        sav_alerts.append("Monthly expenses exceed reported monthly income (negative cashflow).")
    elif monthly_income > 0 and monthly_surplus < effective_sip:
        sav_alerts.append(
            f"Monthly surplus (INR {monthly_surplus:,.0f}) is below total monthly SIP (INR {effective_sip:,.0f})."
        )

    overlap_notes = []
    if len(mf_holdings) >= 2:
        overlap_notes.append(
            f"{len(mf_holdings)} mutual fund holdings reported; verify sector/large-cap overlap across equity schemes."
        )
    elif len(mf_holdings) == 0:
        overlap_notes.append("No existing mutual fund holdings reported.")

    assumed_return = {"Conservative": 7.0, "Moderate": 10.5, "Aggressive": 13.0}.get(risk_appetite, 10.0)

    record = {
        "profile": {
            "customer_id": session_id,
            "name": "Customer Input Profile",
            "tier": f"{risk_appetite} | {horizon}",
            "city": "Self-Reported",
            "currency": "INR",
            "kyc_verified": True,
            "data_as_of": "2026-12-12 (Customer Submitted)",
            "risk_appetite": risk_appetite,
            "investment_horizon": horizon,
            "existing_loans": existing_loans,
            "monthly_expenses_breakdown": {
                "household": exp_household,
                "emi_loans": exp_emi,
                "education": exp_education,
                "other": exp_other,
                "total": monthly_expenses,
            },
        },
        "savings": {
            "account_number_masked": "CUSTOMER-INPUT",
            "account_type": "Customer-Reported Savings & Cashflow",
            "status": "Active",
            "current_balance": savings_bal,
            "available_balance": savings_bal,
            "hold_amount": 0.0,
            "hold_reason": "None reported",
            "monthly_income_credits": monthly_income,
            "monthly_expenditure_debits": monthly_expenses,
            "recent_transactions": [
                {"date": "Monthly", "type": "INCOME", "amount": monthly_income, "description": "Reported Monthly Income"},
                {"date": "Monthly", "type": "EXPENSE_HOUSEHOLD", "amount": exp_household, "description": "Household Expenses"},
                {"date": "Monthly", "type": "EXPENSE_EMI", "amount": exp_emi, "description": "EMI / Loan Payments"},
                {"date": "Monthly", "type": "EXPENSE_EDUCATION", "amount": exp_education, "description": "Education Expenses"},
                {"date": "Monthly", "type": "EXPENSE_OTHER", "amount": exp_other, "description": "Other Monthly Expenses"},
            ],
            "alerts": sav_alerts,
        },
        "investments": {
            "account_id_masked": "OTHER-ASSETS-INPUT",
            "note": (
                "Customer-reported Other Assets (excludes Mutual Funds reported under Agent 4). "
                f"Existing non-card loans: INR {existing_loans:,.0f}."
            ),
            "existing_loans": existing_loans,
            "holdings": (
                [
                    {
                        "name": "Customer-Reported Other Assets",
                        "asset_class": "Other Assets",
                        "invested_value": other_assets,
                        "current_value": other_assets,
                        "valuation_type": "Estimated",
                        "annual_yield_pct": 0.0,
                    }
                ]
                if other_assets > 0
                else []
            ),
            "recent_transactions": [],
        },
        "goals": [
            {
                "goal_id": "G-CUSTOM-01",
                "name": goal_category,
                "category": goal_category,
                "target_amount": target_amount,
                "target_date": target_date_str,
                "current_allocated_amount": total_allocated_towards_goal,
                "linked_source": f"Savings + Other Assets + Mutual Funds ({risk_appetite}, {horizon})",
                "assumed_annual_return_pct": assumed_return,
            }
        ],
        "mutual_funds": {
            "folio_group_id": "MF-CUSTOMER-INPUT",
            "total_monthly_sip_override": effective_sip,
            "holdings": mf_holdings,
            "overlap_analysis": overlap_notes,
        },
        "credit_cards": {
            "cards": [
                {
                    "card_label": f"Customer Credit Cards ({num_cards} card(s))",
                    "card_number_masked": "XXXX-CUSTOMER-CARDS",
                    "credit_limit": credit_limit,
                    "available_credit": available_credit,
                    "outstanding_balance": card_outstanding,
                    "minimum_due": round(card_outstanding * 0.05, 2),
                    "statement_date": "Current Cycle",
                    "payment_due_date": "Upcoming Cycle",
                    "rewards_points": 0,
                    "rewards_value_inr": 0.0,
                    "monthly_spending_by_category": {},
                    "payment_history": [],
                    "alerts": cc_alerts,
                }
            ]
        },
    }

    with _SESSION_LOCK:
        SESSION_CUSTOMERS[session_id] = record
    return session_id


def get_authorized_customer_data(customer_id: str) -> dict | None:
    """Return a deep copy of authorized customer records, or None if unauthorized."""
    with _SESSION_LOCK:
        session_record = SESSION_CUSTOMERS.get(customer_id)
    if session_record is not None:
        return deepcopy(session_record)
    record = AUTHORIZED_CUSTOMERS.get(customer_id)
    return deepcopy(record) if record is not None else None
