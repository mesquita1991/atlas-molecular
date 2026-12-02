#!/usr/bin/env bash
set -euo pipefail
browser="$(command -v google-chrome || command -v chromium || command -v chromium-browser || true)"
[ -n "$browser" ] || { echo "::error::Browser unavailable"; exit 1; }
cp scripts/population-browser-test.html docs/.population-test.html
python3 -m http.server 8768 --directory docs >/tmp/atlas-pop-http.log 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true; rm -f docs/.population-test.html' EXIT
for _ in {1..20}; do if curl -fsS http://127.0.0.1:8768/.population-test.html >/dev/null; then break; fi; sleep 1; done
"$browser" --headless --no-sandbox --disable-dev-shm-usage --virtual-time-budget=20000 --dump-dom http://127.0.0.1:8768/.population-test.html >/tmp/atlas-pop-dom.html 2>/tmp/atlas-pop-browser.log
grep -q 'data-test="pass"' /tmp/atlas-pop-dom.html || { tail -c 1500 /tmp/atlas-pop-dom.html; exit 1; }
echo "Population browser: benchmark, model selection, held-out publication, analyte and reset passed"