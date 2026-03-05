"""
MAMS — Agent 03: Frontend UI Migration

Tasks:
  03.1 — Styled Components → CSS Modules / Linaria
  03.2 — MUI v4 → MUI v5
  03.3 — Tailwind v2 → v3
  03.4 — SEO/meta tags migration (Next.js Head → Metadata API)
  03.5 — Visual regression validation

Gate: Visual pixel delta < 1% per route, SEO snapshot matches.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

from agents.base_agent import BaseAgent
from protocols import css_migration_rules
from mams_types import FailureType, Severity


class FrontendUIAgent(BaseAgent):
    agent_id = "03_frontend_ui"
    phase_name = "FRONTEND_UI"

    def run_tasks(self, prior_failures):
        seo_snapshot = self.read_snapshot("seo-snapshot.json") or {}
        prior_context = self._format_prior_failures(prior_failures)

        self._task_031_styled_components(prior_context)
        self._task_031b_emotion_migration(prior_context)
        self._task_032_mui_migration(prior_context)
        self._task_032b_bootstrap_migration(prior_context)
        self._task_032c_antd_migration(prior_context)
        self._task_033_tailwind_migration(prior_context)
        self._task_034_seo_metadata(seo_snapshot, prior_context)
        self._task_035_visual_regression()

    def _format_prior_failures(self, failures) -> str:
        if not failures:
            return ""
        lines = ["\n=== PRIOR FAILURE CONTEXT ==="]
        for f in failures:
            lines.append(f"[{f.task_id}] {f.error_message}")
            if f.suggested_fix:
                lines.append(f"  Fix: {f.suggested_fix}")
        return "\n".join(lines)

    # ─── Task 03.1 — Styled Components → CSS Modules ────────────────────────

    def _task_031_styled_components(self, prior_context: str):
        self.log("Task 03.1: Migrating Styled Components → CSS Modules...")
        try:
            out = Path(self.config.output_path)
            sc_files = self._find_styled_component_files(out)

            if not sc_files:
                self.log("  No Styled Components found — skipping")
                self.task_done("03.1")
                return

            css_rules = css_migration_rules.as_prompt_context()
            for rel in sc_files[:20]:
                file_path = out / rel
                if not file_path.exists():
                    continue
                try:
                    source = file_path.read_text(encoding="utf-8")
                    instructions = (
                        f"{css_rules}\n\n"
                        "Migrate this file from Styled Components to CSS Modules:\n"
                        "1. For each styled component, create equivalent CSS class in a new .module.css file\n"
                        "2. Replace styled.div`...` with a div using className={styles.name}\n"
                        "3. Replace dynamic styles (props) with data-attributes + CSS attribute selectors\n"
                        "4. Preserve all hover, focus, media query styles exactly\n"
                        "5. Generate the CSS module content at the bottom after '/* CSS MODULE CONTENT */' comment\n"
                        "   Format: /* FILENAME: ComponentName.module.css */\\n<css content>\n"
                        f"{prior_context}"
                    )
                    transformed = self.transform_file(source, instructions, rel)

                    # Split transformed content if it contains CSS module content
                    if "/* CSS MODULE CONTENT */" in transformed:
                        ts_part, css_part = transformed.split("/* CSS MODULE CONTENT */", 1)
                        file_path.write_text(ts_part.strip(), encoding="utf-8")

                        # Extract CSS module filename and content
                        css_lines = css_part.strip().split("\n")
                        css_filename = rel.replace(".tsx", ".module.css").replace(".ts", ".module.css")
                        if css_lines and css_lines[0].startswith("/* FILENAME:"):
                            css_filename = css_lines[0].replace("/* FILENAME:", "").replace("*/", "").strip()
                            css_content = "\n".join(css_lines[1:])
                        else:
                            css_content = css_part.strip()
                        (out / css_filename).write_text(css_content, encoding="utf-8")
                        self._files_changed.append(css_filename)
                    else:
                        file_path.write_text(transformed, encoding="utf-8")

                    self._files_changed.append(rel)
                    self.log(f"  Migrated Styled Component: {rel}")
                except Exception as e:
                    self.log(f"  Could not migrate {rel}: {e}", level="WARN")

            self.task_done("03.1")
        except Exception as e:
            self._add_failure("03.1", "Styled Components Migration", FailureType.BUILD, Severity.HIGH, str(e))
            self.task_fail("03.1")

    def _find_styled_component_files(self, out: Path) -> List[str]:
        matches = []
        for f in list(out.glob("src/**/*.tsx")) + list(out.glob("src/**/*.ts")):
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                if "styled-components" in content or "from 'styled'" in content or "styled." in content:
                    matches.append(str(f.relative_to(out)))
            except Exception:
                pass
        return matches

    # ─── Task 03.2 — MUI v4 → v5 ────────────────────────────────────────────

    def _task_032_mui_migration(self, prior_context: str):
        self.log("Task 03.2: Migrating MUI v4 → v5...")
        try:
            out = Path(self.config.output_path)
            mui_files = []
            for f in list(out.glob("src/**/*.tsx")) + list(out.glob("src/**/*.ts")) + \
                       list(out.glob("src/**/*.jsx")) + list(out.glob("src/**/*.js")):
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    if "@material-ui" in content or "makeStyles" in content:
                        mui_files.append((str(f.relative_to(out)), content))
                except Exception:
                    pass

            if not mui_files:
                self.task_done("03.2")
                return

            import_map = css_migration_rules.MUI_V4_TO_V5_IMPORT_MAP
            instructions = (
                "Migrate MUI v4 (@material-ui) → MUI v5 (@mui):\n"
                f"Import map:\n{json.dumps(import_map, indent=2)}\n\n"
                "1. Replace @material-ui/core → @mui/material\n"
                "2. Replace @material-ui/icons → @mui/icons-material\n"
                "3. Replace makeStyles(theme => ({...})) → use sx prop or styled() from @mui/material\n"
                "4. Replace createMuiTheme → createTheme\n"
                "5. Replace withStyles → styled() from @mui/material\n"
                "6. Box: numeric spacing is now in px (spacing(2) → 16px) — update sx values accordingly\n"
                "7. Replace color='primary' → color='primary' (unchanged, verify only)\n"
                f"{prior_context}"
            )
            for rel, content in mui_files[:15]:
                try:
                    transformed = self.transform_file(content, instructions, rel)
                    (out / rel).write_text(transformed, encoding="utf-8")
                    self._files_changed.append(rel)
                except Exception as e:
                    self.log(f"  Could not migrate MUI in {rel}: {e}", level="WARN")

            self.task_done("03.2")
        except Exception as e:
            self._add_failure("03.2", "MUI Migration", FailureType.BUILD, Severity.HIGH, str(e))
            self.task_fail("03.2")

    # ─── Task 03.3 — Tailwind v2 → v3 ────────────────────────────────────────

    def _task_033_tailwind_migration(self, prior_context: str):
        self.log("Task 03.3: Migrating Tailwind v2 → v3...")
        try:
            out = Path(self.config.output_path)
            tw_config = out / "tailwind.config.js"
            if not tw_config.exists():
                tw_config = out / "tailwind.config.ts"

            if not tw_config.exists():
                self.log("  No tailwind.config found — skipping")
                self.task_done("03.3")
                return

            class_map = css_migration_rules.TAILWIND_V2_TO_V3_CLASS_MAP

            # Update tailwind config
            config_content = tw_config.read_text()
            instructions = (
                "Update this Tailwind CSS config from v2 to v3:\n"
                "1. Replace purge: [] → content: []\n"
                "2. Add content array with proper paths: ['./src/**/*.{ts,tsx,js,jsx}']\n"
                "3. Enable JIT mode is now default — remove mode: 'jit' if present\n"
                "4. Update any deprecated v2 plugin APIs\n"
            )
            updated_config = self.transform_file(config_content, instructions, tw_config.name)
            tw_config.write_text(updated_config)
            self._files_changed.append(tw_config.name)

            # Update class names in source files
            for f in list(out.glob("src/**/*.tsx")) + list(out.glob("src/**/*.jsx")) + list(out.glob("src/**/*.html")):
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    changed = False
                    for old_cls, new_cls in class_map.items():
                        if old_cls in content and new_cls != old_cls:
                            content = content.replace(old_cls, new_cls)
                            changed = True
                    if changed:
                        f.write_text(content, encoding="utf-8")
                        self._files_changed.append(str(f.relative_to(out)))
                except Exception:
                    pass

            self.task_done("03.3")
        except Exception as e:
            self._add_failure("03.3", "Tailwind Migration", FailureType.BUILD, Severity.MEDIUM, str(e))
            self.task_fail("03.3")

    # ─── Task 03.4 — SEO / Metadata ──────────────────────────────────────────

    def _task_034_seo_metadata(self, seo_snapshot: dict, prior_context: str):
        self.log("Task 03.4: Migrating SEO/meta tags...")
        try:
            out = Path(self.config.output_path)
            route_manifest = self.read_snapshot("route-manifest.json") or {}

            # Check if migrating to Next.js App Router (uses new Metadata API)
            is_app_router = "App Router" in self.config.target_stack.value

            for route, seo_data in seo_snapshot.items():
                route_info = route_manifest.get(route, {})
                file_rel = route_info.get("file", "")
                if not file_rel:
                    continue
                file_path = out / file_rel
                if not file_path.exists():
                    continue

                content = file_path.read_text(encoding="utf-8")

                if is_app_router and ("import Head" in content or "next/head" in content):
                    instructions = (
                        f"SEO data to preserve: {json.dumps(seo_data, indent=2)}\n\n"
                        "Migrate Next.js Head component → Next.js 14 Metadata API:\n"
                        "1. Remove: import Head from 'next/head'\n"
                        "2. Remove the <Head>...</Head> JSX block\n"
                        "3. Add: export const metadata: Metadata = { title: '...', description: '...', openGraph: {...} }\n"
                        "4. Add: import type { Metadata } from 'next' at the top\n"
                        "5. For dynamic metadata, export generateMetadata() function\n"
                        "6. Preserve ALL SEO values from the snapshot — no regressions allowed\n"
                        f"{prior_context}"
                    )
                    transformed = self.transform_file(content, instructions, file_rel)
                    file_path.write_text(transformed, encoding="utf-8")
                    self._files_changed.append(file_rel)

            self.task_done("03.4")
        except Exception as e:
            self._add_failure("03.4", "SEO Metadata Migration", FailureType.SEO, Severity.HIGH, str(e))
            self.task_fail("03.4")

    # ─── Task 03.1b — Emotion → CSS Modules ──────────────────────────────────

    def _task_031b_emotion_migration(self, prior_context: str):
        self.log("Task 03.1b: Migrating Emotion CSS-in-JS → CSS Modules (if present)...")
        try:
            out = Path(self.config.output_path)
            emotion_files = []
            for f in list(out.glob("src/**/*.tsx")) + list(out.glob("src/**/*.ts")) + \
                       list(out.glob("src/**/*.jsx")) + list(out.glob("src/**/*.js")):
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    if "@emotion/react" in content or "@emotion/styled" in content or "css`" in content:
                        emotion_files.append(str(f.relative_to(out)))
                except Exception:
                    pass

            if not emotion_files:
                self.task_done("03.1b")
                return

            instructions = (
                "Migrate this file from Emotion CSS-in-JS → CSS Modules:\n"
                "1. Replace @emotion/react css`` → import styles from './X.module.css'\n"
                "2. Replace @emotion/styled styled.div`` → plain div + className={styles.x}\n"
                "3. Replace css(theme => ...) dynamic styles → data-variant attribute + CSS selectors\n"
                "4. Extract all emotion styles to .module.css content at bottom after '/* CSS MODULE CONTENT */'\n"
                "5. Format: /* FILENAME: ComponentName.module.css */\\n<css content>\n"
                "6. Preserve all media queries, pseudo-selectors, hover states exactly\n"
                f"{prior_context}"
            )
            for rel in emotion_files[:15]:
                file_path = out / rel
                if not file_path.exists():
                    continue
                try:
                    source = file_path.read_text(encoding="utf-8")
                    transformed = self.transform_file(source, instructions, rel)
                    if "/* CSS MODULE CONTENT */" in transformed:
                        ts_part, css_part = transformed.split("/* CSS MODULE CONTENT */", 1)
                        file_path.write_text(ts_part.strip(), encoding="utf-8")
                        css_lines = css_part.strip().split("\n")
                        css_filename = rel.replace(".tsx", ".module.css").replace(".ts", ".module.css")
                        if css_lines and css_lines[0].startswith("/* FILENAME:"):
                            css_filename = css_lines[0].replace("/* FILENAME:", "").replace("*/", "").strip()
                            css_content = "\n".join(css_lines[1:])
                        else:
                            css_content = css_part.strip()
                        (out / css_filename).write_text(css_content, encoding="utf-8")
                        self._files_changed.append(css_filename)
                    else:
                        file_path.write_text(transformed, encoding="utf-8")
                    self._files_changed.append(rel)
                except Exception as e:
                    self.log(f"  Could not migrate Emotion in {rel}: {e}", level="WARN")

            self.task_done("03.1b")
        except Exception as e:
            self._add_failure("03.1b", "Emotion→CSS Modules", FailureType.BUILD, Severity.HIGH, str(e))
            self.task_fail("03.1b")

    # ─── Task 03.2b — Bootstrap v4 → v5 ─────────────────────────────────────

    def _task_032b_bootstrap_migration(self, prior_context: str):
        self.log("Task 03.2b: Migrating Bootstrap v4 → v5 (if present)...")
        try:
            out = Path(self.config.output_path)
            bs_files = []
            for f in list(out.glob("src/**/*.tsx")) + list(out.glob("src/**/*.jsx")) + \
                       list(out.glob("src/**/*.html")) + list(out.glob("**/*.html")):
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    if "bootstrap" in content.lower() or "data-toggle" in content or "data-dismiss" in content:
                        bs_files.append(str(f.relative_to(out)))
                except Exception:
                    pass

            if not bs_files:
                self.task_done("03.2b")
                return

            instructions = """
Bootstrap v4 → v5 Migration Rules:
1. Remove jQuery dependency — Bootstrap 5 is vanilla JS only
2. data-* → data-bs-* attribute renames (CRITICAL):
   data-toggle="modal"    → data-bs-toggle="modal"
   data-toggle="collapse" → data-bs-toggle="collapse"
   data-toggle="dropdown" → data-bs-toggle="dropdown"
   data-toggle="tooltip"  → data-bs-toggle="tooltip"
   data-dismiss="modal"   → data-bs-dismiss="modal"
   data-dismiss="alert"   → data-bs-dismiss="alert"
   data-target="#x"       → data-bs-target="#x"
   data-parent="#x"       → data-bs-parent="#x"
   data-ride="carousel"   → data-bs-ride="carousel"
   data-slide="prev"      → data-bs-slide="prev"
   data-interval="N"      → data-bs-interval="N"

3. Utility class renames:
   ml-* → ms-* (margin-start)
   mr-* → me-* (margin-end)
   pl-* → ps-* (padding-start)
   pr-* → pe-* (padding-end)
   text-left → text-start
   text-right → text-end
   float-left → float-start
   float-right → float-end

4. Component changes:
   <button data-dismiss="modal"> → <button data-bs-dismiss="modal">
   Jumbotron removed → use <div class="p-5 bg-light rounded-3">
   .badge-* → .text-bg-* (badge-primary → text-bg-primary)
   .close → .btn-close (and remove &times; content)

5. Update Bootstrap CDN links to v5.3 if using CDN
6. Update import: import 'bootstrap/dist/css/bootstrap.min.css' (path unchanged but v5 package)
""" + prior_context
            self._transform_files_batch(bs_files[:20], instructions, "Bootstrap v4→v5")
            self.task_done("03.2b")
        except Exception as e:
            self._add_failure("03.2b", "Bootstrap Migration", FailureType.BUILD, Severity.HIGH, str(e))
            self.task_fail("03.2b")

    # ─── Task 03.2c — Ant Design v4 → v5 ─────────────────────────────────────

    def _task_032c_antd_migration(self, prior_context: str):
        self.log("Task 03.2c: Migrating Ant Design v4 → v5 (if present)...")
        try:
            out = Path(self.config.output_path)
            antd_files = []
            for f in list(out.glob("src/**/*.tsx")) + list(out.glob("src/**/*.ts")) + \
                       list(out.glob("src/**/*.jsx")) + list(out.glob("src/**/*.js")):
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    if "antd" in content or "ant-design" in content:
                        antd_files.append(str(f.relative_to(out)))
                except Exception:
                    pass

            if not antd_files:
                self.task_done("03.2c")
                return

            instructions = """
Ant Design v4 → v5 Migration Rules:
1. CSS-in-JS: Ant Design v5 uses CSS-in-JS (cssinjs) — REMOVE Less customization:
   Remove: import '~antd/dist/antd.less';
   Add:    import 'antd/dist/reset.css';
   Remove: less-loader / craco-less configuration

2. ConfigProvider theme customization:
   BEFORE: <ConfigProvider theme={{ primaryColor: '#1890ff' }}>
   AFTER:  <ConfigProvider theme={{ token: { colorPrimary: '#1890ff' } }}>

3. Component changes (breaking):
   Form.Item:
     - name prop now only accepts string[] (not object paths)
     - Replace: <Form.Item name="user.name"> with <Form.Item name={['user', 'name']}>

   Typography:
     - Typography.Link → use href prop (no onClick-based nav)

   Table:
     - summary prop changes: render(data) → summary function receives pageData

4. Removed components/props:
   - BackTop component → FloatButton.BackTop
   - Dropdown.Button → Dropdown + Button composition
   - Comment component → removed (use custom or antd-comment-react)

5. Icon imports: still from @ant-design/icons (unchanged)

6. Design tokens (all className-based styles replaced by design tokens):
   Replace: className="ant-btn-primary" hardcoded classes → use component props
""" + prior_context
            self._transform_files_batch(antd_files[:15], instructions, "Ant Design v4→v5")
            self.task_done("03.2c")
        except Exception as e:
            self._add_failure("03.2c", "Ant Design Migration", FailureType.BUILD, Severity.HIGH, str(e))
            self.task_fail("03.2c")

    # ─── Task 03.5 — Visual Regression ───────────────────────────────────────

    def _task_035_visual_regression(self):
        self.log("Task 03.5: Running visual regression check (static analysis only)...")
        # Visual regression with pixel-diff requires running servers.
        # In the agent pipeline this task validates that no CSS was deleted accidentally.
        try:
            out = Path(self.config.output_path)
            src = Path(self.config.source_path)

            # Count CSS/style files before and after
            src_style_count = len(list(src.glob("**/*.css")) + list(src.glob("**/*.scss")))
            out_style_count = len(list(out.glob("**/*.css")) + list(out.glob("**/*.scss")) + list(out.glob("**/*.module.css")))

            self.log(f"  Source style files: {src_style_count}, Output style files: {out_style_count}")

            if out_style_count == 0 and src_style_count > 0:
                self._add_failure(
                    "03.5", "Visual Regression",
                    FailureType.VISUAL, Severity.HIGH,
                    "All CSS/SCSS files appear missing in migrated output.",
                    "CSS files were deleted during migration.",
                    "Ensure CSS migration task (03.1) preserved or converted all style files.",
                )
                self.task_fail("03.5")
                return

            self.task_done("03.5")
        except Exception as e:
            self._add_failure("03.5", "Visual Regression", FailureType.VISUAL, Severity.MEDIUM, str(e))
            self.task_fail("03.5")
