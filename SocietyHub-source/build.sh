
#!/usr/bin/env bash
set -o errexit

# Prevent Railway from silently deploying with SQLite.
if [ -z "${DATABASE_URL:-}" ]; then
    echo "ERROR: DATABASE_URL is missing."
    exit 1
fi

case "$DATABASE_URL" in
    postgres://*|postgresql://*)
        echo "PostgreSQL connection configured."
        ;;
    *)
        echo "ERROR: Railway requires PostgreSQL."
        exit 1
        ;;
esac

pip install -r requirements.txt

python manage.py collectstatic --noinput

python manage.py migrate --noinput

echo "SocietyHub build completed successfully."
