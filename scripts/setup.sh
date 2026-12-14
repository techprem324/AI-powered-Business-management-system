#!/usr/bin/env bash
set -e
echo "=== Setting up CartIQ ==="
cd backend
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python -m ml.run_all
python -m app.seed
cd ../frontend
npm install
echo "Setup complete! Run bash scripts/start.sh to launch."
