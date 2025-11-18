#!/bin/bash
# Deployment script for Ortholog Finder Tool v3
# Target: dulzoltan.hu/ortholog-tool/
#
# Prerequisites:
# - Python virtualenv set up on server with: pip install -r requirements.txt a2wsgi
# - Passenger configured via .htaccess
#
# Usage: ./deploy.sh [--build-only | --upload-only]

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
FRONTEND_DIR="$PROJECT_DIR/frontend"
BACKEND_DIR="$PROJECT_DIR/backend"

# FTP/SFTP config (adjust for your setup)
FTP_HOST="ftp.fogorvosa.hu"
FTP_USER="dentalmanager@fogorvosa.hu"
REMOTE_FRONTEND="/home/fogorvosa/dulzoltan.hu/ortholog-tool"
REMOTE_BACKEND="/home/fogorvosa/ortholog-backend"

echo "=== Ortholog Finder Tool v3 — Deployment ==="
echo ""

# Step 1: Build frontend with production base path
if [ "$1" != "--upload-only" ]; then
    echo "[1/3] Building frontend..."
    cp "$SCRIPT_DIR/vite.config.prod.ts" "$FRONTEND_DIR/vite.config.ts"
    cd "$FRONTEND_DIR"
    npm run build
    # Restore dev config
    cd "$PROJECT_DIR"
    git checkout frontend/vite.config.ts 2>/dev/null || true
    echo "  Frontend build: OK ($(du -sh "$FRONTEND_DIR/dist" | cut -f1))"
fi

if [ "$1" == "--build-only" ]; then
    echo "Build-only mode. Skipping upload."
    exit 0
fi

# Step 2: Show what to upload
echo ""
echo "[2/3] Files to upload:"
echo ""
echo "  FRONTEND → $REMOTE_FRONTEND/"
echo "    Source: $FRONTEND_DIR/dist/"
echo ""
echo "  BACKEND → $REMOTE_BACKEND/"
echo "    Source: $BACKEND_DIR/app/"
echo "    Source: $BACKEND_DIR/data/ortholog.db (608 MB)"
echo "    Source: $SCRIPT_DIR/passenger_wsgi.py"
echo ""
echo "  CONFIG:"
echo "    $SCRIPT_DIR/htaccess-frontend → $REMOTE_FRONTEND/.htaccess"
echo "    $SCRIPT_DIR/htaccess-api → $REMOTE_FRONTEND/api/.htaccess"
echo ""

echo "[3/3] Manual upload required:"
echo ""
echo "  # Upload frontend:"
echo "  lftp -u $FTP_USER $FTP_HOST -e 'mirror -R $FRONTEND_DIR/dist/ $REMOTE_FRONTEND/; quit'"
echo ""
echo "  # Upload backend:"
echo "  lftp -u $FTP_USER $FTP_HOST -e 'mirror -R $BACKEND_DIR/app/ $REMOTE_BACKEND/app/; quit'"
echo ""
echo "  # Upload DB (large file, use rsync if available):"
echo "  rsync -avz $BACKEND_DIR/data/ortholog.db $FTP_USER@$FTP_HOST:$REMOTE_BACKEND/data/"
echo ""
echo "  # Restart Passenger:"
echo "  ssh $FTP_USER@$FTP_HOST 'touch $REMOTE_BACKEND/tmp/restart.txt'"
echo ""
echo "=== Done ==="
