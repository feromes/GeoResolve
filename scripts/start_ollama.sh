#!/bin/sh
set -eu

OLLAMA_BIN="/Applications/Ollama.app/Contents/Resources/ollama"

if [ ! -x "$OLLAMA_BIN" ]; then
    echo "Ollama não encontrado em /Applications/Ollama.app" >&2
    exit 1
fi

exec "$OLLAMA_BIN" serve

