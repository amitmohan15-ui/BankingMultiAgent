# Project Overview — Banking Multi-Agent Personal Financial Management System

## 1. Executive Summary

The **Banking Multi-Agent Personal Financial Management System** is an AI-powered personal banking architecture where a single front-facing **Master Agent (Personal Banking Manager)** serves as the customer's sole point of contact and coordinates **five specialized banking agents** behind the scenes to deliver a verified, unified **Personal Financial Dashboard**.

Instead of relying on a single monolithic LLM prompt, the system applies the **LangGraph Multi-Agent Patterns** taught in **Mission 7**—combining **Router**, **Orchestrator**, and **Supervisor** patterns into one cohesive, auditable banking assistant.

---

## 2. Problem Statement: Why One Prompt Is Not Enough

In personal banking, a customer's financial life spans multiple distinct domains:
- Liquid cash & bank transactions (Savings)
- Direct investment holdings (Investments)
- Long-term life milestones (Financial Goals)
- Pooled market exposure & SIPs (Mutual Funds)
- Short-term credit, billing cycles & utilization (Credit Cards)

Putting all domain rules, compliance checks, calculation logic, and API tools into **one giant prompt** causes four well-known failures:
1. **Context Overload & Distraction:** Irrelevant account history distracts the model and degrades accuracy (demonstrated in `02_what_the_node_reads.py`).
2. **Tool Confusion:** An agent holding tools from five different departments can call the wrong tool or leak responsibilities across boundaries.
3. **No Independent Verification:** When the same model call fetches data and formats the answer, errors and missing data go unchecked (demonstrated in `01_two_llm_steps_in_a_line.py`).
4. **Sequential Bottlenecks:** Fetching five domains one-by-one is slow unless parallel execution is orchestrated.

---

## 3. Proposed Solution: Master Agent + Five Specialists

The customer interacts **only** with the **Master Agent**, which behaves like a seasoned personal banking relationship manager. Behind the scenes, five specialized agents operate on strictly scoped context and domain-specific tools/APIs:

| Agent | Role | Core Domain & Responsibilities |
|---|---|---|
| **Master Agent** | Personal Banking Manager (Supervisor Node) | Single point of contact; classifies intent, routes or fans out to specialists, validates completeness, resolves gaps, and renders the Unified Financial Dashboard. |
| **Agent 1** | Savings Account Manager | Account details, balances, available balance, credits/debits, transaction history, monthly income vs. expenditure, unusual activity flags, statements. |
| **Agent 2** | Investment Account Manager | Investment account details, holdings & valuations, purchase info, investment transactions, asset allocation, performance, asset concentration. |
| **Agent 3** | Financial Goal Manager | Goal creation & tracking (retirement, education, home, emergency), target amounts/dates, mapped investments, progress %, gap & periodic savings estimates. |
| **Agent 4** | Mutual Fund Specialist | Mutual fund holdings, invested vs. current value, equity/debt/hybrid split, market-cap (large/mid/small) & sector exposure, SIPs, fund overlap, risk & historical returns. |
| **Agent 5** | Credit Card Manager | Card details (masked), credit limits, outstanding balance, billing cycles & due dates, utilization %, spending by category, payment history, rewards, unusual spend alerts. |

---

## 4. The Three Coordination Patterns Combined

The Master Agent dynamically selects the right coordination strategy based on the customer's query:

1. **Router Pattern (Single-Domain Requests)**
   - *When used:* The customer asks about one specific domain (e.g., *"What is my savings account balance?"* or *"When is my credit card bill due?"*).
   - *How it works:* LLM structured classification sends the request directly to the single matching specialist agent.

2. **Orchestrator Pattern (Multi-Domain Parallel Fan-Out)**
   - *When used:* The customer asks for a broad or cross-domain view (e.g., *"Show me my complete financial position"*).
   - *How it works:* Using LangGraph's `Send` API, the Master Agent invokes multiple relevant specialists in parallel—each receiving only its own scoped slice—and consolidates their outputs.

3. **Supervisor Pattern (Validation, Reflection & Multi-Step Loop)**
   - *When used:* Complex requests requiring quality checks, missing-data resolution, or cross-agent follow-ups.
   - *How it works:* After specialists return structured outputs, a review/validation step checks completeness and consistency. If data is missing or ambiguous, it loops back to request clarification from the relevant agent (up to a strict iteration limit) before finalizing the response.

---

## 5. Unified Customer Financial Dashboard

Whenever a consolidated financial view is requested, the Master Agent maintains and presents a structured dashboard covering:

- **Customer Profile** (authorized session context)
- **Liquidity:** Savings account balance, monthly credits & debits
- **Investments:** Total investment portfolio value & allocation
- **Mutual Funds:** Total mutual fund exposure, category/cap/sector mix & active SIP commitments
- **Financial Goals:** Goal targets, current progress, and completion percentages
- **Liabilities:** Credit card outstanding balances, limits, utilization, and upcoming due dates
- **Net Position Summary:**
  - Total Verified Assets
  - Total Verified Liabilities
  - Estimated Net Financial Position *(computed without double-counting assets held across accounts)*
- **Alerts & Reminders:** Unusual transactions, high credit utilization, upcoming card due dates, goal shortfalls, or outdated/missing data notices.

---

## 6. End-to-End Customer Scenario

**Customer Query:**
> *"Show me my overall financial position and tell me how I am doing against my financial goals."*

**How the System Executes It:**
1. **Understand & Plan (Master Agent):** Recognizes this is a multi-domain portfolio + goals request requiring all five specialists.
2. **Parallel Fan-Out (Orchestrator / `Send` API):**
   - **Agent 1** fetches savings balance and monthly cashflow.
   - **Agent 2** fetches investment account holdings and valuation.
   - **Agent 3** fetches goal targets, deadlines, and linked progress.
   - **Agent 4** fetches mutual fund valuations, SIPs, and risk/overlap metrics.
   - **Agent 5** fetches credit card outstanding balances, limits, and due dates.
3. **Review & Validate (Supervisor / Reflection):** Checks that all five outputs include verified values, timestamps, and currency, and ensures mutual funds aren't double-counted inside total investments if already aggregated.
4. **Consolidate & Respond (Master Agent):** Computes Total Assets, Total Liabilities, and Net Financial Position, highlights goal gaps and alerts, confirms whether the customer's needs are met, and offers next steps—all in clear, jargon-free language.

---

## 7. Relationship to the `mission7` Codebase

This `mission7` repository provides the **exact LangGraph foundations** used to build such a system:
- **Structured Decisions** (`04_the_decision_step.py`) -> Request classification & supervisor routing
- **Tool-Using Specialist Agents** (`03_agent_with_tools_as_a_node.py`) -> Domain agents with isolated tools
- **Router Graph** (`05_router_and_specialists.py`) -> Single-specialist dispatch
- **Orchestrator Graph** (`06_orchestrator_and_workers.py`) -> `Send` API parallel fan-out & combiner
- **Supervisor Loop** (`07_supervisor_loop.py`) -> Iterative review & `MAX_ROUNDS` safety rail
- **Gradio Web App** (`09_capstone_gradio_app.py`) -> Front-end dashboard with live execution trace & team diagram
- **Teams of Teams & Voting** (`10_bonus_teams_of_teams.py`, `12_bonus_reviewers_and_votes.py`) -> Subgraph isolation & multi-checker validation

See [05-Code-Explanation.md](./05-Code-Explanation.md) for the full code walkthrough.
