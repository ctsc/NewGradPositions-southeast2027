import json
from pathlib import Path

d = json.loads(Path("data/_url_probe_results.json").read_text(encoding="utf-8"))
for r in d["failing_companies"]:
    err = (r.get("error") or "")[:80]
    print(f"{r['company']}\t{r.get('url_status')}\t{err}\t{r['url']}")
