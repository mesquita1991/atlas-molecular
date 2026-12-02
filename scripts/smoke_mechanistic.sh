#!/usr/bin/env bash
set -euo pipefail
browser="$(command -v google-chrome || command -v chromium || command -v chromium-browser || true)"
if [ -z "$browser" ]; then echo "::error::Browser unavailable"; exit 1; fi
cp scripts/mechanistic-browser-test.html docs/.mechanistic-browser-test.html
python3 -m http.server 8766 --directory docs >/tmp/atlas-mech-http.log 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true; rm -f docs/.mechanistic-browser-test.html' EXIT
for _ in {1..20}; do if curl -fsS http://127.0.0.1:8766/.mechanistic-browser-test.html >/dev/null; then break; fi; sleep 1; done
"$browser" --headless --no-sandbox --disable-dev-shm-usage --virtual-time-budget=20000 --dump-dom http://127.0.0.1:8766/.mechanistic-browser-test.html >/tmp/atlas-mech-dom.html 2>/tmp/atlas-mech-browser.log
if ! grep -q 'data-test="pass"' /tmp/atlas-mech-dom.html; then tail -c 1500 /tmp/atlas-mech-dom.html; exit 1; fi
echo "Browser interaction tests: initial calculation, graph, time, uncertainty, invalid inputs, reset and export state passed"
