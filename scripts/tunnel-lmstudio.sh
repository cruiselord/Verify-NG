#!/usr/bin/env bash
set -e

echo "=== VerifyNG LM Studio Tunnel ==="
echo ""
echo "1. Checking LM Studio ..."
if ! curl -s http://localhost:1234/v1/models > /dev/null 2>&1; then
  echo "   ERROR: LM Studio not reachable at http://localhost:1234"
  echo "   Make sure LM Studio is running with OvisOCR2 model loaded."
  exit 1
fi
echo "   LM Studio OK"
echo ""
echo "2. Starting cloudflared tunnel (http://localhost:1234 -> public URL)..."
echo "   Copy the trycloudflare.com URL below when it appears."
echo ""
exec cloudflared tunnel --url http://localhost:1234 --no-autoupdate
