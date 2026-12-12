# AI Architecture — Multi-Agent Banking System (LangGraph)

## 1. Architectural Philosophy

The system is built around three core multi-agent engineering principles established in Mission 7:

1. **Separation of Concerns & Context Isolation:** Each node and specialist agent sees *only* the slice of state and the specific tools needed for its domain. A Credit Card Manager never has access to Mutual Fund tools, and an LLM router never executes banking APIs directly.
2. **Code Acts on Structured LLM Decisions:** Routing, planning, and quality-gate decisions use **Pydantic schemas** (`model.with_structured_output(...)`) with constrained `Literal[...]` choices so graph edges branch deterministically in Python code.
3. **Bounded Reflection & Safety Rails:** Every loop has an explicit maximum iteration counter (`MAX_ROUNDS` / `MAX_REWRITES`) and strict read-only vs. authenticated-write governance boundaries.

---

## 2. System Component Mapping

The table below maps every conceptual banking component to its concrete **LangGraph implementation**:

| System Component | Role in Banking System | LangGraph Implementation |
|---|---|---|
| **Master Agent** | Customer's single point of contact; coordinates specialists and ensures response quality | **Supervisor Node** (`StateGraph` coordinator + structured decision step) |
| **Agents 1–5** | Domain experts (Savings, Investments, Goals, Mutual Funds, Credit Cards) | **Five Specialized Agent Nodes** (created via `create_agent` or compiled subgraphs) |
| **Router** | Directs single-domain customer queries to the right specialist | **LLM-based Request Classification** (`with_structured_output` + `add_conditional_edges`) |
| **Orchestrator** | Gathers cross-domain data simultaneously for dashboard & holistic queries | **Parallel Execution using `Send` API** (dynamic fan-out to selected specialists) |
| **Shared Information** | Holds customer request, partial specialist outputs, dashboard state, and audit trace | **LangGraph State** (`TypedDict` with `Annotated[list, operator.add]` reducers) |
| **Agent Communication** | Reliable, machine-parseable handoffs between Master Agent and Specialists | **State Updates & Structured Outputs** (Pydantic models + typed dict slices) |
| **Reflection** | Checks completeness, prevents double-counting, triggers follow-ups if gaps exist | **Review and Validation Node** (structured PASS/FAIL + feedback loop) |
| **Memory** | Keeps customer identity, session scope, and authorized account boundaries intact | **Customer-Specific Authorized Context** (session-scoped state / checkpointer) |
| **Banking Integrations** | Fetches real balances, holdings, transactions, goals, and card statements | **Secure APIs / MCP Tools** (`@tool` wrappers over authenticated banking backends) |
| **Dashboard** | Displays consolidated financial position, insights, and execution trace | **Front-End Application** (e.g., Gradio UI as demonstrated in `09_capstone_gradio_app.py`) |

---

## 3. Hybrid Coordination Architecture (3 Patterns in One Graph)

### Pattern A: Router (Fast Path for Single-Domain Queries)
- **Trigger:** Query maps clearly to 1 specialist (e.g., *"Show my last 5 savings debits"*).
- **Flow:** `START -> master_classifier -> agent_node -> reflection_check -> master_presenter -> END`
- **Benefit:** Low latency, minimal token cost, zero unnecessary tool calls in unrelated domains.

### Pattern B: Orchestrator (Parallel Fan-Out via `Send`)
- **Trigger:** Query spans 2–5 domains (e.g., *"Show my complete financial position"* or *"Can I afford my home goal given my mutual funds and card debt?"*).
- **Flow:** `START -> master_planner -> [Send(agent_1), Send(agent_2), ... Send(agent_5)] -> consolidator -> reflection_check -> END`
- **Key Mechanism (`Send` API):** As shown in `06_orchestrator_and_workers.py`, a worker launched via `Send("worker_node", payload)` receives **only** its private packet (`customer_session`, `subtask`, `constraints`) rather than the entire shared graph state—guaranteeing strict data minimization.

### Pattern C: Supervisor (Dynamic Loop & Reflection)
- **Trigger:** Specialist outputs are incomplete, conflicting, stale, or require follow-up from another specialist (e.g., Goal Manager finds a shortfall and needs Mutual Fund Manager to check SIP capacity or Savings Manager to check monthly surplus).
- **Flow:** `reflection_check -> (incomplete/conflict) -> master_supervisor -> targeted agent re-query -> reflection_check`
- **Safety Rail:** Enforces a deterministic iteration cap (e.g., `MAX_ROUNDS`), returning a transparent disclosure of any unresolved/missing data rather than looping infinitely.

---

## 4. State Schema Design (Conceptual LangGraph State)

Drawing directly from Mission 7's `TypedDict` + `operator.add` reducer pattern:

```python
class BankingSystemState(TypedDict):
    # Authorized session context
    customer_id: str
    session_authorized: bool
    user_query: str

    # Routing & Orchestration
    coordination_mode: Literal["router", "orchestrator", "supervisor"]
    target_agents: list[str]

    # Specialist outputs (parallel-safe via reducer or keyed slots)
    savings_summary: dict
    investment_summary: dict
    goals_summary: dict
    mutual_fund_summary: dict
    credit_card_summary: dict

    # Dashboard & Verification
    dashboard_payload: dict
    validation_passed: bool
    validation_notes: str
    rounds: int

    # Audit & Observability
    audit_trace: Annotated[list[str], operator.add]
    final_response: str
```

### Why Reducers (`Annotated[list, operator.add]`) Matter
When multiple specialists execute in parallel via `Send`, they cannot safely overwrite the same list key simultaneously. Using `operator.add` (as in `06_orchestrator_and_workers.py` and `09_capstone_gradio_app.py`) lets every parallel agent append its audit trace entry and section output cleanly without race conditions.

---

## 5. Subgraph Scalability ("Teams of Teams")

As demonstrated in `10_bonus_teams_of_teams.py`, each of the 5 banking specialists does not have to be a single ReAct loop—it can itself be a **compiled LangGraph subgraph**:
- Inside **Agent 4 (Mutual Fund Specialist)**, internal nodes could fetch holdings -> compute cap/sector exposure -> detect fund overlap -> summarize risk, returning *only* a clean structured summary to the Master Agent.
- The Master Agent never sees intermediate scratch work—preserving **context isolation** and keeping parent prompts short and accurate.

---

## 6. Governance, Security & Compliance Controls

1. **Session-Scoped Authorization:** Agents only query data tied to the authenticated `customer_id` for the current session; cross-customer access is blocked at the tool/API layer.
2. **Zero Fabrication Rule:** Every specialist prompt explicitly prohibits inventing balances, NAVs, returns, or transactions. Missing fields must be surfaced explicitly with timestamps and currency.
3. **Read-Only Default & Human-in-the-Loop for Writes:** No agent may autonomously execute fund transfers, loan approvals, mutual fund redemptions/switches, or credit card payments without explicit customer confirmation and step-up authentication.
4. **PII & Credential Redaction:** Agent 5 (Credit Card Manager) must never expose full card numbers, CVVs, PINs, or auth tokens.
5. **Double-Counting Prevention:** The Master Agent's consolidation/reflection logic reconciles overlapping holdings (e.g., verifying whether Mutual Funds reported by Agent 4 are already included in Investment Portfolio totals from Agent 2) before calculating **Estimated Net Financial Position**.
6. **Full Audit Trail:** Every routing decision, agent handoff, tool call, and validation pass/fail is appended to `audit_trace` for compliance review and fraud escalation.
