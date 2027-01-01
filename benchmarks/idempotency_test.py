"""Benchmark #2: Concurrent Webhook Idempotency.

Replays the exact same idempotency_key 20 times concurrently and verifies
EXACTLY 1 succeeds (202) and 19 are rejected as duplicates (409).

Run while FastAPI is running on http://127.0.0.1:8000:
    python benchmarks/idempotency_test.py
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import time
import urllib.error
import urllib.request

BASE_URL = "http://127.0.0.1:8000"
TOTAL_REPLAYS = 20


def _post_review(key: str) -> int:
    payload = {
        "org_id": "idem-bench-org",
        "repo_url": "https://github.com/zidan/bench",
        "pr_number": 99,
        "diff": 'diff --git a/app/a.py b/app/a.py\n+password = "123"',
        "idempotency_key": key,
    }
    req = urllib.request.Request(
        f"{BASE_URL}/api/v1/reviews",
        data=json.dumps(payload).encode(),
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            resp.read()
            return resp.status
    except urllib.error.HTTPError as exc:
        exc.read()
        return exc.code


def main() -> None:
    key = f"idem-replay-{int(time.time())}"
    with ThreadPoolExecutor(max_workers=TOTAL_REPLAYS) as pool:
        results = [f.result() for f in as_completed([pool.submit(_post_review, key) for _ in range(TOTAL_REPLAYS)])]

    accepted = results.count(202)
    duplicates = results.count(409)
    print("=== IDEMPOTENCY BENCHMARK ===")
    print(f"Replays sent:       {TOTAL_REPLAYS}")
    print(f"202 Accepted:       {accepted}")
    print(f"409 Duplicates:     {duplicates}")
    print(f"Duplicate created:  {max(0, accepted - 1)}")
    assert accepted == 1 and duplicates == TOTAL_REPLAYS - 1, f"Unexpected results: {results}"
    print("PASS: 0 duplicate reviews created across concurrent replays.")


if __name__ == "__main__":
    main()
