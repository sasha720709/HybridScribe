#!/usr/bin/env bash
# Runs once, after the Codespace container is built.
set -euo pipefail

echo "==> Installing frontend dependencies"
(cd frontend && npm install)

echo "==> Installing backend dependencies"
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt

echo "==> Downloading spaCy Russian model (ru_core_news_sm)"
python -m spacy download ru_core_news_sm

cat <<'EOF'

===============================================================
Setup complete.

  Frontend:  cd frontend && npm run dev        -> port 5173
  Backend:   cd backend && uvicorn main:app --reload --port 8000

Not installed automatically (large, only needed for scraping):
  python -m playwright install --with-deps chromium

Environment variables the backend expects (put them in backend/.env,
or better, set them as Codespaces secrets):
  DB_URL, OPENAI_API_KEY, API_KEY, S3_BUCKET_NAME
===============================================================

EOF
