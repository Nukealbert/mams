"""
MAMS — Agent 02: Frontend Logic Migration

Tasks:
  02.1 — React Router v5 → v6
  02.2 — Redux (legacy) → Redux Toolkit (RTK)
  02.3 — React 17 → React 18 (createRoot, concurrent features)
  02.4 — Custom hooks migration
  02.5 — Dynamic imports / code splitting
  02.6 — Hydration boundary enforcement

Gate: Zero TypeScript errors, zero hydration mismatches on SSR routes.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List

from agents.base_agent import BaseAgent
from protocols import hydration_rules
from mams_types import FailureType, Severity


class FrontendLogicAgent(BaseAgent):
    agent_id = "02_frontend_logic"
    phase_name = "FRONTEND_LOGIC"

    def run_tasks(self, prior_failures):
        route_manifest = self.read_snapshot("route-manifest.json") or {}
        state_flow = self.read_snapshot("state-flow.json") or {}
        prior_context = self._format_prior_failures(prior_failures)

        self._task_021_router_migration(prior_context)
        self._task_022_redux_migration(state_flow, prior_context)
        self._task_023_react18_migration(prior_context)
        self._task_024_hooks_migration(prior_context)
        self._task_025_dynamic_imports(prior_context)
        self._task_026_hydration_boundaries(route_manifest, prior_context)

    def _format_prior_failures(self, failures) -> str:
        if not failures:
            return ""
        lines = ["\n=== PRIOR FAILURE CONTEXT (fix these) ==="]
        for f in failures:
            lines.append(f"[{f.task_id}] {f.error_message}")
            if f.suggested_fix:
                lines.append(f"  Suggested fix: {f.suggested_fix}")
        return "\n".join(lines)

    # ─── Task 02.1 — React Router v5 → v6 ────────────────────────────────────

    def _task_021_router_migration(self, prior_context: str):
        self.log("Task 02.1: Migrating React Router v5 → v6...")
        try:
            out = Path(self.config.output_path)
            router_files = self._find_files_using_pattern(out, [
                "useHistory", "useRouteMatch", "<Switch>", "<Redirect", "exact path",
            ])

            if not router_files:
                self.log("  No React Router v5 patterns found — skipping")
                self.task_done("02.1")
                return

            instructions = """
React Router v5 → v6 Migration Rules:
1. Replace <Switch> with <Routes>
2. Replace <Route component={X}> with <Route element={<X />}>
3. Replace <Route render={() => <X />}> with <Route element={<X />}>
4. Replace useHistory() → useNavigate()
5. Replace history.push('/path') → navigate('/path')
6. Replace history.replace('/path') → navigate('/path', { replace: true })
7. Replace history.goBack() → navigate(-1)
8. Replace history.goForward() → navigate(1)
9. Replace useRouteMatch() → useMatch()
10. Replace match.params.id → useParams().id (params are now typed)
11. Replace <Redirect to="/path"> → <Navigate to="/path" replace />
12. Remove all `exact` props (v6 matches exactly by default)
13. Nested routes: move to centralized route config with <Outlet />
14. Update react-router-dom import to v6 API
""" + prior_context

            self._transform_files_batch(router_files, instructions, "React Router v5→v6")
            self.task_done("02.1")
        except Exception as e:
            self._add_failure("02.1", "React Router Migration", FailureType.TYPE, Severity.HIGH, str(e))
            self.task_fail("02.1")

    # ─── Task 02.2 — Redux → RTK ──────────────────────────────────────────────

    def _task_022_redux_migration(self, state_flow: dict, prior_context: str):
        self.log("Task 02.2: Migrating Redux legacy → Redux Toolkit (RTK)...")
        try:
            out = Path(self.config.output_path)
            redux_files = self._find_files_using_pattern(out, [
                "createStore", "combineReducers", "applyMiddleware", "redux-thunk",
                "redux-saga", "FETCH_", "_REQUEST", "_SUCCESS", "_FAILURE",
            ])

            if not redux_files:
                self.log("  No legacy Redux patterns found — skipping")
                self.task_done("02.2")
                return

            state_context = f"\nExisting state map:\n{json.dumps(state_flow.get('redux', {}), indent=2)}"

            instructions = f"""
Redux Legacy → Redux Toolkit (RTK) Migration Rules:
1. Replace createStore() + combineReducers() → configureStore() from @reduxjs/toolkit
2. Replace manual action creators and string constants → createSlice()
3. Replace switch-case reducers → createSlice reducers (Immer handles immutability)
4. Replace redux-thunk with createAsyncThunk for async operations
5. Replace manually typed action constants (FETCH_USERS_REQUEST) → slice.actions
6. Keep useSelector and useDispatch hooks — they work unchanged with RTK
7. Replace connect(mapState, mapDispatch) → useSelector + useDispatch hooks
8. Add proper TypeScript types: RootState and AppDispatch
9. Store setup: add Redux DevTools by default via configureStore
10. Replace any redux-saga generators with createAsyncThunk
{state_context}
{prior_context}
"""
            self._transform_files_batch(redux_files, instructions, "Redux→RTK")
            self.task_done("02.2")
        except Exception as e:
            self._add_failure("02.2", "Redux RTK Migration", FailureType.TYPE, Severity.HIGH, str(e))
            self.task_fail("02.2")

    # ─── Task 02.3 — React 18 ─────────────────────────────────────────────────

    def _task_023_react18_migration(self, prior_context: str):
        self.log("Task 02.3: Migrating to React 18 (createRoot, concurrent features)...")
        try:
            out = Path(self.config.output_path)
            main_entries = ["src/main.tsx", "src/main.ts", "src/main.jsx", "src/index.tsx", "src/index.ts", "src/index.jsx"]
            entry_file = None
            for e in main_entries:
                if (out / e).exists():
                    entry_file = out / e
                    break

            if entry_file is None:
                self.task_done("02.3")
                return

            content = entry_file.read_text(encoding="utf-8")
            if "ReactDOM.render" in content:
                instructions = """
React 17 → React 18 Entry Point Migration:
1. Replace: ReactDOM.render(<App />, document.getElementById('root'))
   With:
   import { createRoot } from 'react-dom/client';
   const root = createRoot(document.getElementById('root')!);
   root.render(<App />);
2. Remove ReactDOM import if it was only used for .render()
3. Wrap with React.StrictMode if not already present
""" + prior_context
                transformed = self.transform_file(content, instructions, entry_file.name)
                entry_file.write_text(transformed, encoding="utf-8")
                self._files_changed.append(str(entry_file.relative_to(out)))

            self.task_done("02.3")
        except Exception as e:
            self._add_failure("02.3", "React 18 Migration", FailureType.TYPE, Severity.MEDIUM, str(e))
            self.task_fail("02.3")

    # ─── Task 02.4 — Custom Hooks ─────────────────────────────────────────────

    def _task_024_hooks_migration(self, prior_context: str):
        self.log("Task 02.4: Auditing custom hooks for compatibility issues...")
        try:
            out = Path(self.config.output_path)
            hooks_files = [
                f for f in (list(out.glob("src/**/use*.tsx")) + list(out.glob("src/**/use*.ts")))
                if f.is_file()
            ]

            if not hooks_files:
                self.task_done("02.4")
                return

            instructions = (
                "Review this custom hook for React 18 and Strict Mode compatibility:\n"
                "1. Ensure useEffect cleanup functions are correct (Strict Mode runs effects twice in dev)\n"
                "2. Replace deprecated componentWillMount, componentWillReceiveProps if found\n"
                "3. Update any deprecated React.FC usage if needed (remove implicit children)\n"
                "4. Ensure no synchronous state updates that could cause issues with concurrent rendering\n"
            ) + hydration_rules.as_prompt_context() + prior_context

            self._transform_files_batch([str(f.relative_to(out)) for f in hooks_files[:15]], instructions, "Hooks migration")
            self.task_done("02.4")
        except Exception as e:
            self._add_failure("02.4", "Hooks Migration", FailureType.TYPE, Severity.MEDIUM, str(e))
            self.task_fail("02.4")

    # ─── Task 02.5 — Dynamic Imports ─────────────────────────────────────────

    def _task_025_dynamic_imports(self, prior_context: str):
        self.log("Task 02.5: Updating dynamic imports / code splitting...")
        try:
            out = Path(self.config.output_path)
            lazy_files = self._find_files_using_pattern(out, ["React.lazy", "import(", "next/dynamic"])

            if not lazy_files:
                self.task_done("02.5")
                return

            instructions = (
                "Update dynamic imports:\n"
                "1. React.lazy + Suspense — ensure Suspense fallback is present\n"
                "2. Components using browser APIs (window, document) inside dynamic imports → add { ssr: false } for Next.js dynamic()\n"
                "3. Vite: import() works natively — no webpack magic comments needed (/* webpackChunkName */ can be removed)\n"
            ) + prior_context

            self._transform_files_batch(lazy_files[:10], instructions, "Dynamic imports")
            self.task_done("02.5")
        except Exception as e:
            self._add_failure("02.5", "Dynamic Imports", FailureType.TYPE, Severity.MEDIUM, str(e))
            self.task_fail("02.5")

    # ─── Task 02.6 — Hydration Boundaries ───────────────────────────────────

    def _task_026_hydration_boundaries(self, route_manifest: dict, prior_context: str):
        self.log("Task 02.6: Enforcing hydration boundaries...")
        try:
            ssr_routes = {
                r: info for r, info in route_manifest.items()
                if info.get("render_mode") in ("SSR", "ISR", "RSC")
            }

            if not ssr_routes:
                self.log("  No SSR routes — skipping hydration enforcement")
                self.task_done("02.6")
                return

            out = Path(self.config.output_path)
            ssr_files = [info["file"] for info in ssr_routes.values() if info.get("file")]

            instructions = hydration_rules.as_prompt_context() + "\n" + (
                "Fix all hydration rule violations in this SSR component:\n"
                "- Move all browser API access to useEffect\n"
                "- Ensure initialState is SSR-safe\n"
                "- Add 'use client' directive if the component absolutely needs browser APIs\n"
            ) + prior_context

            self._transform_files_batch(ssr_files[:10], instructions, "Hydration boundaries")
            self.task_done("02.6")
        except Exception as e:
            self._add_failure("02.6", "Hydration Boundaries", FailureType.HYDRATION, Severity.CRITICAL, str(e))
            self.task_fail("02.6")

    # ─── Helpers ──────────────────────────────────────────────────────────────

    def _find_files_using_pattern(self, out: Path, patterns: List[str]) -> List[str]:
        """Find all TS/TSX/JS/JSX files containing any of the given string patterns."""
        matches = set()
        for f in list(out.glob("src/**/*.tsx")) + list(out.glob("src/**/*.ts")) + \
                  list(out.glob("src/**/*.jsx")) + list(out.glob("src/**/*.js")):
            try:
                content = f.read_text(encoding="utf-8", errors="ignore")
                if any(p in content for p in patterns):
                    matches.add(str(f.relative_to(out)))
            except Exception:
                pass
        return list(matches)

    def _transform_files_batch(self, rel_paths: List[str], instructions: str, label: str):
        out = Path(self.config.output_path)
        for rel in rel_paths:
            file_path = out / rel
            if not file_path.exists():
                continue
            try:
                source = file_path.read_text(encoding="utf-8")
                transformed = self.transform_file(source, instructions, rel)
                file_path.write_text(transformed, encoding="utf-8")
                self._files_changed.append(rel)
                self.log(f"  Transformed ({label}): {rel}")
            except Exception as e:
                self.log(f"  Could not transform {rel}: {e}", level="WARN")
