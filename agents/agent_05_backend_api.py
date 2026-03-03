"""
MAMS — Agent 05: Backend API Migration

Tasks:
  05.1 — Auto-generate contract tests from pre-migration API snapshot
  05.2 — CORS policy migration
  05.3 — Security headers migration
  05.4 — Rate limiting migration
  05.5 — OpenAPI spec generation & diff validation

Gate: All contract tests pass (zero breaking changes detected).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any

from agents.base_agent import BaseAgent
from protocols import api_contract_rules
from mams_types import FailureType, Severity


class BackendAPIAgent(BaseAgent):
    agent_id = "05_backend_api"
    phase_name = "BACKEND_API"

    def run_tasks(self, prior_failures):
        api_contract = self.read_snapshot("pre-migration-api-contract.json") or {}
        prior_context = self._format_prior_failures(prior_failures)

        self._task_051_contract_tests(api_contract, prior_context)
        self._task_052_cors_migration(api_contract, prior_context)
        self._task_053_security_headers(prior_context)
        self._task_054_rate_limiting(api_contract, prior_context)
        self._task_055_openapi_spec(prior_context)

    def _format_prior_failures(self, failures) -> str:
        if not failures:
            return ""
        lines = ["\n=== PRIOR FAILURE CONTEXT ==="]
        for f in failures:
            lines.append(f"[{f.task_id}] {f.error_message}")
            if f.suggested_fix:
                lines.append(f"  Fix: {f.suggested_fix}")
        return "\n".join(lines)

    # ─── Task 05.1 — Contract Tests ──────────────────────────────────────────

    def _task_051_contract_tests(self, api_contract: dict, prior_context: str):
        self.log("Task 05.1: Generating contract tests from pre-migration snapshot...")
        try:
            endpoints = api_contract.get("endpoints", {})
            if not endpoints:
                self.log("  No endpoints in contract snapshot — skipping", level="WARN")
                self.task_done("05.1")
                return

            out = Path(self.config.output_path)
            tests_dir = out / "tests" / "contract-tests"
            tests_dir.mkdir(parents=True, exist_ok=True)

            system = (
                "You are a contract test generator. Generate Vitest + supertest contract tests. "
                "Return ONLY the TypeScript test file content — no markdown, no explanations."
            )

            for endpoint_key, endpoint in list(endpoints.items())[:20]:
                prompt = (
                    f"{api_contract_rules.as_prompt_context()}\n\n"
                    f"Endpoint: {endpoint_key}\n"
                    f"Contract:\n{json.dumps(endpoint, indent=2)}\n\n"
                    "Generate a complete Vitest + supertest contract test file that:\n"
                    "1. Tests every documented response status code\n"
                    "2. Validates response body schema with AJV\n"
                    "3. Tests required headers\n"
                    "4. Uses test fixtures (no real DB calls)\n"
                    "5. Imports app from '../../src/app' (adjust path as needed)\n"
                    f"{prior_context}"
                )
                test_code = self.ask_llm(system, prompt)
                filename = endpoint_key.replace("/", "_").replace(" ", "_").replace(":", "") + ".contract.test.ts"
                (tests_dir / filename).write_text(test_code, encoding="utf-8")
                self._files_changed.append(f"tests/contract-tests/{filename}")

            self.log(f"  Generated {min(len(endpoints), 20)} contract test files")
            self.task_done("05.1")
        except Exception as e:
            self._add_failure("05.1", "Contract Tests", FailureType.CONTRACT, Severity.CRITICAL, str(e))
            self.task_fail("05.1")

    # ─── Task 05.2 — CORS Policy ─────────────────────────────────────────────

    def _task_052_cors_migration(self, api_contract: dict, prior_context: str):
        self.log("Task 05.2: Migrating CORS policy to Fastify...")
        try:
            out = Path(self.config.output_path)
            cors_files = []
            for f in list(out.glob("**/*.ts")) + list(out.glob("**/*.js")):
                if "node_modules" in str(f):
                    continue
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    if "cors" in content.lower() and ("app.use" in content or "fastify" in content):
                        cors_files.append(str(f.relative_to(out)))
                except Exception:
                    pass

            if cors_files:
                instructions = (
                    "Migrate CORS configuration from Express to Fastify:\n"
                    "OLD: app.use(cors({ origin: [...], methods: [...], credentials: true, maxAge: 86400 }))\n"
                    "NEW: await fastify.register(require('@fastify/cors'), { origin: [...], methods: [...], credentials: true, maxAge: 86400 })\n"
                    "1. Preserve ALL origin, methods, allowedHeaders, credentials, maxAge values\n"
                    "2. Use environment variable for allowed origins: process.env.ALLOWED_ORIGINS?.split(',')\n"
                    "3. Add preflight OPTIONS handling if not already present\n"
                ) + prior_context

                for rel in cors_files[:5]:
                    try:
                        source = (out / rel).read_text(encoding="utf-8")
                        transformed = self.transform_file(source, instructions, rel)
                        (out / rel).write_text(transformed, encoding="utf-8")
                        self._files_changed.append(rel)
                    except Exception as e:
                        self.log(f"  Could not migrate CORS in {rel}: {e}", level="WARN")

            self.task_done("05.2")
        except Exception as e:
            self._add_failure("05.2", "CORS Migration", FailureType.CONTRACT, Severity.HIGH, str(e))
            self.task_fail("05.2")

    # ─── Task 05.3 — Security Headers ────────────────────────────────────────

    def _task_053_security_headers(self, prior_context: str):
        self.log("Task 05.3: Setting up security headers with @fastify/helmet...")
        try:
            out = Path(self.config.output_path)
            server_file = None
            for candidate in ["src/server.ts", "src/app.ts", "server/index.ts", "server.ts", "app.ts"]:
                p = out / candidate
                if p.exists():
                    server_file = p
                    break

            if server_file is None:
                self.log("  No server entry file found — skipping", level="WARN")
                self.task_done("05.3")
                return

            content = server_file.read_text(encoding="utf-8")
            if "@fastify/helmet" not in content:
                instructions = (
                    "Add @fastify/helmet security headers to this Fastify server:\n"
                    "1. Add: await fastify.register(require('@fastify/helmet'), { contentSecurityPolicy: { directives: { defaultSrc: [\"'self'\"], ... } }, hsts: { maxAge: 31536000, includeSubDomains: true, preload: true } })\n"
                    "2. Preserve all existing registrations\n"
                    "3. Add import/require if needed\n"
                ) + prior_context
                transformed = self.transform_file(content, instructions, server_file.name)
                server_file.write_text(transformed, encoding="utf-8")
                self._files_changed.append(str(server_file.relative_to(out)))

            self.task_done("05.3")
        except Exception as e:
            self._add_failure("05.3", "Security Headers", FailureType.CONTRACT, Severity.HIGH, str(e))
            self.task_fail("05.3")

    # ─── Task 05.4 — Rate Limiting ────────────────────────────────────────────

    def _task_054_rate_limiting(self, api_contract: dict, prior_context: str):
        self.log("Task 05.4: Migrating rate limiting configuration...")
        try:
            out = Path(self.config.output_path)
            rate_limit_files = []
            for f in list(out.glob("**/*.ts")) + list(out.glob("**/*.js")):
                if "node_modules" in str(f):
                    continue
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    if "rateLimit" in content or "rate-limit" in content or "express-rate-limit" in content:
                        rate_limit_files.append(str(f.relative_to(out)))
                except Exception:
                    pass

            if rate_limit_files:
                instructions = (
                    "Migrate rate limiting from Express to Fastify:\n"
                    "OLD: app.use(rateLimit({ windowMs: 60000, max: 100 }))\n"
                    "NEW: await fastify.register(require('@fastify/rate-limit'), { global: false, max: 100, timeWindow: '1 minute' })\n"
                    "1. Add global: false to use per-route rate limiting\n"
                    "2. For auth endpoints use stricter limits (max: 10 per minute)\n"
                    "3. Set errorResponseBuilder to preserve error code format: { error: 'Too many requests', code: 'RATE_LIMIT_EXCEEDED' }\n"
                ) + prior_context

                for rel in rate_limit_files[:5]:
                    try:
                        source = (out / rel).read_text(encoding="utf-8")
                        transformed = self.transform_file(source, instructions, rel)
                        (out / rel).write_text(transformed, encoding="utf-8")
                        self._files_changed.append(rel)
                    except Exception as e:
                        self.log(f"  Could not migrate rate limiting in {rel}: {e}", level="WARN")

            self.task_done("05.4")
        except Exception as e:
            self._add_failure("05.4", "Rate Limiting", FailureType.CONTRACT, Severity.MEDIUM, str(e))
            self.task_fail("05.4")

    # ─── Task 05.5 — OpenAPI Spec ─────────────────────────────────────────────

    def _task_055_openapi_spec(self, prior_context: str):
        self.log("Task 05.5: Generating post-migration OpenAPI spec...")
        try:
            out = Path(self.config.output_path)
            api_contract = self.read_snapshot("pre-migration-api-contract.json") or {}

            system = "You are an OpenAPI spec generator. Return only valid OpenAPI 3.0 JSON."
            prompt = (
                f"Pre-migration API contract:\n{json.dumps(api_contract, indent=2)}\n\n"
                "Generate a complete OpenAPI 3.0 specification that:\n"
                "1. Documents all endpoints from the contract\n"
                "2. Preserves all schemas, status codes, and error shapes\n"
                "3. Includes security schemes for JWT auth\n"
                "4. Adds rate limit documentation in headers\n"
                "Return valid OpenAPI 3.0 JSON."
            )
            openapi_spec = self.ask_llm_json(system, prompt)

            snapshots_dir = Path(self.config.snapshots_path)
            (snapshots_dir / "post-migration-openapi.json").write_text(
                json.dumps(openapi_spec, indent=2), encoding="utf-8"
            )
            self.log("  OpenAPI spec saved to snapshots/post-migration-openapi.json")

            # Validate no breaking changes between pre and post specs
            pre_openapi_path = snapshots_dir / "pre-migration-openapi.json"
            if pre_openapi_path.exists():
                self._validate_openapi_diff(
                    json.loads(pre_openapi_path.read_text()),
                    openapi_spec,
                )

            self.task_done("05.5")
        except Exception as e:
            self._add_failure("05.5", "OpenAPI Spec", FailureType.CONTRACT, Severity.MEDIUM, str(e))
            self.task_fail("05.5")

    def _validate_openapi_diff(self, old_spec: dict, new_spec: dict):
        old_paths = set(old_spec.get("paths", {}).keys())
        new_paths = set(new_spec.get("paths", {}).keys())
        removed = old_paths - new_paths

        if removed:
            self._add_failure(
                "05.5", "OpenAPI Diff",
                FailureType.CONTRACT, Severity.CRITICAL,
                f"Breaking change: {len(removed)} endpoints removed from spec: {list(removed)[:5]}",
                "Endpoints were removed during migration.",
                "Verify all endpoints from pre-migration-api-contract.json are implemented.",
            )
            self.task_fail("05.5-diff")
        else:
            self.log(f"  OpenAPI diff: no removed endpoints ({len(new_paths)} total paths)")
