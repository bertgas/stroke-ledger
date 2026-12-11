"""Cloudflare map relay (worker/map-relay.js) with fetch mocked. Needs Node 18+. Usage from the repo root: python3 tests/relay/run_tests.py ."""
import subprocess, sys, pathlib
sys.exit(subprocess.call(['node', str(pathlib.Path(__file__).with_name('run_tests.mjs'))]))
