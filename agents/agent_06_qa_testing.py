"""
MAMS — Agent 06: QA & Testing Migration

Tasks:
  06.1 — Jest → Vitest migration
  06.2 — E2E critical flow test generation (Playwright)
  06.3 — Hydration test suite generation
  06.4 — Visual regression test setup
  06.5 — Performance regression baseline (Lighthouse CI config)

Gate: E2E pass rate >= 95%, test coverage >= baseline, performance within 5 Lighthouse points.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import List

from agents.base_agent import BaseAgent
from mams_types import FailureType, Severity


class QATestingAgent(BaseAgent):
    agent_id = "06_qa_testing"
    phase_name = "QA"

    def run_tasks(self, prior_failures):
        test_baseline = self.read_snapshot("test-coverage-baseline.json") or {}
        route_manifest = self.read_snapshot("route-manifest.json") or {}
        api_contract = self.read_snapshot("pre-migration-api-contract.json") or {}
        prior_context = self._format_prior_failures(prior_failures)
        lang = self.config.language_family
        source = self.config.source_stack.value

        if lang == "java":
            self._task_junit_migration(test_baseline, prior_context)
            self._task_062_e2e_tests(api_contract, prior_context)
        elif lang == "python":
            self._task_pytest_migration(test_baseline, prior_context)
            self._task_062_e2e_tests(api_contract, prior_context)
        else:
            # Detect what framework we came from
            if "Mocha" in source:
                self._task_mocha_to_vitest(prior_context)
            elif "Enzyme" in source:
                self._task_enzyme_to_rtl(prior_context)
            else:
                self._task_061_vitest_migration(test_baseline, prior_context)
            self._task_062_e2e_tests(api_contract, prior_context)
            self._task_063_hydration_tests(route_manifest, prior_context)
            self._task_064_visual_regression_tests(route_manifest)
            self._task_065_lighthouse_config()

    def _format_prior_failures(self, failures) -> str:
        if not failures:
            return ""
        lines = ["\n=== PRIOR FAILURE CONTEXT ==="]
        for f in failures:
            lines.append(f"[{f.task_id}] {f.error_message}")
        return "\n".join(lines)

    # ─── Mocha → Vitest ───────────────────────────────────────────────────────

    def _task_mocha_to_vitest(self, prior_context: str):
        self.log("Task 06.1: Migrating Mocha + Chai → Vitest...")
        try:
            out = Path(self.config.output_path)

            # Write vitest.config.ts
            (out / "vitest.config.ts").write_text(self._generate_vitest_config(), encoding="utf-8")
            self._files_changed.append("vitest.config.ts")

            test_files = (
                list(out.glob("**/*.test.js")) + list(out.glob("**/*.spec.js")) +
                list(out.glob("**/*.test.ts")) + list(out.glob("**/*.spec.ts"))
            )
            test_files = [f for f in test_files if "node_modules" not in str(f)]

            instructions = (
                "Migrate this Mocha + Chai test file to Vitest:\n"
                "1. Remove: const { expect } = require('chai'); → use Vitest's built-in expect\n"
                "2. Remove: require('mocha') / import from 'mocha'\n"
                "3. Add: import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest' (or rely on globals)\n"
                "4. Replace: sinon.stub() → vi.fn() / vi.spyOn()\n"
                "5. Replace: sinon.restore() → vi.restoreAllMocks()\n"
                "6. Replace: chai expect(x).to.equal(y) → expect(x).toBe(y)\n"
                "7. Replace: chai expect(x).to.deep.equal(y) → expect(x).toEqual(y)\n"
                "8. Replace: chai expect(x).to.be.null → expect(x).toBeNull()\n"
                "9. Replace: chai expect(x).to.be.true → expect(x).toBe(true)\n"
                "10. Replace: chai expect(fn).to.throw(Error) → expect(fn).toThrow(Error)\n"
                "11. Remove: .mocharc.js / .mocharc.yml — use vitest.config.ts instead\n"
            ) + prior_context

            for f in test_files[:30]:
                try:
                    content = f.read_text(encoding="utf-8")
                    if any(p in content for p in ["mocha", "chai", "sinon", "require('assert')"]):
                        transformed = self.transform_file(content, instructions, f.name)
                        f.write_text(transformed, encoding="utf-8")
                        self._files_changed.append(str(f.relative_to(out)))
                except Exception as e:
                    self.log(f"  Could not migrate {f.name}: {e}", level="WARN")

            self.task_done("06.1")
        except Exception as e:
            self._add_failure("06.1", "Mocha→Vitest", FailureType.BUILD, Severity.HIGH, str(e))
            self.task_fail("06.1")

    # ─── Enzyme → React Testing Library ──────────────────────────────────────

    def _task_enzyme_to_rtl(self, prior_context: str):
        self.log("Task 06.1: Migrating Enzyme → React Testing Library (RTL)...")
        try:
            out = Path(self.config.output_path)

            # Write vitest.config.ts with RTL setup
            vitest_config = self._generate_vitest_config()
            (out / "vitest.config.ts").write_text(vitest_config, encoding="utf-8")
            self._files_changed.append("vitest.config.ts")

            # Write RTL setup file
            setup_content = """\
import '@testing-library/jest-dom';
"""
            setup_path = out / "src" / "setupTests.ts"
            if not setup_path.parent.exists():
                setup_path.parent.mkdir(parents=True, exist_ok=True)
            setup_path.write_text(setup_content, encoding="utf-8")
            self._files_changed.append("src/setupTests.ts")

            test_files = (
                list(out.glob("**/*.test.tsx")) + list(out.glob("**/*.spec.tsx")) +
                list(out.glob("**/*.test.jsx")) + list(out.glob("**/*.spec.jsx"))
            )
            test_files = [f for f in test_files if "node_modules" not in str(f)]

            instructions = (
                "Migrate this Enzyme test file to React Testing Library (RTL) + Vitest:\n"
                "1. Replace: import { shallow, mount } from 'enzyme' → import { render, screen } from '@testing-library/react'\n"
                "2. Replace: shallow(<Component />) → render(<Component />)\n"
                "3. Replace: mount(<Component />) → render(<Component />)\n"
                "4. Replace: wrapper.find('button').simulate('click') → await userEvent.click(screen.getByRole('button'))\n"
                "5. Replace: wrapper.find('.classname') → screen.getByRole() or screen.getByTestId()\n"
                "6. Replace: wrapper.text() → screen.getByText()\n"
                "7. Replace: wrapper.prop('onClick')() → userEvent.click(element)\n"
                "8. Replace: wrapper.state() → (no direct state access — test observable behavior instead)\n"
                "9. Replace: wrapper.instance() → (no instance access — test from user perspective)\n"
                "10. Add: import userEvent from '@testing-library/user-event'\n"
                "11. Replace jest.* → vi.* (Vitest mocking API)\n"
                "12. Prefer getByRole > getByTestId > getByText for queries (accessibility-first)\n"
            ) + prior_context

            for f in test_files[:30]:
                try:
                    content = f.read_text(encoding="utf-8")
                    if "enzyme" in content.lower() or "shallow(" in content or "mount(" in content:
                        transformed = self.transform_file(content, instructions, f.name)
                        f.write_text(transformed, encoding="utf-8")
                        self._files_changed.append(str(f.relative_to(out)))
                except Exception as e:
                    self.log(f"  Could not migrate {f.name}: {e}", level="WARN")

            self.task_done("06.1")
        except Exception as e:
            self._add_failure("06.1", "Enzyme→RTL", FailureType.BUILD, Severity.HIGH, str(e))
            self.task_fail("06.1")

    # ─── JUnit 4 → JUnit 5 ────────────────────────────────────────────────────

    def _task_junit_migration(self, test_baseline: dict, prior_context: str):
        self.log("Task 06.1: Migrating JUnit 4 → JUnit 5...")
        try:
            from protocols import java_migration_rules
            out = Path(self.config.output_path)

            java_test_files = list(out.glob("**/src/test/**/*.java"))
            if not java_test_files:
                self.task_done("06.1")
                return

            instructions = (
                java_migration_rules.as_prompt_context_junit() + "\n\n"
                "Apply JUnit 4 → JUnit 5 migration to this Java test file.\n"
                f"{prior_context}"
            )

            for f in java_test_files[:30]:
                try:
                    content = f.read_text(encoding="utf-8")
                    if "org.junit.Test" in content or "@RunWith" in content or "junit.framework" in content:
                        transformed = self.transform_file(content, instructions, f.name)
                        f.write_text(transformed, encoding="utf-8")
                        self._files_changed.append(str(f.relative_to(out)))
                except Exception as e:
                    self.log(f"  Could not migrate {f.name}: {e}", level="WARN")

            self.task_done("06.1")
        except Exception as e:
            self._add_failure("06.1", "JUnit Migration", FailureType.BUILD, Severity.HIGH, str(e))
            self.task_fail("06.1")

    # ─── pytest / Django test migration ──────────────────────────────────────

    def _task_pytest_migration(self, test_baseline: dict, prior_context: str):
        self.log("Task 06.1: Reviewing Python test suite for pytest compatibility...")
        try:
            out = Path(self.config.output_path)
            py_test_files = (
                list(out.glob("**/test_*.py")) +
                list(out.glob("**/*_test.py")) +
                list(out.glob("**/tests/**/*.py"))
            )
            py_test_files = [f for f in py_test_files if "__pycache__" not in str(f)]

            if not py_test_files:
                self.task_done("06.1")
                return

            if "Flask" in self.config.source_stack.value:
                instructions = (
                    "Migrate Flask test file → FastAPI + pytest test file:\n"
                    "1. Replace: app.test_client() → TestClient(app) from fastapi.testclient\n"
                    "2. Replace: client.get('/path') → client.get('/path') (same API)\n"
                    "3. Replace: response.status_code == 200 → assert response.status_code == 200\n"
                    "4. Replace: response.get_json() → response.json()\n"
                    "5. Replace: unittest.TestCase subclasses → plain pytest functions where possible\n"
                    "6. Add: from fastapi.testclient import TestClient\n"
                    "7. Use pytest fixtures for setup/teardown instead of setUp/tearDown\n"
                ) + prior_context
            else:
                instructions = (
                    "Review Django test file for Django 5 compatibility:\n"
                    "1. Replace: self.client.get('/path') → still valid\n"
                    "2. Add async test support where needed: @pytest.mark.asyncio\n"
                    "3. Update: TestCase.assertRaisesMessage → assertRaisesMessage (unchanged)\n"
                    "4. Keep: Django TestCase / TransactionTestCase subclasses (still valid)\n"
                    "5. Add: pytest-django compatibility if not already using\n"
                ) + prior_context

            for f in py_test_files[:20]:
                try:
                    content = f.read_text(encoding="utf-8")
                    rel = str(f.relative_to(out))
                    transformed = self.transform_file(content, instructions, rel)
                    f.write_text(transformed, encoding="utf-8")
                    self._files_changed.append(rel)
                except Exception as e:
                    self.log(f"  Could not migrate {f.name}: {e}", level="WARN")

            self.task_done("06.1")
        except Exception as e:
            self._add_failure("06.1", "pytest Migration", FailureType.BUILD, Severity.HIGH, str(e))
            self.task_fail("06.1")

    # ─── Task 06.1 — Jest → Vitest ────────────────────────────────────────────

    def _task_061_vitest_migration(self, test_baseline: dict, prior_context: str):
        self.log("Task 06.1: Migrating Jest → Vitest...")
        try:
            out = Path(self.config.output_path)

            # Write vitest.config.ts
            vitest_config = self._generate_vitest_config()
            (out / "vitest.config.ts").write_text(vitest_config, encoding="utf-8")
            self._files_changed.append("vitest.config.ts")

            # Find and migrate test files
            test_files = (
                list(out.glob("**/*.test.ts")) + list(out.glob("**/*.test.tsx")) +
                list(out.glob("**/*.spec.ts")) + list(out.glob("**/*.spec.tsx")) +
                list(out.glob("**/*.test.js")) + list(out.glob("**/*.spec.js"))
            )
            test_files = [f for f in test_files if "node_modules" not in str(f)]

            instructions = (
                "Migrate this Jest test file to Vitest:\n"
                "API Change Map:\n"
                "- jest.fn()                 → vi.fn()\n"
                "- jest.spyOn()              → vi.spyOn()\n"
                "- jest.clearAllMocks()      → vi.clearAllMocks()\n"
                "- jest.resetAllMocks()      → vi.resetAllMocks()\n"
                "- jest.useFakeTimers()      → vi.useFakeTimers()\n"
                "- jest.runAllTimers()       → vi.runAllTimers()\n"
                "- jest.advanceTimersByTime() → vi.advanceTimersByTime()\n"
                "- jest.mock('./module')     → vi.mock('./module')\n"
                "- @jest/globals import      → import { vi, describe, it, expect } from 'vitest'\n"
                "- setupFilesAfterFramework  → setupFiles in vitest.config.ts\n"
                "Note: describe, it, expect, beforeEach, afterEach are globals in Vitest (no import needed if globals: true)\n"
            ) + prior_context

            migrated_count = 0
            for f in test_files[:30]:
                try:
                    content = f.read_text(encoding="utf-8")
                    if "jest." in content or "from '@jest/" in content or "require('jest" in content:
                        transformed = self.transform_file(content, instructions, f.name)
                        f.write_text(transformed, encoding="utf-8")
                        self._files_changed.append(str(f.relative_to(out)))
                        migrated_count += 1
                except Exception as e:
                    self.log(f"  Could not migrate test {f.name}: {e}", level="WARN")

            self.log(f"  Migrated {migrated_count}/{len(test_files)} test files to Vitest")
            self.task_done("06.1")
        except Exception as e:
            self._add_failure("06.1", "Jest→Vitest", FailureType.BUILD, Severity.HIGH, str(e))
            self.task_fail("06.1")

    def _generate_vitest_config(self) -> str:
        return """\
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react-swc';
import tsconfigPaths from 'vite-tsconfig-paths';

export default defineConfig({
  plugins: [react(), tsconfigPaths()],
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: ['./src/setupTests.ts'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json', 'html'],
      thresholds: {
        lines: 80,
        branches: 75,
        functions: 80,
      },
    },
  },
});
"""

    # ─── Task 06.2 — E2E Tests ────────────────────────────────────────────────

    def _task_062_e2e_tests(self, api_contract: dict, prior_context: str):
        self.log("Task 06.2: Generating E2E critical flow tests (Playwright)...")
        try:
            out = Path(self.config.output_path)
            e2e_dir = out / "tests" / "e2e"
            e2e_dir.mkdir(parents=True, exist_ok=True)

            endpoints = api_contract.get("endpoints", {})
            system = (
                "You are a Playwright E2E test generator. "
                "Generate complete, runnable test files. "
                "Return ONLY TypeScript code — no markdown, no explanations."
            )

            # Auth flow test
            has_auth = any("auth" in k.lower() or "login" in k.lower() for k in endpoints)
            if has_auth:
                auth_prompt = (
                    f"API endpoints: {json.dumps({k: v for k, v in endpoints.items() if 'auth' in k.lower()}, indent=2)}\n\n"
                    "Generate a Playwright E2E test for the authentication flow:\n"
                    "1. User signs up\n2. User logs in\n3. User accesses a protected route\n4. Verify API responses match contract schemas\n"
                    f"{prior_context}"
                )
                auth_test = self.ask_llm(system, auth_prompt)
                (e2e_dir / "auth-flow.spec.ts").write_text(auth_test, encoding="utf-8")
                self._files_changed.append("tests/e2e/auth-flow.spec.ts")

            # Generate Playwright config
            pw_config = self._generate_playwright_config()
            (out / "playwright.config.ts").write_text(pw_config, encoding="utf-8")
            self._files_changed.append("playwright.config.ts")

            self.task_done("06.2")
        except Exception as e:
            self._add_failure("06.2", "E2E Tests", FailureType.E2E, Severity.HIGH, str(e))
            self.task_fail("06.2")

    def _generate_playwright_config(self) -> str:
        return """\
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',
  use: {
    baseURL: process.env.BASE_URL || 'http://localhost:3000',
    trace: 'on-first-retry',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
  ],
  webServer: {
    command: 'npm run preview',
    url: 'http://localhost:3000',
    reuseExistingServer: !process.env.CI,
  },
});
"""

    # ─── Task 06.3 — Hydration Tests ─────────────────────────────────────────

    def _task_063_hydration_tests(self, route_manifest: dict, prior_context: str):
        self.log("Task 06.3: Generating hydration mismatch tests...")
        try:
            out = Path(self.config.output_path)
            hydration_dir = out / "tests" / "hydration"
            hydration_dir.mkdir(parents=True, exist_ok=True)

            ssr_routes = [
                route for route, info in route_manifest.items()
                if info.get("render_mode") in ("SSR", "ISR", "RSC")
            ]

            if not ssr_routes:
                self.log("  No SSR routes — skipping hydration tests")
                self.task_done("06.3")
                return

            hydration_test = f"""\
// AUTO-GENERATED — Hydration mismatch tests
import {{ test, expect }} from '@playwright/test';

const SSR_ROUTES = {json.dumps(ssr_routes, indent=2)};

for (const route of SSR_ROUTES) {{
  test(`No hydration mismatch: ${{route}}`, async ({{ page }}) => {{
    const consoleLogs: string[] = [];
    page.on('console', msg => {{
      if (msg.type() === 'error') consoleLogs.push(msg.text());
    }});

    await page.goto(route);
    await page.waitForLoadState('networkidle');

    const hydrationErrors = consoleLogs.filter(log =>
      log.includes('Hydration failed') ||
      log.includes('did not match') ||
      log.includes('Warning: Text content did not match')
    );

    expect(hydrationErrors).toHaveLength(0);
  }});
}}
"""
            (hydration_dir / "hydration.spec.ts").write_text(hydration_test, encoding="utf-8")
            self._files_changed.append("tests/hydration/hydration.spec.ts")
            self.task_done("06.3")
        except Exception as e:
            self._add_failure("06.3", "Hydration Tests", FailureType.HYDRATION, Severity.HIGH, str(e))
            self.task_fail("06.3")

    # ─── Task 06.4 — Visual Regression Tests ─────────────────────────────────

    def _task_064_visual_regression_tests(self, route_manifest: dict):
        self.log("Task 06.4: Generating visual regression test suite...")
        try:
            out = Path(self.config.output_path)
            visual_dir = out / "tests" / "visual"
            visual_dir.mkdir(parents=True, exist_ok=True)

            routes = list(route_manifest.keys())[:20]
            visual_test = f"""\
// AUTO-GENERATED — Visual regression tests
// Requires: npm install pixelmatch pngjs
// Baselines: snapshots/pre-migration-screenshots/*.png
import {{ test, expect }} from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

const ROUTES = {json.dumps(routes, indent=2)};
const BASELINE_DIR = path.join(__dirname, '../../snapshots/pre-migration-screenshots');
const DIFF_DIR = path.join(__dirname, '../../reports/visual-diffs');

for (const route of ROUTES) {{
  test(`Visual regression: ${{route}}`, async ({{ page }}) => {{
    await page.setViewportSize({{ width: 1440, height: 900 }});
    await page.goto(route, {{ waitUntil: 'networkidle' }});

    const filename = route.replace(/\\//g, '_').replace(/^_/, '') || 'index';
    const baselinePath = path.join(BASELINE_DIR, `${{filename}}.png`);

    if (!fs.existsSync(baselinePath)) {{
      test.skip(true, `No baseline for ${{route}}`);
      return;
    }}

    // Use Playwright's built-in screenshot comparison
    await expect(page).toHaveScreenshot(`${{filename}}.png`, {{
      maxDiffPixelRatio: 0.01,  // 1% threshold
      fullPage: true,
    }});
  }});
}}
"""
            (visual_dir / "visual-regression.spec.ts").write_text(visual_test, encoding="utf-8")
            self._files_changed.append("tests/visual/visual-regression.spec.ts")
            self.task_done("06.4")
        except Exception as e:
            self._add_failure("06.4", "Visual Regression Tests", FailureType.VISUAL, Severity.MEDIUM, str(e))
            self.task_fail("06.4")

    # ─── Task 06.5 — Lighthouse Config ───────────────────────────────────────

    def _task_065_lighthouse_config(self):
        self.log("Task 06.5: Generating Lighthouse CI configuration...")
        try:
            out = Path(self.config.output_path)
            route_manifest = self.read_snapshot("route-manifest.json") or {}
            urls = list(route_manifest.keys())[:5] or ["/"]

            lhci_config = {
                "ci": {
                    "collect": {
                        "url": urls,
                        "startServerCommand": "npm run preview",
                        "numberOfRuns": 3,
                    },
                    "assert": {
                        "assertions": {
                            "categories:performance": ["error", {"minScore": 0.85}],
                            "categories:accessibility": ["error", {"minScore": 0.90}],
                            "categories:seo": ["error", {"minScore": 0.95}],
                            "first-contentful-paint": ["error", {"maxNumericValue": 2000}],
                            "largest-contentful-paint": ["error", {"maxNumericValue": 3000}],
                            "cumulative-layout-shift": ["error", {"maxNumericValue": 0.1}],
                            "total-blocking-time": ["error", {"maxNumericValue": 300}],
                        },
                    },
                    "upload": {
                        "target": "temporary-public-storage",
                    },
                }
            }

            import json as _json
            (out / "lighthouserc.json").write_text(_json.dumps(lhci_config, indent=2), encoding="utf-8")
            self._files_changed.append("lighthouserc.json")
            self.task_done("06.5")
        except Exception as e:
            self._add_failure("06.5", "Lighthouse Config", FailureType.PERF, Severity.LOW, str(e))
            self.task_fail("06.5")
