#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
g++ -std=c++17 -Itests -Iesphome/components/printbridge_mx tests/check.cpp esphome/components/printbridge_mx/printbridge_mx.cpp -o "$tmp/check"
"$tmp/check"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=printbridge_mx python3 - <<'PY'
import panel, run, wake
for i in range(3,10):
    job = {'job-state':i, 'job-printer-uri':'ipp://localhost/printers/'+run.Q}
    assert wake.processing({1:job},run.Q) == (i==5)
    assert not wake.processing({1:job},'other')
assert not wake.processing({},run.Q)
print('IPP states OK')
PY
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=printbridge_mx python3 tests/test_discovery.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=printbridge_mx python3 tests/test_wake.py
