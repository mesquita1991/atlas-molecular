#!/usr/bin/env bash
set -euo pipefail
browser="$(command -v google-chrome || command -v chromium || command -v chromium-browser || true)"
if [ -z "$browser" ]; then echo "::warning::No browser installed on runner; browser smoke not executed"; exit 0; fi
python3 -m http.server 8765 --directory docs >/tmp/atlas-http.log 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
for _ in {1..20}; do if curl -fsS http://127.0.0.1:8765/pkpd.html >/dev/null; then break; fi; sleep 1; done
"$browser" --headless --no-sandbox --disable-dev-shm-usage --virtual-time-budget=10000 --dump-dom http://127.0.0.1:8765/pkpd.html >/tmp/atlas-pkpd-dom.html 2>/tmp/atlas-pkpd-browser.log
grep -q 'data-ready="true"' /tmp/atlas-pkpd-dom.html
grep -q '10 moléculas' /tmp/atlas-pkpd-dom.html
echo "Browser smoke: initial load and dynamic catalogue confirmed"
