"""
MAMS — BaseAgent
All 8 agents inherit from this class. Provides:
  - Structured logging
  - Snapshot read helpers (read-only after Phase 0)
  - File write helpers (always to migrated output path, never source)
  - Failure report generation
  - Standard run() interface
"""
from __future__ import annotations

import json
import os
import shutil
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from config import MigrationConfig
from llm_client import LLMClient
from mams_types import (
    AgentResult,
    AgentStatus,
    ErrorLocation,
    FailureReport,
    FailureType,
    Severity,
)


class BaseAgent(ABC):
    """
    Abstract base class for all MAMS agents.

    Subclasses must implement:
        agent_id: str         — e.g. "00_archaeologist"
        phase_name: str       — e.g. "SNAPSHOT"
        run_tasks()           — the agent's actual work

    The orchestrator calls: result = agent.run(failure_reports)
    """

    agent_id: str = "base"
    phase_name: str = "BASE"

    def __init__(self, config: MigrationConfig, llm: LLMClient) -> None:
        self.config = config
        self.llm = llm
        self._logs: List[str] = []
        self._tasks_completed: List[str] = []
        self._tasks_failed: List[str] = []
        self._files_changed: List[str] = []
        self._failure_reports: List[FailureReport] = []
        self._on_log: Optional[Callable[[str], None]] = None   # UI callback

    # ─── Lifecycle ────────────────────────────────────────────────────────────

    def run(self, prior_failure_reports: Optional[List[FailureReport]] = None) -> AgentResult:
        """Entry point called by the orchestrator."""
        self._logs.clear()
        self._tasks_completed.clear()
        self._tasks_failed.clear()
        self._files_changed.clear()
        self._failure_reports.clear()

        self._ensure_dirs()
        self.log(f"[{self.agent_id}] Starting phase: {self.phase_name}")

        try:
            self.run_tasks(prior_failure_reports or [])
        except Exception as e:
            self.log(f"[{self.agent_id}] UNHANDLED EXCEPTION: {e}", level="ERROR")
            self._add_failure(
                task_id="UNHANDLED",
                task_title="Unhandled agent exception",
                failure_type=FailureType.UNKNOWN,
                severity=Severity.CRITICAL,
                error_message=str(e),
                root_cause="Unhandled Python exception in agent.",
                suggested_fix="Check agent logs for the stack trace.",
            )

        status = AgentStatus.PASS if not self._tasks_failed else AgentStatus.FAIL
        self.log(f"[{self.agent_id}] Finished — status: {status.value}")

        return AgentResult(
            status=status,
            phase=self.phase_name,
            agent_id=self.agent_id,
            tasks_completed=list(self._tasks_completed),
            tasks_failed=list(self._tasks_failed),
            files_changed=list(self._files_changed),
            failure_reports=list(self._failure_reports),
            logs=list(self._logs),
        )

    @abstractmethod
    def run_tasks(self, prior_failures: List[FailureReport]) -> None:
        """Subclasses implement all phase tasks here."""

    # ─── Logging ──────────────────────────────────────────────────────────────

    def log(self, message: str, level: str = "INFO") -> None:
        ts = datetime.utcnow().strftime("%H:%M:%S")
        entry = f"[{ts}] [{level}] {message}"
        self._logs.append(entry)
        if self._on_log:
            self._on_log(entry)

    def set_log_callback(self, callback: Callable[[str], None]) -> None:
        """Attach a real-time log callback (used by Streamlit UI)."""
        self._on_log = callback

    # ─── Task tracking ────────────────────────────────────────────────────────

    def task_done(self, task_id: str) -> None:
        self._tasks_completed.append(task_id)
        self.log(f"  ✓ {task_id}")

    def task_fail(self, task_id: str) -> None:
        self._tasks_failed.append(task_id)
        self.log(f"  ✗ {task_id}", level="ERROR")

    # ─── Failure reporting ────────────────────────────────────────────────────

    def _add_failure(
        self,
        task_id: str,
        task_title: str,
        failure_type: FailureType,
        severity: Severity,
        error_message: str,
        root_cause: str = "",
        suggested_fix: str = "",
        file_path: str = "",
        line: Optional[int] = None,
        iteration: int = 1,
    ) -> FailureReport:
        report_id = f"FR-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{len(self._failure_reports):03d}"
        report = FailureReport(
            id=report_id,
            phase=self.phase_name,
            agent_id=self.agent_id,
            task_id=task_id,
            task_title=task_title,
            failure_type=failure_type,
            severity=severity,
            error_message=error_message,
            error_location=ErrorLocation(file=file_path, line=line) if file_path else None,
            root_cause_hypothesis=root_cause,
            suggested_fix=suggested_fix,
            preceding_context=list(self._tasks_completed),
            iteration=iteration,
        )
        self._failure_reports.append(report)
        self._write_failure_report(report)
        return report

    def _write_failure_report(self, report: FailureReport) -> None:
        reports_dir = Path(self.config.reports_path) / "failure-reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        path = reports_dir / f"{report.id}.json"
        path.write_text(
            json.dumps(
                {
                    "id": report.id,
                    "phase": report.phase,
                    "agent_id": report.agent_id,
                    "task_id": report.task_id,
                    "task_title": report.task_title,
                    "failure_type": report.failure_type.value,
                    "severity": report.severity.value,
                    "error_message": report.error_message,
                    "error_location": {
                        "file": report.error_location.file,
                        "line": report.error_location.line,
                    } if report.error_location else None,
                    "root_cause_hypothesis": report.root_cause_hypothesis,
                    "suggested_fix": report.suggested_fix,
                    "preceding_context": report.preceding_context,
                    "iteration": report.iteration,
                    "timestamp": report.timestamp,
                },
                indent=2,
            )
        )

    # ─── Snapshot helpers (READ-ONLY) ─────────────────────────────────────────

    def read_snapshot(self, filename: str) -> Any:
        """Read a JSON snapshot file. Returns None if not found."""
        path = Path(self.config.snapshots_path) / filename
        if not path.exists():
            self.log(f"Snapshot not found: {filename}", level="WARN")
            return None
        return json.loads(path.read_text())

    # ─── Source file helpers ──────────────────────────────────────────────────

    def read_source_file(self, relative_path: str) -> str:
        """Read a file from the original source project (never modified)."""
        path = Path(self.config.source_path) / relative_path
        if not path.exists():
            raise FileNotFoundError(f"Source file not found: {path}")
        return path.read_text(encoding="utf-8")

    def list_source_files(self, pattern: str = "**/*") -> List[str]:
        """Glob the source project. Returns paths relative to source_path."""
        src = Path(self.config.source_path)
        return [str(p.relative_to(src)) for p in src.glob(pattern) if p.is_file()]

    # ─── Output file helpers ──────────────────────────────────────────────────

    def write_output_file(self, relative_path: str, content: str) -> None:
        """
        Write a file to the migrated output directory.
        NEVER writes to the source directory.
        """
        out_path = Path(self.config.output_path) / relative_path
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content, encoding="utf-8")
        self._files_changed.append(relative_path)

    def copy_source_to_output(self, relative_path: str) -> None:
        """Copy a source file unchanged into the output directory."""
        src = Path(self.config.source_path) / relative_path
        dst = Path(self.config.output_path) / relative_path
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(src), str(dst))
        self._files_changed.append(relative_path)

    def copy_entire_source(self) -> None:
        """
        Copy the entire source project to the output directory as a starting point.
        Agents then overwrite specific files with migrated versions.
        Called once by Agent 01 (Infrastructure) before transformations begin.
        """
        src = Path(self.config.source_path)
        dst = Path(self.config.output_path)
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(str(src), str(dst), ignore=shutil.ignore_patterns(
            "node_modules", ".git", "dist", "build", ".next", "out"
        ))
        self.log(f"Copied source project to: {dst}")

    def write_snapshot(self, filename: str, data: Any) -> None:
        """Write a snapshot file. Only Agent 00 should call this."""
        snapshots_dir = Path(self.config.snapshots_path)
        snapshots_dir.mkdir(parents=True, exist_ok=True)
        path = snapshots_dir / filename
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        self.log(f"Snapshot written: {filename}")

    # ─── LLM helpers ─────────────────────────────────────────────────────────

    def ask_llm(self, system: str, prompt: str) -> str:
        """Simple chat call, returns raw text."""
        return self.llm.chat(system=system, user_message=prompt)

    def ask_llm_json(self, system: str, prompt: str) -> dict:
        """Chat call that parses and returns JSON."""
        return self.llm.chat_json(system=system, user_message=prompt)

    def transform_file(
        self,
        source_code: str,
        transformation_instructions: str,
        file_name: str = "",
    ) -> str:
        """
        Ask the LLM to transform a source file according to instructions.
        Returns the transformed source code as a string.
        """
        system = (
            "You are an expert code migration engineer. "
            "You will receive source code and migration instructions. "
            "Respond ONLY with the fully transformed source code — "
            "no explanations, no markdown fences, no commentary."
        )
        prompt = (
            f"File: {file_name}\n\n"
            f"=== MIGRATION INSTRUCTIONS ===\n{transformation_instructions}\n\n"
            f"=== SOURCE CODE ===\n{source_code}\n\n"
            "Provide the complete transformed file:"
        )
        return self.ask_llm(system, prompt)

    # ─── Internal helpers ─────────────────────────────────────────────────────

    def _ensure_dirs(self) -> None:
        Path(self.config.snapshots_path).mkdir(parents=True, exist_ok=True)
        Path(self.config.reports_path).mkdir(parents=True, exist_ok=True)
        Path(self.config.output_path).mkdir(parents=True, exist_ok=True)
