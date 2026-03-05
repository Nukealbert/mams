"""
MAMS — Migration configuration schema.
Defines what migration to run, source/target stacks, paths.
Supports 50+ migration paths across JavaScript, Java, and Python ecosystems.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List, Optional


# ─── Stack Categories ─────────────────────────────────────────────────────────

class StackCategory(str, Enum):
    REACT_ECOSYSTEM  = "React Ecosystem"
    VUE_ECOSYSTEM    = "Vue / Nuxt"
    ANGULAR          = "Angular"
    STATE_MANAGEMENT = "State Management"
    FRONTEND_UI      = "Frontend UI / CSS"
    FRONTEND_BUILD   = "Build Tools"
    TESTING          = "Testing"
    BACKEND_NODE     = "Backend (Node.js)"
    BACKEND_JAVA     = "Backend (Java / Spring)"
    BACKEND_PYTHON   = "Backend (Python)"
    DATABASE_ORM     = "Database / ORM"
    API_LAYER        = "API Layer"
    MONOREPO_INFRA   = "Monorepo / Infra"


# ─── Source Stacks ────────────────────────────────────────────────────────────

class SourceStack(str, Enum):
    # ── React Ecosystem ──────────────────────────────────────────────────────
    CRA                       = "Create React App (CRA)"
    NEXTJS_PAGES_ROUTER       = "Next.js Pages Router"
    NEXTJS_12                 = "Next.js 12"
    NEXTJS_13                 = "Next.js 13"
    REACT_ROUTER_V4           = "React Router v4"
    REACT_ROUTER_V5           = "React Router v5"
    GATSBY_V3                 = "Gatsby v3/v4"
    REMIX_V1                  = "Remix v1"

    # ── Vue / Nuxt ────────────────────────────────────────────────────────────
    VUE_2                     = "Vue 2"
    NUXT_2                    = "Nuxt 2"
    VUEX_3                    = "Vuex 3/4"

    # ── Angular ───────────────────────────────────────────────────────────────
    ANGULAR_14                = "Angular 14/15"

    # ── State Management ──────────────────────────────────────────────────────
    REDUX_LEGACY              = "Redux (legacy)"
    MOBX_5                    = "MobX 5/6 (class observables)"
    APOLLO_CLIENT_V2          = "Apollo Client v2/v3"

    # ── Frontend UI / CSS ─────────────────────────────────────────────────────
    STYLED_COMPONENTS         = "Styled Components"
    EMOTION_CSS               = "Emotion CSS-in-JS"
    MUI_V4                    = "MUI v4 (@material-ui)"
    TAILWIND_V2               = "Tailwind v2"
    BOOTSTRAP_V4              = "Bootstrap v4"
    ANT_DESIGN_V4             = "Ant Design v4"

    # ── Build Tools ───────────────────────────────────────────────────────────
    WEBPACK_4_5               = "Webpack 4/5"
    BABEL                     = "Babel"
    NODE_14_16                = "Node.js 14/16"
    LERNA                     = "Lerna (monorepo)"

    # ── Testing ───────────────────────────────────────────────────────────────
    JEST                      = "Jest"
    MOCHA                     = "Mocha + Chai"
    ENZYME                    = "Enzyme (React testing)"

    # ── Backend Node.js ───────────────────────────────────────────────────────
    EXPRESS                   = "Express.js"
    KOA                       = "Koa.js"
    HAPI                      = "Hapi.js"
    NESTJS_V8                 = "NestJS v8/v9"
    TRPC_V9                   = "tRPC v9"

    # ── Backend Java ──────────────────────────────────────────────────────────
    SPRING_BOOT_2             = "Spring Boot 2.x"
    JAVA_8_11                 = "Java 8/11"

    # ── Backend Python ────────────────────────────────────────────────────────
    DJANGO_3_4                = "Django 3/4"
    FLASK_1_2                 = "Flask 1/2"
    SQLALCHEMY_V1             = "SQLAlchemy v1"

    # ── Database / ORM ────────────────────────────────────────────────────────
    SEQUELIZE                 = "Sequelize"
    TYPEORM_0_2               = "TypeORM 0.2"
    MONGOOSE_5                = "Mongoose 5/6"
    KNEX                      = "Knex.js"

    # ── API Layer ─────────────────────────────────────────────────────────────
    GRAPHQL_APOLLO_SERVER_V2  = "GraphQL Apollo Server v2/v3"
    OPENAPI_V2_SWAGGER        = "OpenAPI v2 (Swagger)"

    # ── Monorepo / Infra ──────────────────────────────────────────────────────
    DOCKER_COMPOSE_V2         = "Docker Compose v2"


# ─── Target Stacks ────────────────────────────────────────────────────────────

class TargetStack(str, Enum):
    # ── React Ecosystem ──────────────────────────────────────────────────────
    VITE_REACT18              = "Vite + React 18"
    NEXTJS_APP_ROUTER         = "Next.js App Router (14+)"
    NEXTJS_14_PLUS            = "Next.js 14+"
    REACT_ROUTER_V6           = "React Router v6"
    NEXTJS_14_RSC             = "Next.js 14 (App Router + RSC)"
    REMIX_V2                  = "Remix v2"

    # ── Vue / Nuxt ────────────────────────────────────────────────────────────
    VUE_3_COMPOSITION         = "Vue 3 (Composition API)"
    NUXT_3                    = "Nuxt 3"
    PINIA                     = "Pinia"

    # ── Angular ───────────────────────────────────────────────────────────────
    ANGULAR_17_STANDALONE     = "Angular 17+ (Standalone + Signals)"

    # ── State Management ──────────────────────────────────────────────────────
    REDUX_TOOLKIT             = "Redux Toolkit (RTK)"
    ZUSTAND                   = "Zustand"
    APOLLO_CLIENT_V4          = "Apollo Client v4"

    # ── Frontend UI / CSS ─────────────────────────────────────────────────────
    CSS_MODULES               = "CSS Modules"
    LINARIA                   = "Linaria"
    MUI_V5                    = "MUI v5"
    TAILWIND_V3               = "Tailwind v3"
    BOOTSTRAP_V5              = "Bootstrap v5"
    ANT_DESIGN_V5             = "Ant Design v5"

    # ── Build Tools ───────────────────────────────────────────────────────────
    VITE_SWC                  = "Vite + SWC"
    SWC                       = "SWC"
    NODE_20_LTS               = "Node.js 20 LTS"
    TURBOREPO                 = "Turborepo"

    # ── Testing ───────────────────────────────────────────────────────────────
    VITEST                    = "Vitest"
    REACT_TESTING_LIBRARY     = "React Testing Library + Vitest"

    # ── Backend Node.js ───────────────────────────────────────────────────────
    FASTIFY                   = "Fastify"
    NESTJS_V10                = "NestJS v10"
    TRPC_V11                  = "tRPC v11"

    # ── Backend Java ──────────────────────────────────────────────────────────
    SPRING_BOOT_3             = "Spring Boot 3.x (Jakarta EE)"
    JAVA_21                   = "Java 21 (LTS)"

    # ── Backend Python ────────────────────────────────────────────────────────
    DJANGO_5                  = "Django 5"
    FASTAPI                   = "FastAPI"
    SQLALCHEMY_V2             = "SQLAlchemy v2"

    # ── Database / ORM ────────────────────────────────────────────────────────
    PRISMA                    = "Prisma"
    DRIZZLE_ORM               = "Drizzle ORM"

    # ── API Layer ─────────────────────────────────────────────────────────────
    GRAPHQL_APOLLO_SERVER_V4  = "GraphQL Apollo Server v4"
    OPENAPI_V3                = "OpenAPI v3"

    # ── Monorepo / Infra ──────────────────────────────────────────────────────
    DOCKER_COMPOSE_V3         = "Docker Compose v3"


# ─── Source → Category Map ────────────────────────────────────────────────────

SOURCE_STACK_CATEGORIES: dict[SourceStack, StackCategory] = {
    # React
    SourceStack.CRA:                       StackCategory.REACT_ECOSYSTEM,
    SourceStack.NEXTJS_PAGES_ROUTER:       StackCategory.REACT_ECOSYSTEM,
    SourceStack.NEXTJS_12:                 StackCategory.REACT_ECOSYSTEM,
    SourceStack.NEXTJS_13:                 StackCategory.REACT_ECOSYSTEM,
    SourceStack.REACT_ROUTER_V4:           StackCategory.REACT_ECOSYSTEM,
    SourceStack.REACT_ROUTER_V5:           StackCategory.REACT_ECOSYSTEM,
    SourceStack.GATSBY_V3:                 StackCategory.REACT_ECOSYSTEM,
    SourceStack.REMIX_V1:                  StackCategory.REACT_ECOSYSTEM,
    # Vue/Nuxt
    SourceStack.VUE_2:                     StackCategory.VUE_ECOSYSTEM,
    SourceStack.NUXT_2:                    StackCategory.VUE_ECOSYSTEM,
    SourceStack.VUEX_3:                    StackCategory.VUE_ECOSYSTEM,
    # Angular
    SourceStack.ANGULAR_14:                StackCategory.ANGULAR,
    # State
    SourceStack.REDUX_LEGACY:              StackCategory.STATE_MANAGEMENT,
    SourceStack.MOBX_5:                    StackCategory.STATE_MANAGEMENT,
    SourceStack.APOLLO_CLIENT_V2:          StackCategory.STATE_MANAGEMENT,
    # UI/CSS
    SourceStack.STYLED_COMPONENTS:         StackCategory.FRONTEND_UI,
    SourceStack.EMOTION_CSS:               StackCategory.FRONTEND_UI,
    SourceStack.MUI_V4:                    StackCategory.FRONTEND_UI,
    SourceStack.TAILWIND_V2:               StackCategory.FRONTEND_UI,
    SourceStack.BOOTSTRAP_V4:              StackCategory.FRONTEND_UI,
    SourceStack.ANT_DESIGN_V4:             StackCategory.FRONTEND_UI,
    # Build
    SourceStack.WEBPACK_4_5:               StackCategory.FRONTEND_BUILD,
    SourceStack.BABEL:                     StackCategory.FRONTEND_BUILD,
    SourceStack.NODE_14_16:                StackCategory.FRONTEND_BUILD,
    SourceStack.LERNA:                     StackCategory.MONOREPO_INFRA,
    # Testing
    SourceStack.JEST:                      StackCategory.TESTING,
    SourceStack.MOCHA:                     StackCategory.TESTING,
    SourceStack.ENZYME:                    StackCategory.TESTING,
    # Backend Node
    SourceStack.EXPRESS:                   StackCategory.BACKEND_NODE,
    SourceStack.KOA:                       StackCategory.BACKEND_NODE,
    SourceStack.HAPI:                      StackCategory.BACKEND_NODE,
    SourceStack.NESTJS_V8:                 StackCategory.BACKEND_NODE,
    SourceStack.TRPC_V9:                   StackCategory.API_LAYER,
    # Backend Java
    SourceStack.SPRING_BOOT_2:             StackCategory.BACKEND_JAVA,
    SourceStack.JAVA_8_11:                 StackCategory.BACKEND_JAVA,
    # Backend Python
    SourceStack.DJANGO_3_4:                StackCategory.BACKEND_PYTHON,
    SourceStack.FLASK_1_2:                 StackCategory.BACKEND_PYTHON,
    SourceStack.SQLALCHEMY_V1:             StackCategory.BACKEND_PYTHON,
    # DB/ORM
    SourceStack.SEQUELIZE:                 StackCategory.DATABASE_ORM,
    SourceStack.TYPEORM_0_2:               StackCategory.DATABASE_ORM,
    SourceStack.MONGOOSE_5:                StackCategory.DATABASE_ORM,
    SourceStack.KNEX:                      StackCategory.DATABASE_ORM,
    # API
    SourceStack.GRAPHQL_APOLLO_SERVER_V2:  StackCategory.API_LAYER,
    SourceStack.OPENAPI_V2_SWAGGER:        StackCategory.API_LAYER,
    # Monorepo
    SourceStack.DOCKER_COMPOSE_V2:         StackCategory.MONOREPO_INFRA,
}


# ─── Valid Migration Paths ────────────────────────────────────────────────────

VALID_MIGRATION_PATHS: dict[SourceStack, List[TargetStack]] = {
    # ── React Ecosystem ──────────────────────────────────────────────────────
    SourceStack.CRA:                       [TargetStack.VITE_REACT18],
    SourceStack.NEXTJS_PAGES_ROUTER:       [TargetStack.NEXTJS_APP_ROUTER],
    SourceStack.NEXTJS_12:                 [TargetStack.NEXTJS_14_PLUS],
    SourceStack.NEXTJS_13:                 [TargetStack.NEXTJS_14_RSC],
    SourceStack.REACT_ROUTER_V4:           [TargetStack.REACT_ROUTER_V6],
    SourceStack.REACT_ROUTER_V5:           [TargetStack.REACT_ROUTER_V6],
    SourceStack.GATSBY_V3:                 [TargetStack.NEXTJS_14_RSC],
    SourceStack.REMIX_V1:                  [TargetStack.REMIX_V2],

    # ── Vue / Nuxt ────────────────────────────────────────────────────────────
    SourceStack.VUE_2:                     [TargetStack.VUE_3_COMPOSITION],
    SourceStack.NUXT_2:                    [TargetStack.NUXT_3],
    SourceStack.VUEX_3:                    [TargetStack.PINIA],

    # ── Angular ───────────────────────────────────────────────────────────────
    SourceStack.ANGULAR_14:                [TargetStack.ANGULAR_17_STANDALONE],

    # ── State Management ──────────────────────────────────────────────────────
    SourceStack.REDUX_LEGACY:              [TargetStack.REDUX_TOOLKIT],
    SourceStack.MOBX_5:                    [TargetStack.ZUSTAND],
    SourceStack.APOLLO_CLIENT_V2:          [TargetStack.APOLLO_CLIENT_V4],

    # ── Frontend UI / CSS ─────────────────────────────────────────────────────
    SourceStack.STYLED_COMPONENTS:         [TargetStack.CSS_MODULES, TargetStack.LINARIA],
    SourceStack.EMOTION_CSS:               [TargetStack.CSS_MODULES],
    SourceStack.MUI_V4:                    [TargetStack.MUI_V5],
    SourceStack.TAILWIND_V2:               [TargetStack.TAILWIND_V3],
    SourceStack.BOOTSTRAP_V4:              [TargetStack.BOOTSTRAP_V5],
    SourceStack.ANT_DESIGN_V4:             [TargetStack.ANT_DESIGN_V5],

    # ── Build Tools ───────────────────────────────────────────────────────────
    SourceStack.WEBPACK_4_5:               [TargetStack.VITE_SWC],
    SourceStack.BABEL:                     [TargetStack.SWC],
    SourceStack.NODE_14_16:                [TargetStack.NODE_20_LTS],
    SourceStack.LERNA:                     [TargetStack.TURBOREPO],

    # ── Testing ───────────────────────────────────────────────────────────────
    SourceStack.JEST:                      [TargetStack.VITEST],
    SourceStack.MOCHA:                     [TargetStack.VITEST],
    SourceStack.ENZYME:                    [TargetStack.REACT_TESTING_LIBRARY],

    # ── Backend Node.js ───────────────────────────────────────────────────────
    SourceStack.EXPRESS:                   [TargetStack.FASTIFY],
    SourceStack.KOA:                       [TargetStack.FASTIFY],
    SourceStack.HAPI:                      [TargetStack.FASTIFY],
    SourceStack.NESTJS_V8:                 [TargetStack.NESTJS_V10],
    SourceStack.TRPC_V9:                   [TargetStack.TRPC_V11],

    # ── Backend Java ──────────────────────────────────────────────────────────
    SourceStack.SPRING_BOOT_2:             [TargetStack.SPRING_BOOT_3],
    SourceStack.JAVA_8_11:                 [TargetStack.JAVA_21],

    # ── Backend Python ────────────────────────────────────────────────────────
    SourceStack.DJANGO_3_4:                [TargetStack.DJANGO_5],
    SourceStack.FLASK_1_2:                 [TargetStack.FASTAPI],
    SourceStack.SQLALCHEMY_V1:             [TargetStack.SQLALCHEMY_V2],

    # ── Database / ORM ────────────────────────────────────────────────────────
    SourceStack.SEQUELIZE:                 [TargetStack.PRISMA],
    SourceStack.TYPEORM_0_2:               [TargetStack.PRISMA, TargetStack.DRIZZLE_ORM],
    SourceStack.MONGOOSE_5:                [TargetStack.PRISMA],
    SourceStack.KNEX:                      [TargetStack.DRIZZLE_ORM],

    # ── API Layer ─────────────────────────────────────────────────────────────
    SourceStack.GRAPHQL_APOLLO_SERVER_V2:  [TargetStack.GRAPHQL_APOLLO_SERVER_V4],
    SourceStack.OPENAPI_V2_SWAGGER:        [TargetStack.OPENAPI_V3],

    # ── Monorepo / Infra ──────────────────────────────────────────────────────
    SourceStack.DOCKER_COMPOSE_V2:         [TargetStack.DOCKER_COMPOSE_V3],
}


# ─── Human-Readable Migration Descriptions ───────────────────────────────────

MIGRATION_DESCRIPTIONS: dict[tuple[SourceStack, TargetStack], str] = {
    # React
    (SourceStack.CRA, TargetStack.VITE_REACT18):
        "Replace create-react-app with Vite + SWC. Removes react-scripts, migrates REACT_APP_* env vars to VITE_*, moves index.html to project root, and generates vite.config.ts with manual chunking.",
    (SourceStack.NEXTJS_PAGES_ROUTER, TargetStack.NEXTJS_APP_ROUTER):
        "Migrate Next.js Pages Router (/pages) to App Router (/app). Converts getServerSideProps/getStaticProps to async Server Components, migrates next/head → Metadata API, and applies React Server Component boundaries.",
    (SourceStack.NEXTJS_12, TargetStack.NEXTJS_14_PLUS):
        "Upgrade Next.js 12 → 14+. Updates next.config.js, migrates _document/_app, upgrades dependencies, and adopts the App Router where applicable.",
    (SourceStack.NEXTJS_13, TargetStack.NEXTJS_14_RSC):
        "Migrate Next.js 13 (App Router beta) → stable Next.js 14 with React Server Components. Fixes 'use client'/'use server' boundaries and adopts stable Metadata API.",
    (SourceStack.REACT_ROUTER_V4, TargetStack.REACT_ROUTER_V6):
        "Upgrade React Router v4 → v6. Replaces <Switch>/<Route component=> with <Routes>/<Route element=>, migrates useHistory → useNavigate, removes exact prop.",
    (SourceStack.REACT_ROUTER_V5, TargetStack.REACT_ROUTER_V6):
        "Upgrade React Router v5 → v6. Replaces <Switch>/<Route component=> with <Routes>/<Route element=>, migrates useHistory → useNavigate, removes exact prop.",
    (SourceStack.GATSBY_V3, TargetStack.NEXTJS_14_RSC):
        "Migrate Gatsby v3/v4 → Next.js 14 App Router. Converts Gatsby pages/templates → Next.js route segments, migrates gatsby-config → next.config, converts GraphQL data layer to fetch/RSC.",
    (SourceStack.REMIX_V1, TargetStack.REMIX_V2):
        "Upgrade Remix v1 → v2. Adopts new flat route convention, migrates meta/links exports, updates loader/action patterns to v2 API.",

    # Vue/Nuxt
    (SourceStack.VUE_2, TargetStack.VUE_3_COMPOSITION):
        "Migrate Vue 2 Options API → Vue 3 Composition API. Converts this.$data/methods/computed → setup(), migrates Vue.use() plugins, updates Vue Router 3→4, replaces filters/mixins.",
    (SourceStack.NUXT_2, TargetStack.NUXT_3):
        "Upgrade Nuxt 2 → Nuxt 3. Migrates asyncData/fetch → useFetch/useAsyncData, converts plugins/middleware, adopts auto-imports, updates nuxt.config to defineNuxtConfig.",
    (SourceStack.VUEX_3, TargetStack.PINIA):
        "Replace Vuex 3/4 → Pinia. Converts modules to defineStore(), migrates mapState/mapActions → storeToRefs(), removes Vuex namespace boilerplate.",

    # Angular
    (SourceStack.ANGULAR_14, TargetStack.ANGULAR_17_STANDALONE):
        "Upgrade Angular 14/15 → Angular 17+ with Standalone Components and Signals. Removes NgModules, migrates @Component declarations, replaces RxJS BehaviorSubject with Signals, adopts inject().",

    # State
    (SourceStack.REDUX_LEGACY, TargetStack.REDUX_TOOLKIT):
        "Modernize Redux: replace createStore/combineReducers → configureStore(), migrate reducers + action creators → createSlice(), replace redux-thunk/saga → createAsyncThunk.",
    (SourceStack.MOBX_5, TargetStack.ZUSTAND):
        "Replace MobX class-based observables → Zustand stores. Converts @observable/@action class fields to create() store hooks, removes MobX decorators.",
    (SourceStack.APOLLO_CLIENT_V2, TargetStack.APOLLO_CLIENT_V4):
        "Upgrade Apollo Client v2/v3 → v4. Migrates InMemoryCache config, updates useQuery/useMutation hooks, adopts new cache policies and TypeScript codegen.",

    # UI/CSS
    (SourceStack.STYLED_COMPONENTS, TargetStack.CSS_MODULES):
        "Replace runtime CSS-in-JS (styled-components) with zero-runtime CSS Modules. Extracts template literals to .module.css files, converts dynamic styles to data-attributes.",
    (SourceStack.STYLED_COMPONENTS, TargetStack.LINARIA):
        "Replace styled-components runtime CSS-in-JS → Linaria (zero-runtime). Migrates styled.* API to Linaria styled API, sets up Linaria babel/vite plugin.",
    (SourceStack.EMOTION_CSS, TargetStack.CSS_MODULES):
        "Replace Emotion CSS-in-JS → CSS Modules. Extracts css`` template literals and styled() components to .module.css files.",
    (SourceStack.MUI_V4, TargetStack.MUI_V5):
        "Upgrade MUI v4 (@material-ui) → MUI v5 (@mui). Migrates makeStyles → sx prop / styled(), updates import paths, fixes theme spacing changes.",
    (SourceStack.TAILWIND_V2, TargetStack.TAILWIND_V3):
        "Upgrade Tailwind CSS v2 → v3. Replaces purge: [] → content: [], enables JIT by default, applies renamed utility class map.",
    (SourceStack.BOOTSTRAP_V4, TargetStack.BOOTSTRAP_V5):
        "Upgrade Bootstrap v4 → v5. Removes jQuery dependency, migrates data-* → data-bs-* attributes, updates spacing/color utility class names.",
    (SourceStack.ANT_DESIGN_V4, TargetStack.ANT_DESIGN_V5):
        "Upgrade Ant Design v4 → v5. Adopts CSS-in-JS token system, migrates Form.Item name API, removes Less dependency, updates icon imports.",

    # Build
    (SourceStack.WEBPACK_4_5, TargetStack.VITE_SWC):
        "Replace Webpack 4/5 → Vite + SWC. Removes webpack config, generates vite.config.ts, migrates webpack aliases to Vite resolve.alias, removes babel-loader.",
    (SourceStack.BABEL, TargetStack.SWC):
        "Replace Babel transpilation → SWC. Removes @babel/* packages, generates .swcrc, updates Jest (if used) to use @swc/jest transform.",
    (SourceStack.NODE_14_16, TargetStack.NODE_20_LTS):
        "Upgrade Node.js 14/16 → 20 LTS. Updates engines field, fixes deprecated APIs (url.parse, crypto), updates CI/CD node version, removes polyfills no longer needed.",
    (SourceStack.LERNA, TargetStack.TURBOREPO):
        "Replace Lerna monorepo tooling → Turborepo. Migrates lerna.json → turbo.json pipeline, updates package.json workspaces, sets up task caching.",

    # Testing
    (SourceStack.JEST, TargetStack.VITEST):
        "Replace Jest → Vitest. Generates vitest.config.ts, migrates jest.config → vitest config, updates @types/jest → vitest globals, fixes timer/mock API differences.",
    (SourceStack.MOCHA, TargetStack.VITEST):
        "Replace Mocha + Chai → Vitest. Migrates describe/it/expect syntax, replaces chai assertions with Vitest expect matchers, sets up coverage with @vitest/coverage-v8.",
    (SourceStack.ENZYME, TargetStack.REACT_TESTING_LIBRARY):
        "Replace Enzyme → React Testing Library. Migrates shallow/mount → render, replaces enzyme wrapper API with getByRole/getByText queries, adopts user-event for interactions.",

    # Backend Node
    (SourceStack.EXPRESS, TargetStack.FASTIFY):
        "Migrate Express.js → Fastify. Converts routes to Fastify plugins, replaces middleware chain with preHandler hooks, adds JSON schema validation, preserves all API contracts.",
    (SourceStack.KOA, TargetStack.FASTIFY):
        "Migrate Koa.js → Fastify. Converts Koa middleware (ctx, next) → Fastify route handlers, replaces koa-router with Fastify plugins, preserves API contracts.",
    (SourceStack.HAPI, TargetStack.FASTIFY):
        "Migrate Hapi.js → Fastify. Converts Hapi route config objects → Fastify plugin routes, migrates Joi validation → JSON schema / Zod, replaces Hapi lifecycle hooks.",
    (SourceStack.NESTJS_V8, TargetStack.NESTJS_V10):
        "Upgrade NestJS v8/v9 → v10. Updates peer deps, migrates deprecated APIs (@nestjs/axios changes), adopts new swagger decorators, updates TypeORM/Prisma integration.",
    (SourceStack.TRPC_V9, TargetStack.TRPC_V11):
        "Upgrade tRPC v9 → v11. Migrates router/procedure API (createRouter → t.router), updates client createTRPCProxyClient, adopts new React Query v5 integration.",

    # Backend Java
    (SourceStack.SPRING_BOOT_2, TargetStack.SPRING_BOOT_3):
        "Upgrade Spring Boot 2.x → 3.x. Migrates javax.* → jakarta.*, removes deprecated WebSecurityConfigurerAdapter, updates Spring Security 6 config, migrates to Java 17+ features.",
    (SourceStack.JAVA_8_11, TargetStack.JAVA_21):
        "Upgrade Java 8/11 → Java 21 LTS. Adopts records, sealed classes, pattern matching, virtual threads (Project Loom), removes legacy APIs.",

    # Backend Python
    (SourceStack.DJANGO_3_4, TargetStack.DJANGO_5):
        "Upgrade Django 3/4 → Django 5. Migrates url() → path(), removes deprecated MIDDLEWARE_CLASSES, updates AUTH_PASSWORD_VALIDATORS, adopts async views.",
    (SourceStack.FLASK_1_2, TargetStack.FASTAPI):
        "Migrate Flask 1/2 → FastAPI. Converts Flask routes → FastAPI routers with Pydantic models, adds automatic OpenAPI docs, migrates request parsing, adopts async handlers.",
    (SourceStack.SQLALCHEMY_V1, TargetStack.SQLALCHEMY_V2):
        "Upgrade SQLAlchemy v1 → v2. Migrates legacy Query API → select() style, converts Session.query(M) → session.execute(select(M)), updates relationship lazy loading.",

    # Database/ORM
    (SourceStack.SEQUELIZE, TargetStack.PRISMA):
        "Replace Sequelize ORM → Prisma. Generates schema.prisma from Sequelize models, migrates query API (findAll → findMany, create → create), generates Prisma migrations.",
    (SourceStack.TYPEORM_0_2, TargetStack.PRISMA):
        "Replace TypeORM 0.2 → Prisma. Converts @Entity decorators → Prisma schema models, migrates Repository API → PrismaClient, updates relation definitions.",
    (SourceStack.TYPEORM_0_2, TargetStack.DRIZZLE_ORM):
        "Replace TypeORM 0.2 → Drizzle ORM. Converts entities to Drizzle table schemas, migrates queries to Drizzle select/insert/update API.",
    (SourceStack.MONGOOSE_5, TargetStack.PRISMA):
        "Replace Mongoose 5/6 → Prisma (PostgreSQL/MySQL). Converts Schema definitions → Prisma models, migrates .find()/.save() → prisma.model.findMany()/create().",
    (SourceStack.KNEX, TargetStack.DRIZZLE_ORM):
        "Replace Knex.js query builder → Drizzle ORM. Migrates knex().select() → drizzle.select(), converts schema definitions to Drizzle table definitions.",

    # API Layer
    (SourceStack.GRAPHQL_APOLLO_SERVER_V2, TargetStack.GRAPHQL_APOLLO_SERVER_V4):
        "Upgrade Apollo Server v2/v3 → v4. Migrates ApolloServer constructor API, removes express middleware integration (now uses expressMiddleware), updates context function signature.",
    (SourceStack.OPENAPI_V2_SWAGGER, TargetStack.OPENAPI_V3):
        "Upgrade OpenAPI v2 (Swagger) spec → OpenAPI v3. Migrates definitions → components/schemas, updates path item parameters, converts consumes/produces to requestBody/content.",

    # Monorepo/Infra
    (SourceStack.DOCKER_COMPOSE_V2, TargetStack.DOCKER_COMPOSE_V3):
        "Upgrade Docker Compose v2 → v3 format. Updates version field, migrates deprecated options, adds health checks, updates network/volume syntax.",
}


# ─── MigrationConfig ──────────────────────────────────────────────────────────

@dataclass
class MigrationConfig:
    # Required
    project_name: str
    source_path: str                 # Absolute path to the source project
    source_stack: SourceStack
    target_stack: TargetStack

    # Optional
    output_base_dir: str = "./migrated"
    include_frontend: bool = True
    include_backend: bool = True
    include_tests: bool = True
    base_url: str = "http://localhost:3000"     # For SEO/screenshot snapshots
    api_base_url: str = "http://localhost:4000"  # For API contract snapshot

    # ── Derived paths ─────────────────────────────────────────────────────────

    @property
    def output_path(self) -> str:
        return str(Path(self.output_base_dir) / self.project_name)

    @property
    def snapshots_path(self) -> str:
        return str(Path(self.output_path) / "snapshots")

    @property
    def reports_path(self) -> str:
        return str(Path(self.output_path) / "reports")

    @property
    def migrated_src_path(self) -> str:
        return str(Path(self.output_path) / "src")

    # ── Ecosystem helpers ─────────────────────────────────────────────────────

    @property
    def language_family(self) -> str:
        """Returns 'java', 'python', or 'javascript'."""
        java_stacks = {SourceStack.SPRING_BOOT_2, SourceStack.JAVA_8_11}
        python_stacks = {SourceStack.DJANGO_3_4, SourceStack.FLASK_1_2, SourceStack.SQLALCHEMY_V1}
        if self.source_stack in java_stacks:
            return "java"
        if self.source_stack in python_stacks:
            return "python"
        return "javascript"

    @property
    def ecosystem(self) -> str:
        """Returns a more specific sub-ecosystem string for agent branching."""
        vue_stacks = {SourceStack.VUE_2, SourceStack.NUXT_2, SourceStack.VUEX_3}
        angular_stacks = {SourceStack.ANGULAR_14}
        nestjs_stacks = {SourceStack.NESTJS_V8}
        express_stacks = {SourceStack.EXPRESS, SourceStack.KOA, SourceStack.HAPI}
        java_stacks = {SourceStack.SPRING_BOOT_2, SourceStack.JAVA_8_11}
        python_stacks = {SourceStack.DJANGO_3_4, SourceStack.FLASK_1_2, SourceStack.SQLALCHEMY_V1}

        if self.source_stack in vue_stacks:
            return "vue"
        if self.source_stack in angular_stacks:
            return "angular"
        if self.source_stack in nestjs_stacks:
            return "nestjs"
        if self.source_stack in express_stacks:
            return "express"
        if self.source_stack in java_stacks:
            return "java"
        if self.source_stack in python_stacks:
            return "python"
        return "react"

    @property
    def category(self) -> StackCategory:
        return SOURCE_STACK_CATEGORIES.get(self.source_stack, StackCategory.REACT_ECOSYSTEM)

    @property
    def migration_description(self) -> str:
        return MIGRATION_DESCRIPTIONS.get(
            (self.source_stack, self.target_stack),
            f"Migrate {self.source_stack.value} → {self.target_stack.value}",
        )

    # ── Validation ────────────────────────────────────────────────────────────

    def validate(self) -> List[str]:
        """Returns a list of validation errors, empty if config is valid."""
        errors: List[str] = []

        if not self.project_name.strip():
            errors.append("project_name cannot be empty.")

        src = Path(self.source_path)
        if not src.exists():
            errors.append(f"source_path does not exist: {self.source_path}")
        elif not src.is_dir():
            errors.append(f"source_path must be a directory: {self.source_path}")

        allowed_targets = VALID_MIGRATION_PATHS.get(self.source_stack, [])
        if self.target_stack not in allowed_targets:
            errors.append(
                f"Invalid migration path: {self.source_stack.value} → {self.target_stack.value}. "
                f"Allowed targets: {[t.value for t in allowed_targets]}"
            )

        return errors
