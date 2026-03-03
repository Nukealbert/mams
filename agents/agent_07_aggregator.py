"""
MAMS — Agent 07: Aggregator & Accuracy Gate

Responsibilities:
  - Calculate weighted accuracy score across all gates
  - Identify which gates failed and why
  - Determine: DONE (≥95%) | RECURSIVE_RERUN (<95%, iteration≤3) | HUMAN_ESCALATION (3 retries exhausted)
  - Write final migration-log.json
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from agents.base_agent import BaseAgent
from mams_types import (
    AccuracyGateResult,
    AgentResult,
    AgentStatus,
    FailureReport,
    FailureType,
    GateCheck,
    Severity,
)


GATE_WEIGHTS = {
    "build_check":     0.20,
    "contract_check":  0.25,
    "hydration_check": 0.15,
    "visual_check":    0.15,
    "e2e_check":       0.15,
    "seo_check":       0.10,
}

PASS_THRESHOLD = 95.0


class AggregatorAgent(BaseAgent):
    agent_id = "07_aggregator"
    phase_name = "ACCURACY_GATE"

    def __init__(self, config, llm, all_phase_results: Optional[List[AgentResult]] = None, iteration: int = 1):
        super().__init__(config, llm)
        self.all_phase_results = all_phase_results or []
        self.iteration = iteration

    def run_tasks(self, prior_failures):
        result = self.compute_accuracy_gate()
        self._write_migration_log(result)

    def compute_accuracy_gate(self) -> AccuracyGateResult:
        self.log(f"Computing accuracy gate (iteration {self.iteration})...")

        build_check     = self._check_build()
        contract_check  = self._check_contracts()
        hydration_check = self._check_hydration()
        visual_check    = self._check_visual()
        e2e_check       = self._check_e2e()
        seo_check       = self._check_seo()

        gates = {
            "build_check":     build_check,
            "contract_check":  contract_check,
            "hydration_check": hydration_check,
            "visual_check":    visual_check,
            "e2e_check":       e2e_check,
            "seo_check":       seo_check,
        }

        overall = sum(
            GATE_WEIGHTS[name] * (g.score * 100)
            for name, g in gates.items()
        )

        result = AccuracyGateResult(
            build_check=build_check,
            contract_check=contract_check,
            hydration_check=hydration_check,
            visual_check=visual_check,
            e2e_check=e2e_check,
            seo_check=seo_check,
            overall_accuracy=round(overall, 2),
            passed=overall >= PASS_THRESHOLD,
            iteration=self.iteration,
        )

        self.log(f"Overall accuracy: {result.overall_accuracy:.1f}% ({'PASS ✓' if result.passed else 'FAIL ✗'})")
        for name, gate in gates.items():
            status = "✓" if gate.passed else "✗"
            self.log(f"  [{status}] {gate.name}: {gate.score:.0%} (weight {GATE_WEIGHTS[name]:.0%})")
            if gate.failures:
                for failure in gate.failures[:3]:
                    self.log(f"       - {failure}", level="WARN")

        return result

    # ─── Individual gate checks ───────────────────────────────────────────────

    def _check_build(self) -> GateCheck:
        infra_result = self._get_phase_result("INFRA")
        if infra_result is None:
            return GateCheck("Build Check", False, 0.0, GATE_WEIGHTS["build_check"],
                             "Infrastructure phase did not run.", [])

        passed = infra_result.status == AgentStatus.PASS
        failures = [f"{r.task_id}: {r.error_message}" for r in infra_result.failure_reports[:3]]
        return GateCheck(
            name="Build Check",
            passed=passed,
            score=1.0 if passed else 0.0,
            weight=GATE_WEIGHTS["build_check"],
            details=f"Tasks completed: {len(infra_result.tasks_completed)}, failed: {len(infra_result.tasks_failed)}",
            failures=failures,
        )

    def _check_contracts(self) -> GateCheck:
        api_result = self._get_phase_result("BACKEND_API")
        if api_result is None:
            return GateCheck("Contract Check", False, 0.0, GATE_WEIGHTS["contract_check"], "API phase did not run.", [])

        contract_failures = [
            r for r in api_result.failure_reports
            if r.failure_type == FailureType.CONTRACT
        ]
        score = max(0.0, 1.0 - (len(contract_failures) * 0.2))
        return GateCheck(
            name="Contract Check",
            passed=len(contract_failures) == 0,
            score=score,
            weight=GATE_WEIGHTS["contract_check"],
            details=f"{len(contract_failures)} contract violations detected.",
            failures=[f.error_message for f in contract_failures[:3]],
        )

    def _check_hydration(self) -> GateCheck:
        fe_result = self._get_phase_result("FRONTEND_LOGIC")
        if fe_result is None:
            return GateCheck("Hydration Check", True, 1.0, GATE_WEIGHTS["hydration_check"], "No SSR — skipped.", [])

        hydration_failures = [
            r for r in fe_result.failure_reports
            if r.failure_type == FailureType.HYDRATION
        ]
        score = max(0.0, 1.0 - (len(hydration_failures) * 0.25))
        return GateCheck(
            name="Hydration Check",
            passed=len(hydration_failures) == 0,
            score=score,
            weight=GATE_WEIGHTS["hydration_check"],
            details=f"{len(hydration_failures)} hydration issues.",
            failures=[f.error_message for f in hydration_failures[:3]],
        )

    def _check_visual(self) -> GateCheck:
        ui_result = self._get_phase_result("FRONTEND_UI")
        if ui_result is None:
            return GateCheck("Visual Check", True, 1.0, GATE_WEIGHTS["visual_check"], "UI phase did not run.", [])

        visual_failures = [
            r for r in ui_result.failure_reports
            if r.failure_type == FailureType.VISUAL
        ]
        score = max(0.0, 1.0 - (len(visual_failures) * 0.3))
        return GateCheck(
            name="Visual Check",
            passed=len(visual_failures) == 0,
            score=score,
            weight=GATE_WEIGHTS["visual_check"],
            details=f"{len(visual_failures)} visual regressions.",
            failures=[f.error_message for f in visual_failures[:3]],
        )

    def _check_e2e(self) -> GateCheck:
        qa_result = self._get_phase_result("QA")
        if qa_result is None:
            return GateCheck("E2E Check", False, 0.0, GATE_WEIGHTS["e2e_check"], "QA phase did not run.", [])

        e2e_failures = [r for r in qa_result.failure_reports if r.failure_type == FailureType.E2E]
        passed = qa_result.status == AgentStatus.PASS and len(e2e_failures) == 0
        score = 1.0 if passed else max(0.0, 1.0 - (len(e2e_failures) * 0.2))
        return GateCheck(
            name="E2E Check",
            passed=passed,
            score=score,
            weight=GATE_WEIGHTS["e2e_check"],
            details=f"{len(e2e_failures)} E2E failures.",
            failures=[f.error_message for f in e2e_failures[:3]],
        )

    def _check_seo(self) -> GateCheck:
        ui_result = self._get_phase_result("FRONTEND_UI")
        if ui_result is None:
            return GateCheck("SEO Check", True, 1.0, GATE_WEIGHTS["seo_check"], "UI phase did not run.", [])

        seo_failures = [r for r in ui_result.failure_reports if r.failure_type == FailureType.SEO]
        score = max(0.0, 1.0 - (len(seo_failures) * 0.2))
        return GateCheck(
            name="SEO Check",
            passed=len(seo_failures) == 0,
            score=score,
            weight=GATE_WEIGHTS["seo_check"],
            details=f"{len(seo_failures)} SEO regressions.",
            failures=[f.error_message for f in seo_failures[:3]],
        )

    # ─── Migration log ────────────────────────────────────────────────────────

    def _write_migration_log(self, gate_result: AccuracyGateResult):
        reports_dir = Path(self.config.reports_path)
        reports_dir.mkdir(parents=True, exist_ok=True)

        all_changed_files = []
        all_failures = []
        for result in self.all_phase_results:
            all_changed_files.extend(result.files_changed)
            all_failures.extend(
                {
                    "id": r.id,
                    "phase": r.phase,
                    "task_id": r.task_id,
                    "task_title": r.task_title,
                    "failure_type": r.failure_type.value,
                    "severity": r.severity.value,
                    "error_message": r.error_message,
                }
                for r in result.failure_reports
            )

        log = {
            "migration_id": f"MAMS-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}",
            "project_name": self.config.project_name,
            "source_stack": self.config.source_stack.value,
            "target_stack": self.config.target_stack.value,
            "source_path": self.config.source_path,
            "output_path": self.config.output_path,
            "completed_at": datetime.utcnow().isoformat(),
            "accuracy_gate": gate_result.summary_dict(),
            "files_changed": list(set(all_changed_files)),
            "total_files_changed": len(set(all_changed_files)),
            "failure_reports": all_failures,
            "phase_results": [
                {
                    "phase": r.phase,
                    "agent_id": r.agent_id,
                    "status": r.status.value,
                    "tasks_completed": r.tasks_completed,
                    "tasks_failed": r.tasks_failed,
                }
                for r in self.all_phase_results
            ],
        }

        log_path = reports_dir / "migration-log.json"
        log_path.write_text(json.dumps(log, indent=2), encoding="utf-8")
        self.log(f"Migration log written: {log_path}")

        gate_path = reports_dir / "accuracy-gate-results.json"
        gate_path.write_text(json.dumps(gate_result.summary_dict(), indent=2), encoding="utf-8")

    # ─── Helper ───────────────────────────────────────────────────────────────

    def _get_phase_result(self, phase_name: str) -> Optional[AgentResult]:
        for result in self.all_phase_results:
            if result.phase == phase_name:
                return result
        return None

    def collect_all_failure_reports(self) -> List[FailureReport]:
        reports = []
        for result in self.all_phase_results:
            reports.extend(result.failure_reports)
        return reports
