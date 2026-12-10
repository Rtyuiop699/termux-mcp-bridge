#!/data/data/com.termux/files/usr/bin/bash

set -Eeuo pipefail

APP_DIR="$HOME/termux-mcp-bridge"
REPO_URL="https://github.com/Rtyuiop699/termux-mcp-bridge.git"
BRANCH="main"

trap 'echo; echo "ERROR: Installation failed at line $LINENO."; exit 1' ERR

echo "=================================="
echo "      Termux MCP Bridge Installer"
echo "=================================="

# التحقق من بيئة Termux
if [ -z "${PREFIX:-}" ] || [ ! -x "$PREFIX/bin/pkg" ]; then
    echo "ERROR: This installer requires Termux."
    exit 1
fi

echo
echo "[1/5] Updating package lists..."
pkg update -y

echo
echo "[2/5] Installing required packages..."
pkg install -y python git cloudflared

echo
echo "[3/5] Preparing project..."

if [ -d "$APP_DIR/.git" ]; then
    echo "Existing Git repository found."

    REMOTE_URL=$(git -C "$APP_DIR" remote get-url origin)

    if [ "$REMOTE_URL" != "$REPO_URL" ]; then
        echo "ERROR: The existing repository has a different remote."
        exit 1
    fi

    if [ -n "$(git -C "$APP_DIR" status --porcelain)" ]; then
        echo "ERROR: Local changes detected."
        echo "Commit or back up your changes before updating."
        exit 1
    fi

    git -C "$APP_DIR" fetch origin
    git -C "$APP_DIR" pull --ff-only origin "$BRANCH"

elif [ ! -e "$APP_DIR" ]; then
    git clone --branch "$BRANCH" "$REPO_URL" "$APP_DIR"

else
    echo "ERROR: $APP_DIR exists but is not a Git repository."
    echo "Move or back up this directory before installation."
    exit 1
fi

echo
echo "[4/5] Installing Python dependencies..."

if [ ! -x "$APP_DIR/.venv/bin/python" ]; then
    "$PREFIX/bin/python" -m venv "$APP_DIR/.venv"
fi

"$APP_DIR/.venv/bin/python" -m pip install --upgrade pip
"$APP_DIR/.venv/bin/python" -m pip install -r "$APP_DIR/requirements.txt"

chmod +x "$APP_DIR/start.sh"

echo
echo "[5/5] Verifying installation..."

"$APP_DIR/.venv/bin/python" -c "import fastmcp, uvicorn; print('Python packages: OK')"
command -v cloudflared >/dev/null 2>&1 && echo "cloudflared: OK"

if [ ! -d "$HOME/storage/shared" ]; then
    echo
    echo "NOTE: Shared storage is not linked yet."
    echo "Run this once if you need access to phone storage:"
    echo "    termux-setup-storage"
fi

echo
echo "=================================="
echo "Installation completed."
echo "=================================="
echo
echo "To start Termux MCP Bridge, run:"
echo
echo "bash ~/termux-mcp-bridge/start.sh"
echo
