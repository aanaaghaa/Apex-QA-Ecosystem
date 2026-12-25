
# Apex QA Ecosystem — Multi-Stage LangGraph & Playwright AI Test Automation

An autonomous, multi-stage Agentic QA Pipeline built with LangGraph, LangChain, Google Gemini, and Playwright (TypeScript) that transforms raw Gherkin BDD requirements and live application DOMs into a deterministic, CI-ready Page Object Model (POM) test suite.

## Architecture Overview
To improve selector reliability and reduce token usage on large DOMs, this pipeline separates generation and verification into **4 gated stages**:

```text
[Live Web App] ──► Stage 1: DOM Compression & Deterministic Audit (~75% token reduction)
                        │
                        ▼
[BDD .feature] ──► Stage 2: Grounded Scenario Synthesis (Positive, Negative, Boundary, Concurrency)
                        │
                        ▼
[Chromium Live] ─► Stage 2.5: Live Browser ARIA Snapshot Explorer (Runtime Grounding)
                        │
                        ▼
[Playwright TS] ─► Stage 3: 2-Phase POM & Spec Generator ──► TypeScript Compiler & Playwright Audit
                                                                    │
                                                            [HITL Git Commit]
                                                                    │
                                                                    ▼
                                                       Jenkins CI/CD (Deterministic)
```

## Key Engineering Highlights

`* **`** Deterministic DOM Compression (manual/nodes/DOM_Compressor.py):** Strips non-interactive noise while preserving data-test, ARIA roles, form structures, and routing attributes—reducing LLM input tokens by ~75% with a fail-fast completeness audit.
`* **`** Grounded BDD Expansion Matrix (manual/nodes/Test_Scenario_Generator.py):** Expands high-level feature files into structured JSON test plans covering Positive E2E, Negative Validation, Boundary Stress, and API-UI Concurrency scenarios.
`* **`** Live ARIA Browser Exploration (manual/nodes/Live_Explorer.py):** Probes live application flows using Playwright's accessibility tree (ariaSnapshot()) to capture dynamic wizard transitions and dropdown options before code generation.
`* **`** 2-Phase POM & Spec Synthesis (manual/nodes/Automation_Code_Generator.py):** Generates modular TypeScript Page Objects (HomePage, LoginPage, CheckoutPage, ProfilePage), REST API helpers (apiHelper.ts), and Playwright specs (guest_checkout.spec.ts, hybrid_resiliency.spec.ts) using extracted <form>-to-submit contracts.
`* **`** Human-in-the-Loop (HITL) & Deterministic CI (Jenkinsfile):** AI generates ~90% of the test architecture and boilerplate; SDET review locks in multi-step edge cases so CI/CD executes 8/8 passing Playwright tests deterministically with zero LLM calls at runtime.

## Project Structure
```text 
toolshop_langgraph/
├── automation/
│   ├── pages/
│   │   ├── BasePage.ts
│   │   ├── CheckoutPage.ts
│   │   ├── HomePage.ts
│   │   ├── LoginPage.ts
│   │   └── ProfilePage.ts
│   ├── playwright-report/
│   │   └── index.html
│   ├── test-results/
│   │   └── results.json
│   ├── tests/
│   │   ├── guest_checkout.spec.ts
│   │   └── hybrid_resiliency.spec.ts
│   ├── utils/
│   │   └── apiHelper.ts
│   ├── package.json
│   ├── playwright.config.ts
│   └── tsconfig.json
├── compressed_html/
│   └── page_*.html (10 audited page snapshots)
├── generated_scenarios/
│   ├── expanded_scenarios.feature
│   ├── live_exploration_trace.json
│   └── structured_test_plan.json
├── manual/
│   ├── nodes/
│   │   ├── Automation_Audit.py
│   │   ├── Automation_Code_Generator.py
│   │   ├── DOM_Compressor.py
│   │   ├── DOM_Compressor_Audit.py
│   │   ├── Live_Explorer.py
│   │   ├── Self_Healer.py
│   │   ├── Self_Healer_Audit.py
│   │   ├── Test_Scenario_Audit.py
│   │   └── Test_Scenario_Generator.py
│   ├── config.py
│   ├── graph.py
│   ├── prompt.py
│   └── state.py
├── requirements/
│   ├── api_endpoints.json
│   ├── checkout_revenue.feature
│   └── hybrid_resiliency.feature
├── Jenkinsfile
├── readme.md
├── requirements.txt
└── run.py 
```

## Quickstart

### 1. Prerequisites

• ** Python 3.11+ & Node.js 20+**
• Target application running locally (e.g., Practice Software Testing at http://localhost:4200 and API at http://localhost:8091)

### 2. Environment Setup
```bash
cp .env.example .env
# Add your GEMINI_API_KEY, APP_BASE_URL, and API_BASE_URL to .env

pip install -r requirements.txt
cd automation && npm install && npx playwright install chromium && cd ..
```
### 3. Run the AI Generation Pipeline
```bash python run.py```

### 4. Run Deterministic Playwright Suite & View Report
```bash
cd automation
npx playwright test
npx playwright show-report
```
