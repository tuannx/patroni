#!/usr/bin/env python3
"""Deterministic stdlib-only perf harness for patroni pure hot paths.
Fixed inputs, fixed iteration counts, warmup=200, repeat=5, reports min ns/op.
Usage: bench_perf.py [--write-baseline] [--compare perf/baseline.json] [--output out.json]
"""
import argparse, json, os, platform, subprocess, sys, timeit
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from patroni.utils import parse_int, compare_values, deep_compare

CFG_A = {f"key{i}": {"nested": [i, str(i), {"x": i}], "flag": i % 2 == 0} for i in range(50)}
CFG_B = {f"key{i}": {"nested": [i, str(i), {"x": i}], "flag": i % 2 == 0} for i in range(50)}

BENCHES = [
    ("parse_int_unit_conversion", lambda: parse_int('4097.5kB', 'kB'), 20000),
    ("compare_values_integer", lambda: compare_values('integer', 'kB', 4098, '4097.5kB'), 20000),
    ("deep_compare_config_50keys", lambda: deep_compare(CFG_A, CFG_B), 5000),
]
WARMUP = 200

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--write-baseline", action="store_true")
    ap.add_argument("--compare"); ap.add_argument("--output"); a = ap.parse_args()
    results = {}
    for name, fn, n in BENCHES:
        for _ in range(WARMUP): fn()
        best = min(timeit.Timer(fn).repeat(repeat=5, number=n)) / n
        results[name] = {"ns_per_op": round(best*1e9, 1), "ops_per_sec": round(1/best, 1), "unit": "ns/op", "iterations_per_repeat": n, "repeat": 5}
        print(f"{name}: {results[name]['ns_per_op']:.1f} ns/op ({results[name]['ops_per_sec']:.0f} ops/s)")
    try: commit = subprocess.check_output(["git","rev-parse","HEAD"], text=True, cwd=os.path.join(os.path.dirname(__file__),"..")).strip()
    except Exception: commit = "unknown"
    doc = {"repo": "tuannx/patroni", "commit": commit, "date": "2026-11-21", "environment": f"Linux VM, Python {platform.python_version()}, 4 vCPU shared, ~7.7GB RAM", "warmup": WARMUP, "benches": results}
    out = a.output or os.path.join(os.path.dirname(__file__), "results.json")
    json.dump(doc, open(out,"w"), indent=2)
    if a.write_baseline:
        json.dump(doc, open(os.path.join(os.path.dirname(__file__),"baseline.json"),"w"), indent=2); print("baseline written")
    if a.compare:
        base = json.load(open(a.compare)); verdict = "pass"
        for name, r in results.items():
            b = base["benches"].get(name, {}).get("ns_per_op")
            if not b: print(f"{name}: no baseline"); continue
            d = (r["ns_per_op"]-b)/b*100; print(f"{name}: delta {d:+.2f}% vs baseline")
            if d > 25: verdict = "block"
            elif d > 10 and verdict == "pass": verdict = "warn"
        print(f"VERDICT: {verdict}")
    return 0
if __name__ == "__main__": raise SystemExit(main())
