"""
MAMS — Shared data models and type definitions.
All agents and the orchestrator use these types.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


# ─── FSM States ──────────────────────────────────────────────────────────────

class FSMState(str, Enum):
    IDLE               = "IDLE"
    SNAPSHOT           = "SNAPSHOT"
    INFRA              = "INFRA"
    FRONTEND_LOGIC     = "FRONTEND_LOGIC"
    FRONTEND_UI        = "FRONTEND_UI"
    BACKEND_LOGIC      = "BACKEND_LOGIC"
    BACKEND_API        = "BACKEND_API"
    QA                 = "QA"
    ACCURACY_GATE      = "ACCURACY_GATE"
    DONE               = "DONE"
    RECURSIVE_RERUN    = "RECURSIVE_RERUN"
    HUMAN_ESCALATION   = "HUMAN_ESCALATION"


# ─── Agent result ─────────────────────────────────────────────────────────────

class AgentStatus(str, Enum):
    PASS     = "PASS"
    FAIL     = "FAIL"
    ESCALATE = "ESCALATE"
    SKIP     = "SKIP"


@dataclass
class AgentResult:
    status: AgentStatus
    phase: str
    agent_id: str
    tasks_completed: List[str] = field(default_factory=list)
    tasks_failed: List[str] = field(default_factory=list)
    files_changed: List[str] = field(default_factory=list)
    failure_reports: List["FailureReport"] = field(default_factory=list)
    logs: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


# ─── Failure report ───────────────────────────────────────────────────────────

class FailureType(str, Enum):
    BUILD      = "BUILD"
    TYPE       = "TYPE"
    RUNTIME    = "RUNTIME"
    CONTRACT   = "CONTRACT"
    VISUAL     = "VISUAL"
    E2E        = "E2E"
    HYDRATION  = "HYDRATION"
    SEO        = "SEO"
    PERF       = "PERF"
    UNKNOWN    = "UNKNOWN"


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH     = "HIGH"
    MEDIUM   = "MEDIUM"
    LOW      = "LOW"


@dataclass
class ErrorLocation:
    file: str
    line: Optional[int] = None
    column: Optional[int] = None


@dataclass
class FailureReport:
    id: str
    phase: str
    agent_id: str
    task_id: str
    task_title: str
    failure_type: FailureType
    severity: Severity
    error_message: str
    error_location: Optional[ErrorLocation] = None
    root_cause_hypothesis: str = ""
    suggested_fix: str = ""
    preceding_context: List[str] = field(default_factory=list)
    iteration: int = 1
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


# ─── Snapshot types ───────────────────────────────────────────────────────────

@dataclass
class DependencyInfo:
    current: str
    latest: str
    deprecated: bool = False
    has_breaking_upgrade: bool = False
    upgrade_notes: str = ""


@dataclass
class DepGraph:
    direct: Dict[str, DependencyInfo] = field(default_factory=dict)
    transitive: Dict[str, Any] = field(default_factory=dict)
    deprecated: List[str] = field(default_factory=list)
    incompatible_with_target: List[str] = field(default_factory=list)
    upgrade_map: Dict[str, str] = field(default_factory=dict)


@dataclass
class RouteInfo:
    file: str
    render_mode: str  # SSR | SSG | ISR | CSR | RSC
    is_dynamic: bool = False
    dynamic_segments: List[str] = field(default_factory=list)
    has_use_client: bool = False
    data_fetching: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SEOData:
    title: Optional[str] = None
    meta_description: Optional[str] = None
    og_title: Optional[str] = None
    og_description: Optional[str] = None
    og_image: Optional[str] = None
    canonical: Optional[str] = None
    h1: List[str] = field(default_factory=list)
    json_ld: List[Dict] = field(default_factory=list)
    robots_meta: str = "index,follow"
    status_code: int = 200


@dataclass
class TestBaseline:
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    coverage_lines: float = 0.0
    coverage_branches: float = 0.0
    coverage_functions: float = 0.0
    brittle_tests: List[str] = field(default_factory=list)


# ─── Accuracy gate ────────────────────────────────────────────────────────────

@dataclass
class GateCheck:
    name: str
    passed: bool
    score: float        # 0.0 – 1.0
    weight: float       # contribution to overall accuracy
    details: str = ""
    failures: List[str] = field(default_factory=list)


@dataclass
class AccuracyGateResult:
    build_check: GateCheck
    contract_check: GateCheck
    hydration_check: GateCheck
    visual_check: GateCheck
    e2e_check: GateCheck
    seo_check: GateCheck
    overall_accuracy: float   # 0–100
    passed: bool              # >= 95
    iteration: int = 1
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def summary_dict(self) -> Dict[str, Any]:
        return {
            "overall_accuracy": self.overall_accuracy,
            "passed": self.passed,
            "iteration": self.iteration,
            "gates": {
                "build":     {"passed": self.build_check.passed,     "weight": self.build_check.weight},
                "contract":  {"passed": self.contract_check.passed,  "weight": self.contract_check.weight},
                "hydration": {"passed": self.hydration_check.passed, "weight": self.hydration_check.weight},
                "visual":    {"passed": self.visual_check.passed,    "weight": self.visual_check.weight},
                "e2e":       {"passed": self.e2e_check.passed,       "weight": self.e2e_check.weight},
                "seo":       {"passed": self.seo_check.passed,       "weight": self.seo_check.weight},
            },
        }


# ─── LLM provider config ──────────────────────────────────────────────────────

class LLMProvider(str, Enum):
    ANTHROPIC_SONNET = "claude-sonnet-4-6"
    ANTHROPIC_OPUS   = "claude-opus-4-6"
    OLLAMA           = "ollama"


@dataclass
class LLMConfig:
    provider: LLMProvider
    api_key: Optional[str] = None          # Anthropic only
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "codellama"
    max_tokens: int = 8192
    temperature: float = 0.1               # Low temp for deterministic code output
