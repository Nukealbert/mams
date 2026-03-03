"""
MAMS — Migration configuration schema.
Defines what migration to run, source/target stacks, paths.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List, Optional


class SourceStack(str, Enum):
    CRA                  = "Create React App (CRA)"
    NEXTJS_PAGES_ROUTER  = "Next.js Pages Router"
    NEXTJS_12            = "Next.js 12"
    REACT_ROUTER_V5      = "React Router v5"
    REDUX_LEGACY         = "Redux (legacy)"
    STYLED_COMPONENTS    = "Styled Components"
    MUI_V4               = "MUI v4"
    TAILWIND_V2          = "Tailwind v2"
    EXPRESS              = "Express.js"
    SEQUELIZE            = "Sequelize"
    JEST                 = "Jest"
    NODE_14_16           = "Node.js 14/16"
    WEBPACK_4_5          = "Webpack 4/5"
    BABEL                = "Babel"


class TargetStack(str, Enum):
    VITE_REACT18         = "Vite + React 18"
    NEXTJS_APP_ROUTER    = "Next.js App Router"
    NEXTJS_14_PLUS       = "Next.js 14+"
    REACT_ROUTER_V6      = "React Router v6"
    REDUX_TOOLKIT        = "Redux Toolkit (RTK)"
    CSS_MODULES          = "CSS Modules"
    LINARIA              = "Linaria"
    MUI_V5               = "MUI v5"
    TAILWIND_V3          = "Tailwind v3"
    FASTIFY              = "Fastify"
    PRISMA               = "Prisma"
    VITEST               = "Vitest"
    NODE_20_LTS          = "Node.js 20 LTS"
    VITE_SWC             = "Vite + SWC"
    SWC                  = "SWC"


# Valid migration paths (source → target)
VALID_MIGRATION_PATHS: dict[SourceStack, List[TargetStack]] = {
    SourceStack.CRA:                 [TargetStack.VITE_REACT18],
    SourceStack.NEXTJS_PAGES_ROUTER: [TargetStack.NEXTJS_APP_ROUTER],
    SourceStack.NEXTJS_12:           [TargetStack.NEXTJS_14_PLUS],
    SourceStack.REACT_ROUTER_V5:     [TargetStack.REACT_ROUTER_V6],
    SourceStack.REDUX_LEGACY:        [TargetStack.REDUX_TOOLKIT],
    SourceStack.STYLED_COMPONENTS:   [TargetStack.CSS_MODULES, TargetStack.LINARIA],
    SourceStack.MUI_V4:              [TargetStack.MUI_V5],
    SourceStack.TAILWIND_V2:         [TargetStack.TAILWIND_V3],
    SourceStack.EXPRESS:             [TargetStack.FASTIFY],
    SourceStack.SEQUELIZE:           [TargetStack.PRISMA],
    SourceStack.JEST:                [TargetStack.VITEST],
    SourceStack.NODE_14_16:          [TargetStack.NODE_20_LTS],
    SourceStack.WEBPACK_4_5:         [TargetStack.VITE_SWC],
    SourceStack.BABEL:               [TargetStack.SWC],
}


@dataclass
class MigrationConfig:
    # Required
    project_name: str
    source_path: str                 # Absolute path to the source project
    source_stack: SourceStack
    target_stack: TargetStack

    # Optional
    output_base_dir: str = "./migrated"
    include_frontend: bool = True
    include_backend: bool = True
    include_tests: bool = True
    base_url: str = "http://localhost:3000"    # For SEO/screenshot snapshots
    api_base_url: str = "http://localhost:4000" # For API contract snapshot

    # Derived
    @property
    def output_path(self) -> str:
        return str(Path(self.output_base_dir) / self.project_name)

    @property
    def snapshots_path(self) -> str:
        return str(Path(self.output_path) / "snapshots")

    @property
    def reports_path(self) -> str:
        return str(Path(self.output_path) / "reports")

    @property
    def migrated_src_path(self) -> str:
        return str(Path(self.output_path) / "src")

    def validate(self) -> List[str]:
        """Returns a list of validation errors, empty if config is valid."""
        errors: List[str] = []

        if not self.project_name.strip():
            errors.append("project_name cannot be empty.")

        src = Path(self.source_path)
        if not src.exists():
            errors.append(f"source_path does not exist: {self.source_path}")
        elif not src.is_dir():
            errors.append(f"source_path must be a directory: {self.source_path}")

        allowed_targets = VALID_MIGRATION_PATHS.get(self.source_stack, [])
        if self.target_stack not in allowed_targets:
            errors.append(
                f"Invalid migration path: {self.source_stack.value} → {self.target_stack.value}. "
                f"Allowed targets: {[t.value for t in allowed_targets]}"
            )

        return errors
