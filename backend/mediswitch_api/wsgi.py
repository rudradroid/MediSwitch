"""WSGI config for MediSwitch backend."""
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mediswitch_api.settings")
application = get_wsgi_application()
