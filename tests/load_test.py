"""Measure response time and throughput of the deployed system.

Usage: python tests/load_test.py https://192.168.1.10 --requests 500 --concurrency 10 --insecure
--insecure skips the certificate check for the self-signed certificate.
Writes results/load_test.json.
"""
import argparse
import asyncio
import json
import statistics
import time
from pathlib import Path

import httpx

SAMPLES = [
    "Congrats! Nakadaog ka og P50,000. I-claim sa bit.ly/abc karon dayon",
    "Your account will be blocked. Verify at secure-login.xyz",
    "Asa ta magkita ugma para sa project?",
    "Kumain ka na ba? Uwi ka maaga mamaya",
    "Meeting moved to 3pm, see you",
]


async def worker(client, url, n, lat, errors):
    for i in range(n):
        t0 = time.perf_counter()
        try:
            r = await client.post(url, json={"text": SAMPLES[i % len(SAMPLES)]})
            if r.status_code != 200:
                errors.append(r.status_code)
        except httpx.HTTPError as e:
            errors.append(type(e).__name__)
        lat.append((time.perf_counter() - t0) * 1000)


async def run(base, total, conc, verify):
    url = base.rstrip("/") + "/api/check"
    lat, errors = [], []
    per = total // conc
    async with httpx.AsyncClient(verify=verify, timeout=30) as client:
        await client.post(url, json={"text": "warm up"})
        t0 = time.perf_counter()
        await asyncio.gather(*(worker(client, url, per, lat, errors) for _ in range(conc)))
        wall = time.perf_counter() - t0
    lat.sort()
    q = lambda p: round(lat[min(len(lat) - 1, int(p * len(lat)))], 2)
    return {
        "url": url, "requests": len(lat), "concurrency": conc, "errors": len(errors),
        "error_rate_percent": round(100 * len(errors) / max(1, len(lat)), 2),
        "throughput_rps": round(len(lat) / wall, 2),
        "latency_ms": {"mean": round(statistics.mean(lat), 2), "median": q(0.5), "p95": q(0.95), "max": round(lat[-1], 2)},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base_url")
    ap.add_argument("--requests", type=int, default=500)
    ap.add_argument("--concurrency", type=int, nargs="+", default=[1, 10, 25])
    ap.add_argument("--insecure", action="store_true")
    a = ap.parse_args()
    runs = [asyncio.run(run(a.base_url, a.requests, c, not a.insecure)) for c in a.concurrency]
    out = Path(__file__).resolve().parent.parent / "results"
    out.mkdir(exist_ok=True)
    (out / "load_test.json").write_text(json.dumps(runs, indent=2))
    print(json.dumps(runs, indent=2))


if __name__ == "__main__":
    main()
