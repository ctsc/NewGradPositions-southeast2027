"""Probe careers URLs and report HTTP status / failures."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "data" / "atlanta_careers_urls.json"
OUT_PATH = ROOT / "data" / "_url_probe_results.json"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/122.0.0.0 Safari/537.36"
)


async def probe_one(
    client: httpx.AsyncClient,
    company: str,
    meta: dict,
    sem: asyncio.Semaphore,
) -> dict:
    url = meta.get("url") or ""
    el = meta.get("entry_level_url") or url
    heuristic = bool(meta.get("heuristic"))
    result = {
        "company": company,
        "url": url,
        "entry_level_url": el,
        "heuristic": heuristic,
        "url_status": None,
        "url_ok": False,
        "el_status": None,
        "el_ok": False,
        "error": None,
    }
    async with sem:
        try:
            resp = await client.get(url, follow_redirects=True)
            result["url_status"] = resp.status_code
            result["url_final"] = str(resp.url)
            result["url_ok"] = resp.status_code < 400
        except Exception as exc:
            result["error"] = f"url: {type(exc).__name__}: {exc}"
            result["url_ok"] = False

        if el and el != url:
            try:
                resp = await client.get(el, follow_redirects=True)
                result["el_status"] = resp.status_code
                result["el_final"] = str(resp.url)
                result["el_ok"] = resp.status_code < 400
            except Exception as exc:
                result["error"] = (result.get("error") or "") + f" | el: {type(exc).__name__}: {exc}"
                result["el_ok"] = False
        else:
            result["el_status"] = result["url_status"]
            result["el_ok"] = result["url_ok"]
            result["el_final"] = result.get("url_final")
    return result


async def main() -> None:
    data = json.loads(MAP_PATH.read_text(encoding="utf-8"))
    companies: dict = data.get("companies") or {}
    # Probe all, but prioritize heuristics in reporting
    items = list(companies.items())
    sem = asyncio.Semaphore(20)
    timeout = httpx.Timeout(20.0, connect=10.0)
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"}

    async with httpx.AsyncClient(timeout=timeout, headers=headers) as client:
        tasks = [probe_one(client, name, meta, sem) for name, meta in items]
        results = await asyncio.gather(*tasks)

    for r in results:
        status = r.get("url_status")
        if r["url_ok"]:
            r["class"] = "ok"
        elif status == 403:
            r["class"] = "bot_blocked"
        elif status == 429:
            r["class"] = "rate_limited"
        elif status == 404:
            r["class"] = "not_found"
        elif r.get("error"):
            r["class"] = "error"
        else:
            r["class"] = "fail"

    ok = [r for r in results if r["class"] == "ok"]
    bot_blocked = [r for r in results if r["class"] == "bot_blocked"]
    rate_limited = [r for r in results if r["class"] == "rate_limited"]
    # Soft statuses: WAF 403 / rate-limit 429 — URL is usually valid for browsers/scrapers
    soft_ok = {"ok", "bot_blocked", "rate_limited"}
    failing = [r for r in results if r["class"] not in soft_ok]
    heuristic_fail = [r for r in failing if r["heuristic"]]
    curated_fail = [r for r in failing if not r["heuristic"]]

    payload = {
        "total": len(results),
        "ok": len(ok),
        "bot_blocked": len(bot_blocked),
        "rate_limited": len(rate_limited),
        "failing": len(failing),
        "heuristic_failing": len(heuristic_fail),
        "curated_failing": len(curated_fail),
        "results": results,
        "failing_companies": failing,
        "bot_blocked_companies": bot_blocked,
        "rate_limited_companies": rate_limited,
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(
        f"total={len(results)} ok={len(ok)} bot_blocked={len(bot_blocked)} "
        f"rate_limited={len(rate_limited)} hard_fail={len(failing)}"
    )
    print(f"heuristic_failing={len(heuristic_fail)} curated_failing={len(curated_fail)}")
    print(f"wrote {OUT_PATH}")
    for r in failing[:50]:
        print(
            f"FAIL {r['company']}: {r['url_status']} "
            f"{'(heuristic)' if r['heuristic'] else '(curated)'} "
            f"{r.get('error') or r['url']}"
        )
    if bot_blocked:
        print(f"\nbot_blocked ({len(bot_blocked)}): "
              + ", ".join(r["company"] for r in bot_blocked[:25]))
    if rate_limited:
        print(f"rate_limited ({len(rate_limited)}): "
              + ", ".join(r["company"] for r in rate_limited))


if __name__ == "__main__":
    asyncio.run(main())
