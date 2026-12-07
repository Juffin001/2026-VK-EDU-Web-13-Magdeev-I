from pathlib import Path
import os
import sys
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

RUN_IN_DOCKER = os.getenv("RUN_IN_DOCKER") == "1"

if not RUN_IN_DOCKER:
    load_dotenv(BASE_DIR.parent / ".env.local")

SECRET_KEY = os.environ["SECRET_KEY"]
DEBUG = os.getenv("DEBUG", "False").lower() == "true"
TESTING = "test" in sys.argv

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("ALLOWED_HOSTS", "").split(",")
    if host.strip()
]




# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'core',
    'questions',
    'django.contrib.postgres',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

if DEBUG and not TESTING:
    INSTALLED_APPS.append("debug_toolbar")
    MIDDLEWARE.insert(1, "debug_toolbar.middleware.DebugToolbarMiddleware")
    INTERNAL_IPS = ["127.0.0.1", "::1"]

    if RUN_IN_DOCKER:
        DEBUG_TOOLBAR_CONFIG = {
            "SHOW_TOOLBAR_CALLBACK": "debug_toolbar.middleware.show_toolbar_with_docker",
        }

ROOT_URLCONF = 'application.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'questions' / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'questions.context_processors.sidebar',
            ],
        },
    },
]

WSGI_APPLICATION = 'application.wsgi.application'


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["DB_NAME"],
        "USER": os.environ["DB_USER"],
        "PASSWORD": os.environ["DB_PASSWORD"],
        "HOST": os.environ["DB_HOST"],
        "PORT": os.environ["DB_PORT"],
    }
}


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'Europe/Moscow'
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'static'

STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

MEDIA_URL = 'media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# Email
# https://docs.djangoproject.com/en/6.1/topics/email/#topic-email-configuration

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {
            "host": os.environ["SMTP_HOST"],
            "port": int(os.getenv("SMTP_PORT", "1025")),
            "username": os.getenv("SMTP_USER", ""),
            "password": os.getenv("SMTP_PASSWORD", ""),
            "use_tls": os.getenv("SMTP_USE_TLS", "False").lower() == "true",
            "use_ssl": os.getenv("SMTP_USE_SSL", "False").lower() == "true",
            "timeout": int(os.getenv("SMTP_TIMEOUT", "10")),
        },
    },
}

DEFAULT_FROM_EMAIL = os.environ["DEFAULT_FROM_EMAIL"]
SITE_URL = os.environ["SITE_URL"].rstrip("/")

LOGIN_URL = "core:login"
LOGIN_REDIRECT_URL = "questions:index"
CSRF_FAILURE_VIEW = "questions.interactions.csrf_failure"

REDIS_HOST = os.environ["REDIS_HOST"]
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

REDIS_CACHE_DB = int(os.getenv("REDIS_CACHE_DB", "0"))
REDIS_BROKER_DB = int(os.getenv("REDIS_BROKER_DB", "1"))
REDIS_BEAT_DB = int(os.getenv("REDIS_BEAT_DB", "2"))
REDIS_RESULT_DB = int(os.getenv("REDIS_RESULT_DB", "3"))

REDIS_BASE_URL = f"redis://{REDIS_HOST}:{REDIS_PORT}"

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": f"{REDIS_BASE_URL}/{REDIS_CACHE_DB}",
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
        "TIMEOUT": 600,
    },
}

if TESTING:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "askasktask-tests",
        },
    }

CELERY_BROKER_URL = f"{REDIS_BASE_URL}/{REDIS_BROKER_DB}"
CELERY_RESULT_BACKEND = f"{REDIS_BASE_URL}/{REDIS_RESULT_DB}"

CELERY_BEAT_SCHEDULER = "redbeat.RedBeatScheduler"
CELERY_REDBEAT_REDIS_URL = f"{REDIS_BASE_URL}/{REDIS_BEAT_DB}"

CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_RESULT_SERIALIZER = "json"
CELERY_RESULT_EXPIRES = 3600

CELERY_BEAT_SCHEDULE = {
    "refresh-popular-tags-every-5-minutes": {
        "task": "questions.tasks.refresh_popular_tags",
        "schedule": 300.0,
    },
    "refresh-best-users-every-5-minutes": {
        "task": "questions.tasks.refresh_best_users",
        "schedule": 300.0,
    },
}

CENTRIFUGO_API_URL = os.environ["CENTRIFUGO_API_URL"]
CENTRIFUGO_WS_URL = os.environ["CENTRIFUGO_WS_URL"]
CENTRIFUGO_TOKEN_SECRET = os.environ["CENTRIFUGO_TOKEN_SECRET"]
CENTRIFUGO_API_KEY = os.environ["CENTRIFUGO_API_KEY"]
CENTRIFUGO_TOKEN_TTL = 300
