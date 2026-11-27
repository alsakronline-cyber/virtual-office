import json
import os
import glob

def fix_workflow(fpath):
    with open(fpath, 'r', encoding='utf-8') as f:
        try:
            data = json.load(f)
        except Exception as e:
            print(f"SKIP {fpath}: {e}")
            return

    # Derive ID from filename if missing
    base_name = os.path.basename(fpath).replace('.json', '')
    data["id"] = data.get("id") or base_name

    with open(fpath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    print(f"Added ID to {fpath}: {data['id']}")

def main():
    for f in sorted(glob.glob("*/*.json")):
        fix_workflow(f)

if __name__ == "__main__":
    main()
