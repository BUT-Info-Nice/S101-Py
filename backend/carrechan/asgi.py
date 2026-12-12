"""ASGI config (optionnel — Django Channels)."""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "carrechan.settings")

application = get_asgi_application()
