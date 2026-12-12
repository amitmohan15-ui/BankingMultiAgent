# Banking Multi-Agent Personal Financial Management System — Project Info

Welcome to the **Project-Info** documentation hub. This folder contains complete, presentation-ready documentation explaining the **Banking Multi-Agent Personal Financial Management System** design and how it builds directly on the **LangGraph Multi-Agent Patterns** implemented in this `mission7` workspace.

---

## Documentation Index

| File | Purpose | Best For |
|---|---|---|
| [01-Project-Overview.md](./01-Project-Overview.md) | Vision, problem statement, 5 specialized banking agents, Unified Financial Dashboard, and customer walkthrough | Executives, stakeholders, interviews, project demos |
| [02-AI-Architecture.md](./02-AI-Architecture.md) | Hybrid **Router + Orchestrator + Supervisor** architecture, component mapping, LangGraph state & context isolation, governance | Architects, AI engineers, technical reviewers |
| [03-Flow-Diagrams.md](./03-Flow-Diagrams.md) | Visual Mermaid flowcharts, sequence diagrams, and state transitions for all three patterns and end-to-end banking queries | Visual explanations, slides, walkthroughs |
| [04-Agent-Specifications-and-Prompts.md](./04-Agent-Specifications-and-Prompts.md) | Full system prompts, responsibilities, tools, and security guardrails for the Master Agent and Agents 1–5 | Prompt engineers, developers building the banking nodes |
| [05-Code-Explanation.md](./05-Code-Explanation.md) | Detailed breakdown of the `mission7` Python codebase (`models.py`, `graph_view.py`, labs `00`–`12`, Gradio capstone) and how each pattern works in code | Developers studying or extending the LangGraph implementation |
| [06-Setup-and-Presentation-Guide.md](./06-Setup-and-Presentation-Guide.md) | How to run the codebase (`uv`, Groq/DeepSeek `.env`, Gradio UI), plus a 2-minute pitch & Q&A cheat sheet | Presenters, demos, onboarding new contributors |

---

## At a Glance: Implemented Base vs. Target Banking System

To keep documentation accurate and easy to explain:

1. **Implemented in This Workspace (`mission7`):**
   - A progressive **LangGraph Multi-Agent** codebase (`00_setup_check.py` through `12_bonus_reviewers_and_votes.py`) powered by **Groq** (`openai/gpt-oss-120b`) or **DeepSeek** (`deepseek-chat`) via `models.py`.
   - Core architectural patterns implemented as runnable graphs:
     - **Router Pattern** (`05_router_and_specialists.py`)
     - **Orchestrator Pattern with `Send` API** (`06_orchestrator_and_workers.py`)
     - **Supervisor Loop Pattern** (`07_supervisor_loop.py`)
     - **Gradio Web Capstone** (`09_capstone_gradio_app.py`) combining Planning -> Parallel `Send` Workers with `@tool` -> Assembly -> Reviewer Loop -> Live UI Trace.
     - **Subgraphs & Majority Voting** (`10_bonus_teams_of_teams.py`, `12_bonus_reviewers_and_votes.py`).

2. **Runnable Banking Multi-Agent Implementation (`banking_multi_agent/` & `banking_gradio_app.py`):**
   - Implements the **Banking Multi-Agent Personal Financial Management System** in Python + LangGraph:
     - **Master Agent (`master_plan`, `master_consolidate`, `supervisor_review`)** acting as the customer's single point of contact.
     - **Five Specialist Agents (`banking_multi_agent/agents.py`, `banking_multi_agent/tools.py`)**: Savings Account Manager, Investment Account Manager, Financial Goal Manager, Mutual Fund Specialist, and Credit Card Manager.
     - **Gradio Web Dashboard (`banking_gradio_app.py`)** displaying the graph, audit trace, verified financial metrics, and specialist outputs.
     - **Verification Suite (`test_banking_system.py`)** testing tools, security masking, net-worth math, and live graph runs.

---

## Quick 30-Second Explanation

> *"Instead of forcing one giant AI prompt to handle savings, investments, goals, mutual funds, and credit cards all at once, our system uses a **Master Banking Agent** built on **LangGraph**. For simple questions, it acts as a **Router** to one specialist. For full financial reviews, it acts as an **Orchestrator** using LangGraph's `Send` API to run all five banking agents in parallel. Finally, it acts as a **Supervisor** with a reflection/validation check to catch missing data, prevent hallucinations, and present one unified Personal Financial Dashboard."*
