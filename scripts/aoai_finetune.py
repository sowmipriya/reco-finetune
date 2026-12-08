"""Fine-tune a model in Azure OpenAI (Azure AI Foundry), by REST.

Standard library only. Reads AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_KEY from
.env. Build the files first (product recommender: scripts/reco_build.ts).

    python3 -I scripts/aoai_finetune.py models                      # which models this resource can fine-tune
    python3 -I scripts/aoai_finetune.py start --model <model> --train data/reco/train.jsonl --val data/reco/val.jsonl [--epochs 3] [--suffix reco]
    python3 -I scripts/aoai_finetune.py status [JOB_ID]            # default: the last job started
    python3 -I scripts/aoai_finetune.py jobs                        # all jobs

`start` uploads the training and validation files, waits until Azure has
processed them, and creates the job. Training is billed per token (the
recommender set is ~1.75M tokens per pass). When the job succeeds, the
fine-tuned model must still be DEPLOYED (Developer tier: no hourly fee) before
scripts/reco_eval.py can call it.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAST = ROOT / "out" / "aoai_last_job.json"
API_VERSION = os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21")


def load_env() -> tuple[str, str]:
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    endpoint, key = os.environ.get("AZURE_OPENAI_ENDPOINT"), os.environ.get("AZURE_OPENAI_KEY")
    if not endpoint or not key:
        sys.exit("AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_KEY are needed (.env)")
    return endpoint.rstrip("/"), key


def call(method: str, path: str, body: bytes | None = None, ctype: str = "application/json") -> dict:
    endpoint, key = load_env()
    sep = "&" if "?" in path else "?"
    url = f"{endpoint}/openai/{path}{sep}api-version={API_VERSION}"
    req = urllib.request.Request(url, data=body, method=method, headers={"api-key": key, "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} {path} → HTTP {e.code}: {e.read()[:800].decode(errors='replace')}")


def upload(path: Path) -> str:
    boundary = uuid.uuid4().hex
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="purpose"\r\n\r\nfine-tune\r\n'.encode(),
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
        f"Content-Type: application/jsonl\r\n\r\n".encode(),
        path.read_bytes(),
        f"\r\n--{boundary}--\r\n".encode(),
    ]
    f = call("POST", "files", b"".join(parts), f"multipart/form-data; boundary={boundary}")
    print(f"uploaded {path.name} → {f['id']}")
    return f["id"]


def wait_processed(file_id: str) -> None:
    while True:
        st = call("GET", f"files/{file_id}").get("status")
        if st == "processed":
            return
        if st in ("error", "failed", "deleted"):
            sys.exit(f"file {file_id}: {st}")
        print(f"  {file_id}: {st} …")
        time.sleep(15)


def cmd_models(_: argparse.Namespace) -> None:
    ms = call("GET", "models").get("data", [])
    ft = [m["id"] for m in ms if (m.get("capabilities") or {}).get("fine_tune")]
    print("\n".join(sorted(ft)) or "No fine-tunable models in this resource's region.")


def cmd_start(a: argparse.Namespace) -> None:
    train, val = Path(a.train), Path(a.val)
    for p in (train, val):
        if not p.exists():
            sys.exit(f"{p} missing: build the data first")
    tid, vid = upload(train), upload(val)
    wait_processed(tid)
    wait_processed(vid)
    job = call("POST", "fine_tuning/jobs", json.dumps({
        "model": a.model,
        "training_file": tid,
        "validation_file": vid,
        "suffix": a.suffix,
        "seed": 7,
        "hyperparameters": {"n_epochs": a.epochs},
    }).encode())
    LAST.parent.mkdir(exist_ok=True)
    LAST.write_text(json.dumps({"job": job["id"], "model": a.model, "train": train.name}, indent=1))
    print(f"job {job['id']}: {job.get('status')}")
    print("Check progress: python3 -I scripts/aoai_finetune.py status")


def cmd_status(a: argparse.Namespace) -> None:
    jid = a.job or (json.loads(LAST.read_text())["job"] if LAST.exists() else None)
    if not jid:
        sys.exit("no job id given and no last job recorded")
    j = call("GET", f"fine_tuning/jobs/{jid}")
    keep = ("id", "status", "model", "fine_tuned_model", "trained_tokens", "created_at", "finished_at", "error")
    print(json.dumps({k: j.get(k) for k in keep}, indent=1))
    ev = call("GET", f"fine_tuning/jobs/{jid}/events?limit=5").get("data", [])
    for e in reversed(ev):
        print(" ·", e.get("message"))


def cmd_jobs(_: argparse.Namespace) -> None:
    for j in call("GET", "fine_tuning/jobs?limit=20").get("data", []):
        print(j["id"], j.get("status"), j.get("model"), j.get("fine_tuned_model") or "")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("models").set_defaults(fn=cmd_models)
    s = sub.add_parser("start")
    s.add_argument("--model", required=True, help="a model id from the `models` command")
    s.add_argument("--epochs", type=int, default=3)
    s.add_argument("--suffix", default="reco")
    s.add_argument("--train", required=True, help="training JSONL")
    s.add_argument("--val", required=True, help="validation JSONL")
    s.set_defaults(fn=cmd_start)
    t = sub.add_parser("status")
    t.add_argument("job", nargs="?")
    t.set_defaults(fn=cmd_status)
    sub.add_parser("jobs").set_defaults(fn=cmd_jobs)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
