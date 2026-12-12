"""LangGraph workflow combining Router, Orchestrator (Send), and Supervisor patterns
for the Banking Multi-Agent Personal Financial Management System.
"""

import json
import operator
from typing import Annotated, Literal

from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from banking_multi_agent.agents import SPECIALIST_SPECS, build_specialists
from banking_multi_agent.data import get_authorized_customer_data
from models import deepseek_key, get_model, which_provider

AgentKey = Literal["savings", "investment", "goal", "mutual_fund", "credit_card"]

AGENT_NODE_MAP = {
    "savings": "agent_1_savings",
    "investment": "agent_2_investment",
    "goal": "agent_3_goal",
    "mutual_fund": "agent_4_mutual_fund",
    "credit_card": "agent_5_credit_card",
}

MAX_ROUNDS = 2

_SPECIALISTS_CACHE: dict[str, dict] = {}


def _get_specialists(provider: str | None = None):
    key = provider or which_provider()
    if key not in _SPECIALISTS_CACHE:
        _SPECIALISTS_CACHE[key] = build_specialists(provider=key)
    return _SPECIALISTS_CACHE[key]


class RoutingDecision(BaseModel):
    reason: str = Field(description="Brief explanation of which banking domains are required.")
    pattern: Literal["router", "orchestrator"] = Field(
        description="'router' when only 1 specialist is needed; 'orchestrator' when 2 or more specialists are needed."
    )
    agents: list[AgentKey] = Field(
        description="One or more specialist agents required to answer the customer request."
    )
    focus_instruction: str = Field(
        description="Concise guidance telling the specialists what specific details to emphasize."
    )


class ReviewDecision(BaseModel):
    reason: str = Field(
        description="One concise sentence evaluating completeness, consistency, no double-counting, and banking governance."
    )
    passed: bool = Field(
        description="True if the consolidated dashboard/reply fully and accurately answers the customer request."
    )
    follow_up_agents: list[AgentKey] = Field(
        default_factory=list,
        description="If passed is False, which specialist(s) must provide missing/clarifying data; otherwise empty list."
    )
    follow_up_instruction: str = Field(
        default="",
        description="Specific gap or clarification needed from follow_up_agents if passed is False."
    )


class BankingState(TypedDict):
    customer_id: str
    provider: str
    request: str
    pattern: str
    selected_agents: list[str]
    focus_instruction: str
    reports: Annotated[list[dict], operator.add]
    dashboard_metrics: dict
    final_response: str
    passed: bool
    review_note: str
    follow_up_agents: list[str]
    follow_up_instruction: str
    rounds: int
    audit_trace: Annotated[list[str], operator.add]


class SpecialistPacket(TypedDict):
    customer_id: str
    provider: str
    agent_key: str
    request: str
    focus_instruction: str


def _planner_model(provider: str | None = None):
    return get_model(temperature=0.0, max_tokens=450, provider=provider, reasoning_room=300).with_structured_output(RoutingDecision)


def _reviewer_model(provider: str | None = None):
    return get_model(temperature=0.0, max_tokens=450, provider=provider, reasoning_room=300).with_structured_output(ReviewDecision)


def _synthesizer_model(provider: str | None = None):
    return get_model(temperature=0.0, max_tokens=700, provider=provider, reasoning_room=400)


def _unique_preserve_order(items: list[str]) -> list[str]:
    seen = set()
    out = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def compute_verified_dashboard_metrics(customer_id: str, consulted_agents: list[str]) -> dict:
    """Compute verified INR totals only from authorized data of consulted domains.

    Prevents double-counting by treating Agent 2 (direct investments) and
    Agent 4 (mutual funds) as disjoint asset buckets.
    """
    record = get_authorized_customer_data(customer_id)
    if record is None:
        return {"error": "Unauthorized customer session"}

    consulted = set(consulted_agents)
    profile = record["profile"]
    metrics: dict = {
        "customer_name": profile["name"],
        "customer_id": profile["customer_id"],
        "tier": profile["tier"],
        "currency": profile["currency"],
        "data_as_of": profile["data_as_of"],
        "consulted_domains": sorted(consulted),
        "alerts": [],
    }

    total_assets = 0.0
    total_liabilities = 0.0
    have_all_asset_domains = {"savings", "investment", "mutual_fund"}.issubset(consulted)

    if "savings" in consulted:
        sav = record["savings"]
        metrics["savings_balance"] = sav["current_balance"]
        metrics["savings_available_balance"] = sav["available_balance"]
        metrics["monthly_credits"] = sav["monthly_income_credits"]
        metrics["monthly_debits"] = sav["monthly_expenditure_debits"]
        total_assets += sav["current_balance"]
        metrics["alerts"].extend(sav["alerts"])

    if "investment" in consulted:
        inv_total = sum(h["current_value"] for h in record["investments"]["holdings"])
        metrics["investment_portfolio_value"] = inv_total
        total_assets += inv_total
        existing_loans = float(record["investments"].get("existing_loans", 0.0) or 0.0)
        if existing_loans > 0:
            metrics["existing_loans"] = existing_loans
            total_liabilities += existing_loans

    if "mutual_fund" in consulted:
        mf_holdings = record["mutual_funds"]["holdings"]
        mf_total = sum(h["current_value"] for h in mf_holdings)
        mf_sip = record["mutual_funds"].get(
            "total_monthly_sip_override", sum(h["sip_monthly"] for h in mf_holdings)
        )
        metrics["mutual_fund_exposure"] = mf_total
        metrics["monthly_sip_commitments"] = mf_sip
        total_assets += mf_total
        metrics["alerts"].extend(record["mutual_funds"]["overlap_analysis"])

    if "goal" in consulted:
        goal_rows = []
        for g in record["goals"]:
            pct = round((g["current_allocated_amount"] / g["target_amount"]) * 100, 1) if g["target_amount"] else 0.0
            goal_rows.append({
                "name": g["name"],
                "completion_pct": pct,
                "allocated": g["current_allocated_amount"],
                "target": g["target_amount"],
                "target_date": g["target_date"],
            })
        metrics["goals"] = goal_rows

    if "credit_card" in consulted:
        cards = record["credit_cards"]["cards"]
        cc_outstanding = sum(c["outstanding_balance"] for c in cards)
        cc_limit = sum(c["credit_limit"] for c in cards)
        metrics["credit_card_outstanding"] = cc_outstanding
        metrics["credit_card_limit"] = cc_limit
        total_liabilities += cc_outstanding
        for c in cards:
            metrics["alerts"].extend(c["alerts"])

    metrics["verified_assets_from_consulted_domains"] = total_assets
    metrics["verified_liabilities_from_consulted_domains"] = total_liabilities
    metrics["net_position_complete"] = have_all_asset_domains and ("credit_card" in consulted)
    metrics["estimated_net_financial_position"] = total_assets - total_liabilities
    return metrics


# ------------------------------------------------------------------- Graph Nodes
def master_plan(state: BankingState):
    """Master Agent classification & orchestration planner."""
    provider = state.get("provider") or which_provider()
    decision = _planner_model(provider).invoke(
        "You are the Master Banking Agent (Personal Banking Manager).\n"
        "Decide which specialist agent(s) are needed for this customer request:\n"
        "- 'savings': Agent 1 (savings balance, credits/debits, transactions, statements, holds)\n"
        "- 'investment': Agent 2 (direct investments: FDs, SGBs, direct equities, EPF, asset allocation)\n"
        "- 'goal': Agent 3 (financial goals, retirement, home purchase, emergency fund, gaps)\n"
        "- 'mutual_fund': Agent 4 (mutual fund holdings, equity/debt/cap/sector mix, SIPs, overlap, risk)\n"
        "- 'credit_card': Agent 5 (credit cards, limits, dues, utilization, billing dates, rewards, spend)\n\n"
        "Rules:\n"
        "- If the request asks about ONE domain, use pattern='router' and 1 agent.\n"
        "- If the request asks for overall/complete financial position, net worth, or spans multiple domains, "
        "use pattern='orchestrator' and include all relevant agents (all 5 for complete financial position).\n\n"
        f"Customer Request: {state['request']}"
    )
    if decision is None:
        decision = RoutingDecision(
            reason="Fallback orchestrator routing across all domains.",
            pattern="orchestrator",
            agents=["savings", "investment", "goal", "mutual_fund", "credit_card"],
            focus_instruction="Provide complete authorized domain summaries.",
        )
    agents = _unique_preserve_order(list(decision.agents)) or ["savings"]
    pattern = "router" if len(agents) == 1 else "orchestrator"
    agent_names = ", ".join(SPECIALIST_SPECS[a]["title"] for a in agents)
    return {
        "pattern": pattern,
        "selected_agents": agents,
        "focus_instruction": decision.focus_instruction,
        "audit_trace": [
            f"[Master Agent] Classified as {pattern.upper()} -> {agent_names} ({decision.reason})"
        ],
    }


def dispatch_specialists(state: BankingState):
    """Fan out to 1 specialist (Router) or multiple in parallel (Orchestrator via Send)."""
    provider = state.get("provider") or which_provider()
    return [
        Send(
            AGENT_NODE_MAP[agent_key],
            {
                "customer_id": state["customer_id"],
                "provider": provider,
                "agent_key": agent_key,
                "request": state["request"],
                "focus_instruction": state["focus_instruction"],
            },
        )
        for agent_key in state["selected_agents"]
    ]


def _make_specialist_node(agent_key: str):
    """Create a dedicated LangGraph node for one domain-isolated specialist agent."""
    title = SPECIALIST_SPECS[agent_key]["title"]

    def specialist_node(state: SpecialistPacket):
        agent = _get_specialists(state.get("provider"))[agent_key]
        prompt = (
            f"Authorized Customer ID: {state['customer_id']}\n"
            f"Customer Request: {state['request']}\n"
            f"Master Agent Guidance: {state['focus_instruction']}\n"
            "Always call your domain tool(s) with customer_id above before answering."
        )
        result = agent.invoke({"messages": [HumanMessage(content=prompt)]})
        text = result["messages"][-1].content.strip()
        return {
            "reports": [{"agent_key": agent_key, "title": title, "content": text}],
            "audit_trace": [f"[{title}] Retrieved authorized domain data and submitted structured summary."],
        }

    specialist_node.__name__ = AGENT_NODE_MAP[agent_key]
    return specialist_node


def master_consolidate(state: BankingState):
    """Master Agent consolidates specialist reports into the Unified Financial Dashboard."""
    # Keep latest report per agent if follow-up rounds ran
    latest_by_agent = {}
    for rep in state["reports"]:
        latest_by_agent[rep["agent_key"]] = rep

    consulted_keys = list(latest_by_agent.keys())
    metrics = compute_verified_dashboard_metrics(state["customer_id"], consulted_keys)

    sections_text = "\n\n".join(
        f"### {rep['title']}\n{rep['content']}" for rep in latest_by_agent.values()
    )
    compact_metrics = json.dumps(metrics, separators=(",", ":"))

    provider = state.get("provider") or which_provider()
    reply = _synthesizer_model(provider).invoke(
        "You are the Master Banking Agent (Personal Banking Manager).\n"
        "Present a clear, friendly, professional response to the customer using ONLY the "
        "verified specialist reports and verified dashboard metrics below.\n"
        "Requirements:\n"
        "1. Do NOT invent any balance, transaction, return, or card detail.\n"
        "2. Avoid double-counting: Direct Investments (Agent 2) and Mutual Funds (Agent 4) are separate.\n"
        "3. Clearly distinguish facts, analysis, and recommendations.\n"
        "4. If multiple domains were consulted, present a concise Personal Financial Dashboard summary "
        "(Assets, Liabilities, Net Position, Goals, Alerts) and note any missing domains.\n"
        "5. End by confirming if the query is resolved and asking if the customer needs further assistance.\n\n"
        f"Customer Request: {state['request']}\n\n"
        f"Verified Metrics (INR): {compact_metrics}\n\n"
        f"Specialist Reports:\n{sections_text}"
    )
    return {
        "dashboard_metrics": metrics,
        "final_response": reply.content.strip(),
        "audit_trace": [
            f"[Master Consolidator] Synthesized {len(consulted_keys)} specialist report(s) into response."
        ],
    }


def supervisor_review(state: BankingState):
    """Supervisor / Reflection node checking completeness, accuracy, and banking rules."""
    provider = state.get("provider") or which_provider()
    consulted = sorted({rep["agent_key"] for rep in state["reports"]})
    review = _reviewer_model(provider).invoke(
        "You are the Banking Supervisor / Quality & Compliance Reviewer.\n"
        "Check whether the Master Agent's response completely and accurately answers the customer's request "
        "using the consulted specialist reports.\n"
        "Rules:\n"
        "- Verify no specialist domain required by the request was missed.\n"
        "- Verify no full card numbers, CVV, PINs, or unverified numbers appear.\n"
        "- Verify Direct Investments and Mutual Funds are not double-counted.\n"
        "- If complete and compliant, set passed=True and follow_up_agents=[].\n\n"
        f"Customer Request: {state['request']}\n"
        f"Consulted Agents: {consulted}\n"
        f"Master Response:\n{state['final_response']}"
    )
    if review is None:
        review = ReviewDecision(
            reason="Supervisor fallback pass after consolidation.",
            passed=True,
            follow_up_agents=[],
            follow_up_instruction="",
        )
    next_round = state["rounds"] + 1
    mark = "PASS" if review.passed else "FOLLOW-UP NEEDED"
    follow_ups = [a for a in _unique_preserve_order(list(review.follow_up_agents))]
    return {
        "passed": review.passed,
        "review_note": review.reason,
        "follow_up_agents": follow_ups,
        "follow_up_instruction": review.follow_up_instruction,
        "rounds": next_round,
        "audit_trace": [f"[Supervisor Reflection - Round {next_round}] {mark}: {review.reason}"],
    }


def after_review(state: BankingState):
    """Loop back to targeted specialists if gaps exist and rounds < MAX_ROUNDS; else finish."""
    if state["passed"] or state["rounds"] >= MAX_ROUNDS or not state["follow_up_agents"]:
        return "done"
    provider = state.get("provider") or which_provider()
    return [
        Send(
            AGENT_NODE_MAP[agent_key],
            {
                "customer_id": state["customer_id"],
                "provider": provider,
                "agent_key": agent_key,
                "request": state["request"],
                "focus_instruction": state["follow_up_instruction"] or "Provide missing verification details.",
            },
        )
        for agent_key in state["follow_up_agents"]
    ]


def build_banking_graph():
    """Compile and return the Banking Multi-Agent StateGraph."""
    builder = StateGraph(BankingState)
    builder.add_node("master_plan", master_plan)
    for agent_key, node_name in AGENT_NODE_MAP.items():
        builder.add_node(node_name, _make_specialist_node(agent_key))
    builder.add_node("master_consolidate", master_consolidate)
    builder.add_node("supervisor_review", supervisor_review)

    specialist_targets = list(AGENT_NODE_MAP.values())
    review_targets = {"done": END, **{name: name for name in specialist_targets}}

    builder.add_edge(START, "master_plan")
    builder.add_conditional_edges("master_plan", dispatch_specialists, specialist_targets)
    for node_name in specialist_targets:
        builder.add_edge(node_name, "master_consolidate")
    builder.add_edge("master_consolidate", "supervisor_review")
    builder.add_conditional_edges("supervisor_review", after_review, review_targets)
    return builder.compile()


def _is_rate_limit_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return (
        "ratelimit" in type(exc).__name__.lower()
        or "rate_limit" in msg
        or "429" in msg
        or "413" in msg
        or "tokens per minute" in msg
    )


def run_banking_query(
    request: str,
    customer_id: str = "CUST-1001",
    graph=None,
    provider: str | None = None,
) -> dict:
    """Invoke the compiled Banking Multi-Agent graph with automatic DeepSeek fallback."""
    compiled = graph or build_banking_graph()
    chosen_provider = provider or which_provider()
    initial_state = {
        "customer_id": customer_id,
        "provider": chosen_provider,
        "request": request,
        "pattern": "",
        "selected_agents": [],
        "focus_instruction": "",
        "reports": [],
        "dashboard_metrics": {},
        "final_response": "",
        "passed": False,
        "review_note": "",
        "follow_up_agents": [],
        "follow_up_instruction": "",
        "rounds": 0,
        "audit_trace": [],
    }
    invoke_cfg = {"max_concurrency": 2} if chosen_provider == "Groq" else None
    try:
        return compiled.invoke(initial_state, config=invoke_cfg)
    except Exception as exc:
        if chosen_provider == "Groq" and _is_rate_limit_error(exc) and deepseek_key() != "":
            fallback_state = dict(initial_state)
            fallback_state["provider"] = "DeepSeek"
            fallback_state["audit_trace"] = [
                "[System Fallback] Groq rate limit reached; automatically switched to DeepSeek."
            ]
            try:
                return compiled.invoke(fallback_state)
            except Exception as fallback_exc:
                # If fallback key is invalid/unauthorized, surface the original rate-limit error
                if "authentication" in str(fallback_exc).lower() or "401" in str(fallback_exc):
                    raise exc from fallback_exc
                raise
        raise
