#!/bin/bash
set -e

# The C++ binary is compiled at build time by the local `backend` package
# (see requirements.txt): the runtime image has no compiler.
echo "Starting FastAPI server..."
exec uvicorn app:app --host 0.0.0.0 --port "$PORT"
