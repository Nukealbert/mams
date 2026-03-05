"""
MAMS — Agent 01: Infrastructure Migration

Tasks:
  01.1 — Build tool migration (JS: Webpack/Babel→Vite+SWC | Java: pom.xml/build.gradle | Python: requirements.txt)
  01.2 — Environment variable migration
  01.3 — TypeScript / compiler config migration
  01.4 — Scripts / build commands migration
  01.5 — HTML entry point migration (JS only)
  01.6 — Polyfill chain migration (JS only)
  01.7 — CI/CD pipeline migration

Gate: migrated build must compile with zero errors.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List

from agents.base_agent import BaseAgent
from mams_types import FailureType, Severity


class InfrastructureAgent(BaseAgent):
    agent_id = "01_infrastructure"
    phase_name = "INFRA"

    def run_tasks(self, prior_failures):
        # Copy entire source to output directory first
        self.log("Copying source project to output directory...")
        self.copy_entire_source()

        dep_graph = self.read_snapshot("dep-graph.json") or {}
        lang = self.config.language_family

        if lang == "java":
            self._task_011_java_build(dep_graph)
            self._task_012_java_env()
            self._task_017_cicd()
        elif lang == "python":
            self._task_011_python_deps(dep_graph)
            self._task_012_python_env()
            self._task_017_cicd()
        else:
            self._task_011_vite_migration(dep_graph)
            self._task_012_env_vars()
            self._task_013_tsconfig()
            self._task_014_scripts()
            self._task_015_html_entry()
            self._task_016_polyfills(dep_graph)
            self._task_017_cicd()

    # ─── Task 01.1 — Vite + SWC ───────────────────────────────────────────────

    def _task_011_vite_migration(self, dep_graph: dict):
        self.log("Task 01.1: Migrating build tool to Vite + SWC...")
        try:
            out = Path(self.config.output_path)
            pkg_path = out / "package.json"
            if not pkg_path.exists():
                self.task_done("01.1")
                return

            pkg = json.loads(pkg_path.read_text())

            system = (
                "You are an expert build tool migration engineer. "
                "Update package.json to replace Webpack/Babel/CRA with Vite + SWC. "
                "Return ONLY valid JSON — the complete updated package.json."
            )
            prompt = (
                f"Source stack: {self.config.source_stack.value}\n"
                f"Target stack: {self.config.target_stack.value}\n"
                f"Dep graph analysis:\n{json.dumps(dep_graph, indent=2)}\n\n"
                f"Current package.json:\n{json.dumps(pkg, indent=2)}\n\n"
                "Rules:\n"
                "1. Remove: react-scripts, babel-loader, @babel/core, @babel/preset-*, webpack*, html-webpack-plugin, mini-css-extract-plugin, css-loader, style-loader, file-loader, url-loader\n"
                "2. Add to devDependencies: vite, @vitejs/plugin-react-swc, vite-tsconfig-paths\n"
                "3. Add vite-plugin-svgr if SVGs are used\n"
                "4. Update engines.node to >=20.0.0\n"
                "5. Preserve all other dependencies unchanged\n"
                "Return the complete updated package.json as JSON."
            )
            updated_pkg = self.ask_llm_json(system, prompt)
            pkg_path.write_text(json.dumps(updated_pkg, indent=2))
            self._files_changed.append("package.json")

            # Generate vite.config.ts
            vite_config = self._generate_vite_config(pkg)
            (out / "vite.config.ts").write_text(vite_config)
            self._files_changed.append("vite.config.ts")

            self.task_done("01.1")
        except Exception as e:
            self._add_failure("01.1", "Vite Migration", FailureType.BUILD, Severity.CRITICAL, str(e))
            self.task_fail("01.1")

    def _generate_vite_config(self, pkg: dict) -> str:
        has_svgr = any("svg" in d.lower() for d in {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})})
        svgr_import = 'import svgr from "vite-plugin-svgr";\n' if has_svgr else ""
        svgr_plugin = "svgr({ svgrOptions: { exportType: 'default' } })," if has_svgr else ""

        system = "You are a Vite config generator. Return ONLY valid TypeScript code."
        prompt = (
            f"Package: {json.dumps(pkg.get('name', 'app'))}\n"
            f"Has SVG plugin: {has_svgr}\n\n"
            "Generate a complete vite.config.ts for a React + SWC project. Include:\n"
            "- @vitejs/plugin-react-swc\n"
            "- vite-tsconfig-paths\n"
            "- Build target: es2020\n"
            "- Manual chunks: react-vendor, router-vendor, ui-vendor, utils-vendor\n"
            "- Server port 3000\n"
            "- Source maps enabled\n"
            "Return only the vite.config.ts file content."
        )
        return self.ask_llm(system, prompt)

    # ─── Task 01.2 — Environment Variables ───────────────────────────────────

    def _task_012_env_vars(self):
        self.log("Task 01.2: Migrating environment variables REACT_APP_* → VITE_*...")
        try:
            out = Path(self.config.output_path)

            # Update .env files
            for env_file in out.glob(".env*"):
                if env_file.is_file():
                    content = env_file.read_text()
                    updated = content.replace("REACT_APP_", "VITE_")
                    if updated != content:
                        env_file.write_text(updated)
                        self._files_changed.append(env_file.name)

            # Update source file usages
            src_files = (
                list(out.glob("src/**/*.ts")) + list(out.glob("src/**/*.tsx")) +
                list(out.glob("src/**/*.js")) + list(out.glob("src/**/*.jsx"))
            )
            for f in src_files:
                try:
                    content = f.read_text(encoding="utf-8")
                    updated = re.sub(r"process\.env\.REACT_APP_(\w+)", r"import.meta.env.VITE_\1", content)
                    updated = re.sub(r"process\.env\.NODE_ENV", "import.meta.env.MODE", updated)
                    if updated != content:
                        f.write_text(updated, encoding="utf-8")
                        self._files_changed.append(str(f.relative_to(out)))
                except Exception:
                    pass

            # Update .env.example if it exists
            env_example = out / ".env.example"
            if env_example.exists():
                content = env_example.read_text()
                env_example.write_text(content.replace("REACT_APP_", "VITE_"))

            self.task_done("01.2")
        except Exception as e:
            self._add_failure("01.2", "Env Var Migration", FailureType.BUILD, Severity.HIGH, str(e))
            self.task_fail("01.2")

    # ─── Task 01.3 — TypeScript Config ───────────────────────────────────────

    def _task_013_tsconfig(self):
        self.log("Task 01.3: Migrating tsconfig.json...")
        try:
            out = Path(self.config.output_path)
            existing_tsconfig = {}
            tsconfig_path = out / "tsconfig.json"
            if tsconfig_path.exists():
                try:
                    existing_tsconfig = json.loads(tsconfig_path.read_text())
                except json.JSONDecodeError:
                    pass

            new_tsconfig = {
                "compilerOptions": {
                    "target": "ES2020",
                    "useDefineForClassFields": True,
                    "lib": ["ES2020", "DOM", "DOM.Iterable"],
                    "module": "ESNext",
                    "skipLibCheck": True,
                    "moduleResolution": "bundler",
                    "allowImportingTsExtensions": True,
                    "resolveJsonModule": True,
                    "isolatedModules": True,
                    "noEmit": True,
                    "jsx": "react-jsx",
                    "strict": True,
                    "noUnusedLocals": True,
                    "noUnusedParameters": True,
                    "noFallthroughCasesInSwitch": True,
                    "baseUrl": ".",
                    "paths": existing_tsconfig.get("compilerOptions", {}).get("paths", {}),
                },
                "include": ["src"],
                "references": [{"path": "./tsconfig.node.json"}],
            }

            tsconfig_path.write_text(json.dumps(new_tsconfig, indent=2))
            self._files_changed.append("tsconfig.json")

            # Write tsconfig.node.json for vite config itself
            tsconfig_node = {
                "compilerOptions": {
                    "composite": True,
                    "skipLibCheck": True,
                    "module": "ESNext",
                    "moduleResolution": "bundler",
                    "allowSyntheticDefaultImports": True,
                },
                "include": ["vite.config.ts"],
            }
            (out / "tsconfig.node.json").write_text(json.dumps(tsconfig_node, indent=2))
            self._files_changed.append("tsconfig.node.json")
            self.task_done("01.3")
        except Exception as e:
            self._add_failure("01.3", "tsconfig Migration", FailureType.TYPE, Severity.HIGH, str(e))
            self.task_fail("01.3")

    # ─── Task 01.4 — Scripts ──────────────────────────────────────────────────

    def _task_014_scripts(self):
        self.log("Task 01.4: Updating package.json scripts...")
        try:
            out = Path(self.config.output_path)
            pkg_path = out / "package.json"
            if not pkg_path.exists():
                self.task_done("01.4")
                return

            pkg = json.loads(pkg_path.read_text())
            pkg["scripts"] = {
                "dev": "vite",
                "build": "tsc && vite build",
                "preview": "vite preview",
                "test": "vitest run",
                "test:watch": "vitest",
                "test:coverage": "vitest run --coverage",
                "test:e2e": "playwright test",
                "lint": "eslint . --ext ts,tsx --report-unused-disable-directives --max-warnings 0",
                "type-check": "tsc --noEmit",
            }
            pkg_path.write_text(json.dumps(pkg, indent=2))
            self._files_changed.append("package.json")
            self.task_done("01.4")
        except Exception as e:
            self._add_failure("01.4", "Scripts Migration", FailureType.BUILD, Severity.MEDIUM, str(e))
            self.task_fail("01.4")

    # ─── Task 01.5 — HTML Entry ───────────────────────────────────────────────

    def _task_015_html_entry(self):
        self.log("Task 01.5: Migrating HTML entry point...")
        try:
            out = Path(self.config.output_path)
            old_html_path = out / "public" / "index.html"
            new_html_path = out / "index.html"

            if old_html_path.exists():
                content = old_html_path.read_text()
                content = content.replace("%PUBLIC_URL%/", "/").replace("%PUBLIC_URL%", "")
                # Add Vite module script if not already there
                if "src/main.tsx" not in content and "src/main.jsx" not in content:
                    entry = "src/main.tsx" if (out / "src" / "main.tsx").exists() else "src/main.jsx"
                    content = content.replace(
                        "</body>",
                        f'  <script type="module" src="/{entry}"></script>\n</body>',
                    )
                new_html_path.write_text(content)
                self._files_changed.append("index.html")
            elif not new_html_path.exists():
                # Generate a minimal index.html
                entry = "src/main.tsx"
                new_html_path.write_text(
                    '<!DOCTYPE html>\n<html lang="en">\n  <head>\n    <meta charset="UTF-8" />\n'
                    '    <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n'
                    '    <title>App</title>\n  </head>\n  <body>\n    <div id="root"></div>\n'
                    f'    <script type="module" src="/{entry}"></script>\n  </body>\n</html>\n'
                )
                self._files_changed.append("index.html")

            self.task_done("01.5")
        except Exception as e:
            self._add_failure("01.5", "HTML Entry Migration", FailureType.BUILD, Severity.MEDIUM, str(e))
            self.task_fail("01.5")

    # ─── Task 01.6 — Polyfills ────────────────────────────────────────────────

    def _task_016_polyfills(self, dep_graph: dict):
        self.log("Task 01.6: Migrating polyfill chain...")
        try:
            out = Path(self.config.output_path)
            # Remove old polyfill imports from main entry file
            for entry_name in ["src/main.tsx", "src/main.ts", "src/main.jsx", "src/index.tsx", "src/index.ts"]:
                entry_path = out / entry_name
                if entry_path.exists():
                    content = entry_path.read_text(encoding="utf-8")
                    for polyfill in ["core-js/stable", "regenerator-runtime/runtime", "@babel/polyfill"]:
                        content = re.sub(rf"import\s+['\"]?{re.escape(polyfill)}['\"]?\s*;?\n?", "", content)
                    entry_path.write_text(content, encoding="utf-8")
                    self._files_changed.append(entry_name)
                    break
            self.task_done("01.6")
        except Exception as e:
            self._add_failure("01.6", "Polyfill Migration", FailureType.BUILD, Severity.LOW, str(e))
            self.task_fail("01.6")

    # ─── Task 01.7 — CI/CD ────────────────────────────────────────────────────

    def _task_017_cicd(self):
        self.log("Task 01.7: Migrating CI/CD pipeline files...")
        try:
            out = Path(self.config.output_path)
            updated = 0

            # GitHub Actions
            for yml_file in list((out / ".github").glob("**/*.yml")) + list((out / ".github").glob("**/*.yaml")) if (out / ".github").exists() else []:
                content = yml_file.read_text()
                updated_content = content.replace("REACT_APP_", "VITE_").replace("react-scripts build", "npm run build").replace("react-scripts test", "npm test")
                if updated_content != content:
                    yml_file.write_text(updated_content)
                    self._files_changed.append(str(yml_file.relative_to(out)))
                    updated += 1

            # GitLab CI
            gitlab_ci = out / ".gitlab-ci.yml"
            if gitlab_ci.exists():
                content = gitlab_ci.read_text()
                updated_content = content.replace("REACT_APP_", "VITE_")
                if updated_content != content:
                    gitlab_ci.write_text(updated_content)
                    self._files_changed.append(".gitlab-ci.yml")
                    updated += 1

            # Dockerfile
            dockerfile = out / "Dockerfile"
            if dockerfile.exists():
                content = dockerfile.read_text()
                updated_content = content.replace("REACT_APP_", "VITE_")
                if updated_content != content:
                    dockerfile.write_text(updated_content)
                    self._files_changed.append("Dockerfile")
                    updated += 1

            self.log(f"  Updated {updated} CI/CD files")
            self.task_done("01.7")
        except Exception as e:
            self._add_failure("01.7", "CI/CD Migration", FailureType.BUILD, Severity.LOW, str(e))
            self.task_fail("01.7")

    # ─── Java Build Migration ──────────────────────────────────────────────────

    def _task_011_java_build(self, dep_graph: dict):
        self.log("Task 01.1: Migrating Java build configuration (Spring Boot 2 → 3)...")
        try:
            from protocols import java_migration_rules
            out = Path(self.config.output_path)

            # Try Maven pom.xml first
            pom_path = out / "pom.xml"
            if pom_path.exists():
                content = pom_path.read_text(encoding="utf-8")
                instructions = (
                    java_migration_rules.as_prompt_context_spring() + "\n\n"
                    "Update this pom.xml for Spring Boot 3.x:\n"
                    "1. Change spring-boot-starter-parent version to 3.2.x\n"
                    "2. Change java.version property to 21\n"
                    "3. Replace all javax.* dependency coordinates with jakarta.* equivalents\n"
                    "4. Update spring-security version if explicitly declared\n"
                    "5. Add jakarta.xml.bind-api if jaxb was in use\n"
                    "6. Preserve all other dependencies unchanged\n"
                    "Return ONLY the updated pom.xml XML content."
                )
                updated = self.ask_llm(
                    "You are a Maven pom.xml migration expert. Return only valid XML.",
                    instructions + f"\n\nCurrent pom.xml:\n{content[:6000]}"
                )
                pom_path.write_text(updated, encoding="utf-8")
                self._files_changed.append("pom.xml")
                self.log("  Updated pom.xml for Spring Boot 3")

            # Try Gradle
            for gradle_file in ["build.gradle", "build.gradle.kts"]:
                gradle_path = out / gradle_file
                if gradle_path.exists():
                    content = gradle_path.read_text(encoding="utf-8")
                    instructions = (
                        "Update this Gradle build file for Spring Boot 3.x:\n"
                        "1. Change id 'org.springframework.boot' version to '3.2.x'\n"
                        "2. Change sourceCompatibility / javaVersion to JavaVersion.VERSION_21\n"
                        "3. Replace javax.* dependencies with jakarta.* equivalents\n"
                        "Return ONLY the updated Gradle file content."
                    )
                    updated = self.ask_llm(
                        "You are a Gradle migration expert. Return only valid Gradle build file content.",
                        instructions + f"\n\nCurrent {gradle_file}:\n{content[:4000]}"
                    )
                    gradle_path.write_text(updated, encoding="utf-8")
                    self._files_changed.append(gradle_file)
                    self.log(f"  Updated {gradle_file} for Spring Boot 3")

            self.task_done("01.1")
        except Exception as e:
            self._add_failure("01.1", "Java Build Migration", FailureType.BUILD, Severity.CRITICAL, str(e))
            self.task_fail("01.1")

    def _task_012_java_env(self):
        self.log("Task 01.2: Migrating Java application properties...")
        try:
            from protocols import java_migration_rules
            out = Path(self.config.output_path)

            for props_file in list(out.glob("**/application.properties")) + list(out.glob("**/application.yml")) + list(out.glob("**/application.yaml")):
                if "target" in str(props_file):
                    continue
                content = props_file.read_text(encoding="utf-8")
                instructions = (
                    java_migration_rules.as_prompt_context_spring() + "\n\n"
                    "Update these application properties for Spring Boot 3:\n"
                    "1. Apply all property renames from RULE SB4\n"
                    "2. Remove deprecated properties (mark with RULE SB4)\n"
                    "3. Add spring.threads.virtual.enabled=true for Java 21\n"
                    "Return ONLY the updated properties file content."
                )
                updated = self.ask_llm(
                    "You are a Spring Boot properties migration expert. Return only the updated properties content.",
                    instructions + f"\n\nCurrent {props_file.name}:\n{content[:4000]}"
                )
                props_file.write_text(updated, encoding="utf-8")
                self._files_changed.append(str(props_file.relative_to(out)))

            self.task_done("01.2")
        except Exception as e:
            self._add_failure("01.2", "Java Properties Migration", FailureType.BUILD, Severity.HIGH, str(e))
            self.task_fail("01.2")

    # ─── Python Build Migration ───────────────────────────────────────────────

    def _task_011_python_deps(self, dep_graph: dict):
        self.log("Task 01.1: Migrating Python dependencies...")
        try:
            from protocols import python_migration_rules
            out = Path(self.config.output_path)

            # requirements.txt
            req_path = out / "requirements.txt"
            if req_path.exists():
                content = req_path.read_text(encoding="utf-8")

                if "Flask" in self.config.source_stack.value:
                    instructions = (
                        python_migration_rules.as_prompt_context_flask_to_fastapi() + "\n\n"
                        "Update requirements.txt for FastAPI migration:\n"
                        "1. Replace: Flask → fastapi, uvicorn[standard]\n"
                        "2. Replace: flask-sqlalchemy → sqlalchemy[asyncio], asyncpg\n"
                        "3. Replace: flask-login → python-jose[cryptography], passlib[bcrypt]\n"
                        "4. Replace: flask-migrate → alembic\n"
                        "5. Add: pydantic-settings>=2.0\n"
                        "6. Keep: all other packages\n"
                        "Return ONLY the updated requirements.txt content."
                    )
                elif "Django" in self.config.source_stack.value:
                    instructions = (
                        "Update requirements.txt for Django 5 migration:\n"
                        "1. Upgrade Django to >=5.0\n"
                        "2. Upgrade djangorestframework to >=3.14\n"
                        "3. Add channels>=4.0 if using websockets\n"
                        "4. Update psycopg2 → psycopg (version 3) or keep psycopg2-binary\n"
                        "Return ONLY the updated requirements.txt content."
                    )
                else:
                    instructions = (
                        python_migration_rules.as_prompt_context_sqlalchemy() + "\n\n"
                        "Update requirements.txt for SQLAlchemy v2:\n"
                        "1. Upgrade SQLAlchemy to >=2.0\n"
                        "2. Add greenlet>=2.0 if using async\n"
                        "Return ONLY the updated requirements.txt."
                    )

                updated = self.ask_llm(
                    "You are a Python dependency migration expert. Return only the updated requirements.txt.",
                    instructions + f"\n\nCurrent requirements.txt:\n{content}"
                )
                req_path.write_text(updated, encoding="utf-8")
                self._files_changed.append("requirements.txt")
                self.log("  Updated requirements.txt")

            # pyproject.toml (poetry/hatch)
            pyproject_path = out / "pyproject.toml"
            if pyproject_path.exists():
                content = pyproject_path.read_text(encoding="utf-8")
                instructions = (
                    "Update pyproject.toml for the target Python framework:\n"
                    f"Migration: {self.config.source_stack.value} → {self.config.target_stack.value}\n"
                    "1. Update python version requires to >=3.11\n"
                    "2. Update relevant package versions to match the target stack\n"
                    "Return ONLY the updated pyproject.toml content."
                )
                updated = self.ask_llm(
                    "You are a Python packaging expert. Return only valid TOML content.",
                    instructions + f"\n\nCurrent pyproject.toml:\n{content[:4000]}"
                )
                pyproject_path.write_text(updated, encoding="utf-8")
                self._files_changed.append("pyproject.toml")

            self.task_done("01.1")
        except Exception as e:
            self._add_failure("01.1", "Python Deps Migration", FailureType.BUILD, Severity.CRITICAL, str(e))
            self.task_fail("01.1")

    def _task_012_python_env(self):
        self.log("Task 01.2: Migrating Python environment configuration...")
        try:
            out = Path(self.config.output_path)

            # Migrate .env / settings files
            for env_file in list(out.glob(".env*")) + list(out.glob("**/settings.py")):
                if env_file.is_file() and "node_modules" not in str(env_file):
                    content = env_file.read_text(encoding="utf-8", errors="ignore")

                    if env_file.name == "settings.py" and "Flask" in self.config.source_stack.value:
                        # Flask settings → FastAPI pydantic-settings
                        instructions = (
                            "Convert this Flask config class to pydantic-settings BaseSettings:\n"
                            "1. Replace class Config(object): → class Settings(BaseSettings):\n"
                            "2. Add: from pydantic_settings import BaseSettings\n"
                            "3. Add type annotations to all fields\n"
                            "4. Add: class Config: env_file = '.env'\n"
                            "5. Add at bottom: settings = Settings()\n"
                            "Return ONLY the updated settings.py content."
                        )
                        updated = self.ask_llm(
                            "You are a FastAPI/pydantic-settings migration expert. Return only valid Python.",
                            instructions + f"\n\nCurrent settings.py:\n{content[:3000]}"
                        )
                        env_file.write_text(updated, encoding="utf-8")
                        self._files_changed.append(str(env_file.relative_to(out)))

            self.task_done("01.2")
        except Exception as e:
            self._add_failure("01.2", "Python Env Migration", FailureType.BUILD, Severity.HIGH, str(e))
            self.task_fail("01.2")
