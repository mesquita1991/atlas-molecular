#!/usr/bin/env bash
set -euo pipefail
browser="$(command -v google-chrome || command -v chromium || command -v chromium-browser || true)"
[ -n "$browser" ] || { echo "::error::Browser unavailable"; exit 1; }
cp scripts/calibration-browser-test.html docs/.calibration-test.html
python3 -m http.server 8767 --directory docs >/tmp/atlas-cal-http.log 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true; rm -f docs/.calibration-test.html' EXIT
for _ in {1..20}; do if curl -fsS http://127.0.0.1:8767/.calibration-test.html >/dev/null; then break; fi; sleep 1; done
"$browser" --headless --no-sandbox --disable-dev-shm-usage --virtual-time-budget=20000 --dump-dom http://127.0.0.1:8767/.calibration-test.html >/tmp/atlas-cal-dom.html 2>/tmp/atlas-cal-browser.log
grep -q 'data-test="pass"' /tmp/atlas-cal-dom.html || { tail -c 1500 /tmp/atlas-cal-dom.html; exit 1; }
echo "Calibration browser: fit, curves, profile, export state and invalid-input guard passed"