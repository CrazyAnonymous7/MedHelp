"""
MedHelp Development Settings
SQLite database with vector fallback for local development.
"""

from .base import *  # noqa: F401, F403

# =============================================================================
# DEBUG MODE
# =============================================================================

DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0']

# =============================================================================
# DATABASE (SQLite for development)
# =============================================================================

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# =============================================================================
# VECTOR DATABASE FALLBACK
# =============================================================================

# Use JSON field fallback for embeddings in SQLite
USE_PGVECTOR = False

# =============================================================================
# EMAIL (Console backend for development)
# =============================================================================

EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# =============================================================================
# CORS (Allow all in development)
# =============================================================================

CORS_ALLOW_ALL_ORIGINS = True

# =============================================================================
# CELERY (Use eager mode for synchronous execution in dev)
# =============================================================================

CELERY_TASK_ALWAYS_EAGER = env.bool('CELERY_TASK_ALWAYS_EAGER', default=True)
CELERY_TASK_EAGER_PROPAGATES = True

# =============================================================================
# THROTTLING (Relaxed for development)
# =============================================================================

REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {
    'auth': '100/min',
    'upload': '100/min',
    'ai': '100/min',
    'anon': '1000/day',
    'user': '10000/day',
}

# =============================================================================
# LOGGING (Development - file logging)
# =============================================================================

# Reduce verbose SQL logging in terminal
LOGGING['loggers']['apps']['level'] = 'INFO'
LOGGING['loggers']['django']['level'] = 'INFO'

# Add database logger to suppress SQL queries
LOGGING['loggers']['django.db.backends'] = {
    'handlers': ['console'],
    'level': 'WARNING',  # Hide SQL queries
    'propagate': False,
}

# =============================================================================
# SECURITY (Relaxed for development)
# =============================================================================

SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# =============================================================================
# DEBUG TOOLBAR (Optional)
# =============================================================================

try:
    import debug_toolbar  # noqa: F401
    INSTALLED_APPS += ['debug_toolbar']  # noqa: F405
    MIDDLEWARE.insert(0, 'debug_toolbar.middleware.DebugToolbarMiddleware')  # noqa: F405
    INTERNAL_IPS = ['127.0.0.1']
except ImportError:
    pass
