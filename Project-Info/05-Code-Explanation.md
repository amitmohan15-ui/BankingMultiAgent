# Code Explanation — Inside the `mission7` LangGraph Codebase

This document explains the actual Python files in the `mission7` workspace and shows how each building block maps directly to the **Banking Multi-Agent Personal Financial Management System**.

---

## 1. Shared Infrastructure Files

### `models.py` — Unified LLM Provider Configuration
- Loads `.env` from the workspace directory (`load_dotenv(..., override=True)`).
- Supports two providers without modifying any lab code:
  - **Groq** (`GROQ_API_KEY`): uses `ChatGroq` with `GROQ_MODEL = "openai/gpt-oss-120b"`, `reasoning_effort="low"`, `max_retries=8`, and adds `+ 700` to `max_tokens` to leave headroom for reasoning tokens.
  - **DeepSeek** (`DEEPSEEK_API_KEY` when `GROQ_API_KEY` is empty): uses `ChatDeepSeek` with `DEEPSEEK_MODEL = "deepseek-chat"`.
- Exports `which_provider()` and `get_model(temperature=0.0, max_tokens=500)`.

### `graph_view.py` — Automatic Graph Visualization
- Exposes `show(graph, title="The graph", image_name=None)`.
- Unless `SAVE_GRAPH_IMAGES=false` in `.env`, calls `graph.get_graph().draw_mermaid_png()` to save a `.png` diagram beside the script.
- Falls back gracefully to `draw_ascii()` or `draw_mermaid()` if offline.

### `00_setup_check.py` — Environment & Plumbing Verifier
- Verifies Python `>= 3.11`, required packages (`langgraph`, `langchain`, `gradio`, `fastapi`, `requests`, `dotenv`), `.env` presence, and API key availability.
- Builds and invokes a minimal 2-node `StateGraph` (`step_one -> step_two`) and sends a tiny `"Reply with exactly: ready"` probe to the configured LLM provider.

---

## 2. Core Building Blocks (`01` to `04`)

| File | Concept | Key Code Mechanism | Banking System Equivalent |
|---|---|---|---|
| `01_two_llm_steps_in_a_line.py` | **LLM Steps & Shared State** | `ReplyState(TypedDict)` shared between `resolver` (drafts reply) and `checker` (enforces 6 `RULES`, returns `final` + `checker_note`). | Separating response generation from compliance/policy checking. |
| `02_what_the_node_reads.py` | **Scoped State Reads** | `packet_for_checker(state)` toggles `SCOPED` (`False` = full `history` + `complaint` + `rules` + `draft` vs. `True` = only `rules` + `draft`), comparing `packet_words`. | Context isolation: Savings Agent never sees Credit Card history. |
| `03_agent_with_tools_as_a_node.py` | **Real Agent Inside a Node** | Uses `@tool` (`reset_password`, `check_vpn`) + `create_agent(model, tools, system_prompt)` wrapped inside a single `StateGraph` node `helpdesk`. | Each of Agents 1–5 runs its own ReAct tool loop inside one graph node. |
| `04_the_decision_step.py` | **Structured Decision Step** | `Choice(BaseModel)` with `reason: str` before `desk: Literal["it", "finance"]`, bound via `model.with_structured_output(Choice)`. | Master Agent making deterministic routing/supervision choices code can branch on. |

> **Why `reason` comes before the choice field:** Putting `reason` first in Pydantic models (`Choice` in `04`, `Decision` in `07`) prompts the model to articulate its reasoning before committing to a `Literal[...]` selection.

---

## 3. The Three Multi-Agent Coordination Patterns (`05` to `07`)

### `05_router_and_specialists.py` — Pattern 1: Router
**Graph:** `START -> router -> (it_desk | finance_desk) -> END`
- **State (`DeskState`):** `request`, `desk`, `answer`.
- **Router (`router` node):** Uses `model.with_structured_output(Choice)` to classify the request into `"it"` or `"finance"`. Calls zero tools.
- **Conditional Edge (`choose_desk`):** Reads `state["desk"]` and dispatches to either `it_desk` (tools: `reset_password`, `check_vpn`) or `finance_desk` (tools: `claim_status`, `reimbursement_limit`).
- **Banking Mapping:** Single-domain customer queries (e.g., *"What is my savings balance?"*) route straight to Agent 1 without invoking Agents 2–5.

### `06_orchestrator_and_workers.py` — Pattern 2: Orchestrator (`Send` API)
**Graph:** `START -> planner -> [worker ...] -> combiner -> END`
- **State (`BriefState` vs. `WorkerState`):**
  - `BriefState` holds `objective`, `plan`, `sections: Annotated[list, operator.add]`, `brief`.
  - `WorkerState` holds only `objective`, `title`, `instruction`.
- **Dynamic Fan-Out (`fan_out`):** Iterates over `state["plan"]` and returns a `list[Send]`—spawning one parallel `worker` node per subtask with *only* its private 3-key payload.
- **Worker (`worker_agent`):** A `create_agent` instance equipped with `@tool def lookup(topic)` over `PROJECT_FILE`, appending `"## title\n..."` to `sections` via `operator.add`.
- **Combiner (`combiner`):** Merges all parallel `sections` into a single ~150-word `brief`.
- **Banking Mapping:** Multi-domain queries (e.g., *"Show my complete financial position"*) use `Send` to fan out across Agents 1–5 in parallel and merge their outputs into the Unified Dashboard.

### `07_supervisor_loop.py` — Pattern 3: Supervisor Loop
**Graph:** `START -> supervisor -> (researcher | writer) -> supervisor -> ... -> END`
- **State (`TeamState`):** `task`, `log: Annotated[list, operator.add]`, `next_worker`, `rounds: Annotated[int, operator.add]`.
- **Supervisor (`supervisor` node):** Reads `state["log"]`, computes deterministic code flags (`have_facts`, `have_draft`), and uses `supervisor_model = model.with_structured_output(Decision)` to pick `"researcher"`, `"writer"`, or `"FINISH"`, incrementing `rounds` by `1`.
- **Safety Rail (`route`):** Terminates immediately (`"done"`) if `state["rounds"] >= MAX_ROUNDS` (`5`) or `state["next_worker"] == "FINISH"`.
- **Banking Mapping:** Master Agent inspects specialist outputs, detects missing/conflicting metrics (e.g., potential asset overlap or missing SIP detail), loops back to a specialist, and stops safely at `MAX_ROUNDS`.

---

## 4. Capstone & Bonus Patterns (`09`, `10`, `12`)

### `09_capstone_gradio_app.py` — Capstone Web Application ("The Proposal Desk")
**Graph:** `START -> planner -> [Send("writer", ...)] -> assemble -> reviewer -> (rewrite -> assemble | done -> END)`
Combines **Orchestrator (`Send` fan-out)** + **Tool-Using Agents (`writer_agent` with `company_facts`)** + **Reflection/Revision Loop (`reviewer` -> `after_review`)** behind a **Gradio** web UI:
- **`ProposalState`:** `request`, `plan`, `sections` (`operator.add`), `proposal`, `passed`, `note`, `rewrites`, `trace` (`operator.add`).
- **`MAX_REWRITES = 2`:** Caps revision loops between `reviewer` and `assemble`.
- **UI (`gr.Blocks`):** Displays the compiled graph image (`09_capstone_app.png`), live execution `trace` bullets, example prompts, review status, and final output on `http://127.0.0.1:7873` (via `pick_port(7873)`).
- **Banking Mapping:** Directly mirrors how a **Banking Front-End Dashboard** renders the graph, execution audit trace, quality status, and unified financial report.

### `10_bonus_teams_of_teams.py` — Hierarchical Subgraphs
- Compiles two independent subgraphs (`engineering_team` with `EngineeringState`, `marketing_team` with `MarketingState`) and wraps them as single nodes (`run_engineering`, `run_marketing`) inside a parent `OfficeState` graph.
- Demonstrates **subgraph context isolation**: intermediate `diagnosis` and `rough_draft` never leak into the parent state.

### `12_bonus_reviewers_and_votes.py` — Parallel Reviewers & Majority Vote
- Fans out a draft to three parallel reviewer nodes (`reviewer_1`, `reviewer_2`, `reviewer_3`) that each cast a structured `Vote(passed, problems)`.
- `tally` checks if `>= 2` of the last 3 votes passed; otherwise increments `rewrites` (capped by `MAX_REWRITES = 2`) and loops back to `draft`.
- **Banking Mapping:** High-stakes compliance checks (e.g., fraud, suitability, or regulatory disclosure verification) can require consensus across multiple independent checker nodes.

---

## 5. Banking Multi-Agent Implementation (`banking_multi_agent/` & `banking_gradio_app.py`)

Applying all of the Mission 7 patterns above, the runnable banking system is organized into:

| File | Responsibility |
|---|---|
| `banking_multi_agent/data.py` | Session-authorized mock INR records for `CUST-1001` with strict separation between Direct Investments (Agent 2) and Mutual Fund folios (Agent 4). |
| `banking_multi_agent/tools.py` | Domain-isolated read-only `@tool` functions (`get_savings_account_summary`, `get_savings_transactions`, `get_investment_portfolio_summary`, `get_financial_goals_progress`, `get_mutual_fund_portfolio`, `get_credit_card_summary`) with customer authorization checks and masked card data. |
| `banking_multi_agent/agents.py` | Builds Agents 1–5 (`SPECIALIST_SPECS` + `build_specialists()`) via `create_agent`, giving each specialist only its own tools and governance prompt. |
| `banking_multi_agent/graph.py` | Combines **Router** (`len(agents) == 1`), **Orchestrator** (`Send("specialist_worker", ...)` parallel fan-out), **Master Consolidation** (`compute_verified_dashboard_metrics` preventing double-counting), and **Supervisor Reflection Loop** (`supervisor_review` -> `after_review` capped by `MAX_ROUNDS = 2`). |
| `banking_gradio_app.py` | Gradio web UI (`http://127.0.0.1:7874+`) showing the compiled LangGraph diagram, live `audit_trace`, Unified Customer Financial Dashboard table, Master Agent response, and behind-the-scenes specialist reports. |
| `test_banking_system.py` | Verifies tool accuracy, authorization/PII masking, net-worth math, graph compilation, and optional `--live` LLM execution. |
