import json
import os
import glob

def fix_connection_items(obj):
    """Recursively add 'type' and 'index' to connection item objects."""
    if isinstance(obj, dict):
        # If this is a connection item (has 'node'), add type and index
        if "node" in obj:
            if "type" not in obj:
                obj["type"] = "main"
            if "index" not in obj:
                obj["index"] = 0
        for key, value in obj.items():
            fix_connection_items(value)
    elif isinstance(obj, list):
        # For each item in list (like output groups), recurse
        for item in obj:
            fix_connection_items(item)

def fix_workflow(fpath):
    with open(fpath, 'r', encoding='utf-8') as f:
        try:
            data = json.load(f)
        except Exception as e:
            print(f"SKIP {fpath}: {e}")
            return

    if "nodes" not in data:
        print(f"SKIP {fpath}: no nodes field")
        return

    # Ensure required n8n workflow fields
    data.setdefault("connections", {})
    data.setdefault("settings", {})
    data.setdefault("staticData", None)
    data.setdefault("meta", {})
    if "active" not in data:
        data["active"] = False

    # Fix connection items: add type="main" and index
    fix_connection_items(data.get("connections", {}))

    # Remove 'id' if present so n8n generates clean IDs
    data.pop("id", None)

    with open(fpath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    print(f"Fixed {fpath}")

def main():
    # Fix all json files in n8n-workflows/ subdirs
    for f in sorted(glob.glob("*/*.json")):
        fix_workflow(f)

if __name__ == "__main__":
    main()
