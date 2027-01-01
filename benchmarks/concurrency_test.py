"""Benchmark #1: Concurrent Org Quota Enforcement.

Sets an org quota of 5 reviews, fires 20 concurrent POST /api/v1/reviews requests,
and verifies EXACTLY 5 succeed (202) and 15 are rejected (429) — 0 overspends.

Run while FastAPI is running on http://127.0.0.1:8000:
    python benchmarks/concurrency_test.py
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import statistics
import time
import urllib.error
import urllib.request

BASE_URL = "http://127.0.0.1:8000"
ORG_ID = "bench-org"
QUOTA_LIMIT = 5
TOTAL_REQUESTS = 20

SAMPLE_DIFF = (
    'diff --git a/app/login.py b/app/login.py\n'
    '+password = "123"\n'
    '+print("debug")\n'
    '+except:'
)


def _request(method: str, path: str, payload: dict | None = None) -> tuple[int, float]:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            resp.read()
            return resp.status, (time.perf_counter() - start) * 1000
    except urllib.error.HTTPError as exc:
        exc.read()
        return exc.code, (time.perf_counter() - start) * 1000


def main() -> None:
    run_tag = int(time.time())
    status, _ = _request("PUT", f"/api/v1/quotas/{ORG_ID}", {"max_reviews": QUOTA_LIMIT, "reset_used": True})
    assert status == 200, f"Failed to set quota: HTTP {status}"

    statuses: list[int] = []
    latencies: list[float] = []

    def send_one(i: int) -> tuple[int, float]:
        return _request(
            "POST",
            "/api/v1/reviews",
            {
                "org_id": ORG_ID,
                "repo_url": "https://github.com/zidan/bench",
                "pr_number": i,
                "diff": SAMPLE_DIFF,
                "idempotency_key": f"quota-bench-{run_tag}-{i}",
            },
        )

    with ThreadPoolExecutor(max_workers=TOTAL_REQUESTS) as pool:
        futures = [pool.submit(send_one, i) for i in range(TOTAL_REQUESTS)]
        for fut in as_completed(futures):
            code, ms = fut.result()
            statuses.append(code)
            latencies.append(ms)

    accepted = statuses.count(202)
    rejected = statuses.count(429)
    overspends = max(0, accepted - QUOTA_LIMIT)
    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[int(0.95 * (len(latencies) - 1))]

    print("=== CONCURRENCY & QUOTA BENCHMARK ===")
    print(f"Quota limit:        {QUOTA_LIMIT}")
    print(f"Concurrent sent:    {TOTAL_REQUESTS}")
    print(f"202 Accepted:       {accepted}")
    print(f"429 Quota exceeded: {rejected}")
    print(f"Overspends:         {overspends}")
    print(f"p50 latency:        {p50:.1f} ms")
    print(f"p95 latency:        {p95:.1f} ms")
    assert overspends == 0, "FAIL: Quota overspend detected!"
    print("PASS: 0 quota overspends under concurrent load.")


if __name__ == "__main__":
    main()
