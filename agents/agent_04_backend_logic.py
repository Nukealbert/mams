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
        lang = self.config.language_family
        eco = self.config.ecosystem

        if lang == "java":
            self._task_java_spring_migration(api_contract, prior_context)
            self._task_java_security_migration(prior_context)
            self._task_java_orm_migration(prior_context)
        elif lang == "python":
            self._task_python_routes_migration(api_contract, prior_context)
            self._task_python_orm_migration(prior_context)
            self._task_python_auth_migration(prior_context)
        elif eco == "nestjs":
            self._task_nestjs_migration(api_contract, prior_context)
            self._task_044_error_handlers(api_contract, prior_context)
        else:
            # Express / Koa / Hapi → Fastify
            self._task_041_express_to_fastify(api_contract, prior_context)
            self._task_042_sequelize_to_prisma(prior_context)
            self._task_042b_typeorm_migration(prior_context)
            self._task_042c_mongoose_migration(prior_context)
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

    # ─── TypeORM → Prisma ─────────────────────────────────────────────────────

    def _task_042b_typeorm_migration(self, prior_context: str):
        self.log("Task 04.2b: Migrating TypeORM → Prisma (if present)...")
        try:
            out = Path(self.config.output_path)
            typeorm_files = []
            for f in list(out.glob("**/*.ts")) + list(out.glob("**/*.js")):
                if "node_modules" in str(f):
                    continue
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    if any(p in content for p in ["@Entity", "getRepository", "Repository<", "TypeORM", "typeorm"]):
                        typeorm_files.append((str(f.relative_to(out)), content))
                except Exception:
                    pass

            if not typeorm_files:
                self.task_done("04.2b")
                return

            # Generate Prisma schema from TypeORM entities
            entity_snippets = {rel: content[:2000] for rel, content in typeorm_files[:10]}
            prisma_system = "You are a Prisma schema generator. Return only the schema.prisma file content."
            prisma_prompt = (
                f"TypeORM entity files:\n{json.dumps(entity_snippets, indent=2)}\n\n"
                "Generate a complete Prisma schema that:\n"
                "1. Converts @Entity() → model\n"
                "2. Converts @Column() → field with type\n"
                "3. Converts @PrimaryGeneratedColumn() → @id @default(autoincrement())\n"
                "4. Converts @ManyToOne / @OneToMany → @relation\n"
                "5. Converts @CreateDateColumn → @default(now())\n"
                "6. Converts @UpdateDateColumn → @updatedAt\n"
                "Return ONLY the schema.prisma content."
            )
            prisma_schema = self.ask_llm(prisma_system, prisma_prompt)
            prisma_dir = out / "prisma"
            prisma_dir.mkdir(exist_ok=True)
            (prisma_dir / "schema.prisma").write_text(prisma_schema, encoding="utf-8")
            self._files_changed.append("prisma/schema.prisma")

            # Migrate query code
            instructions = (
                "Migrate this file from TypeORM → Prisma Client:\n"
                "1. Replace getRepository(Entity) → prisma.entity\n"
                "2. Replace repository.find() → prisma.entity.findMany()\n"
                "3. Replace repository.findOne({ where: { id } }) → prisma.entity.findUnique({ where: { id } })\n"
                "4. Replace repository.save(entity) → prisma.entity.create({ data: entity })\n"
                "5. Replace repository.remove(entity) → prisma.entity.delete({ where: { id: entity.id } })\n"
                "6. Replace repository.update(id, data) → prisma.entity.update({ where: { id }, data })\n"
                "7. Replace @InjectRepository(Entity) → inject PrismaService via DI\n"
                "8. Add: import { PrismaClient } from '@prisma/client'\n"
            ) + prior_context

            for rel, content in typeorm_files[:15]:
                try:
                    transformed = self.transform_file(content, instructions, rel)
                    (out / rel).write_text(transformed, encoding="utf-8")
                    self._files_changed.append(rel)
                except Exception as e:
                    self.log(f"  Could not migrate TypeORM in {rel}: {e}", level="WARN")

            self.task_done("04.2b")
        except Exception as e:
            self._add_failure("04.2b", "TypeORM→Prisma", FailureType.RUNTIME, Severity.HIGH, str(e))
            self.task_fail("04.2b")

    # ─── Mongoose → Prisma ────────────────────────────────────────────────────

    def _task_042c_mongoose_migration(self, prior_context: str):
        self.log("Task 04.2c: Migrating Mongoose → Prisma (if present)...")
        try:
            out = Path(self.config.output_path)
            mongoose_files = []
            for f in list(out.glob("**/*.ts")) + list(out.glob("**/*.js")):
                if "node_modules" in str(f):
                    continue
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    if any(p in content for p in ["mongoose", "Schema(", "model(", ".find(", ".findById(", "mongoose.connect"]):
                        mongoose_files.append((str(f.relative_to(out)), content))
                except Exception:
                    pass

            if not mongoose_files:
                self.task_done("04.2c")
                return

            # Generate Prisma schema from Mongoose schemas
            schema_snippets = {rel: content[:2000] for rel, content in mongoose_files[:10]}
            prisma_system = "You are a Prisma schema generator from Mongoose schemas. Return only schema.prisma content."
            prisma_prompt = (
                f"Mongoose schema files:\n{json.dumps(schema_snippets, indent=2)}\n\n"
                "Generate a complete Prisma schema (PostgreSQL) that:\n"
                "1. Converts mongoose.Schema({ field: { type: String } }) → model fields\n"
                "2. Maps mongoose types: String→String, Number→Int/Float, Boolean→Boolean, Date→DateTime\n"
                "3. Converts ObjectId references → @relation\n"
                "4. Adds @id @default(cuid()) for _id fields\n"
                "5. Sets datasource db { provider = \"postgresql\" url = env(\"DATABASE_URL\") }\n"
                "Return ONLY the schema.prisma content."
            )
            prisma_schema = self.ask_llm(prisma_system, prisma_prompt)
            prisma_dir = out / "prisma"
            prisma_dir.mkdir(exist_ok=True)
            if not (prisma_dir / "schema.prisma").exists():
                (prisma_dir / "schema.prisma").write_text(prisma_schema, encoding="utf-8")
                self._files_changed.append("prisma/schema.prisma")

            instructions = (
                "Migrate this Mongoose file → Prisma Client:\n"
                "1. Replace Model.find({}) → prisma.model.findMany({})\n"
                "2. Replace Model.findById(id) → prisma.model.findUnique({ where: { id } })\n"
                "3. Replace Model.findOne({ field: value }) → prisma.model.findFirst({ where: { field: value } })\n"
                "4. Replace new Model(data).save() → prisma.model.create({ data })\n"
                "5. Replace Model.findByIdAndUpdate(id, data) → prisma.model.update({ where: { id }, data })\n"
                "6. Replace Model.findByIdAndDelete(id) → prisma.model.delete({ where: { id } })\n"
                "7. Replace .populate('field') → include: { field: true } in Prisma\n"
                "8. Remove: require('mongoose') / import mongoose\n"
                "9. Add: import { PrismaClient } from '@prisma/client'\n"
            ) + prior_context

            for rel, content in mongoose_files[:15]:
                try:
                    transformed = self.transform_file(content, instructions, rel)
                    (out / rel).write_text(transformed, encoding="utf-8")
                    self._files_changed.append(rel)
                except Exception as e:
                    self.log(f"  Could not migrate Mongoose in {rel}: {e}", level="WARN")

            self.task_done("04.2c")
        except Exception as e:
            self._add_failure("04.2c", "Mongoose→Prisma", FailureType.RUNTIME, Severity.HIGH, str(e))
            self.task_fail("04.2c")

    # ─── NestJS v8/v9 → v10 ──────────────────────────────────────────────────

    def _task_nestjs_migration(self, api_contract: dict, prior_context: str):
        self.log("Task 04.N1: Migrating NestJS v8/v9 → v10...")
        try:
            out = Path(self.config.output_path)
            nest_files = list(out.glob("src/**/*.controller.ts")) + \
                         list(out.glob("src/**/*.service.ts")) + \
                         list(out.glob("src/**/*.module.ts")) + \
                         list(out.glob("src/**/*.guard.ts")) + \
                         list(out.glob("src/**/*.interceptor.ts"))
            nest_files = [f for f in nest_files if "node_modules" not in str(f)]

            if not nest_files:
                self.task_done("04.N1")
                return

            instructions = (
                f"API contract to preserve:\n{json.dumps(api_contract.get('endpoints', {}), indent=2)}\n\n"
                "NestJS v8/v9 → v10 Migration Rules:\n"
                "1. @nestjs/axios: HttpModule and HttpService API changed — use HttpService.axiosRef for direct axios access\n"
                "2. @nestjs/swagger: @ApiProperty() is now required for non-primitive types (no more @ApiModelProperty)\n"
                "3. @nestjs/typeorm: Update TypeORM to 0.3+ if using TypeORM — or migrate to Prisma\n"
                "4. Guards/Interceptors: return types are now Observable-friendly (no changes needed usually)\n"
                "5. Circular dependencies: NestJS v10 is stricter — verify @Inject(forwardRef()) is used where needed\n"
                "6. Microservices: @MessagePattern handlers now require explicit return type\n"
                "7. ConfigModule: ConfigService.get<T>('KEY') signature is stronger in v10 — add type params\n"
                "8. Remove: deprecated @Controller(), @Get() overloads with callback params\n"
                "9. Update package.json: @nestjs/* packages → ^10.0.0\n"
                f"{error_contract_rules.as_prompt_context()}\n"
                f"{prior_context}"
            )

            from protocols import error_contract_rules
            for f in nest_files[:20]:
                rel = str(f.relative_to(out))
                try:
                    source = f.read_text(encoding="utf-8")
                    transformed = self.transform_file(source, instructions, rel)
                    f.write_text(transformed, encoding="utf-8")
                    self._files_changed.append(rel)
                    self.log(f"  Migrated NestJS: {rel}")
                except Exception as e:
                    self.log(f"  Could not migrate {rel}: {e}", level="WARN")

            self.task_done("04.N1")
        except Exception as e:
            self._add_failure("04.N1", "NestJS Migration", FailureType.RUNTIME, Severity.HIGH, str(e))
            self.task_fail("04.N1")

    # ─── Spring Boot 2 → 3 ────────────────────────────────────────────────────

    def _task_java_spring_migration(self, api_contract: dict, prior_context: str):
        self.log("Task 04.J1: Migrating Spring Boot 2 → 3 (javax→jakarta, controllers)...")
        try:
            from protocols import java_migration_rules
            out = Path(self.config.output_path)

            java_files = list(out.glob("**/*.java"))
            java_files = [f for f in java_files if "target" not in str(f) and "node_modules" not in str(f)]

            if not java_files:
                self.task_done("04.J1")
                return

            instructions = (
                java_migration_rules.as_prompt_context_spring() + "\n\n"
                f"API contract to preserve:\n{json.dumps(api_contract.get('endpoints', {}), indent=2)}\n\n"
                "Apply Spring Boot 2→3 migration to this Java file:\n"
                "1. Replace ALL javax.* imports with jakarta.* (see rule SB1)\n"
                "2. If this is a SecurityConfig extending WebSecurityConfigurerAdapter → rewrite as @Bean SecurityFilterChain (rule SB2)\n"
                "3. Update Spring Data query patterns (rule SB3)\n"
                "4. Fix any circular dependency issues (rule SB8)\n"
                "5. Preserve all @RequestMapping paths, HTTP methods, and response bodies EXACTLY\n"
                f"{prior_context}"
            )

            for f in java_files[:30]:
                rel = str(f.relative_to(out))
                try:
                    source = f.read_text(encoding="utf-8")
                    transformed = self.transform_file(source, instructions, rel)
                    f.write_text(transformed, encoding="utf-8")
                    self._files_changed.append(rel)
                except Exception as e:
                    self.log(f"  Could not migrate {rel}: {e}", level="WARN")

            self.task_done("04.J1")
        except Exception as e:
            self._add_failure("04.J1", "Spring Boot Migration", FailureType.RUNTIME, Severity.CRITICAL, str(e))
            self.task_fail("04.J1")

    def _task_java_security_migration(self, prior_context: str):
        self.log("Task 04.J2: Migrating Spring Security 5 → 6...")
        try:
            from protocols import java_migration_rules
            out = Path(self.config.output_path)

            security_files = [
                f for f in out.glob("**/*.java")
                if "target" not in str(f) and any(
                    p in f.read_text(encoding="utf-8", errors="ignore")
                    for p in ["WebSecurityConfigurerAdapter", "HttpSecurity", "AuthenticationManagerBuilder", "UserDetailsService"]
                )
            ]

            if not security_files:
                self.task_done("04.J2")
                return

            instructions = (
                java_migration_rules.as_prompt_context_spring() + "\n\n"
                "Migrate Spring Security 5 → 6 in this file:\n"
                "1. Remove extends WebSecurityConfigurerAdapter\n"
                "2. Convert configure(HttpSecurity) → @Bean SecurityFilterChain\n"
                "3. Replace antMatchers() → requestMatchers()\n"
                "4. Replace authorizeRequests() → authorizeHttpRequests()\n"
                "5. Replace and(). chains → use lambda DSL: http.csrf(csrf -> csrf.disable())\n"
                "6. Replace WebSecurityCustomizer → use http.securityMatcher()\n"
                f"{prior_context}"
            )

            for f in security_files[:10]:
                rel = str(f.relative_to(out))
                try:
                    source = f.read_text(encoding="utf-8")
                    transformed = self.transform_file(source, instructions, rel)
                    f.write_text(transformed, encoding="utf-8")
                    self._files_changed.append(rel)
                except Exception as e:
                    self.log(f"  Could not migrate security in {rel}: {e}", level="WARN")

            self.task_done("04.J2")
        except Exception as e:
            self._add_failure("04.J2", "Spring Security Migration", FailureType.RUNTIME, Severity.HIGH, str(e))
            self.task_fail("04.J2")

    def _task_java_orm_migration(self, prior_context: str):
        self.log("Task 04.J3: Migrating Java persistence / Hibernate...")
        try:
            from protocols import java_migration_rules
            out = Path(self.config.output_path)

            repo_files = [
                f for f in out.glob("**/*.java")
                if "target" not in str(f) and any(
                    p in f.read_text(encoding="utf-8", errors="ignore")
                    for p in ["@Repository", "@Entity", "JpaRepository", "CrudRepository", "EntityManager"]
                )
            ]

            if not repo_files:
                self.task_done("04.J3")
                return

            instructions = (
                java_migration_rules.as_prompt_context_spring() + "\n\n"
                "Migrate JPA/Hibernate in this file for Spring Boot 3 / Hibernate 6:\n"
                "1. Replace ALL javax.persistence.* → jakarta.persistence.*\n"
                "2. Replace deprecated @GeneratedValue strategies if needed\n"
                "3. Fix HQL queries for Hibernate 6 dialect\n"
                "4. Replace deprecated @Type annotations with Hibernate 6 equivalents\n"
                "5. Update @OneToMany(fetch=LAZY) — verify lazy loading works with Jakarta Persistence\n"
                f"{prior_context}"
            )

            for f in repo_files[:20]:
                rel = str(f.relative_to(out))
                try:
                    source = f.read_text(encoding="utf-8")
                    transformed = self.transform_file(source, instructions, rel)
                    f.write_text(transformed, encoding="utf-8")
                    self._files_changed.append(rel)
                except Exception as e:
                    self.log(f"  Could not migrate ORM in {rel}: {e}", level="WARN")

            self.task_done("04.J3")
        except Exception as e:
            self._add_failure("04.J3", "Java ORM Migration", FailureType.RUNTIME, Severity.HIGH, str(e))
            self.task_fail("04.J3")

    # ─── Python Backend Migration ─────────────────────────────────────────────

    def _task_python_routes_migration(self, api_contract: dict, prior_context: str):
        self.log("Task 04.P1: Migrating Python routes (Flask→FastAPI or Django upgrade)...")
        try:
            from protocols import python_migration_rules
            out = Path(self.config.output_path)

            if "Flask" in self.config.source_stack.value:
                route_patterns = ["**/*.py"]
                instructions = (
                    python_migration_rules.as_prompt_context_flask_to_fastapi() + "\n\n"
                    f"API contract to preserve:\n{json.dumps(api_contract.get('endpoints', {}), indent=2)}\n\n"
                    "Apply Flask → FastAPI route migration to this Python file.\n"
                    "Preserve ALL routes, HTTP methods, request/response shapes exactly.\n"
                    f"{prior_context}"
                )
                route_files = list(out.glob("**/*.py"))
                route_files = [f for f in route_files if "__pycache__" not in str(f)][:15]

                for f in route_files:
                    try:
                        content = f.read_text(encoding="utf-8", errors="ignore")
                        if "@app.route" in content or "Blueprint" in content or "flask" in content.lower():
                            rel = str(f.relative_to(out))
                            transformed = self.transform_file(content, instructions, rel)
                            f.write_text(transformed, encoding="utf-8")
                            self._files_changed.append(rel)
                    except Exception as e:
                        self.log(f"  Could not migrate {f.name}: {e}", level="WARN")

            elif "Django" in self.config.source_stack.value:
                instructions = (
                    python_migration_rules.as_prompt_context_django() + "\n\n"
                    f"API contract to preserve:\n{json.dumps(api_contract.get('endpoints', {}), indent=2)}\n\n"
                    "Apply Django 3/4 → 5 migration to this Python file.\n"
                    f"{prior_context}"
                )
                for pattern in ["**/urls.py", "**/views.py", "**/settings.py"]:
                    for f in out.glob(pattern):
                        if "__pycache__" in str(f):
                            continue
                        try:
                            content = f.read_text(encoding="utf-8", errors="ignore")
                            rel = str(f.relative_to(out))
                            transformed = self.transform_file(content, instructions, rel)
                            f.write_text(transformed, encoding="utf-8")
                            self._files_changed.append(rel)
                        except Exception as e:
                            self.log(f"  Could not migrate {f.name}: {e}", level="WARN")

            self.task_done("04.P1")
        except Exception as e:
            self._add_failure("04.P1", "Python Routes Migration", FailureType.RUNTIME, Severity.CRITICAL, str(e))
            self.task_fail("04.P1")

    def _task_python_orm_migration(self, prior_context: str):
        self.log("Task 04.P2: Migrating Python ORM (SQLAlchemy v1→v2 or Flask-SQLAlchemy→SQLAlchemy async)...")
        try:
            from protocols import python_migration_rules
            out = Path(self.config.output_path)
            instructions = python_migration_rules.as_prompt_context_sqlalchemy() + "\n\n" + prior_context

            for f in out.glob("**/*.py"):
                if "__pycache__" in str(f):
                    continue
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    if any(p in content for p in ["session.query(", "db.session.query(", "Column(", "from sqlalchemy"]):
                        rel = str(f.relative_to(out))
                        transformed = self.transform_file(content, instructions, rel)
                        f.write_text(transformed, encoding="utf-8")
                        self._files_changed.append(rel)
                except Exception as e:
                    self.log(f"  Could not migrate ORM in {f.name}: {e}", level="WARN")

            self.task_done("04.P2")
        except Exception as e:
            self._add_failure("04.P2", "Python ORM Migration", FailureType.RUNTIME, Severity.HIGH, str(e))
            self.task_fail("04.P2")

    def _task_python_auth_migration(self, prior_context: str):
        self.log("Task 04.P3: Migrating Python auth middleware...")
        try:
            out = Path(self.config.output_path)

            if "Flask" in self.config.source_stack.value:
                instructions = (
                    "Migrate Flask auth → FastAPI auth:\n"
                    "1. Replace @login_required → Depends(get_current_user)\n"
                    "2. Replace flask_login.current_user → user = Depends(get_current_user)\n"
                    "3. Replace login_user(user) → create JWT token and return in response\n"
                    "4. Replace logout_user() → client-side: delete token\n"
                    "5. Add fastapi-users or implement JWT with python-jose\n"
                ) + prior_context
            else:
                instructions = (
                    "Update Django auth for Django 5:\n"
                    "1. Update @login_required → still valid, no change needed\n"
                    "2. Update AUTH_PASSWORD_VALIDATORS in settings.py\n"
                    "3. Replace is_authenticated() → is_authenticated (property, no parens)\n"
                    "4. Update session-based auth if using channels\n"
                ) + prior_context

            for f in out.glob("**/*.py"):
                if "__pycache__" in str(f):
                    continue
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    if any(p in content for p in ["login_required", "current_user", "authenticate", "LoginManager", "JWT", "jwt"]):
                        rel = str(f.relative_to(out))
                        transformed = self.transform_file(content, instructions, rel)
                        f.write_text(transformed, encoding="utf-8")
                        self._files_changed.append(rel)
                except Exception as e:
                    self.log(f"  Could not migrate auth in {f.name}: {e}", level="WARN")

            self.task_done("04.P3")
        except Exception as e:
            self._add_failure("04.P3", "Python Auth Migration", FailureType.RUNTIME, Severity.HIGH, str(e))
            self.task_fail("04.P3")
