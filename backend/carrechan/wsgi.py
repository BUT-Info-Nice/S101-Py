"""WSGI config — déployé par Gunicorn (voir README)."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "carrechan.settings")

application = get_wsgi_application()
