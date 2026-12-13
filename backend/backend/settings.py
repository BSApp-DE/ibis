from datetime import timedelta
from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-$m(%ix36xjrde!ltppj9=kbon25w1&z^fn2l@7#+&^&)lmx%r2')
DEBUG = os.getenv('DEBUG', 'False') == 'True'
ALLOW_REGISTRATION = os.getenv('ALLOW_REGISTRATION', 'False') == 'True'

# Captcha ohne Dienstleister für die Selbstregistrierung (aus Bennu, accounts/captcha.py)
REGISTER_CAPTCHA_ENABLED = os.getenv('REGISTER_CAPTCHA_ENABLED', 'True') == 'True'
REGISTER_CAPTCHA_DIFFICULTY = int(os.getenv('REGISTER_CAPTCHA_DIFFICULTY', '18'))
if not 1 <= REGISTER_CAPTCHA_DIFFICULTY <= 28:
    raise RuntimeError('REGISTER_CAPTCHA_DIFFICULTY muss zwischen 1 und 28 liegen. Aborting.')
REGISTER_CAPTCHA_MIN_SECONDS = int(os.getenv('REGISTER_CAPTCHA_MIN_SECONDS', '3'))
REGISTER_CAPTCHA_TTL_SECONDS = int(os.getenv('REGISTER_CAPTCHA_TTL_SECONDS', '3600'))

# Anzahl eigener Reverse-Proxys vor Django (für die Client-IP beim Rate-Limiting)
TRUSTED_PROXY_HOPS = int(os.getenv('TRUSTED_PROXY_HOPS', '1'))

# Basis-URL des Frontends für Links in E-Mails (z. B. Einladungen)
FRONTEND_URL = os.getenv('FRONTEND_URL', 'http://localhost:5173')

ALLOWED_HOSTS = [h for h in os.getenv('ALLOWED_HOSTS', '').split(',') if h]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'corsheaders',
    'ninja_extra',
    'ninja_jwt',
    'ninja_jwt.token_blacklist',
    'accounts',
    'vereinsverwaltung',
    'masterdata',
    'tournaments',
    'registrations',
    'results',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    # Datei-Uploads per PATCH (Vereinslogo) — Django befüllt request.FILES sonst nur bei POST.
    'ninja.compatibility.files.fix_request_files_middleware',
]

ROOT_URLCONF = 'backend.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'backend.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        # Docker: DB_PATH zeigt in ein Volume-Verzeichnis (docker-compose.yml)
        'NAME': os.getenv('DB_PATH', str(BASE_DIR / 'db.sqlite3')),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Email — console backend in dev, SMTP in prod
if DEBUG:
    EMAIL_BACKEND = 'backend.mail_console.ReadableConsoleBackend'
else:
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = os.getenv('EMAIL_HOST', 'localhost')
    EMAIL_PORT = int(os.getenv('EMAIL_PORT', '587'))
    EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS', 'True') == 'True'
    EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
    EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')

DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'noreply@webapp.local')

MFA_CHALLENGE_EXPIRY_MINUTES = 5
PASSWORD_RESET_TIMEOUT = 3600  # „Passwort vergessen“: Link 1 Stunde gültig
MFA_APP_NAME = os.getenv('MFA_APP_NAME', 'Ibis')

LANGUAGE_CODE = 'de-de'
TIME_ZONE = 'Europe/Berlin'

# Sportjahr N beginnt am 1. dieses Monats im Jahr N−1 (WSV/DSB: 1. Oktober), siehe masterdata.models.sport_year_for
SPORT_YEAR_START_MONTH = 10
USE_I18N = False
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Hochgeladene Dateien (Vereinslogos). Im Docker-Betrieb braucht /app/backend/media ein Volume.
MEDIA_URL = '/media/'
MEDIA_ROOT = Path(os.getenv('MEDIA_ROOT', str(BASE_DIR / 'media')))

# Cache für Rate-Limits und den Captcha-Replay-Schutz. Mit mehreren Gunicorn-Workern einen
# gemeinsamen Cache verwenden (z. B. CACHE_BACKEND=django.core.cache.backends.db.DatabaseCache
# mit CACHE_LOCATION=cache_table), sonst zählt jeder Worker für sich.
CACHES = {
    'default': {
        'BACKEND': os.getenv('CACHE_BACKEND', 'django.core.cache.backends.locmem.LocMemCache'),
        'LOCATION': os.getenv('CACHE_LOCATION', 'ibis-default'),
        'OPTIONS': {'MAX_ENTRIES': int(os.getenv('CACHE_MAX_ENTRIES', '100000'))},
    },
}

FRONTEND_BUILD_DIR = Path(os.getenv('FRONTEND_BUILD_DIR', str(BASE_DIR.parent / 'frontend' / 'build')))
WHITENOISE_ROOT = str(FRONTEND_BUILD_DIR)
WHITENOISE_INDEX_FILE = True

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# CORS
CORS_ALLOWED_ORIGINS = [
    o for o in os.getenv('CORS_ALLOWED_ORIGINS', 'http://localhost:5173').split(',') if o
]

# JWT
NINJA_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,
}
