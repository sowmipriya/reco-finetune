"""Score a recommender deployment against the app's rules on data/reco/test.jsonl.

The rules' answer is the reference ("expected" in each test row). Standard
library only; reads AZURE_OPENAI_ENDPOINT / AZURE_OPENAI_KEY from .env.

    python3 -I scripts/reco_eval.py <deployment> [--limit 150] [--workers 6]

Writes out/reco_eval_<deployment>.jsonl (every answer) and prints:
  valid JSON · each profile field · dermatologist_first · Box #1 product per
  slot (exact) · "For you": overlap of the 10 products, same order, same
  reasons · invented products (names not in the catalogue).
"""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API_VERSION = "2024-10-21"


def env() -> tuple[str, str, str]:
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return (os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/"), os.environ["AZURE_OPENAI_KEY"],
            os.environ.get("AZURE_OPENAI_DEPLOYMENT", "gpt-41"))


def chat(messages: list[dict], deployment: str | None = None, json_mode: bool = True, temperature: float = 0.7,
         max_tokens: int = 900) -> tuple[str, dict]:
    endpoint, key, dep = env()
    url = f"{endpoint}/openai/deployments/{deployment or dep}/chat/completions?api-version={API_VERSION}"
    body = {"messages": messages, "temperature": temperature, "max_tokens": max_tokens}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    for attempt in range(9):
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                     headers={"api-key": key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.load(r)
            return d["choices"][0]["message"]["content"], d.get("usage", {})
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(min(60, int(e.headers.get("retry-after") or 0) + 2 ** attempt))
                continue
            raise RuntimeError(f"HTTP {e.code}: {e.read()[:300]!r}")
        except (urllib.error.URLError, TimeoutError):
            time.sleep(min(60, 2 ** attempt))
    raise RuntimeError("gave up after retries")

CATALOG = {f"{p['brand']} {p['name']}" for p in json.loads((ROOT / "data/reco/catalog.json").read_text())}
FIELDS = ["skin_type", "sensitivity", "oiliness", "hydration", "barrier", "concerns", "dermatologist_first"]


def score(exp: dict, got: dict | None) -> dict:
    s: dict = {"json": got is not None}
    if got is None:
        return s
    gp, ep = got.get("profile", {}), exp["profile"]
    for f in FIELDS:
        s[f] = gp.get(f) == ep.get(f)
    eb = {i["function"]: i["product"] for i in exp["box_1"]}
    gb = {i.get("function"): i.get("product") for i in got.get("box_1", []) if isinstance(i, dict)}
    s["box_slots"] = len(eb)
    s["box_right"] = sum(fn in gb and gb[fn] == prod for fn, prod in eb.items())
    ef = [x["product"] for x in exp["for_you"]]
    gf = [x.get("product") for x in got.get("for_you", []) if isinstance(x, dict)]
    s["fy_n"] = len(ef)
    s["fy_overlap"] = len(set(ef) & set(gf))
    s["fy_same_order"] = ef == gf
    er = {x["product"]: x["reasons"] for x in exp["for_you"]}
    s["fy_reasons_right"] = sum(1 for x in got.get("for_you", []) if isinstance(x, dict) and er.get(x.get("product")) == x.get("reasons"))
    named = [p for p in gf + list(gb.values()) if p]
    # Product names anywhere in the answer, whatever keys the model used.
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "product" and isinstance(v, str): yield v
                else: yield from walk(v)
        elif isinstance(o, list):
            for v in o: yield from walk(v)
    named = list(walk(got))
    s["invented"] = sum(p not in CATALOG for p in named)
    s["named"] = len(named)
    s["exact"] = got == exp
    return s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("deployment")
    ap.add_argument("--limit", type=int, default=150)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    rows = [json.loads(l) for l in (ROOT / "data/reco/test.jsonl").read_text().splitlines()][: a.limit]

    def one(r: dict) -> dict:
        text, _ = chat(r["messages"], deployment=a.deployment, temperature=0, max_tokens=2500)
        try:
            got = json.loads(text)
        except Exception:
            got = None
        return {"id": r["id"], "got": got, "raw": None if got else text, "score": score(r["expected"], got)}

    with ThreadPoolExecutor(a.workers) as ex:
        res = list(ex.map(one, rows))
    (ROOT / "out").mkdir(exist_ok=True)
    with open(ROOT / f"out/reco_eval_{a.deployment}.jsonl", "w") as f:
        for r in res:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    n = len(res)
    S = [r["score"] for r in res]
    ok = [s for s in S if s["json"]]
    pct = lambda k, xs=ok: f"{100 * sum(bool(s.get(k)) for s in xs) / max(1, len(xs)):5.1f}%"
    print(f"{a.deployment}: {n} test profiles, valid JSON {100 * len(ok) / n:.1f}%")
    print("Profile:  " + "  ".join(f"{f} {pct(f)}" for f in FIELDS))
    bs, br = sum(s["box_slots"] for s in ok), sum(s["box_right"] for s in ok)
    print(f"Box #1:   right product in {br}/{bs} slots ({100 * br / max(1, bs):.1f}%)")
    fn, fo = sum(s["fy_n"] for s in ok), sum(s["fy_overlap"] for s in ok)
    print(f"For you:  {fo}/{fn} products match ({100 * fo / max(1, fn):.1f}%) · same list & order {pct('fy_same_order')}"
          f" · reasons right {sum(s['fy_reasons_right'] for s in ok)}/{fn}")
    inv, nm = sum(s["invented"] for s in ok), sum(s["named"] for s in ok)
    print(f"Invented product names: {inv}/{nm}")
    print(f"Whole answer identical to the rules: {pct('exact')}")


if __name__ == "__main__":
    main()
