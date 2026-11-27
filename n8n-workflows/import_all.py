import json
import os
import glob
import urllib.request
import urllib.error

API_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI0MjhkY2I5Zi00OWZjLTQ5MTUtODQwOC03OWVkNzMyZWQyMDIiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiOWI1OTlhODQtY2E5OS00MjUxLThiZjUtODhjYThhMDQ5OWUyIiwiaWF0IjoxNzk1Nzg0MTM3fQ.g3S0HAx5GH17dBarIFQIhHIoy8HOUpLCxhnxzDOGgQ0"
URL = "https://n8n.alsakronline.com/api/v1/workflows"

def fix_connections(connections):
    fixed = {}
    for node_name, types in connections.items():
        fixed[node_name] = {}
        for conn_type, outputs in types.items():
            fixed[node_name][conn_type] = []
            for output_group in outputs:
                new_group = []
                for item in output_group:
                    if isinstance(item, dict):
                        new_item = {
                            "node": item.get("node"),
                            "type": item.get("type", conn_type),
                            "index": item.get("index", 0)
                        }
                        new_group.append(new_item)
                fixed[node_name][conn_type].append(new_group)
    return fixed

def post_workflow(data):
    req = urllib.request.Request(
        URL,
        data=json.dumps(data).encode("utf-8"),
        headers={
            "X-N8N-API-KEY": API_KEY,
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
        },
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")

def main():
    root = "."
    files = glob.glob("*/*.json")
    print(f"Found {len(files)} workflow files.")

    for fpath in sorted(files):
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)

        if "connections" in data:
            data["connections"] = fix_connections(data["connections"])

        # Remove top-level 'id' if present, so n8n generates a clean one
        data.pop("id", None)

        status, resp = post_workflow(data)
        if 200 <= status < 300:
            print(f"[SUCCESS {status}] Imported {fpath}")
        else:
            print(f"[FAILED {status}] {fpath}: {resp}")

if __name__ == "__main__":
    main()
