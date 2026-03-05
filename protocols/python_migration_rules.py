"""
MAMS — Python Migration Protocol Rules

Injected into agent LLM prompts for Python ecosystem migrations.
Rules cover:
  - Django 3/4 → Django 5
  - Flask 1/2 → FastAPI
  - SQLAlchemy v1 → v2
"""

# ─── Django 3/4 → 5 deprecated API map ───────────────────────────────────────

DJANGO_REMOVED_IN_4_MAP: dict[str, str] = {
    "url()":                            "path() or re_path()",
    "django.conf.urls.url":             "django.urls.path / re_path",
    "MIDDLEWARE_CLASSES":               "MIDDLEWARE",
    "django.utils.encoding.force_text": "django.utils.encoding.force_str",
    "django.utils.encoding.smart_text": "django.utils.encoding.smart_str",
    "ugettext()":                       "gettext() (no-op wrapper removed)",
    "ugettext_lazy()":                  "gettext_lazy()",
    "ungettext()":                      "ngettext()",
    "django.utils.translation.ugettext": "django.utils.translation.gettext",
    "NullBooleanField":                 "BooleanField(null=True)",
    "django.utils.http.is_safe_url":    "django.utils.http.url_has_allowed_host_and_scheme",
    "request.is_ajax()":                "check Accept header directly",
    "{% load staticfiles %}":           "{% load static %}",
    "django.contrib.postgres.fields.JSONField": "django.db.models.JSONField",
    "SignedCookieSession":              "Use django.contrib.sessions.backends.signed_cookies",
}

# ─── Flask → FastAPI pattern map ─────────────────────────────────────────────

FLASK_TO_FASTAPI_PATTERN_MAP: dict[str, str] = {
    "@app.route('/path', methods=['GET'])":     "@app.get('/path')",
    "@app.route('/path', methods=['POST'])":    "@app.post('/path')",
    "@app.route('/path', methods=['PUT'])":     "@app.put('/path')",
    "@app.route('/path', methods=['DELETE'])":  "@app.delete('/path')",
    "@app.route('/path', methods=['PATCH'])":   "@app.patch('/path')",
    "request.json":                             "Pydantic model parameter in function signature",
    "request.args.get('key')":                  "Query(None, alias='key') parameter",
    "request.form.get('key')":                  "Form(...) parameter",
    "request.files.get('file')":                "UploadFile parameter",
    "jsonify({})":                              "return {} (FastAPI auto-serializes dicts)",
    "make_response()":                          "Response() or JSONResponse()",
    "abort(404)":                               "raise HTTPException(status_code=404)",
    "@app.before_request":                      "@app.middleware('http') or Depends()",
    "@app.after_request":                       "middleware with response manipulation",
    "@app.errorhandler(404)":                   "@app.exception_handler(404)",
    "g.user":                                   "Depends() dependency injection",
    "current_app.config":                       "pydantic Settings / os.getenv()",
    "Blueprint":                                "APIRouter",
    "url_for('view_name')":                     "Direct URL string (FastAPI uses path operations)",
}

# ─── SQLAlchemy v1 → v2 query style map ──────────────────────────────────────

SQLALCHEMY_V1_TO_V2_QUERY_MAP: dict[str, str] = {
    "session.query(Model)":                         "session.execute(select(Model))",
    "session.query(Model).all()":                   "session.execute(select(Model)).scalars().all()",
    "session.query(Model).first()":                 "session.execute(select(Model)).scalars().first()",
    "session.query(Model).filter(...)":             "session.execute(select(Model).where(...))",
    "session.query(Model).filter_by(...)":          "session.execute(select(Model).filter_by(...))",
    "session.query(Model).get(id)":                 "session.get(Model, id)",
    "session.query(Model).count()":                 "session.execute(select(func.count()).select_from(Model)).scalar()",
    "session.query(Model).order_by(Model.col)":     "session.execute(select(Model).order_by(Model.col))",
    "session.query(Model).limit(n)":                "session.execute(select(Model).limit(n))",
    "session.query(Model).offset(n)":               "session.execute(select(Model).offset(n))",
    "session.query(Model).join(Other)":             "session.execute(select(Model).join(Other))",
    "session.query(Model).options(...)":            "session.execute(select(Model).options(...))",
    "session.add(obj); session.commit()":           "session.add(obj); await session.commit() (async)",
    "session.delete(obj)":                          "await session.delete(obj)",
    "Model.__table__.drop()":                       "async with engine.begin() as conn: await conn.run_sync(Base.metadata.drop_all)",
}

# ─── Prompt context generators ────────────────────────────────────────────────

def as_prompt_context_django() -> str:
    """Returns Django 3/4 → 5 migration rules as LLM prompt context."""
    removed_lines = "\n".join(
        f"  {old} → {new}" for old, new in DJANGO_REMOVED_IN_4_MAP.items()
    )
    return f"""
=== DJANGO 3/4 → DJANGO 5 MIGRATION RULES ===

RULE D1 — URL routing (BREAKING in Django 4):
  Remove all url() calls — they are DELETED in Django 4.
  Use path() for simple patterns, re_path() for regex:
{removed_lines}

RULE D2 — Async views (Django 4.1+):
  BEFORE (sync):
    def my_view(request):
        data = SomeModel.objects.all()
        return JsonResponse(list(data.values()))
  AFTER (async):
    import asyncio
    from asgiref.sync import sync_to_async
    async def my_view(request):
        data = await sync_to_async(list)(SomeModel.objects.all().values())
        return JsonResponse(data)

  For full async ORM: use Django 4.1+ async QuerySet methods:
    await SomeModel.objects.filter(...).afirst()
    await SomeModel.objects.filter(...).acount()
    async for obj in SomeModel.objects.filter(...):
        ...

RULE D3 — Settings changes (Django 5):
  - Remove DATABASES['default']['OPTIONS']['charset'] if using MySQL (now auto-detected)
  - Add DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField' if not present
  - Update STORAGES if using custom storage backends (replaces DEFAULT_FILE_STORAGE / STATICFILES_STORAGE)
  - Use STORAGES = {{"default": {{"BACKEND": "..."}}, "staticfiles": {{"BACKEND": "..."}}}}

RULE D4 — Admin changes:
  - ModelAdmin.list_display can now reference __-separated relations
  - AdminSite.enable_nav_sidebar = True by default

RULE D5 — Template changes:
  - Load "load static" tag not "load staticfiles" tag
  - Check: csrf_token is now auto-included in forms with POST method in Django 5

RULE D6 — Password validators (AUTH_PASSWORD_VALIDATORS):
  Keep all validators. New in Django 5: check PBKDF2PasswordHasher iterations updated.

RULE D7 — Migration squashing:
  Run: python manage.py squashmigrations appname 0001 0010
  After migration to Django 5 to keep migration history clean.

RULE D8 — ASGI / Channels:
  If using Django Channels, update to channels>=4 which supports Django 4/5.
  Update ASGI_APPLICATION in settings.py.
"""


def as_prompt_context_flask_to_fastapi() -> str:
    """Returns Flask → FastAPI migration rules as LLM prompt context."""
    pattern_lines = "\n".join(
        f"  {old} → {new}" for old, new in FLASK_TO_FASTAPI_PATTERN_MAP.items()
    )
    return f"""
=== FLASK → FASTAPI MIGRATION RULES ===

RULE F1 — Route decorator migration:
{pattern_lines}

RULE F2 — Request body (CRITICAL CHANGE):
  BEFORE (Flask):
    @app.route('/users', methods=['POST'])
    def create_user():
        data = request.json  # dict, no validation
        name = data.get('name')
        return jsonify({{"id": 1, "name": name}})

  AFTER (FastAPI):
    from pydantic import BaseModel
    class UserCreate(BaseModel):
        name: str
        email: str

    @app.post('/users', response_model=UserResponse)
    async def create_user(user: UserCreate):
        # user is already validated Pydantic model
        return {{"id": 1, "name": user.name}}

RULE F3 — Application factory migration:
  BEFORE (Flask app factory):
    def create_app(config=None):
        app = Flask(__name__)
        app.config.from_object(config)
        db.init_app(app)
        app.register_blueprint(auth_bp)
        return app

  AFTER (FastAPI equivalent):
    from fastapi import FastAPI
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # startup
        await database.connect()
        yield
        # shutdown
        await database.disconnect()

    def create_app() -> FastAPI:
        app = FastAPI(title="My API", lifespan=lifespan)
        app.include_router(auth_router, prefix="/auth")
        return app

RULE F4 — Error handling:
  BEFORE (Flask):
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({{"error": "Not found"}}), 404
  AFTER (FastAPI):
    from fastapi import HTTPException
    from fastapi.responses import JSONResponse

    @app.exception_handler(404)
    async def not_found_handler(request, exc):
        return JSONResponse(status_code=404, content={{"error": "Not found"}})

    # In routes: raise HTTPException(status_code=404, detail="Not found")

RULE F5 — Authentication / middleware:
  BEFORE (Flask-Login / before_request):
    @app.before_request
    def load_user():
        g.current_user = get_current_user()

  AFTER (FastAPI Depends):
    from fastapi import Depends, Security
    from fastapi.security import HTTPBearer

    security = HTTPBearer()

    async def get_current_user(token: str = Depends(security)):
        return verify_token(token.credentials)

    @app.get("/protected")
    async def protected(user = Depends(get_current_user)):
        return {{"user": user.id}}

RULE F6 — Database (SQLAlchemy async):
  FastAPI works best with async SQLAlchemy:
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    engine = create_async_engine("postgresql+asyncpg://user:pass@localhost/db")

  Replace flask-sqlalchemy db.session → AsyncSession via Depends().

RULE F7 — Configuration (pydantic-settings):
  BEFORE (Flask config class):
    class Config:
        SECRET_KEY = os.environ.get('SECRET_KEY', 'dev')
        DATABASE_URL = os.environ.get('DATABASE_URL')

  AFTER (pydantic-settings):
    from pydantic_settings import BaseSettings
    class Settings(BaseSettings):
        secret_key: str = "dev"
        database_url: str
        class Config:
            env_file = ".env"
    settings = Settings()
"""


def as_prompt_context_sqlalchemy() -> str:
    """Returns SQLAlchemy v1 → v2 migration rules as LLM prompt context."""
    query_lines = "\n".join(
        f"  {old}\n    → {new}" for old, new in SQLALCHEMY_V1_TO_V2_QUERY_MAP.items()
    )
    return f"""
=== SQLALCHEMY v1 → v2 MIGRATION RULES ===

RULE SA1 — Query style (BREAKING CHANGE — legacy Query API is removed in v2):
{query_lines}

RULE SA2 — Engine / Session creation:
  BEFORE (v1):
    engine = create_engine("postgresql://...")
    Session = sessionmaker(bind=engine)
    session = Session()
  AFTER (v2 sync):
    engine = create_engine("postgresql+psycopg2://...")
    Session = sessionmaker(engine, expire_on_commit=False)
    with Session() as session:
        ...
  AFTER (v2 async):
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
    engine = create_async_engine("postgresql+asyncpg://...")
    AsyncSession = async_sessionmaker(engine, expire_on_commit=False)
    async with AsyncSession() as session:
        ...

RULE SA3 — Declarative models (minimal changes):
  BEFORE (v1):
    from sqlalchemy.ext.declarative import declarative_base
    Base = declarative_base()
  AFTER (v2):
    from sqlalchemy.orm import DeclarativeBase
    class Base(DeclarativeBase):
        pass

  Alternatively use: from sqlalchemy.orm import MappedColumn, Mapped
    class User(Base):
        __tablename__ = "users"
        id: Mapped[int] = mapped_column(primary_key=True)
        name: Mapped[str] = mapped_column(String(50))

RULE SA4 — Relationship loading:
  v2 default: selectin loading (was select in v1)
  Add lazy="select" explicitly if behavior relied on lazy load
  Use selectinload() / joinedload() explicitly for performance control

RULE SA5 — Boolean coercion:
  In v2, empty() is stricter. Use is_(None) / is_not(None) instead of == None.

RULE SA6 — Connection / transaction:
  BEFORE (v1):
    with engine.connect() as conn:
        result = conn.execute("SELECT 1")
  AFTER (v2):
    from sqlalchemy import text
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        conn.commit()  # explicit commit required (2.0 style)
"""
