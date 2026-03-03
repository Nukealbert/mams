"""
MAMS — Agent 04: Backend Logic Migration

Tasks:
  04.1 — Express.js → Fastify (routes, middleware, plugins)
  04.2 — Sequelize → Prisma (schema, models, queries)
  04.3 — Authentication middleware migration
  04.4 — Error handler migration
  04.5 — Service layer migration

Gate: All unit tests pass, zero runtime errors in dev server, error shapes match pre-migration contract.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import List

from agents.base_agent import BaseAgent
from protocols import error_contract_rules
from mams_types import FailureType, Severity


class BackendLogicAgent(BaseAgent):
    agent_id = "04_backend_logic"
    phase_name = "BACKEND_LOGIC"

    def run_tasks(self, prior_failures):
        api_contract = self.read_snapshot("pre-migration-api-contract.json") or {}
        prior_context = self._format_prior_failures(prior_failures)

        self._task_041_express_to_fastify(api_contract, prior_context)
        self._task_042_sequelize_to_prisma(prior_context)
        self._task_043_auth_middleware(prior_context)
        self._task_044_error_handlers(api_contract, prior_context)
        self._task_045_service_layer(prior_context)

    def _format_prior_failures(self, failures) -> str:
        if not failures:
            return ""
        lines = ["\n=== PRIOR FAILURE CONTEXT ==="]
        for f in failures:
            lines.append(f"[{f.task_id}] {f.error_message}")
            if f.suggested_fix:
                lines.append(f"  Fix: {f.suggested_fix}")
        return "\n".join(lines)

    # ─── Task 04.1 — Express → Fastify ───────────────────────────────────────

    def _task_041_express_to_fastify(self, api_contract: dict, prior_context: str):
        self.log("Task 04.1: Migrating Express.js → Fastify...")
        try:
            out = Path(self.config.output_path)
            express_files = self._find_express_files(out)

            if not express_files:
                self.log("  No Express files found — skipping")
                self.task_done("04.1")
                return

            contract_json = json.dumps(api_contract.get("endpoints", {}), indent=2)

            middleware_map = """
Express → Fastify Middleware/Plugin Map:
- app.use(express.json())     → Built-in (no plugin needed)
- app.use(cors(options))      → await fastify.register(require('@fastify/cors'), options)
- app.use(helmet())           → await fastify.register(require('@fastify/helmet'), options)
- app.use(compression())      → await fastify.register(require('@fastify/compress'))
- app.use(cookieParser())     → await fastify.register(require('@fastify/cookie'))
- app.use(session(options))   → await fastify.register(require('@fastify/session'), options)
- app.use(rateLimit(options)) → await fastify.register(require('@fastify/rate-limit'), options)
- req.body                    → request.body  (same)
- req.params                  → request.params (same)
- res.json(data)              → return data   (Fastify auto-serializes)
- res.status(404).json(err)   → reply.code(404).send(err)
- next(err)                   → throw err     (Fastify handles it)
- app.use(errorHandler)       → fastify.setErrorHandler(handler)
"""

            instructions = (
                f"{middleware_map}\n\n"
                f"API Contract to preserve (zero drift allowed):\n{contract_json}\n\n"
                "Migration rules:\n"
                "1. Convert every Express router to a Fastify plugin: const routes: FastifyPluginAsync = async (fastify) => { ... }\n"
                "2. Add JSON schema for request params/body/response to every route for validation\n"
                "3. Use preHandler array for middleware (authenticate, authorize)\n"
                "4. Preserve ALL status codes and error.code values exactly as in the API contract\n"
                "5. Register all route plugins with fastify.register(routes, { prefix: '/api/...' })\n"
                "6. Replace app.listen(port) → await fastify.listen({ port, host: '0.0.0.0' })\n"
                f"{error_contract_rules.as_prompt_context()}\n"
                f"{prior_context}"
            )

            for rel in express_files[:15]:
                file_path = out / rel
                if not file_path.exists():
                    continue
                try:
                    source = file_path.read_text(encoding="utf-8")
                    transformed = self.transform_file(source, instructions, rel)
                    file_path.write_text(transformed, encoding="utf-8")
                    self._files_changed.append(rel)
                    self.log(f"  Migrated to Fastify: {rel}")
                except Exception as e:
                    self.log(f"  Could not migrate {rel}: {e}", level="WARN")

            self.task_done("04.1")
        except Exception as e:
            self._add_failure("04.1", "Express→Fastify", FailureType.RUNTIME, Severity.CRITICAL, str(e))
            self.task_fail("04.1")

    def _find_express_files(self, out: Path) -> List[str]:
        matches = []
        for f in list(out.glob("**/*.ts")) + list(out.glob("**/*.js")):
            if "node_modules" in str(f) or "dist" in str(f):
                continue
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                if any(p in content for p in ["express()", "Router()", "app.get(", "app.post(", "router.get(", "router.post("]):
                    matches.append(str(f.relative_to(out)))
            except Exception:
                pass
        return matches

    # ─── Task 04.2 — Sequelize → Prisma ──────────────────────────────────────

    def _task_042_sequelize_to_prisma(self, prior_context: str):
        self.log("Task 04.2: Migrating Sequelize → Prisma...")
        try:
            out = Path(self.config.output_path)
            sequelize_files = []

            for f in list(out.glob("**/*.ts")) + list(out.glob("**/*.js")):
                if "node_modules" in str(f):
                    continue
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    if any(p in content for p in ["sequelize", "DataTypes", "Model.init", "Model.findAll", "Model.create"]):
                        sequelize_files.append((str(f.relative_to(out)), content))
                except Exception:
                    pass

            if not sequelize_files:
                self.log("  No Sequelize files found — skipping")
                self.task_done("04.2")
                return

            # First: generate Prisma schema from models
            model_contents = {rel: content[:2000] for rel, content in sequelize_files[:10]}
            prisma_system = "You are a Prisma schema generator. Return only the schema.prisma file content."
            prisma_prompt = (
                f"Sequelize model files:\n{json.dumps(model_contents, indent=2)}\n\n"
                "Generate a complete Prisma schema (schema.prisma) that:\n"
                "1. Preserves all models, fields, types, and relations\n"
                "2. Uses the correct Prisma field types (String, Int, DateTime, Boolean, etc.)\n"
                "3. Adds @id, @unique, @default, @relation decorators where appropriate\n"
                "4. Sets datasource db { provider = \"postgresql\" url = env(\"DATABASE_URL\") }\n"
                "5. Sets generator client { provider = \"prisma-client-js\" }\n"
                "Return ONLY the schema.prisma content."
            )
            prisma_schema = self.ask_llm(prisma_system, prisma_prompt)
            prisma_dir = out / "prisma"
            prisma_dir.mkdir(exist_ok=True)
            (prisma_dir / "schema.prisma").write_text(prisma_schema, encoding="utf-8")
            self._files_changed.append("prisma/schema.prisma")

            # Then: migrate model query code
            orm_instructions = (
                "Migrate this file from Sequelize → Prisma Client:\n"
                "1. Replace Model.findAll({ where: {} }) → prisma.model.findMany({ where: {} })\n"
                "2. Replace Model.findOne({ where: {} }) → prisma.model.findFirst({ where: {} })\n"
                "3. Replace Model.findByPk(id) → prisma.model.findUnique({ where: { id } })\n"
                "4. Replace Model.create({ ... }) → prisma.model.create({ data: { ... } })\n"
                "5. Replace Model.update({ ... }, { where: {} }) → prisma.model.update({ where: {}, data: {} })\n"
                "6. Replace Model.destroy({ where: {} }) → prisma.model.delete({ where: {} })\n"
                "7. Replace include: [{ model: X }] → include: { x: true }\n"
                "8. Replace Op.like → contains (use mode: 'insensitive' for case-insensitive)\n"
                "9. Import prisma client: import { PrismaClient } from '@prisma/client'\n"
                "10. Use a singleton: const prisma = new PrismaClient()\n"
            ) + prior_context

            for rel, content in sequelize_files[:15]:
                try:
                    transformed = self.transform_file(content, orm_instructions, rel)
                    (out / rel).write_text(transformed, encoding="utf-8")
                    self._files_changed.append(rel)
                except Exception as e:
                    self.log(f"  Could not migrate Sequelize in {rel}: {e}", level="WARN")

            self.task_done("04.2")
        except Exception as e:
            self._add_failure("04.2", "Sequelize→Prisma", FailureType.RUNTIME, Severity.HIGH, str(e))
            self.task_fail("04.2")

    # ─── Task 04.3 — Auth Middleware ──────────────────────────────────────────

    def _task_043_auth_middleware(self, prior_context: str):
        self.log("Task 04.3: Migrating auth middleware...")
        try:
            out = Path(self.config.output_path)
            auth_files = []
            for f in list(out.glob("**/*.ts")) + list(out.glob("**/*.js")):
                if "node_modules" in str(f):
                    continue
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    if any(p in content for p in ["passport", "jwt", "jsonwebtoken", "authenticate", "verifyToken", "requireAuth"]):
                        auth_files.append(str(f.relative_to(out)))
                except Exception:
                    pass

            if not auth_files:
                self.task_done("04.3")
                return

            instructions = (
                "Migrate auth middleware from Express to Fastify:\n"
                "1. Replace Express middleware (req, res, next) → Fastify preHandler (request, reply)\n"
                "2. JWT: replace passport-jwt → @fastify/jwt or manual verification\n"
                "3. Session: replace express-session → @fastify/session\n"
                "4. Error: throw new Error() instead of next(new Error())\n"
                "5. Attach user to request.user (Fastify supports this with type augmentation)\n"
            ) + prior_context

            for rel in auth_files[:10]:
                try:
                    source = (out / rel).read_text(encoding="utf-8")
                    transformed = self.transform_file(source, instructions, rel)
                    (out / rel).write_text(transformed, encoding="utf-8")
                    self._files_changed.append(rel)
                except Exception as e:
                    self.log(f"  Could not migrate auth in {rel}: {e}", level="WARN")

            self.task_done("04.3")
        except Exception as e:
            self._add_failure("04.3", "Auth Middleware", FailureType.RUNTIME, Severity.HIGH, str(e))
            self.task_fail("04.3")

    # ─── Task 04.4 — Error Handlers ──────────────────────────────────────────

    def _task_044_error_handlers(self, api_contract: dict, prior_context: str):
        self.log("Task 04.4: Migrating error handlers (preserving error shapes)...")
        try:
            out = Path(self.config.output_path)
            error_files = []
            for f in list(out.glob("**/*.ts")) + list(out.glob("**/*.js")):
                if "node_modules" in str(f):
                    continue
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    if any(p in content for p in ["errorHandler", "setErrorHandler", "err.code", "error.code", "catch(err"]):
                        error_files.append(str(f.relative_to(out)))
                except Exception:
                    pass

            error_codes = []
            for endpoint in api_contract.get("endpoints", {}).values():
                for resp in endpoint.get("responses", {}).values():
                    schema = resp.get("schema", {}).get("properties", {})
                    if "code" in schema and "enum" in schema["code"]:
                        error_codes.extend(schema["code"]["enum"])

            instructions = (
                f"{error_contract_rules.as_prompt_context()}\n\n"
                f"These error codes MUST be preserved exactly: {error_codes}\n\n"
                "Migrate error handler to Fastify pattern:\n"
                "1. Use fastify.setErrorHandler((error, request, reply) => { ... })\n"
                "2. Preserve ALL error.code string values\n"
                "3. Preserve ALL HTTP status codes\n"
                "4. Response shape must be: { error: string, code: string }\n"
                "5. Never leak stack traces in production (check process.env.NODE_ENV)\n"
            ) + prior_context

            for rel in error_files[:10]:
                try:
                    source = (out / rel).read_text(encoding="utf-8")
                    transformed = self.transform_file(source, instructions, rel)
                    (out / rel).write_text(transformed, encoding="utf-8")
                    self._files_changed.append(rel)
                except Exception as e:
                    self.log(f"  Could not migrate error handler in {rel}: {e}", level="WARN")

            self.task_done("04.4")
        except Exception as e:
            self._add_failure("04.4", "Error Handler Migration", FailureType.CONTRACT, Severity.CRITICAL, str(e))
            self.task_fail("04.4")

    # ─── Task 04.5 — Service Layer ────────────────────────────────────────────

    def _task_045_service_layer(self, prior_context: str):
        self.log("Task 04.5: Reviewing service layer compatibility...")
        try:
            out = Path(self.config.output_path)
            service_files = [
                str(f.relative_to(out)) for f in
                list(out.glob("**/services/**/*.ts")) + list(out.glob("**/service/**/*.ts"))
                if "node_modules" not in str(f)
            ]

            if not service_files:
                self.task_done("04.5")
                return

            instructions = (
                "Review this service file for Node.js 20 compatibility:\n"
                "1. Replace any deprecated Node.js APIs\n"
                "2. Update any callback-style APIs to async/await\n"
                "3. Replace any Sequelize calls with Prisma (if not already done)\n"
                "4. Ensure all async functions have proper error handling\n"
            ) + prior_context

            for rel in service_files[:10]:
                try:
                    source = (out / rel).read_text(encoding="utf-8")
                    transformed = self.transform_file(source, instructions, rel)
                    (out / rel).write_text(transformed, encoding="utf-8")
                    self._files_changed.append(rel)
                except Exception as e:
                    self.log(f"  Could not review service {rel}: {e}", level="WARN")

            self.task_done("04.5")
        except Exception as e:
            self._add_failure("04.5", "Service Layer", FailureType.RUNTIME, Severity.MEDIUM, str(e))
            self.task_fail("04.5")
