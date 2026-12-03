"""ASGI config for KdDjango project."""
import os
import sys
from pathlib import Path

from _compat import install_cgi_shim

install_cgi_shim()

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'KdDjango.settings')

from django.core.asgi import get_asgi_application  # noqa: E402

application = get_asgi_application()
