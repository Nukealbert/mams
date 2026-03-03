"""
MAMS — Orchestrator (Finite State Machine)

FSM States:
  IDLE → SNAPSHOT → INFRA → FRONTEND_LOGIC → FRONTEND_UI →
  BACKEND_LOGIC → BACKEND_API → QA → ACCURACY_GATE →
  [DONE | RECURSIVE_RERUN | HUMAN_ESCALATION]

Max 3 recursive re-run attempts per phase before human escalation.
"""
from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional

from agents.agent_00_archaeologist import ArchaeologistAgent
from agents.agent_01_infrastructure import InfrastructureAgent
from agents.agent_02_frontend_logic import FrontendLogicAgent
from agents.agent_03_frontend_ui import FrontendUIAgent
from agents.agent_04_backend_logic import BackendLogicAgent
from agents.agent_05_backend_api import BackendAPIAgent
from agents.agent_06_qa_testing import QATestingAgent
from agents.agent_07_aggregator import AggregatorAgent
from config import MigrationConfig
from llm_client import LLMClient
from mams_types import (
    AccuracyGateResult,
    AgentResult,
    AgentStatus,
    FailureReport,
    FSMState,
)

MAX_RETRY_ITERATIONS = 3
ACCURACY_THRESHOLD = 95.0


class MigrationOrchestrator:
    """
    Drives the full MAMS pipeline as a Finite State Machine.

    Usage:
        orchestrator = MigrationOrchestrator(config, llm_client)
        orchestrator.set_log_callback(print)   # optional
        orchestrator.run()
    """

    def __init__(self, config: MigrationConfig, llm: LLMClient) -> None:
        self.config = config
        self.llm = llm
        self.state: FSMState = FSMState.IDLE
        self._iteration_counts: Dict[str, int] = {}
        self._all_phase_results: List[AgentResult] = []
        self._all_failure_reports: List[FailureReport] = []
        self._log_callback: Optional[Callable[[str], None]] = None
        self._status_callback: Optional[Callable[[FSMState, str], None]] = None
        self._cancelled = threading.Event()

    # ─── Public API ───────────────────────────────────────────────────────────

    def set_log_callback(self, callback: Callable[[str], None]) -> None:
        """Attach a real-time log callback (e.g. Streamlit st.write)."""
        self._log_callback = callback

    def set_status_callback(self, callback: Callable[[FSMState, str], None]) -> None:
        """Called on every FSM state transition: callback(new_state, agent_id)"""
        self._status_callback = callback

    def cancel(self) -> None:
        """Signal the pipeline to stop after the current agent completes."""
        self._cancelled.set()
        self._log("Pipeline cancellation requested.")

    def run(self) -> AccuracyGateResult:
        """
        Execute the full migration pipeline.
        Returns the final AccuracyGateResult.
        Raises RuntimeError on human escalation.
        """
        self._log(f"MAMS starting — project: {self.config.project_name}")
        self._log(f"  Source:  {self.config.source_stack.value}")
        self._log(f"  Target:  {self.config.target_stack.value}")
        self._log(f"  Output:  {self.config.output_path}")

        pipeline = [
            (FSMState.SNAPSHOT,       ArchaeologistAgent),
            (FSMState.INFRA,          InfrastructureAgent),
            (FSMState.FRONTEND_LOGIC, FrontendLogicAgent),
            (FSMState.FRONTEND_UI,    FrontendUIAgent),
            (FSMState.BACKEND_LOGIC,  BackendLogicAgent),
            (FSMState.BACKEND_API,    BackendAPIAgent),
            (FSMState.QA,             QATestingAgent),
        ]

        for fsm_state, agent_class in pipeline:
            if self._cancelled.is_set():
                self._log("Pipeline cancelled by user.")
                break

            self._transition(fsm_state, agent_class.agent_id)
            agent = agent_class(self.config, self.llm)
            agent.set_log_callback(self._log)

            result = self._run_with_retry(agent, fsm_state.value)

            if result.status == AgentStatus.ESCALATE:
                self._transition(FSMState.HUMAN_ESCALATION, agent.agent_id)
                self._write_escalation_report(result)
                raise RuntimeError(
                    f"Human escalation required for phase {fsm_state.value}. "
                    f"See: {self.config.reports_path}/escalation-report.json"
                )

            self._all_phase_results.append(result)
            self._all_failure_reports.extend(result.failure_reports)

            # Phase-specific gate checks
            if fsm_state == FSMState.SNAPSHOT and result.status == AgentStatus.FAIL:
                self._transition(FSMState.HUMAN_ESCALATION, agent.agent_id)
                raise RuntimeError("Snapshot phase failed — cannot proceed without snapshots.")

        # Accuracy gate
        self._transition(FSMState.ACCURACY_GATE, "07_aggregator")
        gate_result = self._run_accuracy_gate()

        if gate_result.passed:
            self._transition(FSMState.DONE, "07_aggregator")
            self._log(f"Migration COMPLETE — accuracy: {gate_result.overall_accuracy:.1f}%")
        else:
            self._transition(FSMState.HUMAN_ESCALATION, "07_aggregator")
            self._log(
                f"Migration accuracy {gate_result.overall_accuracy:.1f}% below threshold {ACCURACY_THRESHOLD}%. "
                "Human review required.",
                level="WARN",
            )

        return gate_result

    # ─── Retry logic ──────────────────────────────────────────────────────────

    def _run_with_retry(self, agent, phase_name: str) -> AgentResult:
        key = phase_name
        iterations = self._iteration_counts.get(key, 0)

        while iterations < MAX_RETRY_ITERATIONS:
            result = agent.run(prior_failure_reports=self._all_failure_reports)

            if result.status == AgentStatus.PASS:
                self._iteration_counts[key] = 0  # Reset on success
                return result

            iterations += 1
            self._iteration_counts[key] = iterations
            self._all_failure_reports.extend(result.failure_reports)

            self._log(
                f"Phase {phase_name} FAILED (iteration {iterations}/{MAX_RETRY_ITERATIONS}). "
                f"Failures: {[r.task_id for r in result.failure_reports]}",
                level="WARN",
            )

            if iterations >= MAX_RETRY_ITERATIONS:
                result.status = AgentStatus.ESCALATE
                return result

            self._transition(FSMState.RECURSIVE_RERUN, agent.agent_id)
            self._log(f"Re-running {phase_name} with {len(self._all_failure_reports)} failure reports as context...")

        result = AgentResult(
            status=AgentStatus.ESCALATE,
            phase=phase_name,
            agent_id=agent.agent_id,
            failure_reports=self._all_failure_reports,
        )
        return result

    # ─── Accuracy gate ────────────────────────────────────────────────────────

    def _run_accuracy_gate(self, iteration: int = 1) -> AccuracyGateResult:
        aggregator = AggregatorAgent(
            self.config, self.llm,
            all_phase_results=self._all_phase_results,
            iteration=iteration,
        )
        aggregator.set_log_callback(self._log)
        aggregator.run(prior_failure_reports=self._all_failure_reports)
        gate_result = aggregator.compute_accuracy_gate()
        aggregator._write_migration_log(gate_result)

        if not gate_result.passed and iteration < MAX_RETRY_ITERATIONS:
            self._log(
                f"Accuracy gate failed ({gate_result.overall_accuracy:.1f}%). "
                f"Recursive re-run {iteration + 1}/{MAX_RETRY_ITERATIONS}...",
                level="WARN",
            )
            self._transition(FSMState.RECURSIVE_RERUN, "07_aggregator")
            return self._run_accuracy_gate(iteration + 1)

        return gate_result

    # ─── FSM helpers ──────────────────────────────────────────────────────────

    def _transition(self, new_state: FSMState, agent_id: str = "") -> None:
        old_state = self.state
        self.state = new_state
        self._log(f"FSM: {old_state.value} → {new_state.value}")
        if self._status_callback:
            self._status_callback(new_state, agent_id)

    def _log(self, message: str, level: str = "INFO") -> None:
        ts = datetime.utcnow().strftime("%H:%M:%S")
        entry = f"[{ts}] [ORCHESTRATOR] [{level}] {message}"
        if self._log_callback:
            self._log_callback(entry)

    def _write_escalation_report(self, result: AgentResult) -> None:
        reports_dir = Path(self.config.reports_path)
        reports_dir.mkdir(parents=True, exist_ok=True)
        escalation = {
            "escalated_at": datetime.utcnow().isoformat(),
            "phase": result.phase,
            "agent_id": result.agent_id,
            "reason": f"Failed after {MAX_RETRY_ITERATIONS} recursive attempts.",
            "failure_history": [
                {
                    "id": r.id,
                    "task_id": r.task_id,
                    "error_message": r.error_message,
                    "root_cause": r.root_cause_hypothesis,
                    "suggested_fix": r.suggested_fix,
                    "iteration": r.iteration,
                }
                for r in result.failure_reports
            ],
        }
        (reports_dir / "escalation-report.json").write_text(
            json.dumps(escalation, indent=2), encoding="utf-8"
        )

    # ─── State introspection ──────────────────────────────────────────────────

    @property
    def phase_summary(self) -> Dict:
        return {
            "current_state": self.state.value,
            "phases_completed": [r.phase for r in self._all_phase_results],
            "total_failures": len(self._all_failure_reports),
            "files_changed": sum(len(r.files_changed) for r in self._all_phase_results),
        }
