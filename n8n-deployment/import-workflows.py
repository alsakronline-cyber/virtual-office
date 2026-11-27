#!/usr/bin/env python3
"""Import n8n workflows from local folders into the running n8n instance via API and activate them."""
import json
import os
import sys
import urllib.request
import urllib.error

API_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI3Y2UwZmE5Yy01OTM4LTRkNDgtOWRjYi0yYWYzNTY2ZDIxMGEiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiZDM5YmYyMmQtZWJhZC00YTQ2LWE1ZDgtYWU4ZGIwMTY0ODU5IiwiaWF0IjoxNzk1NjE3MTA3fQ.bpkP4bBP97lpIiBsZBB53rg6jD2D5ChcfTNFObPvlpQ"
BASE_URL = "https://n8n.alsakronline.com/api/v1/workflows"
WORKFLOWS_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "n8n-workflows")

def post_workflow(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Ensure active is true
    data["active"] = True

    req = urllib.request.Request(
        BASE_URL,
        data=json.dumps(data).encode("utf-8"),
        headers={
            "X-N8N-API-KEY": API_KEY,
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, body
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")

def main():
    root = WORKFLOWS_ROOT
    if not os.path.isdir(root):
        print(f"Workflows root not found: {root}")
        sys.exit(1)

    total = 0
    ok = 0
    fail = 0

    for folder in sorted(os.listdir(root)):
        folder_path = os.path.join(root, folder)
        if not os.path.isdir(folder_path):
            continue
        for fname in sorted(os.listdir(folder_path)):
            if not fname.endswith(".json"):
                continue
            total += 1
            fpath = os.path.join(folder_path, fname)
            status, body = post_workflow(fpath)
            if 200 <= status < 300:
                ok += 1
                print(f"[OK]   {folder}/{fname} ({status}) - Activated")
            else:
                fail += 1
                print(f"[FAIL] {folder}/{fname} ({status}): {body[:200]}")

    print(f"\nImport & Activation complete: {ok} succeeded, {fail} failed, {total} total")

if __name__ == "__main__":
    main()
