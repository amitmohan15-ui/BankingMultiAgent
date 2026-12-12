"""Gradio Web Application: Banking Multi-Agent Personal Financial Management System.

Run:
    uv run banking_gradio_app.py
"""

import os
import socket

import gradio as gr
from dotenv import load_dotenv

from banking_multi_agent.data import register_custom_profile
from banking_multi_agent.graph import build_banking_graph, run_banking_query
from graph_view import IMAGE_FOLDER
from models import which_provider

load_dotenv()
if which_provider() == "none":
    print("No API key found. Please configure GROQ_API_KEY or DEEPSEEK_API_KEY in .env.")
    raise SystemExit(1)

graph = build_banking_graph()

GRAPH_IMAGE_PATH = os.path.join(IMAGE_FOLDER, "banking_multi_agent_graph.png")
if not (os.path.exists(GRAPH_IMAGE_PATH) and os.path.getsize(GRAPH_IMAGE_PATH) > 1000):
    try:
        png_bytes = graph.get_graph().draw_mermaid_png()
        if png_bytes and len(png_bytes) > 1000:
            with open(GRAPH_IMAGE_PATH, "wb") as handle:
                handle.write(png_bytes)
        else:
            GRAPH_IMAGE_PATH = None
    except Exception:
        GRAPH_IMAGE_PATH = None

CUSTOM_CSS = """
.profile-card {
    border: 1px solid #e5e7eb;
    border-radius: 14px;
    padding: 20px;
    background: #ffffff;
}
.profile-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
}
.profile-badge {
    background: #dcfce7;
    color: #166534;
    font-weight: 600;
    font-size: 13px;
    padding: 4px 12px;
    border-radius: 999px;
    white-space: nowrap;
}
.cta-btn button {
    background: #0a0f1c !important;
    color: #ffffff !important;
    border-radius: 999px !important;
    font-weight: 600 !important;
    padding: 12px 20px !important;
}
"""


def _fmt_inr(amount: float | None) -> str:
    if amount is None:
        return "Not Queried"
    return f"INR {amount:,.0f}"


def _format_dashboard_panel(metrics: dict, result: dict) -> str:
    if not metrics or "error" in metrics:
        return "No authorized dashboard metrics available."

    pattern = result.get("pattern", "").upper() or "N/A"
    rounds = result.get("rounds", 0)
    status = "PASSED" if result.get("passed") else f"COMPLETED ({rounds} round(s))"
    consulted = ", ".join(metrics.get("consulted_domains", []))

    lines = [
        f"### Customer Profile: {metrics.get('customer_name')} (`{metrics.get('customer_id')}` | {metrics.get('tier')})",
        f"- **Data As Of:** {metrics.get('data_as_of')} | **Coordination Pattern:** `{pattern}` | **Supervisor Status:** `{status}`",
        f"- **Consulted Domains:** `{consulted}`",
        "",
        "| Financial Metric | Verified Value |",
        "|---|---|",
        f"| Savings Balance | {_fmt_inr(metrics.get('savings_balance'))} |",
        f"| Monthly Credits / Debits | {_fmt_inr(metrics.get('monthly_credits'))} / {_fmt_inr(metrics.get('monthly_debits'))} |",
        f"| Direct Investment / Other Assets | {_fmt_inr(metrics.get('investment_portfolio_value'))} |",
        f"| Mutual Fund Exposure | {_fmt_inr(metrics.get('mutual_fund_exposure'))} |",
        f"| Monthly SIP Commitments | {_fmt_inr(metrics.get('monthly_sip_commitments'))} |",
        f"| Credit Card Outstanding | {_fmt_inr(metrics.get('credit_card_outstanding'))} |",
    ]

    if metrics.get("existing_loans"):
        lines.append(f"| Existing Loans | {_fmt_inr(metrics.get('existing_loans'))} |")

    lines.extend([
        f"| **Verified Assets (Consulted)** | **{_fmt_inr(metrics.get('verified_assets_from_consulted_domains'))}** |",
        f"| **Verified Liabilities (Consulted)** | **{_fmt_inr(metrics.get('verified_liabilities_from_consulted_domains'))}** |",
        f"| **Estimated Net Financial Position** | **{_fmt_inr(metrics.get('estimated_net_financial_position'))}** |",
    ])

    if "goals" in metrics:
        lines.append("")
        lines.append("**Financial Goals Progress:**")
        for g in metrics["goals"]:
            lines.append(
                f"- {g['name']}: **{g['completion_pct']}%** "
                f"({_fmt_inr(g['allocated'])} / {_fmt_inr(g['target'])}, target {g['target_date']})"
            )

    alerts = metrics.get("alerts", [])
    if alerts:
        lines.append("")
        lines.append("**Alerts & Reminders:**")
        for alert in alerts:
            lines.append(f"- {alert}")

    return "\n".join(lines)


def _format_trace(trace: list[str]) -> str:
    if not trace:
        return "No execution steps recorded."
    return "\n".join(f"- {step}" for step in trace)


def _format_specialist_reports(reports: list[dict]) -> str:
    if not reports:
        return "No specialist outputs yet."
    latest = {r["agent_key"]: r for r in reports}
    return "\n\n---\n\n".join(f"#### {r['title']}\n{r['content']}" for r in latest.values())


def submit_query(customer_id: str, request: str):
    if not request or not request.strip():
        return "Enter a banking request first.", "", "", ""

    result = run_banking_query(request=request.strip(), customer_id=customer_id, graph=graph)
    dashboard_md = _format_dashboard_panel(result.get("dashboard_metrics", {}), result)
    trace_md = _format_trace(result.get("audit_trace", []))
    specialists_md = _format_specialist_reports(result.get("reports", []))
    answer_md = result.get("final_response", "")
    return dashboard_md, answer_md, trace_md, specialists_md


def submit_customer_profile(
    savings_balance,
    monthly_income,
    other_assets,
    existing_loans,
    goal_category,
    target_amount,
    target_date,
    mutual_fund_details,
    total_monthly_sip,
    num_credit_cards,
    credit_limit,
    card_outstanding,
    exp_household,
    exp_emi,
    exp_education,
    exp_other,
    exp_total,
    risk_appetite,
    investment_horizon,
):
    session_id = register_custom_profile(
        {
            "savings_balance": savings_balance,
            "monthly_income": monthly_income,
            "other_assets": other_assets,
            "existing_loans": existing_loans,
            "goal_category": goal_category,
            "target_amount": target_amount,
            "target_date": target_date,
            "mutual_fund_details": mutual_fund_details,
            "total_monthly_sip": total_monthly_sip,
            "num_credit_cards": num_credit_cards,
            "credit_limit": credit_limit,
            "card_outstanding": card_outstanding,
            "exp_household": exp_household,
            "exp_emi": exp_emi,
            "exp_education": exp_education,
            "exp_other": exp_other,
            "exp_total": exp_total,
            "risk_appetite": risk_appetite,
            "investment_horizon": investment_horizon,
        }
    )

    plan_prompt = (
        f"Generate a personalized financial goal plan for '{goal_category}' "
        f"(target: {target_amount or 'as reported'}, target date: {target_date or 'based on horizon'}) "
        f"using my complete submitted financial profile: savings, monthly income and expenses, "
        f"other assets, existing loans, mutual fund holdings & SIPs, credit card details, "
        f"risk appetite ({risk_appetite}), and investment horizon ({investment_horizon}). "
        f"Coordinate with all five specialist agents."
    )
    result = run_banking_query(request=plan_prompt, customer_id=session_id, graph=graph)

    dashboard_md = _format_dashboard_panel(result.get("dashboard_metrics", {}), result)
    trace_md = _format_trace(result.get("audit_trace", []))
    specialists_md = _format_specialist_reports(result.get("reports", []))
    answer_md = result.get("final_response", "")
    status_md = (
        f"**Personalized Financial Goal Plan generated** for session `{session_id}`. "
        f"See the **Unified Customer Financial Dashboard** and **Master Banking Agent Response** above."
    )
    dropdown_update = gr.update(choices=["CUST-1001", session_id], value=session_id)
    return dropdown_update, dashboard_md, answer_md, trace_md, specialists_md, status_md


def load_sample_profile():
    return (
        "500000",
        "150000",
        "1000000",
        "500000",
        "Retirement planning",
        "2 Crore",
        "2038-12-31",
        "HDFC Flexi Cap | ₹10,000 | ₹3,50,000\nNifty 50 Index Direct | ₹15,000 | ₹4,50,000",
        "25000",
        "2",
        "500000",
        "45000",
        "35000",
        "18000",
        "8000",
        "9000",
        "70000",
        "Moderate",
        "Long term (7+ years)",
    )


def pick_free_port(start_port: int = 7874, max_tries: int = 20) -> int:
    for candidate in range(start_port, start_port + max_tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            if probe.connect_ex(("127.0.0.1", candidate)) != 0:
                return candidate
    raise RuntimeError(f"No free port found between {start_port} and {start_port + max_tries - 1}")


with gr.Blocks(title="Banking Multi-Agent Personal Financial Manager") as demo:
    gr.Markdown(
        "# Banking Multi-Agent Personal Financial Management System\n"
        "Master Banking Agent coordinating **5 specialized agents** (Savings, Investments, "
        "Financial Goals, Mutual Funds, Credit Cards) using **Router**, **Orchestrator (`Send` API)**, "
        "and **Supervisor Reflection** patterns.\n\n"
        f"Running on: **{which_provider()}**"
    )

    with gr.Row():
        with gr.Column(scale=1):
            customer_dropdown = gr.Dropdown(
                choices=["CUST-1001"],
                value="CUST-1001",
                label="Authorized Customer Session",
            )
            if GRAPH_IMAGE_PATH is not None:
                gr.Image(
                    value=GRAPH_IMAGE_PATH,
                    label="LangGraph Multi-Agent Architecture",
                    interactive=False,
                    height=360,
                )
            trace_box = gr.Markdown(label="Audit Trace & Agent Handoffs")

        with gr.Column(scale=2):
            request_box = gr.Textbox(
                label="Ask Your Personal Banking Manager",
                placeholder="e.g., Show me my overall financial position and tell me how I am doing against my financial goals.",
                lines=3,
            )
            gr.Examples(
                examples=[
                    "Show me my overall financial position and tell me how I am doing against my financial goals.",
                    "Analyze my mutual fund portfolio, market-cap and sector exposure, SIP commitments, and overlapping funds.",
                    "Show my savings account balance, monthly credits and debits, and any unusual transactions.",
                    "What is my credit card outstanding balance, credit utilization, due date, and rewards?",
                    "Give me a breakdown of my direct investments vs mutual funds and flag any concentration risks.",
                ],
                inputs=request_box,
            )
            submit_btn = gr.Button("Ask Master Banking Agent", variant="primary")
            dashboard_box = gr.Markdown(label="Unified Customer Financial Dashboard")
            answer_box = gr.Markdown(label="Master Banking Agent Response")
            with gr.Accordion("Behind-the-Scenes Specialist Agent Outputs", open=False):
                specialists_box = gr.Markdown()

    # ------------------------------------------------------------------
    # Bottom Tabbed Panel: Customer Financial Profile Form
    # ------------------------------------------------------------------
    with gr.Tabs():
        with gr.Tab("Customer Financial Profile"):
            with gr.Group(elem_classes=["profile-card"]):
                gr.HTML(
                    """
                    <div class="profile-header">
                        <div>
                            <h2 style="margin:0;">My Financial Dashboard</h2>
                            <p style="margin:4px 0 0 0; color:#4b5563;">
                                Provide your financial information to receive a personalized financial plan.
                            </p>
                        </div>
                        <span class="profile-badge">Customer Input</span>
                    </div>
                    <hr style="margin:14px 0; border-color:#e5e7eb;" />
                    """
                )

                gr.Markdown("### 1. Current financial position")
                with gr.Row():
                    in_savings_balance = gr.Textbox(
                        label="Current savings balance (₹)",
                        placeholder="e.g. 500000",
                    )
                    in_monthly_income = gr.Textbox(
                        label="Monthly income (₹)",
                        placeholder="e.g. 150000",
                    )
                with gr.Row():
                    in_other_assets = gr.Textbox(
                        label="Other assets (₹)",
                        placeholder="e.g. 1000000",
                    )
                    in_existing_loans = gr.Textbox(
                        label="Existing loans (₹)",
                        placeholder="e.g. 500000",
                    )

                gr.Markdown("### 2. My financial goals")
                in_goal_category = gr.Radio(
                    choices=[
                        "Retirement planning",
                        "Children's education",
                        "Home purchase",
                        "Wealth creation",
                        "Emergency fund",
                        "Travel and lifestyle",
                        "Other financial goals",
                    ],
                    value="Retirement planning",
                    label="What do you want to achieve?",
                )
                with gr.Row():
                    in_target_amount = gr.Textbox(
                        label="Target amount (₹)",
                        placeholder="e.g. 2 Crore",
                    )
                    in_target_date = gr.Textbox(
                        label="Target achievement date",
                        placeholder="e.g. 2035-12-31 or 10 years",
                    )

                gr.Markdown("### 3. Existing mutual fund investments")
                in_mutual_fund_details = gr.Textbox(
                    label="Mutual fund names and current values",
                    placeholder="Fund name | Monthly SIP | Current value\nExample: HDFC Flexi Cap | ₹5,000 | ₹2,00,000",
                    lines=3,
                )
                in_total_monthly_sip = gr.Textbox(
                    label="Total monthly SIP (₹)",
                    placeholder="e.g. 25000",
                )

                gr.Markdown("### 4. Credit card details")
                with gr.Row():
                    in_num_credit_cards = gr.Textbox(
                        label="Number of credit cards",
                        placeholder="e.g. 3",
                    )
                    in_credit_limit = gr.Textbox(
                        label="Total credit limit (₹)",
                        placeholder="e.g. 500000",
                    )
                    in_card_outstanding = gr.Textbox(
                        label="Current outstanding balance (₹)",
                        placeholder="e.g. 45000",
                    )

                gr.Markdown("### 5. Monthly expenses")
                with gr.Row():
                    in_exp_household = gr.Textbox(label="Household (₹)", placeholder="₹")
                    in_exp_emi = gr.Textbox(label="EMI / Loans (₹)", placeholder="₹")
                with gr.Row():
                    in_exp_education = gr.Textbox(label="Education (₹)", placeholder="₹")
                    in_exp_other = gr.Textbox(label="Other expenses (₹)", placeholder="₹")
                in_exp_total = gr.Textbox(
                    label="Total approximate monthly expenses (₹)",
                    placeholder="Enter monthly expenses",
                )

                gr.Markdown("### 6. Investment preferences")
                with gr.Row():
                    in_risk_appetite = gr.Radio(
                        choices=["Conservative", "Moderate", "Aggressive"],
                        value="Moderate",
                        label="Risk appetite",
                    )
                    in_investment_horizon = gr.Radio(
                        choices=[
                            "Short term (1–3 years)",
                            "Medium term (3–7 years)",
                            "Long term (7+ years)",
                        ],
                        value="Long term (7+ years)",
                        label="Investment horizon",
                    )

                gr.Markdown(
                    "---\n"
                    "### Ready to build your financial plan?\n"
                    "The Master Agent will analyze your financial profile and coordinate with the specialist agents."
                )
                with gr.Row():
                    generate_plan_btn = gr.Button(
                        "Generate My Financial Goal Plan →",
                        variant="primary",
                        elem_classes=["cta-btn"],
                        scale=4,
                    )
                    sample_btn = gr.Button("Load Sample Data", variant="secondary", scale=1)
                profile_status = gr.Markdown()

        with gr.Tab("How Profile Feeds the 5 Agents"):
            gr.Markdown(
                "- **Agent 1 (Savings Account Manager):** Reads savings balance, monthly income, and monthly expenses breakdown to compute net monthly surplus.\n"
                "- **Agent 2 (Investment Account Manager):** Reads other assets and existing loans to evaluate non-MF assets and liabilities.\n"
                "- **Agent 3 (Financial Goal Manager):** Reads your selected goal, target amount, target date, and investment horizon to calculate completion % and savings gaps.\n"
                "- **Agent 4 (Mutual Fund Specialist):** Parses your entered mutual fund holdings & total monthly SIP to evaluate allocation, overlap, and alignment with risk appetite.\n"
                "- **Agent 5 (Credit Card Manager):** Reads card count, credit limit, and outstanding balance to compute credit utilization and alerts."
            )

    profile_inputs = [
        in_savings_balance,
        in_monthly_income,
        in_other_assets,
        in_existing_loans,
        in_goal_category,
        in_target_amount,
        in_target_date,
        in_mutual_fund_details,
        in_total_monthly_sip,
        in_num_credit_cards,
        in_credit_limit,
        in_card_outstanding,
        in_exp_household,
        in_exp_emi,
        in_exp_education,
        in_exp_other,
        in_exp_total,
        in_risk_appetite,
        in_investment_horizon,
    ]

    sample_btn.click(load_sample_profile, inputs=None, outputs=profile_inputs)

    generate_plan_btn.click(
        submit_customer_profile,
        inputs=profile_inputs,
        outputs=[
            customer_dropdown,
            dashboard_box,
            answer_box,
            trace_box,
            specialists_box,
            profile_status,
        ],
    )

    submit_btn.click(
        submit_query,
        inputs=[customer_dropdown, request_box],
        outputs=[dashboard_box, answer_box, trace_box, specialists_box],
    )


if __name__ == "__main__":
    port = pick_free_port(7874)
    print(f"Opening http://127.0.0.1:{port}")
    print("Press Ctrl+C in this terminal to stop.")
    demo.launch(server_name="127.0.0.1", server_port=port, inbrowser=True, css=CUSTOM_CSS)
