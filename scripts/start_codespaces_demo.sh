#!/usr/bin/env bash
set -euo pipefail

# Development-only settings for a temporary GitHub Codespace.
export DJANGO_DEBUG=1
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
export DJANGO_ALLOWED_HOSTS="localhost,127.0.0.1,.app.github.dev"
export DJANGO_CSRF_TRUSTED_ORIGINS="https://*.app.github.dev"

# Use temporary SQLite in the Codespace instead of a hosted database.
unset DATABASE_URL || true

python manage.py migrate
python manage.py seed_workflow
python manage.py collectstatic --noinput
python manage.py check

echo
echo "Development server is starting on port 8000."
echo "Keep this terminal running while testing the site."
python manage.py runserver 0.0.0.0:8000
