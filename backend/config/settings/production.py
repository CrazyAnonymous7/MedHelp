"""
MedHelp Production Settings
PostgreSQL with pgvector, strict security, and HIPAA compliance.
"""

from .base import *  # noqa: F401, F403

# =============================================================================
# DEBUG MODE (MUST be False in production)
# =============================================================================

DEBUG = False

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS')

# =============================================================================
# DATABASE (PostgreSQL with pgvector)
# =============================================================================

DATABASES = {
    'default': env.db('DATABASE_URL'),
}

# Enable pgvector extension
USE_PGVECTOR = True

# Connection pooling
DATABASES['default']['CONN_MAX_AGE'] = 60
DATABASES['default']['OPTIONS'] = {
    'connect_timeout': 10,
}

# =============================================================================
# SECURITY SETTINGS (HIPAA Compliant)
# =============================================================================

# HTTPS enforcement
SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# HSTS Configuration
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Cookie security
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Strict'
SESSION_COOKIE_AGE = 3600  # 1 hour

CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Strict'

# Content Security Policy
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SECURE_BROWSER_XSS_FILTER = True
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

# =============================================================================
# CORS (Strict in production)
# =============================================================================

CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS = env.list('CORS_ALLOWED_ORIGINS')

# =============================================================================
# EMAIL (SMTP for production)
# =============================================================================

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = env('EMAIL_HOST', default='')
EMAIL_PORT = env.int('EMAIL_PORT', default=587)
EMAIL_HOST_USER = env('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD', default='')
EMAIL_USE_TLS = True
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', default='noreply@medhelp.com')

# =============================================================================
# CELERY (Redis in production)
# =============================================================================

CELERY_TASK_ALWAYS_EAGER = False
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True

# =============================================================================
# CACHING (Redis)
# =============================================================================

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': env('REDIS_URL', default='redis://localhost:6379/1'),
    }
}

# =============================================================================
# STATIC FILES (WhiteNoise for production)
# =============================================================================

MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')  # noqa: F405
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# =============================================================================
# LOGGING (Structured for production)
# =============================================================================

LOGGING['handlers']['file']['level'] = 'WARNING'
LOGGING['loggers']['apps']['level'] = 'INFO'
LOGGING['loggers']['django']['level'] = 'WARNING'

# =============================================================================
# ADMIN CONFIGURATION
# =============================================================================

# Change admin URL for security
ADMIN_URL = env('ADMIN_URL', default='secure-admin/')

# =============================================================================
# RATE LIMITING (Strict in production)
# =============================================================================

REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {
    'auth': '10/min',
    'upload': '20/min',
    'ai': '30/min',
    'anon': '100/day',
    'user': '1000/day',
}
