"""Streamlit Cloud Entrypoint: Banking Multi-Agent Personal Financial Management System.

Run locally:
    streamlit run streamlit_app.py
"""

import os
from dotenv import load_dotenv
import streamlit as st

from banking_multi_agent.data import register_custom_profile
from banking_multi_agent.graph import build_banking_graph, run_banking_query
from models import available_providers, which_provider

load_dotenv()


def _find_in_secrets(mapping: dict, target_upper: str) -> str:
    for key, val in mapping.items():
        if isinstance(val, dict):
            nested = _find_in_secrets(val, target_upper)
            if nested:
                return nested
        elif str(key).strip().upper() == target_upper and str(val).strip():
            return str(val).strip()
    return ""


def _sync_secrets_to_env() -> None:
    """Expose Streamlit Cloud secrets (and optional session keys) to env vars."""
    try:
        secrets_dict = st.secrets.to_dict()
    except Exception:
        secrets_dict = {}

    for key in ("GROQ_API_KEY", "DEEPSEEK_API_KEY", "SAVE_GRAPH_IMAGES"):
        if not os.getenv(key, "").strip():
            found = _find_in_secrets(secrets_dict, key)
            if found:
                os.environ[key] = found

    # Apply session-entered fallback keys if provided in sidebar
    if st.session_state.get("session_groq_key"):
        os.environ["GROQ_API_KEY"] = st.session_state["session_groq_key"].strip()
    if st.session_state.get("session_deepseek_key"):
        os.environ["DEEPSEEK_API_KEY"] = st.session_state["session_deepseek_key"].strip()


st.set_page_config(
    page_title="Banking Multi-Agent Financial Manager",
    page_icon=":material/account_balance:",
    layout="wide",
)


@st.cache_resource(max_entries=1)
def get_compiled_graph():
    """Compile and cache the LangGraph multi-agent workflow."""
    return build_banking_graph()


def _init_session_state() -> None:
    defaults = {
        "customer_choices": ["CUST-1001"],
        "active_customer_id": "CUST-1001",
        "query_input": "Show me my overall financial position and tell me how I am doing against my financial goals.",
        "last_result": None,
        "prof_savings": "",
        "prof_income": "",
        "prof_other_assets": "",
        "prof_loans": "",
        "prof_goal": "Retirement planning",
        "prof_target_amt": "",
        "prof_target_date": "",
        "prof_mf_details": "",
        "prof_sip": "",
        "prof_cards": "",
        "prof_card_limit": "",
        "prof_card_out": "",
        "prof_exp_house": "",
        "prof_exp_emi": "",
        "prof_exp_edu": "",
        "prof_exp_other": "",
        "prof_exp_total": "",
        "prof_risk": "Moderate",
        "prof_horizon": "Long term (7+ years)",
        "session_groq_key": "",
        "session_deepseek_key": "",
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _load_sample_profile() -> None:
    st.session_state["prof_savings"] = "500000"
    st.session_state["prof_income"] = "150000"
    st.session_state["prof_other_assets"] = "1000000"
    st.session_state["prof_loans"] = "500000"
    st.session_state["prof_goal"] = "Retirement planning"
    st.session_state["prof_target_amt"] = "2 Crore"
    st.session_state["prof_target_date"] = "2038-12-31"
    st.session_state["prof_mf_details"] = (
        "HDFC Flexi Cap | ₹10,000 | ₹3,50,000\n"
        "Nifty 50 Index Direct | ₹15,000 | ₹4,50,000"
    )
    st.session_state["prof_sip"] = "25000"
    st.session_state["prof_cards"] = "2"
    st.session_state["prof_card_limit"] = "500000"
    st.session_state["prof_card_out"] = "45000"
    st.session_state["prof_exp_house"] = "35000"
    st.session_state["prof_exp_emi"] = "18000"
    st.session_state["prof_exp_edu"] = "8000"
    st.session_state["prof_exp_other"] = "9000"
    st.session_state["prof_exp_total"] = "70000"
    st.session_state["prof_risk"] = "Moderate"
    st.session_state["prof_horizon"] = "Long term (7+ years)"


def _set_sample_query(text: str) -> None:
    st.session_state["query_input"] = text


def _fmt_inr(amount: float | None) -> str:
    if amount is None:
        return "Not queried"
    return f"INR {amount:,.0f}"


def _render_results(result: dict) -> None:
    metrics = result.get("dashboard_metrics", {})
    if not metrics or "error" in metrics:
        st.error("Unable to load authorized dashboard metrics.", icon=":material/error:")
        return

    pattern = (result.get("pattern") or "N/A").upper()
    rounds = result.get("rounds", 0)
    passed = result.get("passed", False)
    consulted = ", ".join(metrics.get("consulted_domains", []))

    with st.container(horizontal=True, vertical_alignment="center"):
        st.badge(f"Pattern: {pattern}", color="blue")
        st.badge(
            "Supervisor: PASSED" if passed else f"Supervisor: {rounds} round(s)",
            color="green" if passed else "orange",
        )
        st.caption(
            f"Customer: {metrics.get('customer_name')} (`{metrics.get('customer_id')}`) | "
            f"Tier: {metrics.get('tier')} | Data as of: {metrics.get('data_as_of')} | "
            f"Consulted: {consulted}"
        )

    # KPI row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(
            "Savings balance",
            _fmt_inr(metrics.get("savings_balance")),
            border=True,
            height="stretch",
        )
    with col2:
        st.metric(
            "Investments & MF",
            _fmt_inr(
                (metrics.get("investment_portfolio_value") or 0.0)
                + (metrics.get("mutual_fund_exposure") or 0.0)
                if (
                    metrics.get("investment_portfolio_value") is not None
                    or metrics.get("mutual_fund_exposure") is not None
                )
                else None
            ),
            border=True,
            height="stretch",
        )
    with col3:
        st.metric(
            "Total liabilities",
            _fmt_inr(metrics.get("verified_liabilities_from_consulted_domains")),
            border=True,
            height="stretch",
        )
    with col4:
        st.metric(
            "Net financial position",
            _fmt_inr(metrics.get("estimated_net_financial_position")),
            border=True,
            height="stretch",
        )

    # Detailed domain metrics table
    rows = [
        {"Metric": "Monthly credits", "Value": _fmt_inr(metrics.get("monthly_credits"))},
        {"Metric": "Monthly debits", "Value": _fmt_inr(metrics.get("monthly_debits"))},
        {"Metric": "Direct investment / other assets", "Value": _fmt_inr(metrics.get("investment_portfolio_value"))},
        {"Metric": "Mutual fund exposure", "Value": _fmt_inr(metrics.get("mutual_fund_exposure"))},
        {"Metric": "Monthly SIP commitments", "Value": _fmt_inr(metrics.get("monthly_sip_commitments"))},
        {"Metric": "Credit card outstanding", "Value": _fmt_inr(metrics.get("credit_card_outstanding"))},
    ]
    if metrics.get("existing_loans"):
        rows.append({"Metric": "Existing loans", "Value": _fmt_inr(metrics.get("existing_loans"))})

    if "goals" in metrics and metrics["goals"]:
        st.subheader("Financial goals progress")
        for g in metrics["goals"]:
            pct_clamped = max(0.0, min(100.0, float(g["completion_pct"]))) / 100.0
            st.markdown(
                f"**{g['name']}** — **{g['completion_pct']}%** "
                f"({_fmt_inr(g['allocated'])} / {_fmt_inr(g['target'])}, target `{g['target_date']}`)"
            )
            st.progress(pct_clamped)

    alerts = metrics.get("alerts", [])
    if alerts:
        st.warning("\n".join(f"- {a}" for a in alerts), title="Alerts & reminders", icon=":material/warning:")

    with st.container(border=True):
        st.subheader("Master Banking Agent response")
        st.markdown(result.get("final_response", ""))

    with st.expander("Unified financial metrics breakdown", expanded=False):
        st.table(rows)

    with st.expander("Behind-the-scenes specialist agent outputs", expanded=False):
        latest = {r["agent_key"]: r for r in result.get("reports", [])}
        for rep in latest.values():
            st.markdown(f"#### {rep['title']}")
            st.markdown(rep["content"])
            st.divider()

    with st.expander("Audit trace & agent handoffs", expanded=False):
        for step in result.get("audit_trace", []):
            st.markdown(f"- {step}")


_init_session_state()
_sync_secrets_to_env()
graph = get_compiled_graph()
provider = which_provider()

# ---------------------------------------------------------------------------
# Sidebar: Session, Provider Status & LangGraph Architecture
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Banking session")
    selected_customer = st.selectbox(
        "Authorized customer session",
        options=st.session_state["customer_choices"],
        index=st.session_state["customer_choices"].index(st.session_state["active_customer_id"]),
    )
    st.session_state["active_customer_id"] = selected_customer

    if provider == "none":
        st.warning(
            "Add `GROQ_API_KEY` or `DEEPSEEK_API_KEY` in **Streamlit Cloud -> Settings -> Secrets**, "
            "or enter a temporary key below for this session.",
            title="API key missing",
            icon=":material/key_off:",
        )
        session_provider = st.segmented_control(
            "Session provider",
            options=["Groq", "DeepSeek"],
            default="Groq",
            key="session_provider_choice",
        )
        session_key = st.text_input(
            "Temporary API key (session only)",
            type="password",
            placeholder="Paste gsk_... or sk-...",
            key="session_api_key_input",
        )
        if session_key.strip():
            if session_provider == "DeepSeek":
                st.session_state["session_deepseek_key"] = session_key.strip()
                os.environ["DEEPSEEK_API_KEY"] = session_key.strip()
            else:
                st.session_state["session_groq_key"] = session_key.strip()
                os.environ["GROQ_API_KEY"] = session_key.strip()
            provider = which_provider()
            st.rerun()
    else:
        configured = available_providers()
        if len(configured) > 1:
            provider_options = ["Auto (Groq -> DeepSeek)"] + configured
            selected_llm = st.selectbox(
                "LLM provider",
                options=provider_options,
                index=0,
                key="selected_llm_provider",
            )
            active_llm_provider = None if selected_llm.startswith("Auto") else selected_llm
        else:
            active_llm_provider = provider
            st.caption(f"Active LLM provider: **{provider}**")

    if provider == "none":
        active_llm_provider = None

    graph_png_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "banking_multi_agent_graph.png")
    if os.path.exists(graph_png_path) and os.path.getsize(graph_png_path) > 1000:
        st.image(
            graph_png_path,
            caption="LangGraph multi-agent architecture",
            alt="LangGraph flowchart showing Master Agent coordinating 5 banking specialists, consolidation, and supervisor reflection loop",
            width="stretch",
        )
    else:
        st.caption("LangGraph multi-agent architecture")
        st.code(graph.get_graph().draw_mermaid(), language="mermaid")

def _execute_query_safely(request: str, customer_id: str, chosen_provider: str | None) -> dict | None:
    """Run the multi-agent query and surface friendly UI errors instead of raw tracebacks."""
    try:
        return run_banking_query(
            request=request,
            customer_id=customer_id,
            graph=graph,
            provider=chosen_provider,
        )
    except Exception as exc:
        err_text = str(exc)
        if "rate" in err_text.lower() or "429" in err_text or "413" in err_text:
            st.error(
                "The LLM provider hit a rate or token-per-minute limit. Wait 30–60 seconds and try again, "
                "or switch **LLM provider** to **DeepSeek** in the sidebar.",
                title="Provider rate limit reached",
                icon=":material/hourglass_top:",
            )
        else:
            st.error(
                f"Unable to complete the request right now ({type(exc).__name__}). Please try again.",
                title="Request error",
                icon=":material/error:",
            )
        return None


# ---------------------------------------------------------------------------
# Main Workspace
# ---------------------------------------------------------------------------
st.title("Banking multi-agent personal financial management system")
st.caption(
    "Master Banking Agent coordinating 5 specialized agents (Savings, Investments, Goals, "
    "Mutual Funds, Credit Cards) using Router, Orchestrator (Send API), and Supervisor reflection."
)

tab_assistant, tab_profile = st.tabs([
    ":material/dashboard: Financial assistant & dashboard",
    ":material/person_edit: Customer financial profile (Interactive Form)",
])

with tab_assistant:
    st.caption(
        "Tip: Use the **Customer financial profile (Interactive Form)** tab above to enter your own "
        "savings, income, loans, mutual funds, credit cards, expenses, and goals."
    )
    sample_queries = [
        ("Full financial position & goals", "Show me my overall financial position and tell me how I am doing against my financial goals."),
        ("Mutual fund deep dive", "Analyze my mutual fund portfolio, market-cap and sector exposure, SIP commitments, and overlapping funds."),
        ("Savings & cashflow", "Show my savings account balance, monthly credits and debits, and any unusual transactions."),
        ("Credit card summary", "What is my credit card outstanding balance, credit utilization, due date, and rewards?"),
    ]
    with st.container(horizontal=True):
        for label, prompt_text in sample_queries:
            st.button(
                label,
                key=f"preset_{label}",
                on_click=_set_sample_query,
                args=(prompt_text,),
            )

    query_text = st.text_area(
        "Ask your personal banking manager",
        key="query_input",
        height=90,
        placeholder="Ask about your savings, mutual funds, investments, credit cards, or complete financial position...",
    )
    ask_clicked = st.button(
        "Ask Master Banking Agent",
        type="primary",
        icon=":material/send:",
        key="ask_btn",
        disabled=(provider == "none"),
    )

    if ask_clicked:
        if not query_text.strip():
            st.warning("Please enter a banking question first.", icon=":material/info:")
        else:
            with st.spinner("Coordinating with specialist banking agents..."):
                result = _execute_query_safely(
                    request=query_text.strip(),
                    customer_id=st.session_state["active_customer_id"],
                    chosen_provider=active_llm_provider,
                )
            if result is not None:
                st.session_state["last_result"] = result

    if st.session_state["last_result"] is not None:
        _render_results(st.session_state["last_result"])

with tab_profile:
    with st.container(border=True):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.subheader("My financial dashboard")
            st.badge("Customer input", color="green")
        st.caption("Provide your financial information to receive a personalized financial plan.")

        with st.container(horizontal=True, horizontal_alignment="right"):
            st.button(
                "Load sample data",
                icon=":material/auto_fix_high:",
                key="load_sample_btn",
                on_click=_load_sample_profile,
            )

        with st.form("customer_profile_form"):
            st.markdown("#### 1. Current financial position")
            c1, c2 = st.columns(2)
            with c1:
                st.text_input("Current savings balance (₹)", key="prof_savings", placeholder="e.g. 500000")
                st.text_input("Other assets (₹)", key="prof_other_assets", placeholder="e.g. 1000000")
            with c2:
                st.text_input("Monthly income (₹)", key="prof_income", placeholder="e.g. 150000")
                st.text_input("Existing loans (₹)", key="prof_loans", placeholder="e.g. 500000")

            st.divider()
            st.markdown("#### 2. My financial goals")
            st.radio(
                "What do you want to achieve?",
                options=[
                    "Retirement planning",
                    "Children's education",
                    "Home purchase",
                    "Wealth creation",
                    "Emergency fund",
                    "Travel and lifestyle",
                    "Other financial goals",
                ],
                key="prof_goal",
            )
            g1, g2 = st.columns(2)
            with g1:
                st.text_input("Target amount (₹)", key="prof_target_amt", placeholder="e.g. 2 Crore")
            with g2:
                st.text_input(
                    "Target achievement date",
                    key="prof_target_date",
                    placeholder="e.g. 2035-12-31 or 10 years",
                )

            st.divider()
            st.markdown("#### 3. Existing mutual fund investments")
            st.text_area(
                "Mutual fund names and current values",
                key="prof_mf_details",
                height=100,
                placeholder="Fund name | Monthly SIP | Current value\nExample: HDFC Flexi Cap | ₹5,000 | ₹2,00,000",
            )
            st.text_input("Total monthly SIP (₹)", key="prof_sip", placeholder="e.g. 25000")

            st.divider()
            st.markdown("#### 4. Credit card details")
            cc1, cc2, cc3 = st.columns(3)
            with cc1:
                st.text_input("Number of credit cards", key="prof_cards", placeholder="e.g. 3")
            with cc2:
                st.text_input("Total credit limit (₹)", key="prof_card_limit", placeholder="e.g. 500000")
            with cc3:
                st.text_input("Current outstanding balance (₹)", key="prof_card_out", placeholder="e.g. 45000")

            st.divider()
            st.markdown("#### 5. Monthly expenses")
            e1, e2 = st.columns(2)
            with e1:
                st.text_input("Household (₹)", key="prof_exp_house", placeholder="₹")
                st.text_input("Education (₹)", key="prof_exp_edu", placeholder="₹")
            with e2:
                st.text_input("EMI / Loans (₹)", key="prof_exp_emi", placeholder="₹")
                st.text_input("Other expenses (₹)", key="prof_exp_other", placeholder="₹")
            st.text_input(
                "Total approximate monthly expenses (₹)",
                key="prof_exp_total",
                placeholder="Enter monthly expenses",
            )

            st.divider()
            st.markdown("#### 6. Investment preferences")
            p1, p2 = st.columns(2)
            with p1:
                st.radio(
                    "Risk appetite",
                    options=["Conservative", "Moderate", "Aggressive"],
                    key="prof_risk",
                )
            with p2:
                st.radio(
                    "Investment horizon",
                    options=[
                        "Short term (1–3 years)",
                        "Medium term (3–7 years)",
                        "Long term (7+ years)",
                    ],
                    key="prof_horizon",
                )

            st.divider()
            st.markdown("#### Ready to build your financial plan?")
            st.caption("The Master Agent will analyze your financial profile and coordinate with the specialist agents.")
            submitted_profile = st.form_submit_button(
                "Generate my financial goal plan →",
                type="primary",
                width="stretch",
                disabled=(provider == "none"),
            )

    if submitted_profile:
        session_id = register_custom_profile(
            {
                "savings_balance": st.session_state["prof_savings"],
                "monthly_income": st.session_state["prof_income"],
                "other_assets": st.session_state["prof_other_assets"],
                "existing_loans": st.session_state["prof_loans"],
                "goal_category": st.session_state["prof_goal"],
                "target_amount": st.session_state["prof_target_amt"],
                "target_date": st.session_state["prof_target_date"],
                "mutual_fund_details": st.session_state["prof_mf_details"],
                "total_monthly_sip": st.session_state["prof_sip"],
                "num_credit_cards": st.session_state["prof_cards"],
                "credit_limit": st.session_state["prof_card_limit"],
                "card_outstanding": st.session_state["prof_card_out"],
                "exp_household": st.session_state["prof_exp_house"],
                "exp_emi": st.session_state["prof_exp_emi"],
                "exp_education": st.session_state["prof_exp_edu"],
                "exp_other": st.session_state["prof_exp_other"],
                "exp_total": st.session_state["prof_exp_total"],
                "risk_appetite": st.session_state["prof_risk"],
                "investment_horizon": st.session_state["prof_horizon"],
            }
        )
        if session_id not in st.session_state["customer_choices"]:
            st.session_state["customer_choices"].append(session_id)
        st.session_state["active_customer_id"] = session_id

        plan_prompt = (
            f"Generate a personalized financial goal plan for '{st.session_state['prof_goal']}' "
            f"(target: {st.session_state['prof_target_amt'] or 'as reported'}, "
            f"target date: {st.session_state['prof_target_date'] or 'based on horizon'}) "
            f"using my complete submitted financial profile: savings, monthly income and expenses, "
            f"other assets, existing loans, mutual fund holdings & SIPs, credit card details, "
            f"risk appetite ({st.session_state['prof_risk']}), and investment horizon "
            f"({st.session_state['prof_horizon']}). Coordinate with all five specialist agents."
        )
        with st.spinner("Master Agent is coordinating all 5 specialist agents..."):
            plan_result = _execute_query_safely(
                request=plan_prompt,
                customer_id=session_id,
                chosen_provider=active_llm_provider,
            )

        if plan_result is not None:
            st.session_state["last_result"] = plan_result
            st.success(
                f"Session `{session_id}` active — your personalized financial goal plan is ready below and in the Dashboard tab.",
                title="Financial goal plan generated",
                icon=":material/check_circle:",
            )
            _render_results(st.session_state["last_result"])
