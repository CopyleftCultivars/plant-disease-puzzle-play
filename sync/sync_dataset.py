#!/usr/bin/env python
"""Copy shared solutions from the game's Google Form into the public Hugging Face dataset.

The game posts each batch of records as the one answer ("payload") of a Google Form. The form's
response sheet is published as CSV. This script reads that CSV, checks every payload with
validate.py, keeps one row per record id, and writes them all to data/records.jsonl in the
dataset, committing only when the file changed. It rebuilds the whole file from the sheet each
time, so running it twice, or after a failure, is always safe. Rows that fail the checks are
counted and dropped, never copied.

Usage: python sync_dataset.py --csv URL_OR_FILE [--dataset REPO] [--dry-run OUT.jsonl]
Needs HF_TOKEN (write access to the dataset) unless --dry-run.
"""
import argparse
import csv
import io
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate   # noqa: E402

PATH_IN_REPO = "data/records.jsonl"
MAX_CSV = 200 * 1024 * 1024


def read_csv(src):
    if src.startswith("https://"):
        with urllib.request.urlopen(src, timeout=60) as res:
            raw = res.read(MAX_CSV + 1)
        if len(raw) > MAX_CSV:
            raise SystemExit("sheet is larger than expected; stopping")
        text = raw.decode("utf-8-sig")
    else:
        with open(src, encoding="utf-8-sig") as fh:
            text = fh.read()
    return list(csv.reader(io.StringIO(text)))


def build(rows):
    """Return (jsonl text, counts) from the sheet's rows (first row is the header)."""
    if not rows:
        return "", {"responses": 0, "rejected": 0, "records": 0}
    head = [h.strip().lower() for h in rows[0]]
    col = head.index("payload") if "payload" in head else len(head) - 1
    seen, out, rejected = set(), [], 0
    for row in rows[1:]:
        try:
            dev, ses, recs = validate.submission(json.loads(row[col]))
        except (ValueError, IndexError, TypeError):
            rejected += 1
            continue
        for r in recs:
            if r["rid"] in seen:
                continue
            seen.add(r["rid"])
            out.append({"device": dev, "session": ses, **r})
    out.sort(key=lambda r: (r["t"], r["rid"]))
    text = "".join(json.dumps(r, separators=(",", ":"), sort_keys=True) + "\n" for r in out)
    return text, {"responses": len(rows) - 1, "rejected": rejected, "records": len(out)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--dataset", default="CopyleftCultivars/plant-disease-puzzle-solutions")
    ap.add_argument("--dry-run")
    args = ap.parse_args()
    text, counts = build(read_csv(args.csv))
    print(json.dumps(counts))
    if args.dry_run:
        with open(args.dry_run, "w") as fh:
            fh.write(text)
        return
    from huggingface_hub import HfApi, hf_hub_download
    from huggingface_hub.errors import EntryNotFoundError
    api = HfApi(token=os.environ["HF_TOKEN"])
    try:
        with open(hf_hub_download(args.dataset, PATH_IN_REPO, repo_type="dataset", token=api.token)) as fh:
            current = fh.read()
    except EntryNotFoundError:
        current = None
    if current == text:
        print("no change")
        return
    if current and len(text) < len(current) // 2:
        raise SystemExit("new file is less than half the old one; stopping rather than losing rows")
    api.upload_file(path_or_fileobj=text.encode(), path_in_repo=PATH_IN_REPO, repo_id=args.dataset,
                    repo_type="dataset", commit_message=f"Sync {counts['records']} records from the game")
    print("committed")


if __name__ == "__main__":
    main()
