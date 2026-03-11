#!/usr/bin/env bash
set -e

PLUGIN_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VENV_DIR="${PLUGIN_ROOT}/.venv"

echo "=== say-summary-supertonic setup ==="

# Create venv if not exists
if [ ! -d "$VENV_DIR" ]; then
  echo "Creating virtual environment..."
  if command -v uv &>/dev/null; then
    uv venv "$VENV_DIR"
  else
    python3 -m venv "$VENV_DIR"
  fi
fi

# Install dependencies
echo "Installing dependencies..."
if command -v uv &>/dev/null; then
  uv pip install --python "$VENV_DIR/bin/python" supertonic claude-agent-sdk
else
  "$VENV_DIR/bin/pip" install supertonic claude-agent-sdk
fi

# Rewrite hooks.json with absolute paths (Claude Code doesn't expand ${CLAUDE_PLUGIN_ROOT} at runtime)
HOOKS_FILE="${PLUGIN_ROOT}/hooks/hooks.json"
cat > "$HOOKS_FILE" << EOF
{
  "description": "Summarize and speak last Claude response using Supertonic TTS",
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "${VENV_DIR}/bin/python ${PLUGIN_ROOT}/scripts/say-summary.py",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
EOF

# Pre-download model (optional, ~260MB)
echo "Pre-downloading Supertonic model..."
"$VENV_DIR/bin/python" -c "from supertonic import TTS; TTS(auto_download=True); print('Model ready')" 2>/dev/null || true

echo ""
echo "Setup complete!"
echo "Default voice: Jessica (F3)"
echo "Edit scripts/config.json to change voice."
