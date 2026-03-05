"""
MAMS — Streamlit UI
Multi-Agent Migration System — Web Interface

Run with: streamlit run app.py
"""
from __future__ import annotations

import os
import threading
import time
from pathlib import Path
from typing import Optional

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from config import (
    MigrationConfig, SourceStack, TargetStack, StackCategory,
    VALID_MIGRATION_PATHS, SOURCE_STACK_CATEGORIES, MIGRATION_DESCRIPTIONS,
)
from llm_client import LLMClient, LLMError
from orchestrator import MigrationOrchestrator
from mams_types import FSMState, LLMConfig, LLMProvider

# ─── Page config ──────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="MAMS — Multi-Agent Migration System",
    page_icon="🔄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Session state defaults ───────────────────────────────────────────────────

def _init_state():
    defaults = {
        "running": False,
        "logs": [],
        "current_state": FSMState.IDLE.value,
        "gate_result": None,
        "error": None,
        "orchestrator": None,
        "phase_statuses": {},
        "thread": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

_init_state()

PIPELINE_PHASES = [
    ("SNAPSHOT",       "00", "Pre-Migration Intelligence"),
    ("INFRA",          "01", "Infrastructure Migration"),
    ("FRONTEND_LOGIC", "02", "Frontend Logic"),
    ("FRONTEND_UI",    "03", "Frontend UI"),
    ("BACKEND_LOGIC",  "04", "Backend Logic"),
    ("BACKEND_API",    "05", "Backend API"),
    ("QA",             "06", "QA & Testing"),
    ("ACCURACY_GATE",  "07", "Accuracy Gate"),
]

# ─── Sidebar ──────────────────────────────────────────────────────────────────

def render_sidebar() -> Optional[LLMConfig]:
    with st.sidebar:
        st.title("MAMS")
        st.caption("Multi-Agent Migration System")
        st.divider()

        # ── LLM Provider ──
        st.subheader("LLM Provider")
        provider_label = st.selectbox(
            "Model",
            options=[
                "Claude Sonnet 4.6 (Anthropic)",
                "Claude Opus 4.6 (Anthropic)",
                "Ollama (local)",
            ],
            help="Select the AI model to power all migration agents.",
        )

        llm_config: Optional[LLMConfig] = None

        if "Sonnet" in provider_label:
            api_key = st.text_input(
                "Anthropic API Key",
                type="password",
                value=os.getenv("ANTHROPIC_API_KEY", ""),
                help="Get yours at console.anthropic.com — never stored to disk.",
                placeholder="sk-ant-...",
            )
            if api_key:
                llm_config = LLMConfig(
                    provider=LLMProvider.ANTHROPIC_SONNET,
                    api_key=api_key,
                )

        elif "Opus" in provider_label:
            api_key = st.text_input(
                "Anthropic API Key",
                type="password",
                value=os.getenv("ANTHROPIC_API_KEY", ""),
                help="Get yours at console.anthropic.com — never stored to disk.",
                placeholder="sk-ant-...",
            )
            if api_key:
                llm_config = LLMConfig(
                    provider=LLMProvider.ANTHROPIC_OPUS,
                    api_key=api_key,
                )

        else:  # Ollama
            ollama_url = st.text_input(
                "Ollama Base URL",
                value=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            )
            ollama_model = st.text_input(
                "Model Name",
                value=os.getenv("OLLAMA_MODEL", "codellama"),
                placeholder="codellama, llama3, deepseek-coder...",
            )
            llm_config = LLMConfig(
                provider=LLMProvider.OLLAMA,
                ollama_base_url=ollama_url,
                ollama_model=ollama_model,
            )
            # List available models
            if st.button("Refresh Ollama Models", use_container_width=True):
                try:
                    tmp_client = LLMClient(llm_config)
                    models = tmp_client.list_ollama_models()
                    if models:
                        st.success(f"Available: {', '.join(models)}")
                    else:
                        st.warning("No models found — is Ollama running?")
                except Exception as e:
                    st.error(str(e))

        # Advanced LLM settings
        with st.expander("Advanced Settings"):
            max_tokens = st.slider("Max tokens per call", 2048, 16384, 8192, step=512)
            temperature = st.slider("Temperature", 0.0, 1.0, 0.1, step=0.05,
                                    help="Lower = more deterministic code output")
            if llm_config:
                llm_config.max_tokens = max_tokens
                llm_config.temperature = temperature

        # Connection test
        if llm_config and st.button("Test Connection", use_container_width=True):
            with st.spinner("Testing..."):
                try:
                    client = LLMClient(llm_config)
                    ok, msg = client.health_check()
                    if ok:
                        st.success(f"Connected! Response: {msg[:30]}")
                    else:
                        st.error(f"Failed: {msg}")
                except LLMError as e:
                    st.error(str(e))

        st.divider()
        st.caption("v2.0 · Open Source · [GitHub](https://github.com/Nukealbert/mams)")
        return llm_config


# ─── Main area ────────────────────────────────────────────────────────────────

def _get_stacks_for_category(category: StackCategory) -> list[SourceStack]:
    """Return all source stacks belonging to the given category."""
    return [s for s, c in SOURCE_STACK_CATEGORIES.items() if c == category]


def render_migration_config() -> Optional[MigrationConfig]:
    st.header("Migration Configuration")

    col1, col2 = st.columns(2)

    with col1:
        project_name = st.text_input(
            "Project Name",
            placeholder="my-app",
            help="Used as the subfolder name inside the migrated/ directory.",
        )
        source_path = st.text_input(
            "Source Project Path",
            placeholder="/path/to/your/project",
            help="Absolute path to the project you want to migrate.",
        )

    with col2:
        # ── Step 1: Pick category ──
        category_options = [c.value for c in StackCategory]
        selected_category_str = st.selectbox(
            "1. Migration Category",
            options=category_options,
            help="Filter by ecosystem to narrow down your source stack choices.",
        )
        selected_category = StackCategory(selected_category_str)

        # ── Step 2: Pick source stack (filtered by category) ──
        category_stacks = _get_stacks_for_category(selected_category)
        if not category_stacks:
            st.error(f"No migration paths available for {selected_category_str}")
            return None

        source_stack_str = st.selectbox(
            "2. Source Stack (From)",
            options=[s.value for s in category_stacks],
            help="The framework/library you are migrating away from.",
        )
        selected_source = SourceStack(source_stack_str)
        allowed_targets = VALID_MIGRATION_PATHS.get(selected_source, [])

        # ── Step 3: Pick target ──
        if not allowed_targets:
            st.error(f"No valid migration targets for {source_stack_str}")
            return None

        target_stack_str = st.selectbox(
            "3. Target Stack (To)",
            options=[t.value for t in allowed_targets],
            help="Only valid migration paths are shown.",
        )

    # ── Migration description ──
    try:
        selected_target = TargetStack(target_stack_str)
        desc_key = (selected_source, selected_target)
        description = MIGRATION_DESCRIPTIONS.get(desc_key)
        if description:
            st.info(f"**{selected_source.value} → {selected_target.value}**\n\n{description}")
    except ValueError:
        return None

    # ── Ecosystem info badge ──
    lang_fam = "java" if selected_source in {
        SourceStack.SPRING_BOOT_2, SourceStack.JAVA_8_11
    } else ("python" if selected_source in {
        SourceStack.DJANGO_3_4, SourceStack.FLASK_1_2, SourceStack.SQLALCHEMY_V1
    } else "javascript")

    eco_badge_map = {
        "javascript": ("🟨 JavaScript / TypeScript", "blue"),
        "java": ("☕ Java / Spring Boot", "orange"),
        "python": ("🐍 Python", "green"),
    }
    badge_text, badge_color = eco_badge_map.get(lang_fam, ("Unknown", "gray"))
    st.caption(f"**Ecosystem:** {badge_text} · **Category:** {selected_category.value}")

    with st.expander("Advanced Options"):
        col3, col4 = st.columns(2)
        with col3:
            output_dir = st.text_input("Output Base Directory", value="./migrated")
            base_url = st.text_input("App Base URL (for SEO/screenshots)", value="http://localhost:3000")
        with col4:
            api_url = st.text_input("API Base URL (for contract snapshot)", value="http://localhost:4000")
            include_frontend = st.checkbox("Include Frontend", value=True)
            include_backend = st.checkbox("Include Backend", value=True)
            include_tests = st.checkbox("Include Tests", value=True)

    if not project_name or not source_path:
        return None

    config = MigrationConfig(
        project_name=project_name,
        source_path=source_path,
        source_stack=selected_source,
        target_stack=selected_target,
        output_base_dir=output_dir,
        base_url=base_url,
        api_base_url=api_url,
        include_frontend=include_frontend,
        include_backend=include_backend,
        include_tests=include_tests,
    )

    errors = config.validate()
    if errors:
        for err in errors:
            st.error(err)
        return None

    return config


def render_pipeline_status():
    st.subheader("Pipeline Status")
    cols = st.columns(len(PIPELINE_PHASES))
    current = st.session_state.current_state
    phase_statuses = st.session_state.phase_statuses

    for i, (phase_key, agent_num, label) in enumerate(PIPELINE_PHASES):
        status = phase_statuses.get(phase_key, "pending")
        with cols[i]:
            if status == "done":
                st.success(f"**{agent_num}**\n{label}", icon="✓")
            elif status == "running":
                st.info(f"**{agent_num}**\n{label}", icon="⟳")
            elif status == "failed":
                st.error(f"**{agent_num}**\n{label}", icon="✗")
            else:
                st.container().markdown(
                    f"<div style='border:1px solid #ccc;border-radius:4px;padding:8px;text-align:center;opacity:0.5'>"
                    f"<b>{agent_num}</b><br>{label}</div>",
                    unsafe_allow_html=True,
                )


def render_logs():
    st.subheader("Live Logs")
    log_area = st.empty()
    logs = st.session_state.logs[-200:]  # Show last 200 lines
    log_text = "\n".join(logs)
    log_area.code(log_text, language=None)


def render_gate_results(gate_result):
    st.subheader("Accuracy Gate Results")

    overall = gate_result.overall_accuracy
    color = "green" if gate_result.passed else "red"
    label = "PASSED" if gate_result.passed else "FAILED"

    st.markdown(
        f"<h2 style='color:{color}'>Overall Accuracy: {overall:.1f}% — {label}</h2>",
        unsafe_allow_html=True,
    )

    gates = [
        ("Build Check",     gate_result.build_check),
        ("Contract Check",  gate_result.contract_check),
        ("Hydration Check", gate_result.hydration_check),
        ("Visual Check",    gate_result.visual_check),
        ("E2E Check",       gate_result.e2e_check),
        ("SEO Check",       gate_result.seo_check),
    ]

    col1, col2 = st.columns(2)
    for i, (name, gate) in enumerate(gates):
        col = col1 if i % 2 == 0 else col2
        with col:
            icon = "✓" if gate.passed else "✗"
            status_color = "green" if gate.passed else "red"
            st.markdown(
                f"<div style='border:1px solid #{'2e7d32' if gate.passed else 'd32f2f'};"
                f"border-radius:6px;padding:10px;margin-bottom:8px;'>"
                f"<b style='color:{status_color}'>{icon} {gate.name}</b><br>"
                f"Score: {gate.score:.0%} · Weight: {gate.weight:.0%}<br>"
                f"<small>{gate.details}</small>"
                + (f"<br><small style='color:red'>{'<br>'.join(gate.failures[:2])}</small>" if gate.failures else "")
                + "</div>",
                unsafe_allow_html=True,
            )


def render_failure_reports(config: MigrationConfig):
    reports_dir = Path(config.reports_path) / "failure-reports"
    if not reports_dir.exists():
        return

    reports = list(reports_dir.glob("*.json"))
    if not reports:
        return

    st.subheader(f"Failure Reports ({len(reports)})")
    for report_file in sorted(reports)[:10]:
        try:
            import json as _json
            data = _json.loads(report_file.read_text())
            with st.expander(f"[{data.get('severity', '?')}] {data.get('task_title', report_file.stem)}"):
                st.json(data)
        except Exception:
            pass


# ─── Background migration runner ─────────────────────────────────────────────

def run_migration_thread(config: MigrationConfig, llm_config: LLMConfig):
    """Run the migration pipeline in a background thread."""
    try:
        llm_client = LLMClient(llm_config)
        orchestrator = MigrationOrchestrator(config, llm_client)
        st.session_state.orchestrator = orchestrator

        def on_log(entry: str):
            st.session_state.logs.append(entry)

        def on_state_change(state: FSMState, agent_id: str):
            st.session_state.current_state = state.value
            # Update phase statuses
            phase_map = {
                FSMState.SNAPSHOT:       "SNAPSHOT",
                FSMState.INFRA:          "INFRA",
                FSMState.FRONTEND_LOGIC: "FRONTEND_LOGIC",
                FSMState.FRONTEND_UI:    "FRONTEND_UI",
                FSMState.BACKEND_LOGIC:  "BACKEND_LOGIC",
                FSMState.BACKEND_API:    "BACKEND_API",
                FSMState.QA:             "QA",
                FSMState.ACCURACY_GATE:  "ACCURACY_GATE",
            }
            for fsm_s, phase_key in phase_map.items():
                if st.session_state.phase_statuses.get(phase_key) == "running":
                    st.session_state.phase_statuses[phase_key] = "done"
            if state in phase_map:
                st.session_state.phase_statuses[phase_map[state]] = "running"

        orchestrator.set_log_callback(on_log)
        orchestrator.set_status_callback(on_state_change)

        gate_result = orchestrator.run()
        st.session_state.gate_result = gate_result

        # Mark remaining running phases as done
        for phase_key, status in st.session_state.phase_statuses.items():
            if status == "running":
                st.session_state.phase_statuses[phase_key] = "done"

    except RuntimeError as e:
        st.session_state.error = str(e)
        for phase_key, status in st.session_state.phase_statuses.items():
            if status == "running":
                st.session_state.phase_statuses[phase_key] = "failed"
    except Exception as e:
        st.session_state.error = f"Unexpected error: {e}"
    finally:
        st.session_state.running = False


# ─── Main layout ──────────────────────────────────────────────────────────────

def main():
    llm_config = render_sidebar()

    st.title("MAMS — Multi-Agent Migration System")
    st.caption(
        "50+ migration paths across React, Vue, Angular, NestJS, Spring Boot, Django, FastAPI, and more. "
        "8 specialized agents · ≥95% accuracy target · Recursive self-healing · "
        "Snapshot → Infrastructure → Frontend → Backend → QA → Accuracy Gate."
    )

    tab_config, tab_run, tab_results = st.tabs(["Configure", "Run Migration", "Results & Reports"])

    # ── Tab 1: Configure ──
    with tab_config:
        migration_config = render_migration_config()

        if migration_config:
            st.success(
                f"Config valid — output will be written to: `{migration_config.output_path}`"
            )
            st.session_state["migration_config"] = migration_config

    # ── Tab 2: Run Migration ──
    with tab_run:
        config: Optional[MigrationConfig] = st.session_state.get("migration_config")

        if config is None:
            st.info("Complete the Configuration tab first, then return here to run the migration.")
        elif llm_config is None:
            st.warning("Select an LLM provider and enter credentials in the sidebar.")
        else:
            col_run, col_cancel = st.columns([3, 1])
            with col_run:
                run_disabled = st.session_state.running
                if st.button(
                    "Start Migration" if not st.session_state.running else "Migration Running...",
                    type="primary",
                    disabled=run_disabled,
                    use_container_width=True,
                ):
                    # Reset state
                    st.session_state.logs = []
                    st.session_state.current_state = FSMState.IDLE.value
                    st.session_state.gate_result = None
                    st.session_state.error = None
                    st.session_state.phase_statuses = {}
                    st.session_state.running = True

                    thread = threading.Thread(
                        target=run_migration_thread,
                        args=(config, llm_config),
                        daemon=True,
                    )
                    st.session_state.thread = thread
                    thread.start()
                    st.rerun()

            with col_cancel:
                if st.session_state.running:
                    if st.button("Cancel", use_container_width=True):
                        if st.session_state.orchestrator:
                            st.session_state.orchestrator.cancel()

            # Pipeline status
            if st.session_state.phase_statuses or st.session_state.running:
                render_pipeline_status()

            # Error display
            if st.session_state.error:
                st.error(f"**Error:** {st.session_state.error}")

            # Live logs
            if st.session_state.logs or st.session_state.running:
                render_logs()

            # Auto-refresh while running
            if st.session_state.running:
                time.sleep(1)
                st.rerun()

    # ── Tab 3: Results ──
    with tab_results:
        config: Optional[MigrationConfig] = st.session_state.get("migration_config")
        gate_result = st.session_state.get("gate_result")

        if gate_result is None and config is None:
            st.info("Run a migration first to see results here.")
        elif gate_result is not None:
            render_gate_results(gate_result)
            if config:
                render_failure_reports(config)

                # Output path link
                out_path = Path(config.output_path)
                if out_path.exists():
                    st.success(f"Migrated project written to: `{out_path.resolve()}`")

                # Download migration log
                log_path = Path(config.reports_path) / "migration-log.json"
                if log_path.exists():
                    with open(log_path, "rb") as f:
                        st.download_button(
                            "Download Migration Log",
                            data=f,
                            file_name="migration-log.json",
                            mime="application/json",
                        )
        else:
            st.info("Migration in progress — switch to the Run Migration tab to monitor.")


if __name__ == "__main__":
    main()
