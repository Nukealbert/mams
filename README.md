# MAMS — Multi-Agent Migration System

> **Automated full-stack web app migration powered by Claude AI (or local Ollama models) — targeting ≥95% accuracy.**

MAMS decomposes complex framework migrations into 8 isolated, sequenced agents. Each agent owns one domain, validates its own gate condition, and feeds a structured failure report back into the next attempt — up to 3 recursive self-healing iterations before escalating to a human.

---

## Supported Migration Paths (v1)

| From | To |
|---|---|
| Create React App (CRA) | Vite + React 18 |
| Next.js Pages Router | Next.js App Router |
| Next.js 12 | Next.js 14+ |
| React Router v5 | React Router v6 |
| Redux (legacy) | Redux Toolkit (RTK) |
| Styled Components | CSS Modules |
| MUI v4 | MUI v5 |
| Tailwind v2 | Tailwind v3 |
| Express.js | Fastify |
| Sequelize | Prisma |
| Jest | Vitest |
| Node.js 14/16 | Node.js 20 LTS |
| Webpack 4/5 | Vite + SWC |
| Babel | SWC |

---

## How It Works

```
IDLE → SNAPSHOT → INFRA → FRONTEND_LOGIC → FRONTEND_UI → BACKEND_LOGIC → BACKEND_API → QA → ACCURACY_GATE → DONE
```

**8 Agents, each with a hard gate:**

| Agent | Phase | Gate Condition |
|---|---|---|
| `00_archaeologist` | SNAPSHOT | All 7 snapshots written |
| `01_infrastructure` | INFRA | Build compiles with zero errors |
| `02_frontend_logic` | FRONTEND_LOGIC | Zero TypeScript errors |
| `03_frontend_ui` | FRONTEND_UI | Visual delta < 1%, SEO preserved |
| `04_backend_logic` | BACKEND_LOGIC | All unit tests pass |
| `05_backend_api` | BACKEND_API | Contract tests pass (zero breaking changes) |
| `06_qa_testing` | QA | E2E pass rate ≥ 95% |
| `07_aggregator` | ACCURACY_GATE | Weighted score ≥ 95% |

**Accuracy gate weights:**
- Build: 20% · Contract: 25% · Hydration: 15% · Visual: 15% · E2E: 15% · SEO: 10%

**Recursive self-healing:** failed gates trigger a re-run with full failure context appended (max 3 iterations → human escalation).

---

## Quick Start

### 1. Clone & install

```bash
git clone https://github.com/YOUR_USERNAME/mams.git
cd mams
pip install -r requirements.txt
playwright install chromium   # optional — for screenshots & E2E
```

### 2. Configure your LLM

**Option A — Anthropic Claude (recommended):**
```bash
cp .env.example .env
# Edit .env and set: ANTHROPIC_API_KEY=sk-ant-...
```

**Option B — Ollama (local, no API key):**
```bash
# Install Ollama: https://ollama.com
ollama pull codellama   # or llama3, deepseek-coder, etc.
# In the UI: select Ollama, set base URL + model name
```

### 3. Run

```bash
streamlit run app.py
```

Open **http://localhost:8501** in your browser.

---

## UI Walkthrough

| Tab | What you do |
|---|---|
| **Configure** | Set project path, source stack, target stack |
| **Run Migration** | Pick LLM, test connection, hit Start |
| **Results & Reports** | View accuracy gate scores, failure reports, download migration log |

The sidebar lets you switch between **Claude Sonnet 4.6**, **Claude Opus 4.6**, or any **Ollama model** at any time.

---

## Project Structure

```
mams/
├── app.py                   # Streamlit UI
├── orchestrator.py          # FSM controller
├── mams_types.py            # Shared data models
├── config.py                # Migration config + validation
├── llm_client.py            # LLM abstraction (Anthropic + Ollama)
│
├── agents/
│   ├── base_agent.py        # Base class — logging, snapshots, file I/O, LLM helpers
│   ├── agent_00_archaeologist.py
│   ├── agent_01_infrastructure.py
│   ├── agent_02_frontend_logic.py
│   ├── agent_03_frontend_ui.py
│   ├── agent_04_backend_logic.py
│   ├── agent_05_backend_api.py
│   ├── agent_06_qa_testing.py
│   └── agent_07_aggregator.py
│
├── protocols/               # Enforcement rules injected into agent prompts
│   ├── hydration_rules.py   # H1-H5: SSR/client boundary rules
│   ├── api_contract_rules.py # A1-A5: Zero-drift API contract rules
│   ├── css_migration_rules.py # C1-C6 + Tailwind/MUI class maps
│   └── error_contract_rules.py # E1-E5: Error shape preservation
│
├── .env.example             # Template — no real keys
├── requirements.txt
└── .gitignore
```

**Generated at runtime (gitignored):**
```
migrated/<project-name>/    ← Migrated output (never touches source)
snapshots/                  ← READ-ONLY ground truth after Phase 0
reports/                    ← Failure reports + accuracy gate results
```

---

## Open Source — No API Keys in Code

MAMS is designed to be fully open source:
- **No keys are hardcoded anywhere** in this repo
- API keys are entered in the Streamlit sidebar (password field, session-only) or via a local `.env` file
- `.env` is in `.gitignore` — it is never committed

---

## Requirements

```
Python 3.10+
anthropic>=0.40.0
streamlit>=1.40.0
pydantic>=2.0.0
python-dotenv>=1.0.0
requests>=2.31.0
playwright>=1.40.0   # optional
Pillow>=10.0.0
semver>=3.0.0
rich>=13.0.0
```

---

## Contributing

PRs welcome! Areas where contributions are most valuable:
- New migration paths (e.g. Angular → React, Nuxt 2 → Nuxt 3)
- Improved AST-based transformations (tree-sitter integration)
- Additional E2E flow generators
- Accuracy gate improvements

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a PR.

---

## License

MIT — see [LICENSE](LICENSE).
