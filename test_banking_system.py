"""Verification checks for the Banking Multi-Agent System."""

import json
import sys

from banking_multi_agent.data import register_custom_profile
from banking_multi_agent.graph import build_banking_graph, compute_verified_dashboard_metrics, run_banking_query
from banking_multi_agent.tools import (
    get_credit_card_summary,
    get_financial_goals_progress,
    get_investment_portfolio_summary,
    get_mutual_fund_portfolio,
    get_savings_account_summary,
    get_savings_transactions,
)


def verify_tools_and_security():
    sav = json.loads(get_savings_account_summary.invoke({"customer_id": "CUST-1001"}))
    assert sav["current_balance"] == 485000.0
    assert sav["available_balance"] == 470000.0

    tx = json.loads(get_savings_transactions.invoke({"customer_id": "CUST-1001"}))
    assert len(tx["recent_transactions"]) == 5

    inv = json.loads(get_investment_portfolio_summary.invoke({"customer_id": "CUST-1001"}))
    assert inv["total_current_value"] == 1960000.0
    assert inv["actual_valued_amount"] == 1315000.0
    assert inv["estimated_valued_amount"] == 645000.0

    goals = json.loads(get_financial_goals_progress.invoke({"customer_id": "CUST-1001"}))
    assert len(goals["goals"]) == 3

    mf = json.loads(get_mutual_fund_portfolio.invoke({"customer_id": "CUST-1001"}))
    assert mf["total_invested_value"] == 1230000.0
    assert mf["total_current_value"] == 1500000.0
    assert mf["total_monthly_sip"] == 35000.0
    assert len(mf["funds"]) == 4

    cc = json.loads(get_credit_card_summary.invoke({"customer_id": "CUST-1001"}))
    card = cc["cards"][0]
    assert card["card_number_masked"].startswith("XXXX-")
    assert card["outstanding_balance"] == 108000.0
    assert card["credit_utilization_pct"] == 36.0
    cc_text = json.dumps(cc).lower()
    assert "cvv" not in cc_text
    assert '"pin"' not in cc_text
    assert "card_pin" not in cc_text

    unauth = json.loads(get_savings_account_summary.invoke({"customer_id": "CUST-9999"}))
    assert "error" in unauth


def verify_dashboard_math():
    all_five = ["savings", "investment", "goal", "mutual_fund", "credit_card"]
    metrics = compute_verified_dashboard_metrics("CUST-1001", all_five)
    assert metrics["verified_assets_from_consulted_domains"] == 3945000.0
    assert metrics["verified_liabilities_from_consulted_domains"] == 108000.0
    assert metrics["estimated_net_financial_position"] == 3837000.0
    assert metrics["net_position_complete"] is True


def verify_custom_profile_flow():
    sid = register_custom_profile(
        {
            "savings_balance": "500000",
            "monthly_income": "150000",
            "other_assets": "1000000",
            "existing_loans": "500000",
            "goal_category": "Retirement planning",
            "target_amount": "2 Crore",
            "target_date": "10 years",
            "mutual_fund_details": "HDFC Flexi Cap | ₹5,000 | ₹2,00,000\nNifty 50 Index | ₹10,000 | ₹3,00,000",
            "total_monthly_sip": "25000",
            "num_credit_cards": "3",
            "credit_limit": "500000",
            "card_outstanding": "45000",
            "exp_household": "30000",
            "exp_emi": "15000",
            "exp_education": "5000",
            "exp_other": "10000",
            "exp_total": "",
            "risk_appetite": "Moderate",
            "investment_horizon": "Long term (7+ years)",
        },
        session_id="CUSTOM-TEST",
    )
    mf = json.loads(get_mutual_fund_portfolio.invoke({"customer_id": sid}))
    assert mf["total_current_value"] == 500000.0
    assert mf["total_monthly_sip"] == 25000.0

    goals = json.loads(get_financial_goals_progress.invoke({"customer_id": sid}))
    assert goals["goals"][0]["target_amount"] == 20_000_000.0
    assert goals["goals"][0]["target_date"] == "2036-12-31"

    metrics = compute_verified_dashboard_metrics(
        sid, ["savings", "investment", "goal", "mutual_fund", "credit_card"]
    )
    # Assets: 500k savings + 1000k other assets + 500k MF = 2,000,000
    # Liabilities: 500k loans + 45k card = 545,000 -> Net = 1,455,000
    assert metrics["verified_assets_from_consulted_domains"] == 2_000_000.0
    assert metrics["verified_liabilities_from_consulted_domains"] == 545_000.0
    assert metrics["estimated_net_financial_position"] == 1_455_000.0


def verify_graph_compile():
    compiled = build_banking_graph()
    nodes = set(compiled.get_graph().nodes.keys())
    expected = {
        "__start__",
        "master_plan",
        "agent_1_savings",
        "agent_2_investment",
        "agent_3_goal",
        "agent_4_mutual_fund",
        "agent_5_credit_card",
        "master_consolidate",
        "supervisor_review",
        "__end__",
    }
    assert expected.issubset(nodes), f"Missing nodes: {expected - nodes}"
    return compiled


if __name__ == "__main__":
    verify_tools_and_security()
    print("[OK] All 5 specialist domain tools & authorization/masking checks passed.")
    verify_dashboard_math()
    print("[OK] Net financial position & double-counting prevention checks passed.")
    verify_custom_profile_flow()
    print("[OK] Customer Financial Profile parsing & net-worth checks passed.")
    compiled_graph = verify_graph_compile()
    print("[OK] LangGraph compiled successfully.")

    if "--live" in sys.argv:
        print("[..] Running live Agent 4 (Mutual Fund Specialist) Router test...")
        res_mf = run_banking_query(
            "Analyze my mutual fund portfolio, SIP commitments, and overlapping exposures.",
            customer_id="CUST-1001",
            graph=compiled_graph,
        )
        print("Pattern:", res_mf["pattern"], "| Rounds:", res_mf["rounds"], "| Passed:", res_mf["passed"])
        for step in res_mf["audit_trace"]:
            print(" ", step)

        print("[..] Running live 5-Agent Orchestrator + Supervisor test...")
        res_all = run_banking_query(
            "Show me my overall financial position and tell me how I am doing against my financial goals.",
            customer_id="CUST-1001",
            graph=compiled_graph,
        )
        print("Pattern:", res_all["pattern"], "| Rounds:", res_all["rounds"], "| Passed:", res_all["passed"])
        for step in res_all["audit_trace"]:
            print(" ", step)
