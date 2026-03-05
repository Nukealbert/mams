"""
MAMS — Agent 00: Archaeologist (Pre-Migration Intelligence)

Tasks:
  00.1 — Dependency graph construction (JS: package.json, Java: pom.xml/build.gradle, Python: requirements.txt/pyproject.toml)
  00.2 — Rendering mode detection (SSR/SSG/ISR/CSR/RSC per route — JS only)
  00.3 — API contract snapshot (routes, schemas, status codes)
  00.4 — State architecture map (Redux, Vuex, MobX, Pinia, Zustand, Context, Django sessions)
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
        lang = self.config.language_family
        self._task_001_dep_graph(lang)
        self._task_002_rendering_modes(lang)
        self._task_003_api_contract(lang)
        self._task_004_state_map(lang)
        self._task_005_seo_snapshot(lang)
        self._task_006_screenshots()
        self._task_007_test_baseline(lang)

    # ─── Task 00.1 — Dependency Graph ─────────────────────────────────────────

    def _task_001_dep_graph(self, lang: str):
        self.log(f"Task 00.1: Building dependency graph (language_family={lang})...")
        try:
            src = Path(self.config.source_path)

            if lang == "java":
                self._dep_graph_java(src)
            elif lang == "python":
                self._dep_graph_python(src)
            else:
                self._dep_graph_javascript(src)

            self.task_done("00.1")
        except Exception as e:
            self._add_failure(
                "00.1", "Dependency Graph", FailureType.UNKNOWN, Severity.HIGH,
                str(e), "Failed to parse dependency manifest or get LLM analysis.",
                "Verify the project root has a valid dependency manifest.",
            )
            self.task_fail("00.1")

    def _dep_graph_javascript(self, src: Path):
        pkg_path = src / "package.json"
        if not pkg_path.exists():
            self.log("No package.json found — skipping dep graph", level="WARN")
            self.write_snapshot("dep-graph.json", {"direct": {}, "incompatible_with_target": [], "upgrade_map": {}})
            return

        pkg = json.loads(pkg_path.read_text())
        all_deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}

        prompt = (
            f"Source stack: {self.config.source_stack.value}\n"
            f"Target stack: {self.config.target_stack.value}\n\n"
            f"package.json dependencies:\n{json.dumps(all_deps, indent=2)}\n\n"
            "Analyze these dependencies and return a JSON object with:\n"
            '{ "direct": { "<pkg>": { "current": "<ver>", "action": "KEEP|REMOVE|REPLACE|UPGRADE", '
            '"replace_with": "<new_pkg>", "notes": "<reason>" } }, '
            '"incompatible_with_target": [], "upgrade_map": {}, "deprecated": [], "new_packages_required": [] }'
        )
        system = (
            "You are an expert Node.js dependency migration analyst. "
            "Analyze package dependencies and return structured JSON only."
        )
        result = self.ask_llm_json(system, prompt)
        self.write_snapshot("dep-graph.json", result)

    def _dep_graph_java(self, src: Path):
        manifest_content = ""
        manifest_type = "unknown"

        pom = src / "pom.xml"
        gradle = src / "build.gradle"
        gradle_kts = src / "build.gradle.kts"

        if pom.exists():
            manifest_content = pom.read_text(encoding="utf-8", errors="ignore")[:6000]
            manifest_type = "maven"
        elif gradle_kts.exists():
            manifest_content = gradle_kts.read_text(encoding="utf-8", errors="ignore")[:6000]
            manifest_type = "gradle-kts"
        elif gradle.exists():
            manifest_content = gradle.read_text(encoding="utf-8", errors="ignore")[:6000]
            manifest_type = "gradle"

        prompt = (
            f"Source: {self.config.source_stack.value} → Target: {self.config.target_stack.value}\n"
            f"Build tool: {manifest_type}\n\n"
            f"Manifest:\n{manifest_content}\n\n"
            "Return JSON: { \"dependencies\": {\"<groupId:artifactId>\": {\"version\": \"\", \"action\": \"KEEP|UPGRADE|REPLACE|REMOVE\", \"replace_with\": \"\", \"notes\": \"\"}}, "
            "\"spring_boot_version_target\": \"3.x\", \"java_version_target\": \"21\", \"new_dependencies_required\": [] }"
        )
        system = "You are a Java/Maven/Gradle dependency migration expert. Return structured JSON only."
        result = self.ask_llm_json(system, prompt)
        result["manifest_type"] = manifest_type
        self.write_snapshot("dep-graph.json", result)

    def _dep_graph_python(self, src: Path):
        deps_content = ""
        manifest_type = "unknown"

        req = src / "requirements.txt"
        pyproject = src / "pyproject.toml"
        pipfile = src / "Pipfile"

        if pyproject.exists():
            deps_content = pyproject.read_text(encoding="utf-8", errors="ignore")[:4000]
            manifest_type = "pyproject.toml"
        elif req.exists():
            deps_content = req.read_text(encoding="utf-8", errors="ignore")[:4000]
            manifest_type = "requirements.txt"
        elif pipfile.exists():
            deps_content = pipfile.read_text(encoding="utf-8", errors="ignore")[:4000]
            manifest_type = "Pipfile"

        prompt = (
            f"Source: {self.config.source_stack.value} → Target: {self.config.target_stack.value}\n"
            f"Manifest type: {manifest_type}\n\n"
            f"Dependencies:\n{deps_content}\n\n"
            "Return JSON: { \"packages\": {\"<package>\": {\"version\": \"\", \"action\": \"KEEP|UPGRADE|REPLACE|REMOVE\", \"replace_with\": \"\", \"notes\": \"\"}}, "
            "\"new_packages_required\": [], \"python_version_target\": \"3.12\" }"
        )
        system = "You are a Python dependency migration expert. Return structured JSON only."
        result = self.ask_llm_json(system, prompt)
        result["manifest_type"] = manifest_type
        self.write_snapshot("dep-graph.json", result)

    # ─── Task 00.2 — Rendering Modes ─────────────────────────────────────────

    def _task_002_rendering_modes(self, lang: str):
        self.log("Task 00.2: Detecting rendering modes per route...")
        if lang in ("java", "python"):
            # Non-JS ecosystems: detect server-side view templates only
            self._detect_server_templates(lang)
            return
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

    def _detect_server_templates(self, lang: str):
        """For Java/Python projects: snapshot template/view structure."""
        try:
            src = Path(self.config.source_path)
            template_manifest: Dict[str, Any] = {}

            if lang == "java":
                # Thymeleaf, JSP, FreeMarker
                for pat in ["**/*.html", "**/*.jsp", "**/*.ftl", "**/*.ftlh"]:
                    for f in src.glob(pat):
                        if "node_modules" in str(f) or "target" in str(f):
                            continue
                        rel = str(f.relative_to(src))
                        template_manifest[rel] = {
                            "type": f.suffix.lstrip("."),
                            "render_mode": "SSR",
                        }
            elif lang == "python":
                # Jinja2/Django templates
                for pat in ["**/templates/**/*.html", "**/templates/**/*.jinja", "**/templates/**/*.j2"]:
                    for f in src.glob(pat):
                        rel = str(f.relative_to(src))
                        template_manifest[rel] = {
                            "type": "server_template",
                            "render_mode": "SSR",
                        }

            self.write_snapshot("route-manifest.json", template_manifest)
            self.task_done("00.2")
        except Exception as e:
            self._add_failure("00.2", "Server Template Detection", FailureType.UNKNOWN, Severity.MEDIUM, str(e))
            self.task_fail("00.2")

    # ─── Task 00.3 — API Contract Snapshot ───────────────────────────────────

    def _task_003_api_contract(self, lang: str):
        self.log(f"Task 00.3: Capturing API contract snapshot (lang={lang})...")
        try:
            src = Path(self.config.source_path)
            api_files: List[str] = []
            framework_hint = self.config.source_stack.value

            if lang == "java":
                # Spring MVC/Boot: look for @RestController, @RequestMapping
                for pat in ["**/*Controller*.java", "**/*Resource*.java", "**/*RestController*.java"]:
                    api_files.extend([str(f.relative_to(src)) for f in src.glob(pat) if f.is_file()])
            elif lang == "python":
                # Django urls.py, Flask routes, FastAPI routers
                for pat in ["**/urls.py", "**/routes.py", "**/views.py", "**/api.py", "**/*router*.py"]:
                    api_files.extend([str(f.relative_to(src)) for f in src.glob(pat) if f.is_file()])
            else:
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
                f"Backend framework: {framework_hint}\n"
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

    def _task_004_state_map(self, lang: str):
        self.log("Task 00.4: Mapping state architecture...")
        try:
            src = Path(self.config.source_path)
            state_files: Dict[str, str] = {}

            if lang == "java":
                # Java: no client-side state. Capture Spring beans / services.
                for pat in ["**/*Service*.java", "**/*Repository*.java", "**/*Bean*.java"]:
                    for f in src.glob(pat):
                        if "test" in str(f).lower():
                            continue
                        rel = str(f.relative_to(src))
                        try:
                            state_files[rel] = f.read_text(encoding="utf-8", errors="ignore")[:1000]
                        except Exception:
                            pass
            elif lang == "python":
                # Python: Django models, Flask-Login session
                for pat in ["**/models.py", "**/model.py", "**/*model*.py"]:
                    for f in src.glob(pat):
                        rel = str(f.relative_to(src))
                        try:
                            state_files[rel] = f.read_text(encoding="utf-8", errors="ignore")[:1000]
                        except Exception:
                            pass
            else:
                patterns = [
                    "**/*Slice*.{ts,js}", "**/*slice*.{ts,js}",
                    "**/*store*.{ts,js}", "**/*Store*.{ts,js}",
                    "**/*context*.{tsx,ts,jsx,js}", "**/*Context*.{tsx,ts,jsx,js}",
                    "**/*atom*.{ts,js}", "**/*atoms*.{ts,js}",
                    # Vue Vuex / Pinia
                    "**/store/**/*.{ts,js,vue}",
                    # Angular services
                    "**/*service*.ts", "**/*.store.ts",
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

    def _task_005_seo_snapshot(self, lang: str):
        self.log("Task 00.5: Capturing SEO snapshot (static analysis)...")
        if lang == "java":
            # Java: SEO typically in Thymeleaf templates — scan HTML templates
            self._seo_java_templates()
            return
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

    def _seo_java_templates(self):
        """SEO snapshot for Java Thymeleaf/JSP templates."""
        try:
            src = Path(self.config.source_path)
            seo_snapshot: Dict[str, Any] = {}
            for f in list(src.glob("**/templates/**/*.html")) + list(src.glob("**/*.jsp")):
                if "target" in str(f):
                    continue
                rel = str(f.relative_to(src))
                content = f.read_text(encoding="utf-8", errors="ignore")[:2000]
                system = "You are an SEO metadata analyst. Return JSON only."
                prompt = (
                    f"File: {rel}\nContent:\n{content}\n\n"
                    "Extract: {\"title\": null, \"meta_description\": null, \"h1\": [], \"og_title\": null, \"robots_meta\": \"index,follow\"}"
                )
                seo_snapshot[rel] = self.ask_llm_json(system, prompt)
            self.write_snapshot("seo-snapshot.json", seo_snapshot)
            self.task_done("00.5")
        except Exception as e:
            self._add_failure("00.5", "SEO Snapshot (Java)", FailureType.SEO, Severity.MEDIUM, str(e))
            self.task_fail("00.5")

    # ─── Task 00.7 — Test Coverage Baseline ──────────────────────────────────

    def _task_007_test_baseline(self, lang: str):
        self.log(f"Task 00.7: Capturing test coverage baseline (lang={lang})...")
        try:
            src = Path(self.config.source_path)

            if lang == "java":
                # JUnit tests
                test_files = list(src.glob("**/src/test/**/*.java"))
                framework = self._detect_test_framework_java(src)
            elif lang == "python":
                # pytest / unittest
                test_files = list(src.glob("**/test_*.py")) + list(src.glob("**/*_test.py")) + list(src.glob("**/tests/**/*.py"))
                framework = "pytest"
            else:
                # JS ecosystem
                test_files = (
                    list(src.glob("**/*.test.ts")) + list(src.glob("**/*.test.tsx")) +
                    list(src.glob("**/*.test.js")) + list(src.glob("**/*.test.jsx")) +
                    list(src.glob("**/*.spec.ts")) + list(src.glob("**/*.spec.tsx")) +
                    list(src.glob("**/*.spec.js")) + list(src.glob("**/*.spec.jsx"))
                )
                framework = self._detect_test_framework_js(src)

            baseline = {
                "total_test_files": len(test_files),
                "test_framework": framework,
                "test_files": [str(f.relative_to(src)) for f in test_files[:50]],
                "coverage": {"lines": 0, "branches": 0, "functions": 0},
                "language_family": lang,
                "note": "Static analysis only — run tests to get exact coverage numbers.",
            }

            self.write_snapshot("test-coverage-baseline.json", baseline)
            self.task_done("00.7")
        except Exception as e:
            self._add_failure("00.7", "Test Coverage Baseline", FailureType.UNKNOWN, Severity.MEDIUM, str(e))
            self.task_fail("00.7")

    def _detect_test_framework_js(self, src: Path) -> str:
        pkg_path = src / "package.json"
        if pkg_path.exists():
            try:
                pkg = json.loads(pkg_path.read_text())
                all_deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
                if "vitest" in all_deps:
                    return "vitest"
                if "jest" in all_deps or "@jest/core" in all_deps:
                    return "jest"
                if "mocha" in all_deps:
                    return "mocha"
                if "enzyme" in all_deps:
                    return "enzyme"
            except Exception:
                pass
        return "unknown"

    def _detect_test_framework(self, src: Path) -> str:
        """Backward-compat alias for JS test framework detection."""
        return self._detect_test_framework_js(src)

    def _detect_test_framework_java(self, src: Path) -> str:
        pom = src / "pom.xml"
        if pom.exists():
            content = pom.read_text(encoding="utf-8", errors="ignore")
            if "junit-jupiter" in content or "junit5" in content.lower():
                return "junit5"
            if "junit" in content:
                return "junit4"
        gradle = src / "build.gradle"
        if gradle.exists():
            content = gradle.read_text(encoding="utf-8", errors="ignore")
            if "junit-jupiter" in content:
                return "junit5"
            if "junit" in content:
                return "junit4"
        return "junit4"
