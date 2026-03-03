"""
MAMS — Agent 00: Archaeologist (Pre-Migration Intelligence)

Tasks:
  00.1 — Dependency graph construction
  00.2 — Rendering mode detection (SSR/SSG/ISR/CSR/RSC per route)
  00.3 — API contract snapshot (routes, schemas, status codes)
  00.4 — State architecture map (Redux, Zustand, Context, Jotai, Recoil)
  00.5 — SEO snapshot (title, meta, OG, canonical, h1, JSON-LD)
  00.6 — Pre-migration screenshot capture
  00.7 — Test coverage baseline

All outputs written to /snapshots/ — READ-ONLY ground truth for all subsequent agents.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from agents.base_agent import BaseAgent
from mams_types import FailureType, Severity


class ArchaeologistAgent(BaseAgent):
    agent_id = "00_archaeologist"
    phase_name = "SNAPSHOT"

    def run_tasks(self, prior_failures):
        self._task_001_dep_graph()
        self._task_002_rendering_modes()
        self._task_003_api_contract()
        self._task_004_state_map()
        self._task_005_seo_snapshot()
        self._task_006_screenshots()
        self._task_007_test_baseline()

    # ─── Task 00.1 — Dependency Graph ─────────────────────────────────────────

    def _task_001_dep_graph(self):
        self.log("Task 00.1: Building dependency graph...")
        try:
            pkg_path = Path(self.config.source_path) / "package.json"
            if not pkg_path.exists():
                self.log("No package.json found — skipping dep graph", level="WARN")
                self.write_snapshot("dep-graph.json", {"direct": {}, "incompatible_with_target": [], "upgrade_map": {}})
                self.task_done("00.1")
                return

            pkg = json.loads(pkg_path.read_text())
            all_deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}

            # Ask LLM to analyze dependencies for migration
            prompt = (
                f"Source stack: {self.config.source_stack.value}\n"
                f"Target stack: {self.config.target_stack.value}\n\n"
                f"package.json dependencies:\n{json.dumps(all_deps, indent=2)}\n\n"
                "Analyze these dependencies and return a JSON object with:\n"
                "{\n"
                '  "direct": { "<pkg>": { "current": "<version>", "action": "KEEP|REMOVE|REPLACE|UPGRADE", "replace_with": "<new_pkg>", "notes": "<reason>" } },\n'
                '  "incompatible_with_target": ["<pkg1>", "<pkg2>"],\n'
                '  "upgrade_map": { "<old_pkg>": "<what replaces it>" },\n'
                '  "deprecated": ["<pkg>"],\n'
                '  "new_packages_required": ["<pkg>"]\n'
                "}"
            )
            system = (
                "You are an expert Node.js dependency migration analyst. "
                "Analyze package dependencies for a migration and return structured JSON. "
                "Be thorough — every dependency that will break or need replacing must be identified."
            )
            result = self.ask_llm_json(system, prompt)
            self.write_snapshot("dep-graph.json", result)
            self.task_done("00.1")
        except Exception as e:
            self._add_failure(
                "00.1", "Dependency Graph", FailureType.UNKNOWN, Severity.HIGH,
                str(e), "Failed to parse package.json or get LLM analysis.",
                "Verify package.json exists at project root.",
            )
            self.task_fail("00.1")

    # ─── Task 00.2 — Rendering Modes ─────────────────────────────────────────

    def _task_002_rendering_modes(self):
        self.log("Task 00.2: Detecting rendering modes per route...")
        try:
            src = Path(self.config.source_path)
            route_manifest: Dict[str, Any] = {}

            # Find page/route files
            for candidate_dir in ["pages", "src/pages", "app", "src/app"]:
                pages_dir = src / candidate_dir
                if pages_dir.exists():
                    ts_files = list(pages_dir.glob("**/*.tsx")) + list(pages_dir.glob("**/*.ts")) + \
                               list(pages_dir.glob("**/*.jsx")) + list(pages_dir.glob("**/*.js"))
                    for f in ts_files:
                        content = f.read_text(encoding="utf-8", errors="ignore")
                        rel = str(f.relative_to(pages_dir))
                        route_path = self._file_to_route(rel)
                        render_mode = self._detect_render_mode(content, rel)
                        route_manifest[route_path] = {
                            "file": str(f.relative_to(src)),
                            "render_mode": render_mode,
                            "is_dynamic": bool(re.search(r"\[.+\]", rel)),
                            "dynamic_segments": re.findall(r"\[([^\]]+)\]", rel),
                            "has_use_client": "'use client'" in content or '"use client"' in content,
                            "data_fetching": {
                                "has_gssp": "getServerSideProps" in content,
                                "has_gsp": "getStaticProps" in content,
                                "has_gspaths": "getStaticPaths" in content,
                            },
                        }
                    break

            if not route_manifest:
                self.log("No pages/app directory found — using LLM to infer routes", level="WARN")
                route_manifest = self._infer_routes_from_llm()

            self.write_snapshot("route-manifest.json", route_manifest)
            self.task_done("00.2")
        except Exception as e:
            self._add_failure(
                "00.2", "Rendering Mode Detection", FailureType.UNKNOWN, Severity.HIGH,
                str(e), "Could not scan route files.", "Check source_path is correct.",
            )
            self.task_fail("00.2")

    def _detect_render_mode(self, content: str, filename: str) -> str:
        if "getServerSideProps" in content:
            return "SSR"
        if "getStaticProps" in content:
            if re.search(r"revalidate\s*:", content):
                return "ISR"
            return "SSG"
        if "'use client'" in content or '"use client"' in content:
            return "CSR"
        if filename.startswith("app/") or "/app/" in filename:
            return "RSC"
        return "CSR"

    def _file_to_route(self, filename: str) -> str:
        route = filename.replace("\\", "/")
        for ext in [".tsx", ".ts", ".jsx", ".js"]:
            route = route.replace(ext, "")
        route = re.sub(r"\[\.\.\.(.+?)\]", r"*", route)
        route = re.sub(r"\[(.+?)\]", r":\1", route)
        if route == "index":
            return "/"
        route = re.sub(r"/index$", "", route)
        return "/" + route

    def _infer_routes_from_llm(self) -> dict:
        files = self.list_source_files("**/*.{ts,tsx,js,jsx}")
        system = "You are a route structure analyst. Return JSON only."
        prompt = (
            f"Project files:\n{json.dumps(files[:50], indent=2)}\n\n"
            "Infer the route manifest. Return: {\"<route_path>\": {\"render_mode\": \"CSR|SSR|SSG|ISR|RSC\", \"is_dynamic\": bool}}"
        )
        return self.ask_llm_json(system, prompt)

    # ─── Task 00.3 — API Contract Snapshot ───────────────────────────────────

    def _task_003_api_contract(self):
        self.log("Task 00.3: Capturing API contract snapshot...")
        try:
            src = Path(self.config.source_path)
            api_files: List[str] = []

            for pattern in ["**/*router*.{ts,js}", "**/*routes*.{ts,js}", "**/*controller*.{ts,js}", "api/**/*.{ts,js}", "routes/**/*.{ts,js}"]:
                api_files.extend([str(f.relative_to(src)) for f in src.glob(pattern) if f.is_file()])

            api_files = list(set(api_files))[:20]  # Cap to avoid token overflow

            code_snippets = {}
            for f in api_files:
                try:
                    code_snippets[f] = (src / f).read_text(encoding="utf-8", errors="ignore")[:3000]
                except Exception:
                    pass

            # Check for OpenAPI spec
            for spec_name in ["openapi.json", "swagger.json", "openapi.yaml", "swagger.yaml"]:
                spec_path = src / spec_name
                if spec_path.exists():
                    self.log(f"Found existing OpenAPI spec: {spec_name}")
                    self.write_snapshot("pre-migration-openapi.json", spec_path.read_text())
                    break

            system = (
                "You are an API contract analyst. Extract the complete API surface. "
                "Return JSON only."
            )
            prompt = (
                f"Backend framework: Express/Fastify/NestJS/other\n"
                f"Source files:\n{json.dumps(code_snippets, indent=2)}\n\n"
                "Extract the full API contract. Return:\n"
                "{\n"
                "  \"version\": \"1.0.0\",\n"
                "  \"endpoints\": {\n"
                "    \"METHOD /path\": {\n"
                "      \"method\": \"GET|POST|PUT|PATCH|DELETE\",\n"
                "      \"path\": \"/path\",\n"
                "      \"params\": {},\n"
                "      \"query\": {},\n"
                "      \"body\": null,\n"
                "      \"responses\": { \"200\": { \"schema\": {} }, \"400\": { \"schema\": {} } },\n"
                "      \"auth_required\": true,\n"
                "      \"headers\": { \"required\": [], \"response\": [] }\n"
                "    }\n"
                "  }\n"
                "}"
            )
            contract = self.ask_llm_json(system, prompt)
            contract["capturedAt"] = __import__("datetime").datetime.utcnow().isoformat()
            self.write_snapshot("pre-migration-api-contract.json", contract)
            self.task_done("00.3")
        except Exception as e:
            self._add_failure(
                "00.3", "API Contract Snapshot", FailureType.CONTRACT, Severity.CRITICAL,
                str(e), "Failed to extract API contract.", "Verify backend source files exist.",
            )
            self.task_fail("00.3")

    # ─── Task 00.4 — State Architecture Map ──────────────────────────────────

    def _task_004_state_map(self):
        self.log("Task 00.4: Mapping state architecture...")
        try:
            src = Path(self.config.source_path)
            state_files: Dict[str, str] = {}

            patterns = [
                "**/*Slice*.{ts,js}", "**/*slice*.{ts,js}",
                "**/*store*.{ts,js}", "**/*Store*.{ts,js}",
                "**/*context*.{tsx,ts,jsx,js}", "**/*Context*.{tsx,ts,jsx,js}",
                "**/*atom*.{ts,js}", "**/*atoms*.{ts,js}",
            ]
            for pat in patterns:
                for f in src.glob(pat):
                    rel = str(f.relative_to(src))
                    try:
                        state_files[rel] = f.read_text(encoding="utf-8", errors="ignore")[:2000]
                    except Exception:
                        pass

            if not state_files:
                self.write_snapshot("state-flow.json", {"redux": {}, "zustand": {}, "context": [], "note": "No state files found"})
                self.task_done("00.4")
                return

            system = "You are a state management analyst. Return JSON only."
            prompt = (
                f"State files:\n{json.dumps(state_files, indent=2)}\n\n"
                "Produce a state architecture map:\n"
                "{\n"
                "  \"redux\": { \"<slice>\": { \"file\": \"\", \"initial_state\": {}, \"actions\": [] } },\n"
                "  \"zustand\": { \"<store>\": { \"file\": \"\", \"state_shape\": {} } },\n"
                "  \"context\": [ { \"name\": \"\", \"file\": \"\", \"shape\": {} } ],\n"
                "  \"jotai\": [ { \"atom\": \"\", \"file\": \"\", \"default\": null } ],\n"
                "  \"migration_notes\": \"What needs to change for target stack\"\n"
                "}"
            )
            result = self.ask_llm_json(system, prompt)
            self.write_snapshot("state-flow.json", result)
            self.task_done("00.4")
        except Exception as e:
            self._add_failure("00.4", "State Architecture Map", FailureType.UNKNOWN, Severity.MEDIUM, str(e))
            self.task_fail("00.4")

    # ─── Task 00.5 — SEO Snapshot ─────────────────────────────────────────────

    def _task_005_seo_snapshot(self):
        self.log("Task 00.5: Capturing SEO snapshot (static analysis)...")
        try:
            src = Path(self.config.source_path)
            route_manifest = self.read_snapshot("route-manifest.json") or {}
            seo_snapshot: Dict[str, Any] = {}

            for route, info in route_manifest.items():
                file_rel = info.get("file", "")
                file_path = src / file_rel if file_rel else None
                content = file_path.read_text(encoding="utf-8", errors="ignore") if file_path and file_path.exists() else ""

                if content:
                    system = "You are an SEO metadata analyst. Return JSON only."
                    prompt = (
                        f"Route: {route}\nFile: {file_rel}\n\n"
                        f"Source code:\n{content[:3000]}\n\n"
                        "Extract all SEO metadata. Return:\n"
                        "{\n"
                        "  \"title\": null,\n"
                        "  \"meta_description\": null,\n"
                        "  \"og_title\": null,\n"
                        "  \"og_description\": null,\n"
                        "  \"og_image\": null,\n"
                        "  \"canonical\": null,\n"
                        "  \"h1\": [],\n"
                        "  \"json_ld\": [],\n"
                        "  \"robots_meta\": \"index,follow\"\n"
                        "}"
                    )
                    seo_data = self.ask_llm_json(system, prompt)
                else:
                    seo_data = {"title": None, "meta_description": None, "h1": [], "robots_meta": "index,follow"}

                seo_snapshot[route] = seo_data

            self.write_snapshot("seo-snapshot.json", seo_snapshot)
            self.task_done("00.5")
        except Exception as e:
            self._add_failure("00.5", "SEO Snapshot", FailureType.SEO, Severity.HIGH, str(e))
            self.task_fail("00.5")

    # ─── Task 00.6 — Screenshots ──────────────────────────────────────────────

    def _task_006_screenshots(self):
        self.log("Task 00.6: Pre-migration screenshots (Playwright)...")
        screenshots_dir = Path(self.config.snapshots_path) / "pre-migration-screenshots"
        screenshots_dir.mkdir(parents=True, exist_ok=True)

        # Try Playwright if available; gracefully skip if not
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.log("Playwright not installed — skipping screenshots. Run: playwright install", level="WARN")
            self.task_done("00.6")
            return

        route_manifest = self.read_snapshot("route-manifest.json") or {}
        if not route_manifest:
            self.log("No routes found — skipping screenshots.", level="WARN")
            self.task_done("00.6")
            return

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                for route in list(route_manifest.keys())[:20]:  # Cap at 20 routes
                    try:
                        page = browser.new_page()
                        page.set_viewport_size({"width": 1440, "height": 900})
                        page.goto(f"{self.config.base_url}{route}", wait_until="networkidle", timeout=10000)
                        filename = (route.replace("/", "_").lstrip("_") or "index") + ".png"
                        page.screenshot(path=str(screenshots_dir / filename), full_page=True)
                        page.close()
                        self.log(f"  Screenshot: {route}")
                    except Exception as e:
                        self.log(f"  Could not screenshot {route}: {e}", level="WARN")
                browser.close()
            self.task_done("00.6")
        except Exception as e:
            self.log(f"Screenshot capture failed (non-critical): {e}", level="WARN")
            self.task_done("00.6")  # Non-blocking — screenshots are best-effort

    # ─── Task 00.7 — Test Coverage Baseline ──────────────────────────────────

    def _task_007_test_baseline(self):
        self.log("Task 00.7: Capturing test coverage baseline...")
        try:
            src = Path(self.config.source_path)
            test_files = list(src.glob("**/*.test.{ts,tsx,js,jsx}")) + list(src.glob("**/*.spec.{ts,tsx,js,jsx}"))
            test_count = len(test_files)

            baseline = {
                "total_test_files": test_count,
                "test_framework": self._detect_test_framework(src),
                "test_files": [str(f.relative_to(src)) for f in test_files[:50]],
                "coverage": {"lines": 0, "branches": 0, "functions": 0},
                "note": "Static analysis only — run tests to get exact coverage numbers.",
            }

            self.write_snapshot("test-coverage-baseline.json", baseline)
            self.task_done("00.7")
        except Exception as e:
            self._add_failure("00.7", "Test Coverage Baseline", FailureType.UNKNOWN, Severity.MEDIUM, str(e))
            self.task_fail("00.7")

    def _detect_test_framework(self, src: Path) -> str:
        pkg_path = src / "package.json"
        if pkg_path.exists():
            pkg = json.loads(pkg_path.read_text())
            all_deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
            if "vitest" in all_deps:
                return "vitest"
            if "jest" in all_deps or "@jest/core" in all_deps:
                return "jest"
        return "unknown"
