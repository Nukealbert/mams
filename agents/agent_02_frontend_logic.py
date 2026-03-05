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
        eco = self.config.ecosystem

        if eco == "vue":
            self._task_vue_composition_api(prior_context)
            self._task_vuex_to_pinia(prior_context)
            self._task_vue_router_migration(prior_context)
        elif eco == "angular":
            self._task_angular_standalone(prior_context)
            self._task_angular_signals(prior_context)
        else:
            # React / default JS ecosystem
            self._task_021_router_migration(prior_context)
            self._task_022_redux_migration(state_flow, prior_context)
            self._task_022b_mobx_to_zustand(prior_context)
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

    # ─── Task 02.2b — MobX → Zustand ─────────────────────────────────────────

    def _task_022b_mobx_to_zustand(self, prior_context: str):
        self.log("Task 02.2b: Migrating MobX → Zustand (if present)...")
        try:
            out = Path(self.config.output_path)
            mobx_files = self._find_files_using_pattern(out, [
                "@observable", "@action", "@computed", "makeObservable", "makeAutoObservable",
                "from 'mobx'", "from \"mobx\"",
            ])
            if not mobx_files:
                self.task_done("02.2b")
                return

            instructions = """
MobX 5/6 (class observables) → Zustand Migration Rules:
1. Replace each MobX store class with a Zustand create() call:
   BEFORE:
     class CounterStore {
       @observable count = 0;
       @action increment() { this.count++; }
     }
   AFTER:
     import { create } from 'zustand';
     const useCounterStore = create((set) => ({
       count: 0,
       increment: () => set((s) => ({ count: s.count + 1 })),
     }));

2. Replace observer() HOC → no HOC needed (Zustand uses React hooks)
3. Replace inject() → useXStore() hook directly in components
4. Replace reaction() / autorun() → useEffect() with store subscription
5. Remove mobx-react-lite / mobx-react imports
6. Add: import { create } from 'zustand'
7. For persistence: add zustand/middleware persist wrapper if needed
""" + prior_context
            self._transform_files_batch(mobx_files[:15], instructions, "MobX→Zustand")
            self.task_done("02.2b")
        except Exception as e:
            self._add_failure("02.2b", "MobX→Zustand", FailureType.TYPE, Severity.HIGH, str(e))
            self.task_fail("02.2b")

    # ─── Vue 2 → Vue 3 Migration Tasks ────────────────────────────────────────

    def _task_vue_composition_api(self, prior_context: str):
        self.log("Task 02.V1: Migrating Vue 2 Options API → Vue 3 Composition API...")
        try:
            out = Path(self.config.output_path)
            vue_files = list(out.glob("src/**/*.vue")) + list(out.glob("**/*.vue"))
            vue_files = [f for f in vue_files if "node_modules" not in str(f)]

            if not vue_files:
                self.task_done("02.V1")
                return

            instructions = """
Vue 2 Options API → Vue 3 Composition API Migration Rules:
1. Replace data() { return {} } → const data = ref() / reactive()
2. Replace methods: { fn() {} } → const fn = () => {}
3. Replace computed: { val() { return ... } } → const val = computed(() => ...)
4. Replace watch: { prop(val) {} } → watch(prop, (val) => {})
5. Replace mounted() → onMounted()
6. Replace created() → (top-level setup code or onBeforeMount)
7. Replace beforeDestroy() → onBeforeUnmount()
8. Replace destroyed() → onUnmounted()
9. Replace this.xxx → xxx (no more 'this' in setup)
10. Replace this.$emit('event', data) → emit('event', data) — use defineEmits()
11. Replace this.$props.xxx → props.xxx — use defineProps()
12. Replace this.$router → useRouter(); this.$route → useRoute()
13. Replace this.$store.state.x → Pinia store (if also migrating Vuex)
14. Add <script setup> syntax where possible (modern SFC shorthand)
15. Filters are REMOVED in Vue 3 → convert to computed properties or methods
16. Replace v-bind="$attrs" → v-bind="$attrs" (same but behavior changed — verify inheritAttrs)
17. Global event bus (new Vue() / $on/$off/$emit) → mitt library or Pinia
""" + prior_context
            self._transform_files_batch(
                [str(f.relative_to(out)) for f in vue_files[:20]],
                instructions, "Vue 2→3 Composition API"
            )
            self.task_done("02.V1")
        except Exception as e:
            self._add_failure("02.V1", "Vue Composition API", FailureType.TYPE, Severity.HIGH, str(e))
            self.task_fail("02.V1")

    def _task_vuex_to_pinia(self, prior_context: str):
        self.log("Task 02.V2: Migrating Vuex → Pinia...")
        try:
            out = Path(self.config.output_path)
            vuex_files = self._find_files_using_pattern(out, [
                "from 'vuex'", 'from "vuex"', "createStore", "useStore",
                "commit(", "dispatch(", "mapState", "mapGetters", "mapActions",
            ])
            if not vuex_files:
                self.task_done("02.V2")
                return

            instructions = """
Vuex 3/4 → Pinia Migration Rules:
1. Replace createStore({ state, getters, mutations, actions }) → defineStore():
   BEFORE:
     export default createStore({
       state: { count: 0 },
       getters: { doubled: (state) => state.count * 2 },
       mutations: { INCREMENT(state) { state.count++ } },
       actions: { async fetchData({ commit }) { ... commit('SET_DATA', data) } }
     })
   AFTER:
     export const useCounterStore = defineStore('counter', {
       state: () => ({ count: 0 }),
       getters: { doubled: (state) => state.count * 2 },
       actions: {
         increment() { this.count++ },
         async fetchData() { this.data = await api.getData() }
       }
     })

2. Replace store.commit('MUTATION') → store.mutationName() (actions replace mutations)
3. Replace store.dispatch('action') → store.actionName()
4. Replace mapState(['x']) → storeToRefs(useXStore())
5. Replace mapGetters(['x']) → storeToRefs(useXStore()).x
6. Replace mapActions(['x']) → const store = useXStore(); store.x()
7. Remove Vuex modules namespace — each defineStore() is its own store
8. Replace store/index.ts createStore → remove and use individual stores
9. Replace useStore() → useXStore() (specific store hook)
10. Remove: import { useStore } from 'vuex' everywhere
11. Pinia setup in main.ts: app.use(createPinia())
""" + prior_context
            self._transform_files_batch(vuex_files[:15], instructions, "Vuex→Pinia")
            self.task_done("02.V2")
        except Exception as e:
            self._add_failure("02.V2", "Vuex→Pinia", FailureType.TYPE, Severity.HIGH, str(e))
            self.task_fail("02.V2")

    def _task_vue_router_migration(self, prior_context: str):
        self.log("Task 02.V3: Migrating Vue Router 3 → Vue Router 4...")
        try:
            out = Path(self.config.output_path)
            router_files = self._find_files_using_pattern(out, [
                "createRouter", "VueRouter", "new VueRouter",
                "this.$router", "this.$route", "mode: 'history'",
            ])
            if not router_files:
                self.task_done("02.V3")
                return

            instructions = """
Vue Router 3 → Vue Router 4 Migration Rules:
1. Replace new VueRouter({ mode: 'history', routes }) → createRouter({ history: createWebHistory(), routes })
2. Replace mode: 'history' → history: createWebHistory()
3. Replace mode: 'hash' → history: createWebHashHistory()
4. Replace mode: 'abstract' → history: createMemoryHistory()
5. Replace router.beforeEach((to, from, next) => { next() }) → router.beforeEach((to, from) => { return true })
6. Replace this.$router → useRouter()
7. Replace this.$route → useRoute()
8. Import from 'vue-router' v4: createRouter, createWebHistory, useRouter, useRoute
9. Remove: Vue.use(VueRouter)
10. scrollBehavior(to, from, savedPosition) → scrollBehavior(to, from, savedPosition) — same but async-friendly
""" + prior_context
            self._transform_files_batch(router_files[:10], instructions, "Vue Router 3→4")
            self.task_done("02.V3")
        except Exception as e:
            self._add_failure("02.V3", "Vue Router Migration", FailureType.TYPE, Severity.HIGH, str(e))
            self.task_fail("02.V3")

    # ─── Angular Standalone Components Tasks ──────────────────────────────────

    def _task_angular_standalone(self, prior_context: str):
        self.log("Task 02.A1: Migrating Angular to Standalone Components...")
        try:
            out = Path(self.config.output_path)
            ng_files = list(out.glob("src/**/*.component.ts")) + list(out.glob("src/**/*.module.ts"))
            ng_files = [f for f in ng_files if "node_modules" not in str(f)]

            if not ng_files:
                self.task_done("02.A1")
                return

            instructions = """
Angular NgModule → Standalone Components Migration Rules (Angular 17+):
1. Add standalone: true to @Component, @Directive, @Pipe decorators
2. Remove each component from its NgModule declarations array
3. For standalone components, move imports to the @Component imports array directly
4. Replace NgModule bootstrap: [AppComponent] with bootstrapApplication(AppComponent, config) in main.ts
5. Remove AppModule if it only bootstrapped AppComponent
6. Replace RouterModule.forRoot(routes) → provideRouter(routes) in app.config.ts
7. Replace HttpClientModule → provideHttpClient() in app.config.ts
8. Replace BrowserModule → CommonModule (or individual directives like NgIf, NgFor)
9. Update lazy-loaded routes: loadComponent(() => import('./x.component').then(m => m.XComponent))
10. Replace @NgModule imports array → @Component imports array for standalone
11. Keep shared NgModules (e.g. SharedModule) but mark their exports as standalone too
""" + prior_context
            self._transform_files_batch(
                [str(f.relative_to(out)) for f in ng_files[:20]],
                instructions, "Angular Standalone"
            )
            self.task_done("02.A1")
        except Exception as e:
            self._add_failure("02.A1", "Angular Standalone", FailureType.TYPE, Severity.HIGH, str(e))
            self.task_fail("02.A1")

    def _task_angular_signals(self, prior_context: str):
        self.log("Task 02.A2: Migrating Angular to Signals (reactive primitives)...")
        try:
            out = Path(self.config.output_path)
            service_files = list(out.glob("src/**/*.service.ts"))
            service_files = [f for f in service_files if "node_modules" not in str(f)]

            if not service_files:
                self.task_done("02.A2")
                return

            instructions = """
Angular 17+ Signals Migration (replaces RxJS BehaviorSubject for simple state):
1. Replace: private _count = new BehaviorSubject<number>(0);
            readonly count$ = this._count.asObservable();
   With:    readonly count = signal(0);

2. Replace: this._count.next(value) → this.count.set(value)
3. Replace: this._count.getValue() → this.count()
4. Replace: combineLatest / switchMap for derived state → computed(() => ...)
5. Keep: HTTP observables (HttpClient returns observables — do NOT convert these to signals)
6. In components: replace async pipe (count$ | async) → {{ count() }} (signal auto-tracks)
7. Add: import { signal, computed, effect } from '@angular/core'
8. Use inject() function instead of constructor injection where possible:
   BEFORE: constructor(private userService: UserService) {}
   AFTER:  private userService = inject(UserService);
""" + prior_context
            self._transform_files_batch(
                [str(f.relative_to(out)) for f in service_files[:15]],
                instructions, "Angular Signals"
            )
            self.task_done("02.A2")
        except Exception as e:
            self._add_failure("02.A2", "Angular Signals", FailureType.TYPE, Severity.MEDIUM, str(e))
            self.task_fail("02.A2")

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
