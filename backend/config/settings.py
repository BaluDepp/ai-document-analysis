import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "dev-insecure-key-change-me")
DEBUG = os.getenv("DJANGO_DEBUG", "True") == "True"
ALLOWED_HOSTS = [h.strip() for h in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
# Hosting on Render: its public address is added automatically (no manual setting needed)
_render_host = os.getenv("RENDER_EXTERNAL_HOSTNAME")
if _render_host:
    ALLOWED_HOSTS.append(_render_host)
    CSRF_TRUSTED_ORIGINS.append(f"https://{_render_host}")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework.authtoken",
    "corsheaders",
    "accounts",
    "documents",
    "analyzer",
    "chatbot",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",   # serves /static/ (admin css) in production
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [], "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"

# Local: SQLite file. Live site: set DATABASE_URL (a Postgres address) and it is used instead.
import dj_database_url
DATABASES = {"default": dj_database_url.config(default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=600)}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Uploaded files are stored outside any publicly served path.
# They are NEVER exposed through MEDIA_URL; access is only via authenticated API views.
MEDIA_ROOT = BASE_DIR / "media"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.TokenAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.UserRateThrottle", "rest_framework.throttling.AnonRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"user": "1000/hour", "anon": "60/hour"},
    "EXCEPTION_HANDLER": "config.exceptions.api_exception_handler",
}

CORS_ALLOWED_ORIGINS = [o for o in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173").split(",") if o]

# Document upload rules
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "15"))
ALLOWED_DOCUMENT_EXTENSIONS = ["pdf", "docx", "txt"]
DATA_UPLOAD_MAX_MEMORY_SIZE = (MAX_UPLOAD_SIZE_MB + 1) * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

# Chunking
CHUNK_SIZE_CHARS = 1000
CHUNK_OVERLAP_CHARS = 150

# ---- AI / RAG ----
# Pick a provider in .env with AI_PROVIDER. Free options: groq, gemini, ollama (local), openrouter.
_PRESETS = {  # provider: (OpenAI-compatible base URL, default model)
    "groq": ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "gemini-flash-lite-latest"),
    "ollama": ("http://localhost:11434/v1", "llama3.2"),
    "openrouter": ("https://openrouter.ai/api/v1", "meta-llama/llama-3.3-70b-instruct:free"),
    "anthropic": ("", "claude-sonnet-5-5"),
}
AI_PROVIDER = (os.getenv("AI_PROVIDER") or ("anthropic" if os.getenv("ANTHROPIC_API_KEY") else "groq")).lower()
_base, _model = _PRESETS.get(AI_PROVIDER, ("", ""))
AI_BASE_URL = os.getenv("AI_BASE_URL") or _base          # set this (plus AI_MODEL) to use any other OpenAI-compatible service
AI_MODEL = os.getenv("AI_MODEL") or (os.getenv("ANTHROPIC_MODEL") if AI_PROVIDER == "anthropic" else None) or _model
AI_API_KEY = os.getenv("AI_API_KEY") or (os.getenv("ANTHROPIC_API_KEY", "") if AI_PROVIDER == "anthropic" else "")
# Free tiers have small per-minute token limits, so send less text per request unless using Anthropic.
AI_MAX_CONTEXT_CHARS = int(os.getenv("AI_MAX_CONTEXT_CHARS") or (60000 if AI_PROVIDER == "anthropic" else 12000))
# If the main model is overloaded (503), the app retries, then tries this model. Gemini gets a default; others: set it yourself.
AI_FALLBACK_MODEL = os.getenv("AI_FALLBACK_MODEL") or ("gemini-flash-latest" if AI_PROVIDER == "gemini" else "")
EMBEDDING_BACKEND = os.getenv("EMBEDDING_BACKEND", "auto")   # auto | fastembed | hash  (always local and free)
FASTEMBED_MODEL = os.getenv("FASTEMBED_MODEL", "BAAI/bge-small-en-v1.5")
RAG_TOP_K = 6
ANALYSIS_RUN_SYNC = False   # tests set True; normally analysis runs in a background thread

# ---- Production hardening (only when DJANGO_DEBUG=False, i.e. on the live site) ----
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")   # the host terminates HTTPS for us
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    if SECRET_KEY.startswith(("dev-insecure", "change-me")) or len(SECRET_KEY) < 32:
        raise RuntimeError("Set DJANGO_SECRET_KEY to a long random value before running with DJANGO_DEBUG=False.")
