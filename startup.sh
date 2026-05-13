#!/bin/bash
# MindCompanion++ — Render startup script
# Runs DB init then starts gunicorn

echo "Initialising database..."
python -c "from database import init_db; init_db()"

echo "Starting server..."
exec gunicorn app:app \
  --workers 2 \
  --timeout 120 \
  --bind 0.0.0.0:$PORT \
  --access-logfile - \
  --error-logfile -
