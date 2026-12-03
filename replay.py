"""Replay synthetic hourly weights against your own EcoBuy stack."""
import argparse
import csv
import json
import math
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

MAX_IN_FLIGHT = 64

def probe(url):
    started = time.monotonic()
    try:
        with urlopen(url, timeout=3) as response:
            response.read()
            return ((time.monotonic() - started) * 1000, response.headers.get("X-EcoBuy-Host"))
    except OSError:
        return (None, None)

def collect(pending):
    for future, row in list(pending.items()):
        if not future.done():
            continue
        del pending[future]
        latency, host = future.result()
        if latency is None or not host:
            row["errors"] += 1
        else:
            row["latencies"].append(latency)
            row["hosts"][host] += 1

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--seconds-per-hour", type=int, default=60)
    parser.add_argument("--peak-rps", type=int, default=80)
    parser.add_argument("--output", type=Path, default=Path("observed-results.json"))
    args = parser.parse_args()
    if urlsplit(args.url).scheme not in ("http", "https") or not 1 <= args.peak_rps <= 120 or args.seconds_per_hour < 1:
        parser.error("Use an HTTP(S) EcoBuy URL, 1–120 peak RPS, and positive phase duration.")
    with (Path(__file__).parent / "datasets" / "traffic.csv").open() as dataset:
        phases = list(csv.DictReader(dataset))
    peak = max(int(row["hits"]) for row in phases)
    results = []
    pending = {}
    with ThreadPoolExecutor(max_workers=MAX_IN_FLIGHT) as pool:
        for phase in phases:
            rps = max(1, round(args.peak_rps * int(phase["hits"]) / peak))
            print(f"{phase['hour_utc']} dataset hour | {phase['phase']} | {rps} offered requests/s", flush=True)
            started = time.monotonic()
            deadline = started + args.seconds_per_hour
            for index in range(rps * args.seconds_per_hour):
                scheduled = started + index / rps
                time.sleep(max(0, scheduled - time.monotonic()))
                now = time.monotonic()
                if now >= deadline:
                    break
                minute = time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())
                if not results or (results[-1]["utc_minute"], results[-1]["phase"]) != (minute, phase["phase"]):
                    results.append({"utc_minute": minute, "phase": phase["phase"], "rps": rps,
                                    "sent": 0, "errors": 0, "skipped": 0, "latencies": [], "hosts": Counter()})
                row = results[-1]
                collect(pending)
                if len(pending) >= MAX_IN_FLIGHT or now - scheduled >= 1 / rps:
                    row["skipped"] += 1
                    continue
                row["sent"] += 1
                pending[pool.submit(probe, args.url)] = row
            time.sleep(max(0, deadline - time.monotonic()))
    collect(pending)
    for row in results:
        latencies = sorted(row.pop("latencies"))
        for name, quantile in (("p50_ms", .5), ("p95_ms", .95)):
            row[name] = round(latencies[math.ceil(len(latencies) * quantile) - 1], 2) if latencies else None
    args.output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(args.output)

if __name__ == "__main__":
    main()
