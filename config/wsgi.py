import os

from django.core.wsgi import get_wsgi_application

if os.getenv("DJANGO_DEBUG", "0") != "1" and not os.getenv("DJANGO_SECRET_KEY"):
    raise RuntimeError(
        "DJANGO_SECRET_KEY must be configured before starting the production server."
    )

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_wsgi_application()
