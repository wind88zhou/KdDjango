"""Django settings for the TestDev Platform.

Based on the original KdDjango project (Django 3.0.8) and upgraded to the
Django 3.2 LTS line. Security hazards in the original file (hard-coded public
MySQL credentials, DEBUG=True, ALLOWED_HOSTS=['*'], disabled CSRF middleware)
have been removed.
"""
import os
from pathlib import Path

from _compat import install_cgi_shim

install_cgi_shim()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    'TESTDEV_SECRET_KEY',
    'django-insecure-localdev-only-change-me-in-production',
)

DEBUG = os.environ.get('TESTDEV_DEBUG', '1') == '1'

ALLOWED_HOSTS = ['127.0.0.1', 'localhost', '*'] if DEBUG else [
    h for h in os.environ.get('TESTDEV_ALLOWED_HOSTS', 'localhost').split(',') if h
]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Legacy learning apps are kept as source code and URL routes only.
    # Their historical migrations conflict (two apps map to the same `bookinfo`
    # table), so they are intentionally excluded from INSTALLED_APPS; the
    # platform does not depend on their data models.
    # Test development platform apps
    'api_test',
    'ui_test',
    'perf_test',
    'case_mgmt',
    'ai_test',
    'data_label',
    'reports',
    'openapi',
    'allure_reports',
    'scheduler_app',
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

ROOT_URLCONF = 'KdDjango.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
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

WSGI_APPLICATION = 'KdDjango.wsgi.application'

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

LANGUAGE_CODE = 'zh-Hans'
TIME_ZONE = 'Asia/Shanghai'
USE_I18N = True
USE_L10N = True
USE_TZ = False

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
MEDIA_ROOT = BASE_DIR / 'static' / 'media'
MEDIA_URL = '/media/'

DEFAULT_AUTO_FIELD = 'django.db.models.AutoField'

# Execution engine settings
API_TEST_TIMEOUT = int(os.environ.get('API_TEST_TIMEOUT', '10'))
PERF_TEST_MAX_WORKERS = int(os.environ.get('PERF_TEST_MAX_WORKERS', '50'))
UPLOAD_ROOT = BASE_DIR / 'uploads'
UPLOAD_ROOT.mkdir(exist_ok=True)
