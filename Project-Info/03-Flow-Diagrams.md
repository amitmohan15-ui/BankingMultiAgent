# Flow Diagrams — Multi-Agent Banking System & Mission 7 Graphs

This document provides visual flow diagrams for explaining the **Banking Multi-Agent Personal Financial Management System** and the underlying **LangGraph execution patterns**.

---

## 1. Overall Hybrid Architecture (Master Agent + 5 Specialists + Dashboard)

This diagram shows how a customer request enters the **Master Agent**, chooses between **Router** (single agent) or **Orchestrator** (parallel `Send` fan-out), passes through the **Supervisor / Reflection** quality gate, and renders the **Unified Customer Financial Dashboard**.

```mermaid
flowchart TD
    U["Customer Query via Banking UI"] --> AUTH["Session Auth and Customer Context"]
    AUTH --> MA["Master Agent: Personal Banking Manager"]

    MA -->|"Pattern A: Single Domain"| R["Router: LLM Classification"]
    MA -->|"Pattern B: Multi-Domain"| O["Orchestrator: Parallel Send API"]

    R -->|"Pick 1 Specialist"| S_PICK["Selected Specialist Node"]

    O -->|"Send Slice 1"| A1["Agent 1: Savings Account Manager"]
    O -->|"Send Slice 2"| A2["Agent 2: Investment Account Manager"]
    O -->|"Send Slice 3"| A3["Agent 3: Financial Goal Manager"]
    O -->|"Send Slice 4"| A4["Agent 4: Mutual Fund Specialist"]
    O -->|"Send Slice 5"| A5["Agent 5: Credit Card Manager"]

    A1 --> T1["Secure Savings APIs / MCP Tools"]
    A2 --> T2["Secure Investment APIs / MCP Tools"]
    A3 --> T3["Goal Tracking Store / Calculators"]
    A4 --> T4["Mutual Fund & SIP Analytics Tools"]
    A5 --> T5["Masked Card & Billing APIs"]

    T1 --> A1
    T2 --> A2
    T3 --> A3
    T4 --> A4
    T5 --> A5

    S_PICK --> STATE["LangGraph Shared State & Audit Trace"]
    A1 --> STATE
    A2 --> STATE
    A3 --> STATE
    A4 --> STATE
    A5 --> STATE

    STATE --> CONS["Consolidator: Assets, Liabilities, Net Position"]
    CONS --> SUP["Supervisor / Reflection Node: Quality & Completeness Check"]

    SUP -->|"Pattern C: Incomplete or Conflict & Rounds <= Max"| FOLLOW["Targeted Re-Query or Clarifying Agent"]
    FOLLOW --> MA

    SUP -->|"PASS or Max Rounds Reached"| DASH["Unified Customer Financial Dashboard & Reply"]
    DASH --> U
```

---

## 2. Pattern A — Router Pattern (Single-Domain Request)

Used when the customer asks about **one** banking area (e.g., *"Show my savings account balance and last 5 transactions"*). Mirrors `05_router_and_specialists.py`.

```mermaid
flowchart LR
    START(["START"]) --> ROUTER["Master Router: Structured Output"]
    ROUTER -->|"savings"| A1["Agent 1: Savings Account"]
    ROUTER -->|"investments"| A2["Agent 2: Investment Account"]
    ROUTER -->|"goals"| A3["Agent 3: Financial Goals"]
    ROUTER -->|"mutual_funds"| A4["Agent 4: Mutual Funds"]
    ROUTER -->|"credit_card"| A5["Agent 5: Credit Card"]

    A1 --> CHECK["Master Presentation & Policy Check"]
    A2 --> CHECK
    A3 --> CHECK
    A4 --> CHECK
    A5 --> CHECK
    CHECK --> END(["END"])
```

---

## 3. Pattern B — Orchestrator Pattern (Parallel `Send` Fan-Out)

Used when the customer asks for a **complete financial position** or multi-domain synthesis. Mirrors `06_orchestrator_and_workers.py` and `09_capstone_gradio_app.py`.

```mermaid
flowchart TD
    START(["START"]) --> PLAN["Master Planner: Identify Required Domains"]
    PLAN -->|"Send Packet 1"| A1["Agent 1: Savings"]
    PLAN -->|"Send Packet 2"| A2["Agent 2: Investments"]
    PLAN -->|"Send Packet 3"| A3["Agent 3: Goals"]
    PLAN -->|"Send Packet 4"| A4["Agent 4: Mutual Funds"]
    PLAN -->|"Send Packet 5"| A5["Agent 5: Credit Card"]

    A1 -->|"operator.add update"| MERGE["Consolidator: Merge Into Unified Dashboard"]
    A2 -->|"operator.add update"| MERGE
    A3 -->|"operator.add update"| MERGE
    A4 -->|"operator.add update"| MERGE
    A5 -->|"operator.add update"| MERGE

    MERGE --> END(["END"])
```

---

## 4. Pattern C — Supervisor & Reflection Loop (Quality Gate)

Used when specialist results must be checked for completeness, double-counting, or follow-up actions before replying. Mirrors `07_supervisor_loop.py` and the review loop in `09_capstone_gradio_app.py`.

```mermaid
stateDiagram-v2
    [*] --> MasterSupervisor
    MasterSupervisor --> InvokeSpecialist : "Missing data or follow-up needed"
    InvokeSpecialist --> ReflectionCheck : "Return structured output + timestamps"
    ReflectionCheck --> MasterSupervisor : "FAIL: incomplete or inconsistency found"
    ReflectionCheck --> FinalDashboard : "PASS: verified & consistent"
    MasterSupervisor --> FinalDashboard : "Safety Rail: rounds >= MAX_ROUNDS"
    FinalDashboard --> [*]
```

---

## 5. End-to-End Sequence Diagram (Full Financial Position + Goal Check)

Customer asks: *"Show me my overall financial position and tell me how I am doing against my financial goals."*

```mermaid
sequenceDiagram
    actor Customer
    participant Master as "Master Agent (Supervisor)"
    participant A1 as "Agent 1: Savings"
    participant A2 as "Agent 2: Investments"
    participant A3 as "Agent 3: Goals"
    participant A4 as "Agent 4: Mutual Funds"
    participant A5 as "Agent 5: Credit Card"
    participant Reflect as "Reflection / Validator"

    Customer->>Master: "Show my overall financial position and goal progress"
    Master->>Master: Classify as Multi-Domain Orchestrator + Supervisor task

    par Parallel Fan-Out via Send API
        Master->>A1: Fetch savings balance, monthly credits & debits
        Master->>A2: Fetch investment holdings & valuations
        Master->>A3: Fetch goals, targets, dates & linked progress
        Master->>A4: Fetch mutual fund exposure, SIPs & risk metrics
        Master->>A5: Fetch card limits, dues, utilization & rewards
    end

    A1-->>Master: Savings summary + timestamp + currency
    A2-->>Master: Investment summary + actual vs estimated tags
    A3-->>Master: Goal progress + gap analysis + assumptions
    A4-->>Master: MF exposure + SIPs + overlap/risk warnings
    A5-->>Master: Masked card balances + utilization + due dates

    Master->>Reflect: Validate completeness & check asset double-counting
    alt Gap or Discrepancy Found
        Reflect-->>Master: FAIL (e.g., verify if MF total overlaps Investment total)
        Master->>A2: Clarify whether MF holdings are included in total investments
        A2-->>Master: Clarified breakdown (non-overlapping)
        Master->>Reflect: Re-validate consolidated numbers
    end

    Reflect-->>Master: PASS (all metrics verified)
    Master-->>Customer: Unified Personal Financial Dashboard + Goal Insights + Next Steps
```

---

## 6. Mission 7 Codebase Learning Progression

How the runnable Python labs in this repository build up step-by-step to the full Capstone and Banking Architecture:

```mermaid
flowchart LR
    L0["00: Setup Check"] --> L1["01: Two LLM Steps"]
    L1 --> L2["02: Scoped State Reads"]
    L2 --> L3["03: Agent With Tools"]
    L3 --> L4["04: Structured Decision"]
    L4 --> L5["05: Router Pattern"]
    L4 --> L6["06: Orchestrator + Send"]
    L4 --> L7["07: Supervisor Loop"]
    L5 --> L9["09: Capstone Gradio App"]
    L6 --> L9
    L7 --> L9
    L9 --> L10["10: Teams of Teams Subgraphs"]
    L9 --> L12["12: Parallel Reviewers Vote"]
```
