#!/bin/bash
set -e

# Load options from environment with sensible defaults
MODEL_PATH=${LLM_MODEL:-"/models/sarvam-2b-v0.5.Q4_K_M.gguf"}
L_PORT=${LLAMA_PORT:-"8080"}
F_PORT=${FASTAPI_PORT:-"9000"}

# Use --no-mmap by default if LLAMA_ARGS is completely unset (Pi 4 default)
if [ -z "${LLAMA_ARGS+x}" ]; then
  L_ARGS="--no-mmap"
else
  # Strip quotes if present (e.g. YAML quotes like "")
  L_ARGS=$(echo "$LLAMA_ARGS" | sed 's/^["]*//;s/["]*$//')
fi

echo "🤖 Starting llama-server on port $L_PORT with model $MODEL_PATH..."
llama-server \
  -m "$MODEL_PATH" \
  --host 127.0.0.1 --port "$L_PORT" \
  -c 2048 \
  -t $(nproc) \
  $L_ARGS \
  --log-disable &

echo "⏳ Waiting for llama-server to load model (could take 1-2 minutes)..."
until curl -sf http://127.0.0.1:"$L_PORT"/health > /dev/null 2>&1; do
  sleep 2
done
echo "✅ llama-server ready"

echo "🌐 Starting API on :$F_PORT..."
cd /app
exec uvicorn api:app --host 0.0.0.0 --port "$F_PORT"
