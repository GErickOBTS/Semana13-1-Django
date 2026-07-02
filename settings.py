"""
Settings mejorado con:
  - Middleware custom registrado
  - Configuración de sesiones seguras
  - Logging para auditoría
  - Configuración de seguridad
"""

from pathlib import Path
from decouple import config

BASE_DIR = Path(__file__).resolve().parent

SECRET_KEY = config('SECRET_KEY', default='django-insecure-dev-only-change-in-production-abc123xyz')
DEBUG = config('DEBUG', default=True, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='127.0.0.1,localhost').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'catalogo',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    # Middleware custom (después de Auth para tener request.user disponible)
    'catalogo.middleware.AuditoriaMiddleware',
    'catalogo.middleware.SessionInfoMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'es-pe'
TIME_ZONE = 'America/Lima'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ──────────────────────────────────────────────
# SESIONES SEGURAS
# ──────────────────────────────────────────────
# SESSION_ENGINE: dónde se almacena la sesión
# 'django.contrib.sessions.backends.db' → en BD (default)
# 'django.contrib.sessions.backends.cache' → en caché (más rápido)
SESSION_ENGINE = 'django.contrib.sessions.backends.db'

# Tiempo de vida de la sesión en segundos (1 hora)
SESSION_COOKIE_AGE = 3600

# True → La sesión expira al cerrar el navegador
SESSION_EXPIRE_AT_BROWSER_CLOSE = False

# True → Cookie solo enviada por HTTPS (activar en producción)
SESSION_COOKIE_SECURE = not DEBUG

# True → JS no puede leer la cookie de sesión (anti-XSS)
SESSION_COOKIE_HTTPONLY = True

# SameSite: 'Strict' | 'Lax' | 'None'
# 'Lax' → Protege contra CSRF en la mayoría de casos
SESSION_COOKIE_SAMESITE = 'Lax'

# Nombre de la cookie de sesión (cambia el default para oscurecer)
SESSION_COOKIE_NAME = 'catalogo_sid'

# ──────────────────────────────────────────────
# SEGURIDAD (activar en producción)
# ──────────────────────────────────────────────
# CSRF cookie segura
CSRF_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Lax'

# HTTPS (activar en producción)
SECURE_SSL_REDIRECT = False  # True en producción
SECURE_HSTS_SECONDS = 0      # 31536000 en producción (1 año)
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False

# Prevenir clickjacking
X_FRAME_OPTIONS = 'DENY'

# Content type sniffing
SECURE_CONTENT_TYPE_NOSNIFF = True

# XSS filter (browsers modernos lo ignoran pero no daña)
SECURE_BROWSER_XSS_FILTER = True

# Redirecciones de login
LOGIN_URL = '/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'

# ──────────────────────────────────────────────
# LOGGING (auditoría)
# ──────────────────────────────────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name} — {message}',
            'style': '{',
            'datefmt': '%Y-%m-%d %H:%M:%S',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'catalogo.audit': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.security': {
            'handlers': ['console'],
            'level': 'WARNING',
            'propagate': False,
        },
    },
}
