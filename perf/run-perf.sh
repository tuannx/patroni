#!/bin/sh
# Re-run patroni perf benches and compare against perf/baseline.json
# regression >10% = warn, >25% = block
set -e; cd "$(dirname "$0")/.."
if [ -f perf/baseline.json ]; then python3 perf/bench_perf.py --compare perf/baseline.json; else python3 perf/bench_perf.py; fi
