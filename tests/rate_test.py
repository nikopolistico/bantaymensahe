"""Show that Nginx rate-limits one device: sends many requests at once and counts status codes.

Usage: python tests/rate_test.py https://192.168.1.10 --requests 60 --insecure
Expected with rate=10r/s burst=20: about 20 answered 200, the rest refused with 503.
Writes results/rate_test.json.
"""
import argparse
import asyncio
import json
from collections import Counter
from pathlib import Path

import httpx


async def run(base, total, verify):
    url = base.rstrip("/") + "/api/health"
    async with httpx.AsyncClient(verify=verify, timeout=30) as client:
        codes = await asyncio.gather(*(client.get(url) for _ in range(total)))
    return {"url": url, "requests": total, "status_codes": dict(sorted(Counter(r.status_code for r in codes).items()))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base_url")
    ap.add_argument("--requests", type=int, default=60)
    ap.add_argument("--insecure", action="store_true")
    a = ap.parse_args()
    result = asyncio.run(run(a.base_url, a.requests, not a.insecure))
    out = Path(__file__).resolve().parent.parent / "results"
    out.mkdir(exist_ok=True)
    (out / "rate_test.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
